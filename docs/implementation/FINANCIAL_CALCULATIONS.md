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
