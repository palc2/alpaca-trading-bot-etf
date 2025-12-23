# Trading Rules Validation

## Rule 1: First Monthly Purchase on RSP -1% Decline
**Rule**: "The first monthly increase occurs when the S&P 500 Equal Weight Index (RSP) declines -1% for the first time that month."

**Code Implementation** (`_should_trigger_first_purchase()`):
- ✅ Checks if RSP declined -1% from start of month: `decline_1_percent`
- ✅ Ensures it's the first time: `not self.state.first_purchase_triggered`
- ✅ Triggers purchase #1

**Status**: ✅ **CORRECT**

---

## Rule 2: Fallback Purchase on Third Friday
**Rule**: "If condition 1 is not met during the month, the first monthly increase will occur before the close of trading on the third Friday of the month (regardless of whether the market is up or down)."

**Code Implementation** (`_should_trigger_first_purchase()`):
- ✅ Calculates third Friday of month: `_get_third_friday()`
- ✅ Checks if today is third Friday: `now.date() == third_friday.date()`
- ✅ Ensures condition 1 wasn't met: `not self.state.first_purchase_triggered`
- ✅ Executes before market close: `now.hour < 16` (before 4 PM ET)
- ✅ "Regardless of up or down" = doesn't check market direction (correct)

**Status**: ✅ **CORRECT**

---

## Rule 3: Second Purchase on RSP -5% Decline
**Rule**: "If the RSP declines -5% during the month and conditions 1 or 2 are met, a second monthly increase will occur."

**Code Implementation** (`_should_trigger_second_purchase()`):
- ✅ Checks if first purchase occurred: `self.state.first_purchase_triggered`
- ✅ Checks if RSP declined -5%: `decline_5_percent` (uses minimum price from start of month)
- ✅ Ensures it's the second purchase: `purchases_this_month == 1`
- ✅ Prevents duplicate triggers: `not self.state.five_percent_decline_triggered`

**Status**: ✅ **CORRECT**

---

## Rule 4: Up to Three Purchases + August Rebalancing
**Rule**: "Purchases will be made up to three times per month, with each purchase equally allocated to five ETFs (in equal quantities). The portfolio will be rebalanced and evenly distributed every August."

**Code Implementation**:

**Equal Allocation** (`_calculate_order_quantities()`):
- ✅ Divides cash equally: `symbol_cash = cash_amount / len(SYMBOLS)`
- ✅ Calculates equal quantities per symbol
- ✅ Allocates to all 5 ETFs: RSP, IWY, SPMO, PFF, VNQ

**Up to Three Purchases** (`run()`):
- ✅ Limits purchases: `if self.state.purchases_this_month < 3`
- ✅ First purchase: Rule 1 or Rule 2
- ✅ Second purchase: Rule 3 (RSP -5%)
- ✅ Third purchase: Also triggered by RSP -5% if second purchase occurred

**August Rebalancing** (`_rebalance_portfolio()`):
- ✅ Checks if August: `now.month == 8`
- ✅ Prevents duplicate rebalancing: checks `last_rebalance_month` and `last_rebalance_year`
- ✅ Calculates equal distribution: `target_value_per_symbol = portfolio_value / len(SYMBOLS)`
- ✅ Rebalances all positions to equal value

**Status**: ✅ **CORRECT**

---

## Summary

All 4 trading rules are correctly implemented in the codebase. The trading bot will:
1. ✅ Trigger first purchase when RSP declines -1% OR on third Friday
2. ✅ Trigger second purchase when RSP declines -5% (after first purchase)
3. ✅ Allow up to 3 purchases per month with equal allocation
4. ✅ Rebalance portfolio equally in August

---

## Note on Third Purchase

The code allows a third purchase when:
- Two purchases have already occurred
- RSP is still at -5% decline (or worse)

This is consistent with Rule 4 ("up to three times per month") and Rule 3 (which specifies "a second monthly increase" but doesn't prohibit additional increases if conditions continue to be met).

