# Financial calculations

Current money accounting uses integer paise; pure backtesting evaluates closes and fills next open. Phase7 risk metrics must document frequency, periods, benchmark alignment and cash flows. Phase2 discovery breadth uses only available tracked quotes; sector aggregation, if present, is an equally weighted sample change, not an exchange sector index. No missing quote becomes zero.

Research indicators use chronological bars. Bollinger20 is mean ± two population
standard deviations. ATR14 seeds with the mean of 14 true ranges, then Wilder
smooths `(previous * 13 + TR) / 14`; first TR is high-low, later TR also includes
absolute gaps from previous close. Invalid OHLC resets ATR warmup. Session VWAP
uses `(high + low + close) / 3`, weighted by volume; each Asia/Kolkata calendar date
resets cumulative totals. It requires provider-labelled intraday intervals. Missing
volume invalidates the remaining session, zero cumulative volume is unavailable,
and daily bars never claim session VWAP. No annualization applies to these metrics.
RSI warmup is unavailable; zero average gain and loss is 50. Missing MACD histogram
stays unavailable rather than neutral. Chart indicators join prices by timestamp,
and latest summaries require matching final bar timestamps.

Statement normalization (not yet an activated provider): explicit decimal scale
converts amounts into base currency units. Margins divide operating/net profit by
positive revenue. YoY compares matching scope, currency, canonical identity and
annual/quarter duration, roughly one year apart; zero/negative prior values yield
unavailable growth. ROE uses net income divided by average opening/closing positive
equity, never just ending equity. Historical cutoffs exclude future publications
and future restatements; conflicting equal-time revisions are rejected. Missing
amounts remain null. These calculations do not establish source coverage or rights.

Portfolio integrity correction: quote prices round to integer paise using decimal
HALF_UP, then multiply by integer shares; totals and P&L differences are computed
in integer paise before conversion. A missing wallet is unavailable, not initial
demo credit. Registration is the only automatic initial-credit workflow. Missing,
stale, invalid or non-INR valuation quotes fail explicitly; purchase costs never
stand in for market value. Transaction idempotency records commit with the fill,
wallet, ledger, holdings and cost-basis changes in one transaction.

Backtesting now shares research's Wilder ATR and population-deviation Bollinger
bands. Saved data records engine version `2.0-wilder-atr-shared-bands`; older saved
runs retain their original metrics. Indian simulation boundaries use Asia/Kolkata
midnight. Upstox daily history with unverified corporate actions requires explicit
exploratory opt-in; its price returns must not be described as adjusted investment
returns. Yahoo reports provider auto-adjustment, not independent action verification.
