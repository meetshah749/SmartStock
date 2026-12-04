# Current extractable component menu

Prefer layout extraction before drafting. Basic primitives can remain inline HTML. Extract navigation/state flags only; do not convert financial prices, credentials, account records, decorative styles or arbitrary strings into component props. No proper logo Brand Asset is present in source.

## AppShell

- Source: `frontend/components/layout/AppShell.tsx`
- Category: layout
- Description: Responsive sidebar/header/footer/main shell with native mobile drawer.
- Extractable props: isNavigationOpen (boolean, default false)
- Hardcoded: Sidebar width, breakpoints, icon markup, shell spacing, backdrop and borders.

## Sidebar

- Source: `frontend/components/layout/Sidebar.tsx`
- Category: layout
- Description: Grouped route links, active state, brand text and strategy callout.
- Extractable props: activeItem (string, default overview), isAdmin (boolean, default false)
- Hardcoded: All current route labels/URLs, Lucide icons, typography, green identity/callout styling.

## Header

- Source: `frontend/components/layout/Header.tsx`
- Category: layout
- Description: Global search, contextual route label, mobile menu, theme and account navigation.
- Extractable props: activeItem (string, default overview), isAuthenticated (boolean, default true), isAccountMenuOpen (boolean, default false)
- Hardcoded: Control labels, search placeholder, account-menu items, icons and styles. Profile identity in a canvas must use a clearly labelled fixture, not real user data.

## Footer

- Source: `frontend/components/layout/Footer.tsx`
- Category: layout
- Description: Research and virtual-trading limitations.
- Extractable props: none
- Hardcoded: Disclosure wording, product text and border/spacing styles.

## StockSearch

- Source: `frontend/components/market/StockSearch.tsx`
- Category: basic
- Description: Shared labelled keyboard-accessible stock combobox.
- Extractable props: isExpanded (boolean, default false), activeIndex (number, default -1)
- Hardcoded: Search placeholder/labels, icons, dimensions, shortcuts and styles.

## ThemeToggle

- Source: `frontend/components/theme/ThemeToggle.tsx`
- Category: basic
- Description: Theme switching control.
- Extractable props: isDark (boolean, default false)
- Hardcoded: Moon/Sun SVGs, accessible label, focus and border styles.

## DataState

- Source: `frontend/components/ui/DataState.tsx`
- Category: basic
- Description: Reusable loading/status/error/retry presentation.
- Extractable props: isLoading (boolean, default false), canRetry (boolean, default true)
- Hardcoded: Status/retry content, SVG icons, classes and layout; page-specific copy should remain intentional inline content.
