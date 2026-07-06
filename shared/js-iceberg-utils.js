/**
 * Shared JavaScript Utilities for FMZ Iceberg Order Strategies
 *
 * Common functions extracted from:
 *   - 冰山委托-买入.md
 *   - 冰山委托-卖出.md
 *   - 冰山委托买入简单版Simple-Iceberg-order-to-buy.md
 *   - 冰山委托卖出简单版Simple-Iceberg-order-to-sell.md
 *   - 现货冰山委托买入插件Simple-Iceberg-order-to-buy-Copy.md
 *   - 现货冰山委托卖出插件Simple-Iceberg-order-to-sell-Copy.md
 *   - Python版冰山委托-买入.md (JS counterpart)
 *   - Python版冰山委托-卖出.md (JS counterpart)
 *
 * Usage: Copy the needed functions into your strategy, or reference
 * this file as a template when building new iceberg order strategies.
 */

// =====================================================================
// Order Management
// =====================================================================

/**
 * Cancel all pending orders with a retry loop.
 *
 * @param {number} retryInterval - Milliseconds between cancel retries
 */
function CancelPendingOrders(retryInterval) {
    retryInterval = retryInterval || 1000;
    while (true) {
        var orders = _C(exchange.GetOrders);
        if (orders.length === 0) {
            return;
        }
        for (var j = 0; j < orders.length; j++) {
            exchange.CancelOrder(orders[j].Id);
            if (j < orders.length - 1) {
                Sleep(retryInterval);
            }
        }
    }
}

// =====================================================================
// Iceberg Buy
// =====================================================================

/**
 * Execute one iceberg-buy dispatch cycle.
 *
 * Checks whether the last order is still active (cancels if price has
 * deviated too much), then places a new randomized small buy order.
 *
 * @param {object}  opts
 * @param {object}  opts.initAccount    - Initial account snapshot
 * @param {number}  opts.totalBuyNet    - Total purchase amount in quote
 * @param {number}  opts.avgBuyOnce     - Mean per-order spend in quote
 * @param {number}  opts.floatPoint     - Random fluctuation percent (e.g. 10)
 * @param {number}  opts.entrustDepth   - Order depth percent (e.g. 0.1)
 * @param {number}  opts.maxBuyPrice    - Max allowed buy price
 * @param {number}  opts.minStock       - Minimum trade quantity
 * @param {number}  opts.lastBuyPrice   - Price of last buy order (0 if none)
 * @returns {{continueLoop: boolean, lastBuyPrice: number}}
 */
function icebergBuyDispatch(opts) {
    var account = null;
    var ticker = _C(exchange.GetTicker);

    if (opts.lastBuyPrice > 0) {
        if (_C(exchange.GetOrders).length > 0) {
            if (ticker.Last > opts.lastBuyPrice
                && ((ticker.Last - opts.lastBuyPrice) / opts.lastBuyPrice) > (2 * (opts.entrustDepth / 100))) {
                Log('偏离过多, 最新成交价:', ticker.Last, '委托价', opts.lastBuyPrice);
                CancelPendingOrders();
            } else {
                return { continueLoop: true, lastBuyPrice: opts.lastBuyPrice };
            }
        } else {
            account = _C(exchange.GetAccount);
            Log("买单完成, 累计花费:",
                _N(opts.initAccount.Balance - account.Balance),
                "平均买入价:",
                _N((opts.initAccount.Balance - account.Balance) / (account.Stocks - opts.initAccount.Stocks)));
        }
        opts.lastBuyPrice = 0;
    }

    var BuyPrice = _N(ticker.Buy * (1 - opts.entrustDepth / 100));
    if (BuyPrice > opts.maxBuyPrice) {
        return { continueLoop: true, lastBuyPrice: 0 };
    }

    if (!account) {
        account = _C(exchange.GetAccount);
    }

    if ((opts.initAccount.Balance - account.Balance) >= opts.totalBuyNet) {
        return { continueLoop: false, lastBuyPrice: 0 };
    }

    var RandomAvgBuyOnce = (opts.avgBuyOnce * ((100 - opts.floatPoint) / 100))
        + (((opts.floatPoint * 2) / 100) * opts.avgBuyOnce * Math.random());
    var UsedMoney = Math.min(
        account.Balance,
        RandomAvgBuyOnce,
        opts.totalBuyNet - (opts.initAccount.Balance - account.Balance)
    );

    var BuyAmount = _N(UsedMoney / BuyPrice);
    if (BuyAmount < opts.minStock) {
        return { continueLoop: false, lastBuyPrice: 0 };
    }

    exchange.Buy(BuyPrice, BuyAmount, '花费:', _N(UsedMoney), '上次成交价', ticker.Last);
    return { continueLoop: true, lastBuyPrice: BuyPrice };
}

// =====================================================================
// Iceberg Sell
// =====================================================================

