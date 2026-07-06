/**
 * Shared JavaScript Utilities for FMZ Futures Trading Strategies
 *
 * Common functions extracted from multiple futures strategy files:
 *   - Dual-Thrust-OKCoin-期货.md
 *   - Dual-Thrust-OKEX期货-教学.md
 *   - Dual-Thrust-OKEX-Feature.md
 *   - 教学策略TCI策略麦语言移植.md
 *   - SuperTrend策略教学.md
 *   - python版-Dual-Thrust-OKCoin-期货.md (JS counterpart)
 *   - and other futures strategies
 *
 * Usage: Copy the needed functions into your strategy, or reference
 * this file as a template when building new futures strategies.
 */

// =====================================================================
// State Constants
// =====================================================================

var STATE_IDLE  = 0;
var STATE_LONG  = 1;
var STATE_SHORT = 2;

// =====================================================================
// Position Management
// =====================================================================

/**
 * Retrieve current position for a given position type.
 *
 * @param {number} posType - PD_LONG or PD_SHORT
 * @returns {number[]} [averagePrice, amount] — returns [0, 0] if no position
 */
function GetPosition(posType) {
    var positions = exchange.GetPosition();
    for (var i = 0; i < positions.length; i++) {
        if (positions[i].Type === posType) {
            return [positions[i].Price, positions[i].Amount];
        }
    }
    return [0, 0];
}

/**
 * Retrieve position for a specific contract type and position direction.
 *
 * @param {string} contractSymbol - Contract identifier (e.g. "quarter")
 * @param {number} posType        - PD_LONG or PD_SHORT
 * @param {number} retryInterval  - Sleep between retries in ms
 * @returns {number[]} [averagePrice, amount]
 */
function GetPositionByContract(contractSymbol, posType, retryInterval) {
    retryInterval = retryInterval || 1000;
    var positions = exchange.GetPosition();
    if (!positions) {
        Sleep(retryInterval);
        return [0, 0];
    }
    for (var i = 0; i < positions.length; i++) {
        if (positions[i].ContractType === contractSymbol
            && positions[i].Type === posType) {
            return [positions[i].Price, positions[i].Amount];
        }
    }
    return [0, 0];
}

// =====================================================================
// Order Management
// =====================================================================

/**
 * Cancel all pending orders with a retry loop.
 * Continues until there are no remaining open orders.
 *
 * @param {number} retryInterval - Milliseconds between cancel attempts (default 500)
 */
function CancelPendingOrders(retryInterval) {
    retryInterval = retryInterval || 500;
    while (true) {
        var orders = exchange.GetOrders();
        for (var i = 0; i < orders.length; i++) {
            exchange.CancelOrder(orders[i].Id);
            Sleep(retryInterval);
        }
        if (orders.length === 0) {
            break;
        }
    }
}

/**
 * Cancel all orders across one or more exchange objects.
 * Useful for multi-exchange / hedging strategies.
 *
 * @param {object} e         - Exchange object (exchange or exchanges[i])
 * @param {number} orderType - Optional: filter by order type (ORDER_TYPE_BUY etc.)
 * @param {number} retryDelay - Milliseconds between retries
 */
function CancelPendingOrdersForExchange(e, orderType, retryDelay) {
    retryDelay = retryDelay || 500;
    while (true) {
        var orders = e.GetOrders();
        if (!orders) {
            Sleep(retryDelay);
            continue;
        }
        var processed = 0;
        for (var j = 0; j < orders.length; j++) {
            if (typeof orderType === 'number' && orders[j].Type !== orderType) {
                continue;
            }
            e.CancelOrder(orders[j].Id);
            processed++;
            if (j < orders.length - 1) {
                Sleep(retryDelay);
            }
        }
        if (processed === 0) {
            break;
        }
    }
}

// =====================================================================
// Trade Execution (Futures)
// =====================================================================

/**
 * Execute a state transition: close the current position (if any) and
 * open a new one in the desired direction.
 *
 * This is the core "Trade" function from the Dual Thrust family of
 * strategies, generalized for reuse.
 *
 * @param {number}  currentState  - Current state (STATE_IDLE / STATE_LONG / STATE_SHORT)
 * @param {number}  nextState     - Desired state (STATE_LONG / STATE_SHORT)
 * @param {number}  amount        - Number of contracts to open
 * @param {object}  initAccount   - Initial account snapshot (for profit logging)
 * @param {number}  [slippage=0.001] - Price slippage factor
 * @param {number}  [retryInterval=500] - ms between order attempts
 */
