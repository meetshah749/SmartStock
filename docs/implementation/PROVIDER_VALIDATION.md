# Actual provider validation — 4 December 2026

Keys were read/saved only in ignored backend/.env. No key/credential URL belongs
in reports, browser bundles, logs or Git. No subscription was purchased. SMTP stays
disabled. Upstox approval/token is pending. The application remains localhost-only
private research and paper trading.

## Connectivity and Indian coverage

| Provider | Actual requests | Result |
| --- | --- | --- |
| Groq | Model listing, strict structured completion, actual source-field selector | HTTP200; openai/gpt-oss-20b available; valid schema and only supplied field IDs returned |
| Marketaux | Six company entity searches, six company news searches, oversize limit probe | All HTTP200 with the exact supplied token; requested10articles was capped to3 |
| Marketaux freshness | Exact .NS symbols, last30-days, explicit publication sorting | All six returned3mapped recent articles; dates/entity identity checked |
| FMP | AAPL profile control | HTTP200,1record; authentication works |
| FMP Indian coverage | Twelve endpoint families × six .NS companies | All72returned HTTP402 subscription restrictions; zero usable Indian records |

Initial Marketaux screenshot transcription returned401; the exact text token
provided by the user fixed authentication. No access restriction was bypassed.

| Indian company / NSE symbol | Last30-day Marketaux matches reported by API | Returned sample publication range (UTC) |
| --- | ---: | --- |
| Reliance / RELIANCE | 19 | 2–3December2026 |
| TCS / TCS | 29 | 2–4 December 2026 |
| Infosys / INFY | 41 | 3–4 December 2026 |
| HDFC Bank / HDFCBANK | 67 | 3–4 December 2026 |
| ICICI Bank / ICICIBANK | 43 | 30November–2December2026 |
| SBI / SBIN | 230 | 3–4 December 2026 |

Match counts are provider-reported, not a claim that all matching articles were
downloaded. Unsorted name search returned some old high-relevance stories; the
adapter therefore explicitly sorts by publication and bounds the date window.
Entity metadata sometimes has a null exchange; mapping uses exact .NS/.BO symbols
and country=in. ADRs, partly-paid variants and similarly named entities are rejected.
Provider sentiment scores are never used as human evaluation labels.

## Free-tier boundaries

[Marketaux pricing](https://www.marketaux.com/pricing) currently lists25 requests/day
and3 articles/request. Observed response headers advertise limit30/remaining29; those
headers do not establish a higher daily entitlement. No quota was intentionally
exhausted. The app uses one-hour coalesced caching, maximum 3 articles, a separate
cross-process25-request/day local cap and no automatic429retry. Scheduler news runs
every 8 hours for at most 6 symbols. Validation calls also consume provider quota.

[Groq rate limits](https://console.groq.com/docs/rate-limits) list30 RPM for this model;
actual completion headers reported1000 requests/day and8000 tokens/minute. Calls use
bounded transient retries, Retry-After/cooldown and explicit unavailable states.
The [strict structured-output contract](https://console.groq.com/docs/structured-outputs)
was tested. Financial Groq output selects supplied source IDs only; server code
renders calculations, values and explanations. User notes are never source facts.

[FMP plan documentation](https://site.financialmodelingprep.com/pricing-plans) lists
250 calls/day on Basic and restricts many datasets by symbol/market. Actual probes
tested profile, income statement, balance sheet, cash flow, ratios, earnings,
dividends, splits, share float, institutional ownership/latest, full EOD and
dividend-adjusted EOD for RELIANCE.NS,TCS.NS,INFY.NS,HDFCBANK.NS,ICICIBANK.NS,SBIN.NS.
Every Indian query returned 402 with a premium-symbol/endpoint restriction. Share
float/institutional ownership also do not establish Indian promoter/FII/DII
shareholding coverage. Successful US authentication cannot establish Indian access.
No FMP fundamentals/actions adapter was activated because the user's required
Indian coverage condition failed. Authorized publication-aware imports remain.

## Permitted use and alternatives

[Marketaux documentation](https://www.marketaux.com/documentation) supplies news
metadata, publication time, entity associations and excerpts. Its
[terms](https://www.marketaux.com/tos) provide a personal noncommercial-use scope;
local inference over API-supplied headlines/excerpts is used as a private research
interpretation, not a claim of publisher redistribution or model-training rights.
No publisher pages/full bodies are scraped. Source links/attribution are preserved.
The general website terms are not a blanket license to republish third-party text.

[FMP's AI-use policy](https://site.financialmodelingprep.com/terms-of-service) expressly
prohibits model training, benchmarking, evaluation and calibration with its data
under these personal terms. Pipeline and promotion reject FMP sources. Even an
accessible adjusted-price endpoint would not authorize prediction-model development.
No FMP dataset was sent for model development or used as labels. Personal research
explanations are subject to its separate AI-use restrictions and data-retention terms.

The [official NSE corporate-action page](https://www.nseindia.com/companies-listing/corporate-filings-actions)
and company investor-relations filings are source candidates for authorized manual
statement/shareholding/action research. The existing import workflow preserves
publication dates, rights confirmation and links. This is not complete automated
coverage. [NSE's own data guidance](https://www.nseindia.in/nse-mcp) states that its
old prices are unadjusted for splits/bonuses; public availability alone cannot make
a verified adjusted training dataset. No anti-bot or access controls were bypassed.
[Alpha Vantage's documentation](https://www.alphavantage.co/documentation/#dailyadj)
describes adjusted histories, but no account key or actual Indian entitlement was
available for validation; it is not activated or claimed as a verified alternative.
Waiting for the already-requested Upstox token avoids unnecessary new paid accounts.
Upstox adjustment and model-development rights still need verification after access.

## Real-data integration evidence

The new Marketaux synchronization endpoint was exercised through FastAPI in a
separate temporary SQLite database: three actual Infosys articles imported with
original timestamps/exact entity mapping and local benchmark-evaluated FinBERT
sentiment. Cached replay preserved exactly three rows. No SMTP or existing user
database was used. The API reports imported versus duplicate records separately.
This establishes the tested live-news path, not exchange-wide news completeness.

Raw private evidence is in ignored tmp/provider-validation.json,
tmp/marketaux-validation.json, tmp/marketaux-freshness.json and
tmp/live-news-acceptance.json. FinBERT details and actual metrics are in
FINBERT_EVALUATION.md. Existing-data approval/backup is in MIGRATION_PLAN.md.
