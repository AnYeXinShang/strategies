"""
Shared Python Utilities for FMZ Spot Trading Strategies

Common functions extracted from multiple spot strategy files:
  - Python版冰山委托-买入.md
  - Python版冰山委托-卖出.md
  - Python版单平台均衡策略教学.md
  - SpotGridStra.md
  - python版现货数字货币交易类库Python-Version-Spot-Cryptocurrency-Trading-Class-Library.md

Usage: Copy the needed functions into your strategy, or reference
this file as a template when building new spot strategies.
"""
import random


# =====================================================================
# Order Management
# =====================================================================

def cancel_pending_orders(retry_interval=1000):
    """Cancel all pending orders with a retry loop.

    Keeps polling until no orders remain. Returns whether any
    cancellation occurred.

    Args:
        retry_interval: Milliseconds between retries.
    Returns:
        True if at least one order was cancelled.
    """
    ret = False
    while True:
        orders = _C(exchange.GetOrders)
        if len(orders) == 0:
            return ret

        for j in range(len(orders)):
            exchange.CancelOrder(orders[j].Id)
            ret = True
            if j < len(orders) - 1:
                Sleep(retry_interval)
    return ret


def cancel_pending_orders_dict(retry_interval=1000):
    """Cancel all pending orders (dict-style access for Python).

    Some FMZ Python strategies use dict-style access (orders[j]["Id"])
    rather than attribute access (orders[j].Id). This variant supports that.
    """
    while True:
        orders = _C(exchange.GetOrders)
        if len(orders) == 0:
            return

        for j in range(len(orders)):
            exchange.CancelOrder(orders[j]["Id"])
            if j < len(orders) - 1:
                Sleep(retry_interval)


# =====================================================================
# Iceberg Buy
# =====================================================================

def iceberg_buy_dispatch(init_account, total_buy_net, avg_buy_once,
                         float_point, entrust_depth, max_buy_price,
                         min_stock, last_buy_price):
    """Execute one iceberg-buy dispatch cycle.

    Returns:
        (continue_loop, new_last_buy_price)
    """
    account = None
    ticker = _C(exchange.GetTicker)
    LogStatus(_D(), "ticker:", ticker)

    if last_buy_price > 0:
        if len(_C(exchange.GetOrders)) > 0:
            if (ticker["Last"] > last_buy_price
                    and ((ticker["Last"] - last_buy_price) / last_buy_price)
                    > (2 * (entrust_depth / 100))):
                Log("偏离过多, 最新成交价:", ticker["Last"], "委托价", last_buy_price)
                cancel_pending_orders_dict()
            else:
                return True, last_buy_price
        else:
            account = _C(exchange.GetAccount)
            Log("买单完成, 累计花费:",
                _N(init_account["Balance"] - account["Balance"]),
                "平均买入价:",
                _N((init_account["Balance"] - account["Balance"])
                   / (account["Stocks"] - init_account["Stocks"])))
        last_buy_price = 0

    buy_price = _N(ticker["Buy"] * (1 - entrust_depth / 100))
    if buy_price > max_buy_price:
        return True, 0

    if not account:
        account = _C(exchange.GetAccount)

    if (init_account["Balance"] - account["Balance"]) >= total_buy_net:
        return False, 0

    rand_avg = (avg_buy_once * ((100.0 - float_point) / 100.0)
                + (((float_point * 2) / 100.0) * avg_buy_once * random.random()))
    used_money = min(account["Balance"], rand_avg,
                     total_buy_net - (init_account["Balance"] - account["Balance"]))

    buy_amount = _N(used_money / buy_price)
    if buy_amount < min_stock:
        return False, 0

    exchange.Buy(buy_price, buy_amount,
                 "花费：￥", _N(used_money), "上次成交价", ticker["Last"])
    return True, buy_price


# =====================================================================
# Iceberg Sell
# =====================================================================

def iceberg_sell_dispatch(init_account, total_sell_stocks, avg_sell_once,
                          float_point, entrust_depth, min_sell_price,
                          min_stock, last_sell_price):
    """Execute one iceberg-sell dispatch cycle.

    Returns:
        (continue_loop, new_last_sell_price)
    """
    account = None
    ticker = _C(exchange.GetTicker)
    LogStatus(_D(), "ticker:", ticker)

    if last_sell_price > 0:
        if len(_C(exchange.GetOrders)) > 0:
            if (ticker["Last"] < last_sell_price
                    and ((last_sell_price - ticker["Last"]) / ticker["Last"])
                    > (2 * (entrust_depth / 100))):
                Log("偏离过多，最新成交价：", ticker["Last"], "委托价", last_sell_price)
                cancel_pending_orders_dict()
            else:
                return True, last_sell_price
        else:
            account = _C(exchange.GetAccount)
            Log("卖单完成，累计卖出：",
                _N(init_account["Stocks"] - account["Stocks"]),
                "平均卖出价：",
                _N((account["Balance"] - init_account["Balance"])
                   / (init_account["Stocks"] - account["Stocks"])))
            last_sell_price = 0

    sell_price = _N(ticker["Sell"] * (1 + entrust_depth / 100))
    if sell_price < min_sell_price:
        return True, 0

    if not account:
        account = _C(exchange.GetAccount)

    if (init_account["Stocks"] - account["Stocks"]) >= total_sell_stocks:
        return False, 0

    rand_avg = (avg_sell_once * ((100.0 - float_point) / 100.0)
                + (((float_point * 2) / 100.0) * avg_sell_once * random.random()))
    sell_amount = min(
        total_sell_stocks - (init_account["Stocks"] - account["Stocks"]),
        rand_avg
    )
    if sell_amount < min_stock:
        return False, 0

    exchange.Sell(sell_price, sell_amount, "上次成交价", ticker["Last"])
    return True, sell_price


# =====================================================================
# Balance Strategy Helpers
# =====================================================================

def balance_cancel_pending_orders():
    """Cancel all pending orders - attribute-style access variant.

    Used by 单平台均衡策略 and similar balance strategies.
    """
    ret = False
    while True:
        orders = _C(exchange.GetOrders)
        if len(orders) == 0:
            return ret
        for j in range(len(orders)):
            exchange.CancelOrder(orders[j].Id)
            ret = True
            if j < len(orders) - 1:
                Sleep(1000)
    return ret
