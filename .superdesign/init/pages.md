# Complete local import trees

## frontend/app/admin/page.tsx
- frontend/app/admin/page.tsx
  - frontend/lib/api-config.ts
  - frontend/lib/auth-context.tsx
    - frontend/lib/api-config.ts

## frontend/app/backtesting/page.tsx
- frontend/app/backtesting/page.tsx
  - frontend/lib/api-config.ts
  - frontend/components/auth/ProtectedRoute.tsx
    - frontend/lib/auth-context.tsx
      - frontend/lib/api-config.ts
  - frontend/lib/auth-context.tsx
    - frontend/lib/api-config.ts

## frontend/app/compare/page.tsx
- frontend/app/compare/page.tsx
  - frontend/lib/api-config.ts

## frontend/app/forgot-password/page.tsx
- frontend/app/forgot-password/page.tsx
  - frontend/lib/api-config.ts

## frontend/app/login/page.tsx
- frontend/app/login/page.tsx
  - frontend/lib/auth-context.tsx
    - frontend/lib/api-config.ts

## frontend/app/onboarding/page.tsx
- frontend/app/onboarding/page.tsx
  - frontend/lib/auth-context.tsx
    - frontend/lib/api-config.ts
  - frontend/lib/api-config.ts
  - frontend/components/auth/ProtectedRoute.tsx
    - frontend/lib/auth-context.tsx
      - frontend/lib/api-config.ts

## frontend/app/page.tsx
- frontend/app/page.tsx
  - frontend/lib/api-config.ts
  - frontend/components/market/MarketIndicesBar.tsx
    - frontend/lib/api-config.ts
  - frontend/components/market/StockSearch.tsx
    - frontend/lib/api-config.ts
  - frontend/components/market/MarketNewsFeed.tsx
    - frontend/lib/api-config.ts

## frontend/app/portfolio/page.tsx
- frontend/app/portfolio/page.tsx
  - frontend/lib/auth-context.tsx
    - frontend/lib/api-config.ts
  - frontend/lib/api-config.ts
  - frontend/components/auth/ProtectedRoute.tsx
    - frontend/lib/auth-context.tsx
      - frontend/lib/api-config.ts
  - frontend/components/trading/TradeModal.tsx
    - frontend/lib/auth-context.tsx
      - frontend/lib/api-config.ts
    - frontend/lib/api-config.ts

## frontend/app/profile/page.tsx
- frontend/app/profile/page.tsx
  - frontend/lib/auth-context.tsx
    - frontend/lib/api-config.ts
  - frontend/lib/api-config.ts
  - frontend/components/auth/ProtectedRoute.tsx
    - frontend/lib/auth-context.tsx
      - frontend/lib/api-config.ts

## frontend/app/register/page.tsx
- frontend/app/register/page.tsx
  - frontend/lib/auth-context.tsx
    - frontend/lib/api-config.ts
