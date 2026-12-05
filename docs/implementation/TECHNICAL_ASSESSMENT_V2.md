# Technical assessment v2

## Purpose and existing flow

`GET /api/v1/stocks/{symbol}/assessment` calls `assessment_service.assessment`,
which obtains the configured provider's daily OHLCV and invokes the pure
`smartstock_ml.assessment.assess` function. The exact visible section is
`frontend/components/market/SmartStockAssessment.tsx`. The overview research
shortlist consumes the same assessment service. `TechnicalSignalCard` is not
this section. No new analytical service, external provider, trained model,
database migration or LLM explanation has been introduced.

V1 requested approximately four months of history, required 60 observations,
combined four broad rules, and returned mostly prose. It could not calculate
SMA200, measure participation or trend strength, compare benchmarks, establish
historical levels, or give numerical session changes. Legacy inference also
used a different, rolling-window RSI; its RSI method now calls the same Wilder
implementation as the assessment and chart.

The existing Slate & Cobalt component, typography, controls, and three evidence
columns remain. Compact dimension statuses, historical levels and session
changes extend the existing content. Calculation details, provenance, warmup,
events, monitoring conditions and horizon context use the existing disclosure.

## Dataset and units

Request one date-bounded daily series per instrument for 450 calendar days
(roughly 300 trading observations). Use the same validated series for all
indicators and comparisons with the previous completed observation. This is a
request window, not a guarantee of 200 observations for every listing.

Upstox includes its end date; Yahoo excludes it. Request through tomorrow and
filter incomplete sessions centrally. A daily timestamp may identify midnight
or session open: it is **not** treated as a completion timestamp. Exclude the
current date until 16:15 Asia/Kolkata, providing a conservative publication
buffer after normal equity trading closes at 15:30. Exclude explicit
`is_complete=false` and future-dated observations. The timestamp returned is
the source candle label; `reference.session_date` supplies its IST session date.
Exceptional sessions require provider confirmation; no special-session calendar
is invented. Daily data supplied late is still subject to the provider's cache.

References are completed daily closes, not live LTP. A separately timestamped
quote is returned and labeled separately; its price never enters the daily
indicator dataset. Known currency is preserved; unknown currency remains
unverified. Price-unit distances are not labeled rupees without currency
metadata. Returns, distances and ATR/close are percentages; relative market
performance is **percentage points**; relative volume is a multiple; RSI,
ADX and DI are oscillator points; raw MACD and ATR use source price units.

## Formulas and warmup

All arrays align one-to-one with input observations. Missing warmup outputs
are `null`, never fallback prices or synthetic neutral oscillators. Existing
SMA, EMA, MACD and RSI public rounding conventions are preserved: SMA/EMA/RSI
and MACD outputs round to two decimal places; ATR rounds to four; new ADX,
relative volume and volatility outputs round to six. Wilder recursive state
is maintained without intermediate rounding; MACD consumes the existing
rounded EMA outputs. This can matter near zero/threshold boundaries.

| Metric | Formula | First available observation |
| --- | --- | --- |
| SMA n | Mean of last n closes | n: 20, 50, or 200 |
| MA distance | `(close / SMA - 1) * 100` | n |
| MA recent slope | `(SMA[t] / SMA[t-5] - 1) * 100` | n + 5 |
| Wilder RSI14 | Seed mean of first 14 positive/negative close changes; thereafter `(old*13 + change)/14`; `100 - 100/(1+gain/loss)` | 15 |
| MACD12/26/9 | SMA-seeded EMA12 minus EMA26; nine-value EMA of MACD; histogram = MACD minus signal | line 26; signal/histogram 34 |
| Return n | `(close[t] / close[t-n] - 1) * 100` | n+1: 2, 6, 21, 61 |
| True range | `max(high-low, abs(high-prev_close), abs(low-prev_close))` | First bar uses high-low |
| ATR14 | Mean first 14 TRs; thereafter `(old*13 + TR)/14` | 14 |
| Relative volume20 | `volume[t] / mean(volume[t-20:t])` | 21 |
| HV20 | Sample standard deviation (`ddof=1`) of 20 log close returns, multiplied by `sqrt(252)*100` | 21 |
| HV baseline | Median of preceding 60 available HV20 values, excluding current | 81 |