function TradeStateTransition(currentState, nextState, amount, initAccount, slippage, retryInterval) {
    slippage = slippage || 0.001;
    retryInterval = retryInterval || 500;
    var pfn = nextState === STATE_LONG ? exchange.Buy : exchange.Sell;

    // Close existing position
    if (currentState !== STATE_IDLE) {
        exchange.SetDirection(currentState === STATE_LONG ? "closebuy" : "closesell");
        while (true) {
            var posAmount = GetPosition(currentState === STATE_LONG ? PD_LONG : PD_SHORT)[1];
            if (posAmount === 0) {
                break;
            }
            var ticker = _C(exchange.GetTicker);
            var closePrice = nextState === STATE_LONG
                ? ticker.Sell * (1 + slippage)
                : ticker.Buy * (1 - slippage);
            pfn(closePrice, posAmount);
            Sleep(retryInterval);
            CancelPendingOrders(retryInterval);
        }
        var account = exchange.GetAccount();
        LogProfit(
            _N(account.Stocks - initAccount.Stocks, 3),
            "收益率:",
            _N((account.Stocks - initAccount.Stocks) * 100 / initAccount.Stocks, 3) + '%'
        );
    }

    // Open new position
    exchange.SetDirection(nextState === STATE_LONG ? "buy" : "sell");
    while (true) {
        var pos = GetPosition(nextState === STATE_LONG ? PD_LONG : PD_SHORT);
        if (pos[1] >= amount) {
            Log("持仓均价", pos[0], "数量:", pos[1]);
            break;
        }
        var ticker2 = _C(exchange.GetTicker);
        var openPrice = nextState === STATE_LONG
            ? ticker2.Sell * (1 + slippage)
            : ticker2.Buy * (1 - slippage);
        pfn(openPrice, amount - pos[1]);
        Sleep(retryInterval);
        CancelPendingOrders(retryInterval);
    }
}

// =====================================================================
// Dual Thrust Indicator
// =====================================================================

/**
 * Calculate Dual Thrust upper and lower tracks.
 *
 * @param {object[]} records - K-line records array
 * @param {number}   nPeriod - Lookback period
 * @param {number}   ks      - Upper track coefficient
 * @param {number}   kx      - Lower track coefficient
 * @param {number}   [pricePrecision=3] - Decimal precision for rounding
 * @returns {{upTrack: number, downTrack: number}|null} null if insufficient data
 */
function calcDualThrust(records, nPeriod, ks, kx, pricePrecision) {
    pricePrecision = pricePrecision || 3;
    if (!records || records.length <= nPeriod) {
        return null;
    }
    var bar = records[records.length - 1];
    var HH = TA.Highest(records, nPeriod, 'High');
    var HC = TA.Highest(records, nPeriod, 'Close');
    var LL = TA.Lowest(records, nPeriod, 'Low');
    var LC = TA.Lowest(records, nPeriod, 'Close');
    var range = Math.max(HH - LC, HC - LL);
    return {
        upTrack: _N(bar.Open + ks * range, pricePrecision),
        downTrack: _N(bar.Open - kx * range, pricePrecision)
    };
}

// =====================================================================
// Exit Handler
// =====================================================================

/**
 * Standard onexit handler for futures strategies.
 * Warns if there are open positions upon exit.
 */
function onexitWarnPositions() {
    var pos = exchange.GetPosition();
    if (pos.length > 0) {
        Log("警告, 退出时有持仓", pos);
    }
}

/**
 * Standard onexit handler that cancels all orders and logs account.
 */
function onexitCancelAll() {
    CancelPendingOrders();
    Log("策略成功停止");
    Log(_C(exchange.GetAccount));
}

// =====================================================================
// Main Loop Template
// =====================================================================

/**
 * Standard futures strategy main loop.
 *
 * @param {function} onTick   - Called each iteration
 * @param {number}   interval - Sleep interval in ms
 */
function runFuturesLoop(onTick, interval) {
    while (true) {
        onTick();
        Sleep(interval);
    }
}
