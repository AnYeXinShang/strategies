# Shared Utilities for FMZ Strategies

This directory contains common code patterns extracted from the strategy collection. Many strategies in this repository duplicate the same utility functions — this library consolidates them for reuse.

## Files

| File | Language | Description |
|------|----------|-------------|
| `js-spot-utils.js` | JavaScript | Spot trading: order cancellation, precision detection, account tracking, trade execution, portfolio init, main loop |
| `js-futures-utils.js` | JavaScript | Futures trading: position management, order cancellation, Dual Thrust indicator, state-machine trade execution, exit handlers |
| `js-iceberg-utils.js` | JavaScript | Iceberg orders: randomized buy/sell dispatch for large-order splitting |
| `py_spot_utils.py` | Python | Spot trading: order cancellation, iceberg buy/sell dispatch, balance strategy helpers |
| `py_futures_utils.py` | Python | Futures trading: position management, order cancellation, Dual Thrust indicator, state-machine trade execution |

## Duplicated Patterns Found

### 1. `CancelPendingOrders` / `cancelAll` (32+ JS files, 7+ Python files)

The most duplicated pattern. Three main variants:
- **Simple loop**: Cancel all orders once (`cancelAll` in 小草's strategies)
- **Retry loop**: Keep cancelling until queue is empty (`CancelPendingOrders` in Zero's strategies)
- **Typed cancel**: Cancel only specific order types (`CancelPendingOrders(e, orderType)` in 策略框架模板)

**Affected files** (JS): 单平台均衡策略, 现货单币种平衡策略, 现货移动止盈策略, 现货预定价格循环买卖, 冰山委托-买入, 冰山委托-卖出, Dual-Thrust-OKCoin-期货, Dual-Thrust-OKEX期货-教学, 高频收割机一号, 趋势跟踪震荡策略, 破冰者, 策略框架模板, 网格变形策略之单边网格, and 15+ more.

**Affected files** (Python): Python版冰山委托-买入, Python版冰山委托-卖出, python版-Dual-Thrust-OKCoin-期货, Python版单平台均衡策略教学, SpotGridStra, 简易等差合约网格, python版现货数字货币交易类库.

### 2. `GetPosition` (13+ JS files, Python counterparts)

Retrieves the current futures position by type (long/short). Nearly identical across all Dual Thrust variants and other futures strategies.

**Affected files**: Dual-Thrust-OKCoin-期货, Dual-Thrust-OKEX-Feature, Dual-Thrust-OKEX期货-教学, SuperTrend策略教学, 教学策略TCI策略麦语言移植, python版-Dual-Thrust-OKCoin-期货, and others.

### 3. `GetPrecision` (3+ JS files)

Detects price/amount decimal precision from the order book. Identical code in all 小草 spot strategies.

**Affected files**: 现货单币种平衡策略, 现货移动止盈策略, 现货预定价格循环买卖.

### 4. `updateAccount` / `updateTicker` (3+ JS files)

Account state tracking with fill detection logging. Identical code across spot strategies.

**Affected files**: 现货单币种平衡策略, 现货移动止盈策略, 现货预定价格循环买卖.

### 5. `trade` (spot execution) (3+ JS files)

Spot buy/sell order placement with balance checks and order tracking.

**Affected files**: 现货单币种平衡策略, 现货移动止盈策略, 现货预定价格循环买卖.

### 6. `Trade` (futures state machine) (3+ JS files, Python counterparts)

Closes existing position and opens a new one, with retry loops. Core logic of Dual Thrust family.

**Affected files**: Dual-Thrust-OKCoin-期货, Dual-Thrust-OKEX-Feature, Dual-Thrust-OKEX期货-教学, python版-Dual-Thrust-OKCoin-期货.

### 7. `onexit` (43+ JS files)

Exit cleanup handler. Two common variants:
- Cancel all orders on exit
- Warn about open positions on exit

**Affected files**: Nearly all strategies with persistent order placement.

### 8. Iceberg dispatch (4 JS files, 2 Python files)

Buy/sell dispatch with randomized order sizes and drift detection. Virtually identical between buy and sell versions.

**Affected files**: 冰山委托-买入, 冰山委托-卖出, Python版冰山委托-买入, Python版冰山委托-卖出, 冰山委托买入简单版, 冰山委托卖出简单版.

### 9. Main loop pattern (45+ JS files, 13+ Python files)

```javascript
function main() {
    while (true) {
        onTick();
        Sleep(interval);
    }
}
```

### 10. `updateStatus` / status display (3+ JS files)

Portfolio status table rendering with periodic profit logging.

**Affected files**: 现货单币种平衡策略, 现货移动止盈策略, 现货预定价格循环买卖.

## How to Use

Since FMZ strategies are self-contained scripts, these utilities serve as a **reference library**. To use them in a new strategy:

1. Identify which patterns your strategy needs
2. Copy the relevant functions from the appropriate utility file
3. Adjust parameters and variable names to match your strategy's conventions
4. See each utility file's JSDoc/docstring comments for parameter details

For FMZ platform template libraries, you can also register these as reusable templates via the FMZ template system.
