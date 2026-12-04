# Manual testing

From backend/, generate an [Upstox Analytics Token](https://upstox.com/developer/api-documentation/analytics-token/) under Developer Apps and set UPSTOX_ACCESS_TOKEN in backend/.env. Set MARKET_DATA_PROVIDER=upstox and MARKET_DATA_USAGE=private. Set UPSTOX_PERSONAL_USER_ID to your SmartStock account ID (returned by /api/v1/auth/me) for the owner-only WebSocket. Restart the backend after changing settings. Keep both servers bound to localhost for personal testing.

For fixture testing, use the isolated server below. It disables SMTP and AI calls and stores accounts and trades in a temporary database for this session. Quotes carry the DEVELOPMENT DATA label.

From backend/ run:
```powershell
.venv/Scripts/python -m scripts.browser_test_server
```

From frontend/ run:
```powershell
$env:BACKEND_API_URL = 'http://127.0.0.1:8011'
$env:NEXT_PUBLIC_API_URL = ''
node node_modules/next/dist/bin/next start -p 3100
```

Open http://127.0.0.1:3100. Register a temporary account, complete onboarding, search TATASTEEL, create and save a watchlist from its research page, reload Watchlists, then rename and remove the item. Buy and sell a simulated share and check Wallet and Portfolio. Actual Upstox quotes, candles, and live streaming still require a token and separate acceptance.
