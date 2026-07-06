/**
 * Shared JavaScript Utilities for FMZ Spot Trading Strategies
 *
 * Common functions extracted from multiple spot strategy files:
 *   - 现货单币种平衡策略.md
 *   - 现货移动止盈策略.md
 *   - 现货预定价格循环买卖.md
 *   - 单平台均衡策略.md
 *   - and others by author 小草 / Zero
 *
 * Usage: Copy the needed functions into your strategy, or reference
 * this file as a template when building new spot strategies.
 */

// =====================================================================
// Order Management
// =====================================================================

/**
 * Cancel all pending orders (simple variant).
 * Loops until all open orders are cancelled.
 */
function cancelAll() {
    Log('撤销所有订单');
    var orders = exchange.GetOrders();
    if (!orders) {
        Log('获取订单失败');
    }
    for (var j = 0; j < orders.length; j++) {
        exchange.CancelOrder(orders[j].Id);
        Sleep(10);
    }
}

/**
 * Cancel all pending orders with retry loop.
 * Keeps polling until no orders remain. Returns whether any
 * cancellation occurred.
 *
 * @param {number} retryInterval - Milliseconds between retries (default 1000)
 * @returns {boolean} true if at least one order was cancelled
 */
function CancelPendingOrders(retryInterval) {
    retryInterval = retryInterval || 1000;
    var ret = false;
    while (true) {
        var orders = null;
        while (!(orders = exchange.GetOrders())) {
            Sleep(retryInterval);
        }
        if (orders.length === 0) {
            return ret;
        }
        for (var j = 0; j < orders.length; j++) {
            exchange.CancelOrder(orders[j].Id);
            ret = true;
            if (j < orders.length - 1) {
                Sleep(retryInterval);
            }
        }
    }
    return ret;
}

// =====================================================================
// Market Data
// =====================================================================

/**
 * Detect trading precision (price decimals and amount decimals) from the
 * current order book. Returns {price: <int>, amount: <int>}.
 * Falls back to {price:6, amount:6} in backtesting (IsVirtual).
 */
function GetPrecision() {
    if (IsVirtual()) {
        return { price: 6, amount: 6 };
    }
    var precision = { price: 0, amount: 0 };
    var depth = exchange.GetDepth();
    if (!depth) {
        throw '无法连接交易所行情,需要海外托管者';
    }
    for (var i = 0; i < depth.Asks.length; i++) {
        var amountStr = depth.Asks[i].Amount.toString();
        var amountPrecision = amountStr.indexOf('.') > -1
            ? amountStr.split('.')[1].length
            : 0;
        precision.amount = Math.max(precision.amount, amountPrecision);

        var priceStr = depth.Asks[i].Price.toString();
        var pricePrecision = priceStr.indexOf('.') > -1
            ? priceStr.split('.')[1].length
            : 0;
        precision.price = Math.max(precision.price, pricePrecision);
    }
    return precision;
}

// =====================================================================
// Account Tracking
// =====================================================================

/**
 * Update the global `account` variable and log buy/sell fills when the
 * stock balance changes.
 *
 * Expects globals: `account` (previous account state or null).
 * Mutates: `account`.
 *
 * @param {object} prevAccount - Previous account snapshot (may be null on first call)
 * @returns {object|null} Updated account, or null on error
 */
function updateAccount(prevAccount) {
    var acc = exchange.GetAccount();
    if (acc) {
        if (prevAccount) {
            var prevTotal = _N(prevAccount.Stocks + prevAccount.FrozenStocks, 6);
            var newTotal = _N(acc.Stocks + acc.FrozenStocks, 6);
            if (newTotal !== prevTotal) {
                if (newTotal > prevTotal) {
                    Log('买单成交：', _N(newTotal - prevTotal, 6),
                        '  数量变动：', prevTotal, ' -> ', newTotal);
                } else {
                    Log('卖单成交：', _N(prevTotal - newTotal, 6),
                        '  数量变动：', prevTotal, ' -> ', newTotal);
                }
            }
        }
        return acc;
    }
    Log('获取账户信息出错');
    return null;
}

/**
 * Fetch and return the latest ticker price.
 * Logs an error and returns 0 if the ticker API fails.
 *
 * @returns {number} Last price, or 0 on failure
 */
function updateTicker() {
    var ticker = exchange.GetTicker();
    if (ticker) {
        return ticker.Last;
    }
    Log('获取行情出错');
    return 0;
}

