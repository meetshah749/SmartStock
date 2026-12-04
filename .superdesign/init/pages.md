# Current page and local-import dependency trees

Generated from the actual current local imports, recursively following `@/` and relative imports, including side-effect stylesheet imports. Third-party packages are excluded. Logic-only/auth modules may be named in discovery trees but must not be uploaded merely because they occur here. Select only required visual context, then apply the Superdesign payload budget.

## Shared root shell applied to every route

- `frontend/app/layout.tsx`
  - `frontend/app/globals.css`
  - `frontend/components/theme/ThemeProvider.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/components/layout/AppShell.tsx`
    - `frontend/components/layout/Header.tsx`
      - `frontend/components/theme/ThemeToggle.tsx`
      - `frontend/components/market/StockSearch.tsx`
        - `frontend/lib/market-client.ts`
          - `frontend/lib/api-config.ts`
      - `frontend/lib/auth-context.tsx`
    - `frontend/components/layout/Sidebar.tsx`
      - `frontend/lib/navigation.ts`
      - `frontend/lib/auth-context.tsx`
    - `frontend/components/layout/Footer.tsx`
  - `frontend/components/assistant/StockAssistant.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/lib/auth-context.tsx`

## `/`

Entry: `frontend/app/page.tsx`

- `frontend/app/page.tsx`
  - `frontend/components/market/MarketIndicesBar.tsx`
    - `frontend/components/ui/DataState.tsx`
    - `frontend/lib/market-client.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/StockSearch.tsx`
    - `frontend/lib/market-client.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/MarketNewsFeed.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/lib/auth-context.tsx`
    - `frontend/components/ui/DataState.tsx`
  - `frontend/components/market/DiscoveryOverview.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/components/ui/DataState.tsx`
  - `frontend/components/market/PreferredWorkspace.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/OverviewWorkspace.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/components/ui/DataState.tsx`

- `frontend/app/page.tsx`
  - `frontend/components/market/MarketIndicesBar.tsx`
    - `frontend/components/ui/DataState.tsx`
    - `frontend/lib/market-client.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/StockSearch.tsx`
    - `frontend/lib/market-client.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/MarketNewsFeed.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/lib/auth-context.tsx`
    - `frontend/components/ui/DataState.tsx`
  - `frontend/components/market/DiscoveryOverview.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/components/ui/DataState.tsx`
  - `frontend/components/market/PreferredWorkspace.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/OverviewWorkspace.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/components/ui/DataState.tsx`

## `/stocks`

Entry: `frontend/app/stocks/page.tsx`

- `frontend/app/stocks/page.tsx`
  - `frontend/components/market/StockSearch.tsx`
    - `frontend/lib/market-client.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/MarketIndicesBar.tsx`
    - `frontend/components/ui/DataState.tsx`
    - `frontend/lib/market-client.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/ui/DataState.tsx`
  - `frontend/lib/market-store.ts`
    - `frontend/lib/market-cache.ts`
  - `frontend/lib/market-cache.ts`

- `frontend/app/stocks/page.tsx`
  - `frontend/components/market/StockSearch.tsx`
    - `frontend/lib/market-client.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/MarketIndicesBar.tsx`
    - `frontend/components/ui/DataState.tsx`
    - `frontend/lib/market-client.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/ui/DataState.tsx`
  - `frontend/lib/market-store.ts`
    - `frontend/lib/market-cache.ts`
  - `frontend/lib/market-cache.ts`

## `/stocks/[symbol]`

Entry: `frontend/app/stocks/[symbol]/page.tsx`

- `frontend/app/stocks/[symbol]/page.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/market/FinancialChart.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/components/ui/DataState.tsx`
  - `frontend/components/trading/TradeModal.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/TechnicalSignalCard.tsx`
    - `frontend/lib/api-config.ts`
  - `frontend/components/market/MarketNewsFeed.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/lib/auth-context.tsx`
    - `frontend/components/ui/DataState.tsx`
  - `frontend/components/market/WatchlistPicker.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/watchlists.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/ResearchWorkspace.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/lib/auth-context.tsx`