/**
 * Execute one iceberg-sell dispatch cycle.
 *
 * @param {object}  opts
 * @param {object}  opts.initAccount      - Initial account snapshot
 * @param {number}  opts.totalSellStocks  - Total sell quantity in base
 * @param {number}  opts.avgSellOnce      - Mean per-order sell quantity
 * @param {number}  opts.floatPoint       - Random fluctuation percent
 * @param {number}  opts.entrustDepth     - Order depth percent
 * @param {number}  opts.minSellPrice     - Minimum allowed sell price
 * @param {number}  opts.minStock         - Minimum trade quantity
 * @param {number}  opts.lastSellPrice    - Price of last sell order (0 if none)
 * @returns {{continueLoop: boolean, lastSellPrice: number}}
 */
function icebergSellDispatch(opts) {
    var account = null;
    var ticker = _C(exchange.GetTicker);

    if (opts.lastSellPrice > 0) {
        if (_C(exchange.GetOrders).length > 0) {
            if (ticker.Last < opts.lastSellPrice
                && ((opts.lastSellPrice - ticker.Last) / ticker.Last) > (2 * (opts.entrustDepth / 100))) {
                Log('偏离过多, 最新成交价:', ticker.Last, '委托价', opts.lastSellPrice);
                CancelPendingOrders();
            } else {
                return { continueLoop: true, lastSellPrice: opts.lastSellPrice };
            }
        } else {
            account = _C(exchange.GetAccount);
            Log("卖单完成, 累计卖出:",
                _N(opts.initAccount.Stocks - account.Stocks),
                "平均卖出价:",
                _N((account.Balance - opts.initAccount.Balance) / (opts.initAccount.Stocks - account.Stocks)));
        }
        opts.lastSellPrice = 0;
    }

    var SellPrice = _N(ticker.Sell * (1 + opts.entrustDepth / 100));
    if (SellPrice < opts.minSellPrice) {
        return { continueLoop: true, lastSellPrice: 0 };
    }

    if (!account) {
        account = _C(exchange.GetAccount);
    }

    if ((opts.initAccount.Stocks - account.Stocks) >= opts.totalSellStocks) {
        return { continueLoop: false, lastSellPrice: 0 };
    }

    var RandomAvgSellOnce = (opts.avgSellOnce * ((100 - opts.floatPoint) / 100))
        + (((opts.floatPoint * 2) / 100) * opts.avgSellOnce * Math.random());
    var SellAmount = Math.min(
        opts.totalSellStocks - (opts.initAccount.Stocks - account.Stocks),
        RandomAvgSellOnce
    );
    if (SellAmount < opts.minStock) {
        return { continueLoop: false, lastSellPrice: 0 };
    }

    exchange.Sell(SellPrice, SellAmount, '上次成交价', ticker.Last);
    return { continueLoop: true, lastSellPrice: SellPrice };
}

// =====================================================================
// Iceberg Main Loop Template
// =====================================================================

/**
 * Run an iceberg buy loop until the total budget is spent.
 *
 * @param {object} opts - Same as icebergBuyDispatch opts
 * @param {number} loopInterval - Sleep in ms between dispatch cycles
 */
function runIcebergBuyLoop(opts, loopInterval) {
    if (exchange.GetName().indexOf('Futures_') !== -1) {
        throw "只支持现货";
    }
    CancelPendingOrders();
    opts.initAccount = _C(exchange.GetAccount);
    Log(opts.initAccount);
    if (opts.initAccount.Balance < opts.totalBuyNet) {
        throw "账户余额不足";
    }
    opts.lastBuyPrice = 0;
    loopInterval = Math.max(loopInterval, 1);
    while (true) {
        var result = icebergBuyDispatch(opts);
        opts.lastBuyPrice = result.lastBuyPrice;
        if (!result.continueLoop) { break; }
        Sleep(loopInterval);
    }
    Log("委托全部完成", _C(exchange.GetAccount));
}

/**
 * Run an iceberg sell loop until the total quantity is sold.
 *
 * @param {object} opts - Same as icebergSellDispatch opts
 * @param {number} loopInterval - Sleep in ms between dispatch cycles
 */
function runIcebergSellLoop(opts, loopInterval) {
    if (exchange.GetName().indexOf('Futures_') !== -1) {
        throw "只支持现货";
    }
    CancelPendingOrders();
    opts.initAccount = _C(exchange.GetAccount);
    Log(opts.initAccount);
    if (opts.initAccount.Stocks < opts.totalSellStocks) {
        throw "账户币数不足";
    }
    opts.lastSellPrice = 0;
    loopInterval = Math.max(loopInterval, 1);
    while (true) {
        var result = icebergSellDispatch(opts);
        opts.lastSellPrice = result.lastSellPrice;
        if (!result.continueLoop) { break; }
        Sleep(loopInterval);
    }
    Log("委托全部完成", _C(exchange.GetAccount));
}
