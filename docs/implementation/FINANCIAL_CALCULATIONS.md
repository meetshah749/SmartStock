# Financial calculations

## Completion calculation additions — 4 December 2026

Observed performance takes the latest 1000 stored equity observations in the current
paper-reset epoch. Exact observed paise P&L = ending equity minus starting equity
minus net external ledger flows. Trading costs are already in equity. TWR chains
(ending equity minus flow)/prior equity only when every external flow has an
explicit valuation boundary; otherwise TWR is null. Admin changes attempt atomic
pre/post snapshots; unavailable quotes withhold TWR. This is an observation series,
not reconstructed daily returns or the constant-weight historical risk scenario.

Backtest benchmark uses the exact same session set as the strategy. Any missing or
extra session makes comparison unavailable; no forward fill. New results record
exact-session-v2 and original request schema2; old results are unchanged. Fixture
lab candles are hypothetical weekday observations with no exchange-holiday claims,
no corporate actions and explicit DEVELOPMENT DATA labels. They never enter risk
or promoted models. Upstox adjustment remains unverified.

Price-alert storage keeps hundredth natural metric units in threshold_paise for
compatibility: INR paise for price, percent*100 for RSI/change_percent and shares*100
for volume. API/UI use natural units. Crossing/baseline dedupe applies to each metric.
RSI requires adjusted daily history; fixtures cannot silently satisfy it.

Financial screening keeps annual/quarterly and standalone/consolidated separate,
uses published owned non-fixture inputs and discloses periods. Sentiment bounds use
recent 7-day unique article clusters; absent classifier output stays null. Canonical
holding confirmation preserves quantity/cost basis. Paper reset archives prior book
values without inventing a market valuation and preserves historical realized data.

## Historical implementation notes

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

Phase 7 scenario: current integer-paise position values plus actual cash determine
weights. Historical adjusted-price returns use complete consecutive session pairs
from the union calendar; missing sessions are not bridged or forward-filled.
Weights are held constant via assumed daily rebalancing, cash earns zero and costs/
cash flows are excluded. This is not actual portfolio performance. At least 30
complete daily observations are required. Sample standard deviation/covariance,
252 sessions/year and 0% risk-free/Sortino target are explicit. Near-zero variance
ratios are unavailable. Historical 95% one-session VaR/CVaR use the worst ceil(5%*N)
losses, floored at zero; CVaR is that tail's mean. Benchmark beta/correlation use
exactly matching one-session intervals; unavailable benchmark leaves these null.
Period ROE uses matching opening/closing equity snapshots and the income period's
net income, without annualizing a quarter or substituting ending equity alone.

Phase 8 simulation charges: `flat_paise + floor((notional_paise * basis_points +
5000) / 10000)`, using integers throughout. Buy ledger/cost basis includes charges;
sell ledger and realized P&L use net proceeds. Charges exceeding sale proceeds block
the fill. Rounded average buy price is a display value using integer HALF_UP; exact
remaining cost basis still controls partial sales and complete liquidation.
Buy limits reserve limit notional plus frozen charges; sell limits reserve owned
quantity. Actual fills release that intent's reservation and apply the observed
crossing quote atomically; price improvement returns unused capacity. Reservations
are included in cash/net worth and excluded from spendable cash. Cancellation has
no cash ledger entry. Equity observations include reserved cash once; they do not
reconstruct daily returns, deposits, withdrawals or a cash-flow-adjusted account curve.
