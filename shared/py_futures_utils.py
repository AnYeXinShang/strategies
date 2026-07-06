"""
Shared Python Utilities for FMZ Futures Trading Strategies

Common functions extracted from multiple futures strategy files:
  - python版-Dual-Thrust-OKCoin-期货.md
  - 简易等差合约网格.md
  - and other Python futures strategies

Usage: Copy the needed functions into your strategy, or reference
this file as a template when building new futures strategies.
"""

# =====================================================================
# State Constants
# =====================================================================

STATE_IDLE = 0
STATE_LONG = 1
STATE_SHORT = 2


# =====================================================================
# Position Management
# =====================================================================

def get_position(pos_type):
    """Retrieve current position for a given position type.

    Args:
        pos_type: PD_LONG or PD_SHORT
    Returns:
        List of dicts [{'Price': ..., 'Amount': ...}] matching pos_type,
        or empty list if none.
    """
    positions = exchange.GetPosition()
    return [
        {'Price': p['Price'], 'Amount': p['Amount']}
        for p in positions
        if p['Type'] == pos_type
    ]


# =====================================================================
# Order Management
# =====================================================================

def cancel_pending_orders():
    """Cancel all pending orders with a retry loop.

    Uses list-comprehension cancel style from Dual-Thrust Python strategy.
    """
    while True:
        orders = exchange.GetOrders()
        [exchange.CancelOrder(order['Id']) for order in orders if not Sleep(500)]
        if len(orders) == 0:
            break


def cancel_pending_orders_fmz(retry_interval=1000):
    """Cancel all pending orders using _C wrapper for retry.

    Args:
        retry_interval: Milliseconds between cancel retries.
    """
    while True:
        orders = _C(exchange.GetOrders)
        if len(orders) > 0:
            for j in range(len(orders)):
                exchange.CancelOrder(orders[j].Id)
                if j < len(orders) - 1:
                    Sleep(retry_interval)
        else:
            break


# =====================================================================
# Trade Execution (Futures)
# =====================================================================

def trade_state_transition(current_state, next_state, amount, init_account,
                           last_account=None, slippage=0.001, retry_interval=500):
    """Execute a state transition: close existing position, open new one.

    This is the core Trade function from the Dual Thrust family of
    strategies, ported to Python.

    Args:
        current_state: Current state (STATE_IDLE / STATE_LONG / STATE_SHORT)
        next_state: Desired state (STATE_LONG / STATE_SHORT)
        amount: Number of contracts to open
        init_account: Initial account snapshot
        last_account: Previous account snapshot (for win/loss tracking), or None
        slippage: Price slippage factor (default 0.001)
        retry_interval: ms between order attempts
    Returns:
        Updated last_account snapshot
    """
    pfn = exchange.Buy if next_state == STATE_LONG else exchange.Sell

    # Close existing position
    if current_state != STATE_IDLE:
        close_dir = "closebuy" if current_state == STATE_LONG else "closesell"
        exchange.SetDirection(close_dir)
        pos_type = PD_LONG if current_state == STATE_LONG else PD_SHORT
        while True:
            positions = get_position(pos_type)
            if not positions or positions[0]['Amount'] == 0:
                break
            ticker = _C(exchange.GetTicker)
            if next_state == STATE_LONG:
                price = ticker['Sell'] * (1 + slippage)
            else:
                price = ticker['Buy'] * (1 - slippage)
            pfn(price, positions[0]['Amount'])
            Sleep(retry_interval)
            cancel_pending_orders()

        account = exchange.GetAccount()
        profit = account['Stocks'] - init_account['Stocks']
        pct = profit * 100 / init_account['Stocks'] if init_account['Stocks'] else 0
        LogProfit(_N(profit, 3), "收益率:", str(_N(pct, 3)) + '%')
        last_account = account

    # Open new position
    open_dir = "buy" if next_state == STATE_LONG else "sell"
    exchange.SetDirection(open_dir)
    target_type = PD_LONG if next_state == STATE_LONG else PD_SHORT
    while True:
        positions = get_position(target_type)
        current_amount = positions[0]['Amount'] if positions else 0
        if current_amount >= amount:
            Log("持仓均价", positions[0]['Price'], "数量:", positions[0]['Amount'])
            break
        ticker = _C(exchange.GetTicker)
        if next_state == STATE_LONG:
            price = ticker['Sell'] * (1 + slippage)
        else:
            price = ticker['Buy'] * (1 - slippage)
        pfn(price, amount - current_amount)
        Sleep(retry_interval)
        cancel_pending_orders()

    return last_account


# =====================================================================
# Dual Thrust Indicator
# =====================================================================

def calc_dual_thrust(records, n_period, ks, kx, price_precision=3):
    """Calculate Dual Thrust upper and lower tracks.

    Args:
        records: K-line records list
        n_period: Lookback period
        ks: Upper track coefficient
        kx: Lower track coefficient
        price_precision: Decimal places for rounding
    Returns:
        (up_track, down_track) or None if insufficient data
    """
    if not records or len(records) <= n_period:
        return None
    bar = records[-1]
    hh = TA.Highest(records, n_period, 'High')
    hc = TA.Highest(records, n_period, 'Close')
    ll = TA.Lowest(records, n_period, 'Low')
    lc = TA.Lowest(records, n_period, 'Close')
    rng = max(hh - lc, hc - ll)
    up_track = _N(bar['Open'] + ks * rng, price_precision)
    down_track = _N(bar['Open'] - kx * rng, price_precision)
    return up_track, down_track
