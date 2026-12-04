# External configuration needed

Keep secrets in backend/.env. Share provider names and coverage details in chat.

| Feature | Configuration or access needed | Work that can continue independently |
| --- | --- | --- |
| Upstox quotes and historical candles | UPSTOX_ACCESS_TOKEN generated for your own account | Adapter contracts, validation, caching, failure tests |
| Personal live streaming | Same token and UPSTOX_PERSONAL_USER_ID from authenticated /api/v1/auth/me | Protobuf decoding, subscriptions and reconnection tests |
| Historical model evaluation | Authorized historical OHLCV through Upstox, sufficient instruments and dates | Dataset preparation, temporal splitting, training/evaluation code and labelled fixtures |
| Fundamentals and corporate events | Confirm a structured provider subscription covering Indian statements, publication dates, earnings, actions and shareholding | Schema, ingestion adapter, research UI and unavailable states |
| Financial news and FinBERT evaluation | Provider access with Indian company coverage and permitted article processing, plus an appropriately labelled evaluation sample | Deduplication, entity mapping, inference and scoring code |
| Email verification and alerts | SMTP_HOST, SMTP_PORT, SMTP_USER, SMTP_PASSWORD and EMAILS_FROM_EMAIL | Templates, delivery retries and isolated tests |
| Optional research assistant | AI_API_KEY, AI_BASE_URL and AI_MODEL for an OpenAI-compatible provider | Source-grounded request construction and deterministic explanations |
| Public multi-user market display | Commercial exchange-authorized market-data agreement and provider credentials | Provider abstraction and account authorization |

Upstox personal access supports the approved private-development scope. Public distribution requires a separately authorized source.

Credentials are prerequisites for live acceptance. Fixture tests and rendering checks remain useful development evidence. Each phase report must record outstanding external acceptance.

Current implementation scope and test evidence are tracked in PROGRESS.md.