Flat RSI is 50; exclusively rising/falling prices produce 100/0. Missing
volume or zero mean volume makes relative volume unavailable. HV is annualized
percent throughout; no daily/annualized mixing. An unavailable/zero volatility
baseline does not establish a volatility regime.

### ADX14 initialization

Use the TA-Lib Wilder directional-movement convention. For adjacent candles:
`up = high[t]-high[t-1]`, `down = low[t-1]-low[t]`. Positive DM equals up
only when up > down and up > 0; negative DM equals down only when down > up
and down > 0. Ties give zero to both.

Seed TR/+DM/-DM sums from the first 13 differences (indices 1..13). Starting
at index 14, update each sum with `sum - sum/14 + current`. Compute
`+DI=100*plus_sum/TR_sum`, `-DI=100*minus_sum/TR_sum`, then
`DX=100*abs(+DI--DI)/(+DI+-DI)`. Zero denominators give zero directional
movement. First ADX is the mean of the 14 DX values at indices 14..27;
subsequently `(old_ADX*13+DX)/14`. DI begins at observation 15 and ADX at
28. Invalid OHLC resets standalone ADX warmup; assessment validation rejects
invalid candles before any indicator calculation.

ATR's existing first-bar seed differs from implementations that omit the
first high-low observation. This convention remains explicit and regression
tested; do not compare different seeds as if they were identical.

## Analytical dimensions and interpretation

Each dimension returns status, structured metrics, numerical evidence,
conflicting evidence, explanation, calculation time and data availability.

- **Trend:** Bullish requires close > SMA20 > SMA50 and both five-session
  SMA changes positive. Bearish is the inverse. A strong opposing DI direction
  makes the result mixed. Otherwise mixed, flat alignment neutral, insufficient
  averages unavailable. SMA200 is separately reported only after 200 observations.
  ADX >=25 means strong, <20 weak, 20..<25 developing; ADX is never directional.
- **Momentum:** Bullish requires RSI >50, histogram >0 and five-session return
  >0; bearish requires all three below their midpoints. Conflicts are mixed;
  zero histogram/return is neutral; missing inputs unavailable. RSI >=70 or
  <=30 is described without promising a decline/rebound. RSI below 45 is not
  automatically a strong bearish signal. Current/previous RSI, point change,
  MACD line/signal/histogram, histogram direction and returns are all exposed.
- **Volume:** Relative volume >=1.5x with rising/falling close describes bullish/
  bearish participation; otherwise neutral. Rising price below 0.8x is an
  explicit conflict. Volume cannot establish institutional accumulation.
- **Volatility:** HV20 / preceding 60-value median >=1.25 is elevated,
  <0.75 subdued, otherwise typical. Insufficient/zero baseline is unavailable,
  even if ATR/HV numbers themselves exist. ATR price units, ATR/close, and raw
  and percentage ATR changes remain available independently.
- **Relative strength:** Compare with existing-provider Nifty 50, independently
  of RSI. For each of 1/5/20/60 sessions, require exactly matching IST dates
  across the **whole** window, not just endpoints. Return stock return,
  benchmark return, start/end dates and stock minus benchmark in percentage
  points. No forward-filling or interpolation. Prefer 20 sessions for the
  dimension label, then 5, 1, 60 if supported. Require consistent sources and
  adjustment bases. Sector index remains unavailable: no verified mapping
  and aligned sector history are currently configured.

Explicit conflicts include bearish moving averages with rising RSI/histogram,
rising prices on weak volume, positive stock returns with Nifty
underperformance, and breakouts during elevated volatility. Improvement in a
momentum oscillator does not by itself establish a trend reversal.

### Legacy shortlist score

For compatibility only, retain `rule_score`: bullish/bearish trend +2/-2,
bullish/bearish momentum +1/-1; mixed, neutral or unavailable zero. Range
-3..3. Positive setup requires +3; caution -3; otherwise mixed. The existing
shortlist ranks this disclosed alignment score and uses alphabetical tie
breaking. Volume, volatility, relative performance, news and fundamentals are
not combined into it. It is neither a probability nor expected return.

## Historical levels and events

Use at most 120 prior daily observations for strict two-left/two-right swing
highs/lows. A pivot becomes usable only when its two later observations have
completed. Same-kind pivots within 0.5 **prior** ATR form a cluster, using the
cluster's running median as the comparison anchor. Require two pivots separated
by at least five observations. Level price is the median of accepted pivots.
The lookback needs at least 21 prior observations and valid positive ATR.

