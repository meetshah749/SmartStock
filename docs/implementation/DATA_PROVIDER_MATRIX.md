# Data provider evaluation - 3 December 2026

## Latest configured-provider checkpoint

Groq and Marketaux are configured and actually validated. FinBERT is downloaded,
checksum-pinned, locally configured and measured on300 published human-labelled
Indian headlines: balanced accuracy 0.753333, macro F1 0.754897, log loss 0.690745.
See PROVIDER_VALIDATION.md and FINBERT_EVALUATION.md for evidence and limits.
FMP authenticates for the US control, but all 72 Indian feature queries returned 402;
no Indian fundamentals/actions adapter was activated. Its personal terms prohibit
model development, independently of endpoint access. Authorized imports remain.
Upstox approval/token is pending; SMTP is intentionally deferred. No production
prediction artifact is activated. Local scheduler is prepared, not auto-installed.
Existing development DB remains untouched pending the specifically requested approval;
backup and clone rehearsal passed(MIGRATION_PLAN.md). Historical unconfigured/pending
descriptions below are earlier checkpoints, superseded by this paragraph.

## Completion source status — 4 December 2026

Actual Upstox token/personal owner, SMTP, prediction registry and FinBERT are
unconfigured; no secrets were printed. Owned statement/shareholding/news imports
are available with explicit rights/publication/source/version and fixture flags.
Imported facts and supplied URLs are not independently verified. Default news now
uses owned nonfixture imports, never fake publisher stories. Fixture chart/lab data
is explicitly hypothetical; it does not prove authentic historical prices.

Complete licensed breadth/calendar/events/fundamentals/news coverage and daily
corporate-action adjustment are not available. Upstox raw/unverified daily data
does not qualify for real risk or model promotion. Private fixture acceptance is
separate from live-provider acceptance; see ACCEPTANCE.md and MANUAL_TESTING.md.

## Historical implementation notes

User-approved use: private/local research; no paid subscription or new purchase.
An API token does not establish redistribution rights. No broker orders are integrated.

