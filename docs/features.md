# Implemented feature inventory

This lists current product behavior, not everything proposed in the research.
Paths below are the main review entrypoints. External integrations require their
corresponding environment configuration and provider availability.

| Feature | What exists | Main implementation |
| --- | --- | --- |
| Accounts and sessions | Register, login, logout, current user, rotating refresh tokens | `backend/app/services/auth_service.py` |
| Email verification and recovery | Verification codes, resend, expiring reset links, SMTP delivery and refresh revocation after reset | `auth_service.py`, `email_service.py` |
| Profile and onboarding | Profile editing, investment preferences, stored questionnaire, rule-based risk category | `profile_service.py`, `onboarding_service.py`, `risk_profile.py` |
| Stock discovery | Symbol/company search and curated Indian equity directory with exchange filtering | `stock_service.py`, `backend/app/market/` |
| Market quotes | Company metadata, quotes, indices, provider/exchange status and WebSocket subscription gateway | `stock_service.py`, `backend/app/integrations/market_data/` |
| Price charts | Historical OHLCV and interactive chart timeframes with supported indicators | `frontend/components/market/FinancialChart.tsx` |
| Technical indicators | SMA, EMA, RSI and MACD, plus backtest-specific feature series | `ml/src/smartstock_ml/technical_indicators.py`, `backtesting/engine.py` |
| Directional signals | Rule-based signal, factor explanations and illustrative scenario targets using supplied history | `ml/src/smartstock_ml/inference/technical_signal.py` |
| Two-stock comparison | Technical scoring, relative strengths, explanation and basic quote/company comparison | `analysis_service.py`, `ml/src/smartstock_ml/inference/stock_comparison.py` |
| Research assistant | Educational explanations, symbol resolution, stock snapshots, comparison and optional compatible LLM calls | `assistant_service.py`, `frontend/components/assistant/` |
| Virtual trading | INR buy/sell orders with positive quote validation and serialized wallet mutations | `trading_service.py` |
| Demo wallet and ledger | Initial virtual balance, integer-paise accounting, transaction history and CSV export | `wallet_service.py`, `frontend/app/wallet/` |
| Virtual portfolio | Holdings, cost basis, current value and realized/unrealized P&L | `portfolio_service.py`, `frontend/app/portfolio/` |
| Historical backtesting | Preset/custom rule conditions, position sizing, fees/slippage, trades, equity/drawdown, metrics, stored runs and optional analysis | `backtesting_service.py`, `ml/src/smartstock_ml/backtesting/engine.py` |
| Admin controls | User/order lists, system summaries, account activation, admin role toggles and audited wallet adjustment | `admin_service.py` |
| Themes and navigation | Dark/light themes, responsive navigation, keyboard focus and skip link | `frontend/components/theme/`, `frontend/components/layout/` |
| Health and operations | Health endpoint, application logging, executable schema migration and automated checks | `health_service.py`, `backend/alembic/`, `.github/workflows/ci.yml` |

## Demonstration and partial capabilities

- News and sentiment are demonstration fixtures (`demo_news_service.py`), not a live news/NLP pipeline.
- Directional signals and comparison are technical rules. Scores are not calibrated
  probabilities; there are no trained ML artifacts or validated forecast metrics.
- The assistant's volatility-based shortlist is an educational screen, not a saved watchlist.
- WebSocket infrastructure exists; continuous live delivery depends on the provider.
- Phone profile fields exist; mobile OTP verification is not implemented.
- Redis connectivity can be checked; a persistent caching/worker pipeline is not implemented.

## Missing from the proposed roadmap

Validated trained ML and SHAP, live news sentiment, persistent watchlists and
alerts, deeper financial statements/fundamentals, historical portfolio analytics,
correlation/optimization/what-if tools, mobile OTP, payments/subscriptions and
production ingestion/monitoring infrastructure. See [project review](project-review.md)
for source-by-source coverage and release gates.