The latest event candle is excluded from level establishment. Return each
pivot's timestamp and confirmation timestamp, cluster pivot count, nearest
support below and resistance above close, absolute/percentage distance,
establishment time, lookback, methodology and current-session broken flag.
The count is **confirmed pivots**, not every price touch or independent test of
predictive significance. Without a qualifying level, return unavailable with
a reason. Old swing levels can lose relevance; these are descriptive historical
reference levels, not validated execution prices.

Break buffer is `max(0.25 * previous_ATR14, 0.2% * previous_close)`.
A completed close crossing that buffer above resistance/below support is a
breakout/breakdown condition. Relative volume >=1.5x and valid ATR qualify it
as a `CONFIRMED_HISTORICAL_EVENT`; otherwise `UNCONFIRMED_CONDITION`.
Confirmation describes past price/volume only, never future continuation.

A resistance rejection tests within the buffer at the high and closes below
the lower buffer. A close still within resistance's buffer is a
`POSSIBLE_SETUP`, not a breakout. A failed breakout requires a previous close
above the buffer and latest close below it, using a level already established
**before that previous candle**. MA recoveries use previous price/MA versus
current price/MA; SMA20/50 and SMA50/200 crossover and MACD/signal sign-cross
events require two valid completed observations. Events describe the latest
completed session; they are not an all-history event scanner.

`AssessmentRules` makes the disclosed thresholds configurable in code; defaults
are returned in `thresholds`. Formula/lookback changes require a methodology
version increment and new cache keys.

## Monitoring and previous-session comparison

Conditions contain metric, current value, operator, threshold, required
confirmation and explanation. Examples are losing/reclaiming the current
SMA20/SMA50, a buffered close beyond a verified level with qualifying volume,
MACD histogram crossing zero, and RSI crossing the documented 50 midpoint.
Moving-average levels must be recalculated each session; these are current
reference thresholds, not frozen future prices or personalized trade signals.

Previous/current close, Wilder RSI, histogram, relative volume, ATR and trend
status are derived from the same aligned series. No missing prior values are
manufactured. The UI prioritizes a changed trend status and numerical changes;
the full API retains all changes. Trader context prioritizes technical levels,
momentum, participation and variability. Investor context adds SMA200,
60-session returns and the existing financial-statement/news tabs. Owned
financials and FinBERT/Marketaux evidence remain in those authenticated
workflows; the public assessment neither leaks private imports nor triggers
extra news or financial API calls.

## Data checks, caching and compatibility

Reject non-chronological/duplicate timestamps or duplicate daily dates,
non-daily intervals, nonfinite/nonpositive OHLC, invalid OHLC order, negative
volume, declared symbol/venue mismatch, inconsistent source/instrument/currency/
adjustment identity, non-INR declared currency, and >=25% close discontinuities
anywhere in the fetched history. The latter is a conservative review guard,
not proof of a corporate action, and can reject real exceptional moves. No
prices are adjusted speculatively. Unknown identity/source metadata remains
explicitly unverified; provider-normalized history is not an exchange master.

Missing volume disables the volume metric without inventing data. No verified
full exchange calendar is currently available across all providers. Weekends
are never labeled missing sessions; weekday gaps are reported **unverified**
because they could be holidays or suspensions. If a same-source, validated
Nifty series contains dates absent from the stock (including a more recent
completed benchmark date), the service refuses to bridge those sessions and
returns an unavailable assessment pending gap/suspension review. A shared
holiday absent from both series is not counted as missing. This observed-date
check is not advertised as a complete holiday/special-session calendar.

More than seven calendar days since the latest observation is stale and
unavailable. Shorter age is disclosed without claiming live/session-calendar
freshness. Long exceptional closures may therefore require review. No
forward-fill or silent interpolation is performed. Invalid histories return
the legacy unavailable envelope with reason and methodology version.