| Provider / official evidence | Coverage and history | Frequency / limits / authentication / cost | Rights, quality and decision |
| --- | --- | --- | --- |
| [Existing yfinance](https://ranaroussi.github.io/yfinance/) | Yahoo-supported NSE/BSE/global symbols, variable OHLC history; no exchange master guarantee | Unofficial snapshots/history; delay and quotas not guaranteed; no configured key; no paid subscription | Library documents personal research use and directs users to Yahoo terms. Retain only for user-approved local research. No live-feed or redistribution approval; no SLA; preserve failures and unknown timestamps. |
| [Upstox V3 quotes](https://upstox.com/developer/api-documentation/get-full-market-quote-v3/), [history](https://upstox.com/developer/api-documentation/v3/get-historical-candle-data), [instruments](https://upstox.com/developer/api-documentation/instruments/) | NSE/BSE/MCX instruments; canonical instrument_key; documented daily data from 2000, intraday from 2022 subject to interval/range limits; global catalog now documented | [Current rate limits](https://upstox.com/developer/api-documentation/rate-limiting/): 500 keys/quote request; standard APIs 50/s, 500/min, 2000/30min. Standard access documented as no-cost; Plus optional. [Analytics token](https://upstox.com/developer/api-documentation/analytics-token/) is read-only GET, one-year validity; ordinary OAuth daily expiry | Preferred initial licensed-provider candidate, not approved/activated. No token or confirmed permitted-use agreement exists locally. Public multi-user redistribution and retention/derived-data rights remain unverified. Adapter must be GET-only, gated by explicit configured permission and token. No credential-driven fallback to another feed. |
| [Kite Connect](https://kite.trade/docs/connect/v3/), [pricing](https://kite.trade/), [limits](https://kite.trade/docs/connect/v3/exceptions/) | NSE/BSE and supported instrument master; historical candles and streaming on Connect tier; instrument-specific history | Official page lists Connect at INR500/month; free personal tier is not evidence of market-data entitlement. api_key and user access_token; quotes 1/s and history 3/s documented on exceptions page; confirm account terms before activation | Alternative, not selected because no credentials/budget/subscription. Business distribution needs separate confirmation; no broker execution integration. |
| [NSE paid data](https://www.nse.in/static/market-data/real-time-data-subscription), [policy](https://www.nseindia.com/static/market-data/nse-data-policy) | Exchange-level real-time, snapshot/delayed, historical, corporate and master data products | Commercial agreement and tariff depend on product, channel and display/non-display use; technical quota/update frequency feed-specific | Policy restricts redistribution to the agreement. Preferred source class for future public distribution; not approved or purchased. Never substitute web scraping. BSE rights must be assessed separately. |
| [Finnhub docs](https://finnhub.io/docs/api), [pricing](https://finnhub.io/pricing) | Global products vary; Indian company news/financial statement completeness and historical rights not established by docs | Published free plan 60/min personal use; premium plans vary; API key required | Candidate for news only after Indian coverage and article rights evaluation. Not selected, no key, no rights to rehost full articles inferred. |
| [Official corporate announcements](https://www.nseindia.in/companies-listing/corporate-filings-announcements) and company annual reports | Primary disclosure evidence; publication dates matter | Manual access does not establish bulk ingestion or redistribution permission; structured licensed API absent | Complementary source; automated collection blocked pending permission. Existing Yahoo metadata is not a licensed historical statement database. |
| TrueData (existing adapter) | Existing credential-dependent quote/history/stream code; contract-specific coverage | No credentials; price, quotas and display/non-display rights not verified in this run | Preserve adapter; not an approved live source. Missing credentials must be explicit; do not silently claim another provider is TrueData. |

## Fallback and activation
Upstox is now the preferred private development provider per the latest user instruction. No credentials are configured. Yahoo is an explicitly selected private-research alternative only, never an automatic fallback. Fixture mode
requires explicit selection and stays DEVELOPMENT DATA. Upstox requires backend-only
UPSTOX_ACCESS_TOKEN and UPSTOX_DATA_USE_APPROVED=true after account terms review.
No paid service is purchased. Unsupported feeds return capability-level unavailable
states. Do not silently blend reference fixture prices with real prices.

## Local diagnosis
Backend health, directory and indices return HTTP200 at 127.0.0.1:8000. Requests with
Origin localhost:3000 receive an allow-origin header; localhost:3001 does not. The
production preview uses 3001, so browser CORS rejects data that the API can serve.
Use a fixed-upstream Next server proxy by default; retain explicit direct API URL
support for deployments which configure their own CORS. Existing Yahoo code labels
unverified snapshots LIVE, stamps retrieval as exchange time and substitutes index
catalog prices; these are implementation defects, not provider approval evidence.

## Confirmed Upstox private-use policy
The [official usage policy](https://upstox.com/developer/api-documentation/api-usage-policy/)
permits personal analysis, local retention and private paper-trading/research within
quotas, while disallowing display to other platform users. This supports the user's
private development scope; it is not approval for the long-term public application.
Market Data Feed V3 uses official protobuf decoding and one shared backend connection.
No client receives the access token or authorized upstream WebSocket URL.

Implementation follow-up: Yahoo snapshots now retain unknown exchange timestamps,
never claim LIVE and have no catalog-price fallback. Upstox history normalizes,
sorts/deduplicates and rejects invalid OHLCV. Upstox daily adjustment remains
UNVERIFIED; Yahoo history explicitly reports provider auto-adjustment. Both adapters
label bar intervals so session VWAP cannot be inferred from daily candles. Contract,
retry and synthetic stream tests passed; authenticated upstream acceptance remains
blocked by credentials and must not be inferred from these tests.

Backtesting now accepts selected Upstox daily history as well as Yahoo. Unknown
corporate-action adjustment blocks by default; a user may explicitly permit an
exploratory price-only simulation, disclosed in the UI and saved result. This
opt-in does not establish adjustment quality, data entitlements or live acceptance.

The Phase 3–7 batch adds private user-authorized statement/news imports with source
URLs, publication times, rights confirmation and fixture classification. These are
not provider activation or independent verification of imported facts. FinBERT is
optional local-only and disabled for public/production use; its model card currently
labels CC BY-NC-SA 4.0 (see MODEL_SELECTION.md). Real news evaluation is pending.
Prediction and risk pipelines require explicitly adjusted daily data. Upstox's
unverified action adjustment is not silently accepted for these analytics. Fixture
models cannot be served; fixture/stale quotes cannot establish alert/risk results.

Phase 8 execution policy requires an INR NSE/BSE quote with explicit source/status
and exchange timestamp within 15 minutes. Missing Yahoo exchange timestamps and
unverified-delay snapshots do not establish an executable quote. Development fixtures
remain an explicit nonproduction simulation exception and are frozen as DEVELOPMENT
DATA on executions and equity observations. No additional data provider is activated.