- `frontend/app/stocks/[symbol]/page.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/market/FinancialChart.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/components/ui/DataState.tsx`
  - `frontend/components/trading/TradeModal.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/TechnicalSignalCard.tsx`
    - `frontend/lib/api-config.ts`
  - `frontend/components/market/MarketNewsFeed.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/lib/auth-context.tsx`
    - `frontend/components/ui/DataState.tsx`
  - `frontend/components/market/WatchlistPicker.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/watchlists.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/ResearchWorkspace.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/lib/auth-context.tsx`

## `/portfolio`

Entry: `frontend/app/portfolio/page.tsx`

- `frontend/app/portfolio/page.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/trading/TradeModal.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/ui/DataState.tsx`
  - `frontend/components/market/PortfolioRisk.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/trading/VirtualOrderBook.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/ObservedPerformance.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/trading/LegacyHoldingIdentity.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/trading/PaperReset.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`

- `frontend/app/portfolio/page.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/trading/TradeModal.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/api-config.ts`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/ui/DataState.tsx`
  - `frontend/components/market/PortfolioRisk.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/trading/VirtualOrderBook.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/market/ObservedPerformance.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/trading/LegacyHoldingIdentity.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/components/trading/PaperReset.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`

## `/wallet`

Entry: `frontend/app/wallet/page.tsx`

- `frontend/app/wallet/page.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/ui/DataState.tsx`
  - `frontend/lib/csv.ts`

- `frontend/app/wallet/page.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/ui/DataState.tsx`
  - `frontend/lib/csv.ts`

## `/backtesting`

Entry: `frontend/app/backtesting/page.tsx`

- `frontend/app/backtesting/page.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/trading/StrategyLibrary.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
    - `frontend/lib/download.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/lib/download.ts`
    - `frontend/lib/api-config.ts`
  - `frontend/lib/auth-context.tsx`

- `frontend/app/backtesting/page.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/trading/StrategyLibrary.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
    - `frontend/lib/download.ts`
      - `frontend/lib/api-config.ts`
  - `frontend/lib/download.ts`
    - `frontend/lib/api-config.ts`
  - `frontend/lib/auth-context.tsx`

## `/reports`

Entry: `frontend/app/reports/page.tsx`

- `frontend/app/reports/page.tsx`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/research-api.ts`
    - `frontend/lib/api-config.ts`
  - `frontend/lib/download.ts`
    - `frontend/lib/api-config.ts`

- `frontend/app/reports/page.tsx`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/research-api.ts`
    - `frontend/lib/api-config.ts`
  - `frontend/lib/download.ts`
    - `frontend/lib/api-config.ts`

## `/watchlists`

Entry: `frontend/app/watchlists/page.tsx`

- `frontend/app/watchlists/page.tsx`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/ui/DataState.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/watchlists.ts`
    - `frontend/lib/api-config.ts`

- `frontend/app/watchlists/page.tsx`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/ui/DataState.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/watchlists.ts`
    - `frontend/lib/api-config.ts`

## `/screener`

Entry: `frontend/app/screener/page.tsx`

- `frontend/app/screener/page.tsx`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/research-api.ts`
    - `frontend/lib/api-config.ts`

- `frontend/app/screener/page.tsx`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/research-api.ts`
    - `frontend/lib/api-config.ts`

## `/profile`

Entry: `frontend/app/profile/page.tsx`

- `frontend/app/profile/page.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/market/ResearchPreferences.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`

- `frontend/app/profile/page.tsx`
  - `frontend/lib/auth-context.tsx`
  - `frontend/lib/api-config.ts`
  - `frontend/components/auth/ProtectedRoute.tsx`
    - `frontend/lib/auth-context.tsx`
  - `frontend/components/market/ResearchPreferences.tsx`
    - `frontend/lib/auth-context.tsx`
    - `frontend/lib/research-api.ts`
      - `frontend/lib/api-config.ts`