Reuse `AsyncTTLCache` on the configured provider. Request envelopes and daily
history use 300-second caching; concurrent stock/benchmark requests coalesce.
The shared Nifty history is fetched once across concurrent assessments.
Calculation keys contain instrument, daily interval, last completed timestamp,
methodology version and an input digest, including benchmark data. The digest
excludes retrieval time but includes revised historical values: corrections
invalidate results even when the last timestamp is unchanged. Calculation TTL
is 24 hours. Request-time age/completion metadata is refreshed when calculations
are reused. Unavailable responses cool down for 30 seconds, and empty histories
are not frozen in the successful cache. One stock series feeds all indicators;
there are no per-indicator network requests or substitute providers.

The existing route and legacy fields (`stance`, `summary`, `supporting_signals`,
`risks`, `what_changes_it`, `indicators`, `rule_score`, `notice`) remain.
Additive fields include `instrument`, `source_metadata`, `reference`,
`current_quote`, `dimensions`, `support_resistance`, `events`,
`monitoring_conditions`, `previous_session`, `research_context`,
`data_completeness`, `thresholds`, `limitations` and `methodology_version`.

## Hand-checkable examples and references

- Relative volume: twenty preceding volumes of 100, latest 1,000 => 10x,
  not 7x (which would incorrectly include the latest observation).
- ATR2 with true ranges 2,3,2,3,2 => null,2.5,2.25,2.625,2.3125.
- ADX2 on closes 10,12,11,13,12, with high=close+1 and low=close-1:
  first DI at index2 uses DM=(1,1), TR=3.5 => DX=0; next DM=(2.5,.5)
  => DX=66.6667; first ADX=33.3333, next=16.6667.
- A linear one-unit-per-day series produces MACD12/26=7 and histogram=0
  after the signal warmup.
- RSI's first Wilder example has gain sum3.34/loss sum1.40 over14 changes:
  `100-100/(1+3.34/1.40)=70.4641`, exposed as70.46.
- Stock +5%, benchmark +8% over identical sessions => relative -3 percentage
  points, even though the stock itself rose.

Primary references checked during implementation:
[TA-Lib ADX source](https://github.com/TA-Lib/ta-lib/blob/main/src/ta_func/ta_ADX.c),
[TA-Lib ADX formula](https://ta-lib.org/functions/adx),
[TA-Lib RSI](https://ta-lib.org/functions/rsi.html),
[TA-Lib ATR](https://ta-lib.org/functions/atr.html), and
[NSE equity market timings](https://nseindia.com/market-data/market-timings).
References support formulas/session timing, not predictive validity of our rules.

## Validation and remaining risks

Focused numerical tests use the explicit calculations above, including ADX
direction independence, invalid warmup, log-return volatility units, strict
pivot confirmation, failed/weak-volume breaks, unmatched benchmark dates,
corporate-action guards, incomplete sessions, staleness and numerical changes.
API tests cover legacy compatibility, shared benchmark requests, no live/daily
price mixing, corrected-input cache invalidation and source failure behavior.
Browser tests cover the richer and legacy/unavailable responses, mobile width,
light/dark themes and accessibility; existing research workflows are rerun.

Executed validation:

- Combined backend/ML suite: 203 passed, 1 skipped, 656.74 seconds. Six sklearn
  warnings concern tiny fixture classes in the existing prediction pipeline.
- Final focused mathematical suite: 27 passed, including three additional pivot,
  possible-setup and benchmark-identity checks added after the full run started.
- Focused backend/API/provider/cache run: 21 passed.
- Playwright assessment plus existing research workflows: 8 passed across
  Chromium and Firefox. Final assessment-only rerun: 4 passed, including
  mobile width, both themes, unavailable compatibility and scoped axe checks.
- Frontend type check, full lint, isolated acceptance build and final local
  production build passed. Ruff check and formatting passed.
- Acceptance builds used `.next-acceptance`, separate test ports 3102/8013 and
  a disposable browser database. The local frontend was stopped before its
  production rebuild and restarted afterward, avoiding stale chunk references.

Live integration check on 5 December 2026: configured Upstox returned 304 valid
completed daily TCS observations and v2 output with all five dimensions. No
live-data quality or statistical predictive claim follows from this smoke test.

Remaining limitations: unverified adjustment/calendar completeness, source
delays, exceptional closures/session schedules, potential suspensions, threshold
sensitivity, rounded legacy MACD near-zero behavior, regime classification with
limited history, and no empirical validation of levels/rules as trading
strategies. No sector benchmark, ML confidence, future price target or inferred
fundamental value is fabricated.