// =====================================================================
// Trade Execution (Spot)
// =====================================================================

/**
 * Place a buy or sell order with basic balance checks.
 *
 * @param {string}  direction  - 'buy' or 'sell'
 * @param {number}  price      - Order price
 * @param {number}  value      - Total order value in quote currency
 * @param {string}  msg        - Log message
 * @param {object}  account    - Current account snapshot
 * @param {object}  order      - Mutable order-tracking object
 *   {buy_price, buy_id, sell_price, sell_id}
 * @param {object}  precision  - {price: int, amount: int}
 * @param {number}  [balanceMultiplier=1.5] - Required balance margin
 */
function spotTrade(direction, price, value, msg, account, order, precision, balanceMultiplier) {
    if (price <= 0) { return; }
    balanceMultiplier = balanceMultiplier || 1.5;
    var amount = _N(value / price, precision.amount);

    if (order[direction + '_id']) {
        exchange.CancelOrder(order[direction + '_id']);
        order[direction + '_price'] = 0;
        order[direction + '_id'] = 0;
    }
    var id = null;
    if (direction === 'buy') {
        if (account.Balance < balanceMultiplier * value) {
            Log('资金不足, 无法挂买单');
        } else {
            id = exchange.Buy(price, amount, msg);
        }
    }
    if (direction === 'sell') {
        if (account.Stocks < balanceMultiplier * amount) {
            Log('余币不足, 无法挂卖单');
        } else {
            id = exchange.Sell(price, amount, msg);
        }
    }
    order[direction + '_id'] = id;
    order[direction + '_price'] = price;
}

// =====================================================================
// Status Display
// =====================================================================

/**
 * Compute profit relative to initial account state and log it
 * periodically via LogProfit.
 *
 * @param {object}  account       - Current account snapshot
 * @param {number}  last          - Latest price
 * @param {object}  initAccount   - {balance: <number>, amount: <number>}
 * @param {number}  initValue     - Initial portfolio value
 * @param {number}  logInterval   - Milliseconds between LogProfit calls
 * @param {number}  lastLogTime   - Timestamp of last LogProfit call
 * @returns {number} Updated lastLogTime
 */
function logProfitPeriodic(account, last, initAccount, initValue, logInterval, lastLogTime) {
    var nowValue = (account.Stocks + account.FrozenStocks) * last
        + account.Balance + account.FrozenBalance;
    var profit = _N(nowValue - initAccount.amount * last - initAccount.balance, 6);
    if (Date.now() - lastLogTime > logInterval) {
        LogProfit(profit);
        return Date.now();
    }
    return lastLogTime;
}

// =====================================================================
// Initialization Helpers
// =====================================================================

/**
 * Validate that the connected exchange is a spot exchange
 * (not futures). Throws if validation fails.
 */
function assertSpotExchange() {
    if (exchange.GetName().slice(0, 7) === 'Futures') {
        throw '此策略只支持现货';
    }
}

/**
 * Initialize or restore portfolio value tracking.
 * On first run, saves to _G; on restart, restores from _G.
 *
 * @param {object} account - Current account snapshot
 * @param {number} last    - Current price
 * @returns {{initValue: number, initAccount: {balance: number, amount: number}}}
 */
function initPortfolioTracking(account, last) {
    if (_G('init_value')) {
        return {
            initValue: _G('init_value'),
            initAccount: _G('init_account')
        };
    }
    var initValue = _N(
        account.Balance + account.FrozenBalance
        + (account.Stocks + account.FrozenStocks) * last, 6
    );
    var initAccount = {
        balance: account.Balance + account.FrozenBalance,
        amount: account.Stocks + account.FrozenStocks
    };
    Log('第一次启动策略, 始总价值为: ', initValue);
    _G('init_value', initValue);
    _G('init_account', initAccount);
    return { initValue: initValue, initAccount: initAccount };
}

// =====================================================================
// Main Loop Template
// =====================================================================

/**
 * Standard spot strategy main loop.
 *
 * @param {function} onTick       - Called each iteration
 * @param {function} updateStatus - Called each iteration (optional)
 * @param {number}   interval     - Sleep interval in ms
 */
function runSpotLoop(onTick, updateStatus, interval) {
    while (true) {
        onTick();
        if (typeof updateStatus === 'function') {
            updateStatus();
        }
        if (!IsVirtual()) {
            Sleep(interval);
        }
    }
}
