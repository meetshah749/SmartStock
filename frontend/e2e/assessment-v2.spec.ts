import { expect, test } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

const dimensions = Object.fromEntries([
  ['trend', 'Bearish', {sma50: 120, adx14: 28.5}],
  ['momentum', 'Mixed', {rsi14: 42.4, previous_rsi14: 39.8, histogram: -0.4}],
  ['volume', 'Neutral', {relative_volume20: 0.7}],
  ['volatility', 'Elevated', {atr14: 3.2, atr_percent: 3.2}],
  ['relative_strength', 'Unavailable', {reason: 'No aligned benchmark history'}],
].map(([key, status, metrics]) => [key, {
  status, metrics, supporting_evidence: [`Explicit ${key} fixture evidence.`],
  conflicting_evidence: [], explanation: `${key} fixture methodology.`, data_availability: status === 'Unavailable' ? 'UNAVAILABLE' : 'AVAILABLE',
}]));

const assessment = {
  symbol: 'TCS', status: 'TECHNICAL_ASSESSMENT', stance: 'Mixed signals',
  summary: 'Completed close 100.00: trend bearish, momentum mixed.',
  supporting_signals: ['RSI increased from 39.8 to 42.4.'],
  risks: ['Momentum is improving while the broader trend remains bearish.'],
  what_changes_it: ['A completed close above SMA50 (currently 120.00) would improve price alignment.'],
  source: 'Explicit browser fixture', features_as_of: '2026-12-04T00:00:00+05:30',
  calculated_at: '2026-12-05T10:00:00Z', observations: 230, methodology_version: 'transparent-technical-v2',
  adjustment_status: 'UNVERIFIED', notice: 'Deterministic research; no ML probability.',
  reference: {close: 100, currency: 'INR', session_date: '2026-12-04'},
  current_quote: {price: 101.5, timestamp: '2026-12-05T10:00:00Z', data_status: 'SNAPSHOT'},
  dimensions,
  support_resistance: {
    support: {status: 'AVAILABLE', price: 94, distance_price: 6, distance_percent: 6, touches: 3},
    resistance: {status: 'UNAVAILABLE', reason: 'No repeated confirmed swing cluster'},
    method: 'Strict confirmed swings', lookback_observations: 120,
  },
  previous_session: {timestamp: '2026-12-03T00:00:00+05:30', changes: [{metric: 'rsi14', previous: 39.8, current: 42.4, change: 2.6}]},
  monitoring_conditions: [{metric: 'sma50', current_value: 100, threshold: 120, trigger_condition: 'close_above', required_confirmation: 'One completed daily close', explanation: 'Reclaim SMA50 at 120.00.'}],
  events: [], data_completeness: {status: 'PARTIAL', calendar_status: 'UNVERIFIED', freshness: 'RECENT', excluded_incomplete: 1, unverified_weekday_gaps: []},
  limitations: ['Corporate-action adjustments are unverified.'],
};

test('assessment separates dimensions, levels, changes and sources without changing the page design', async ({page}, testInfo) => {
  test.setTimeout(90000);
  const errors: string[] = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('**/api/v1/stocks/TCS/assessment', route => route.fulfill({json: assessment}));
  await page.goto('/stocks/TCS');
  const panel = page.getByRole('region', {name: 'SmartStock assessment', exact: true});
  await expect(panel).toContainText('trend bearish, momentum mixed');
  await expect(panel).toContainText('94 · 6% (6 price units) from close · 3 confirmed pivots');
  await expect(panel).toContainText('Unavailable: No repeated confirmed swing cluster');
  await expect(panel).toContainText('39.8 → 42.4 (+2.6)');
  await expect(panel).toContainText('Separate quote: 101.5');
  await panel.getByText('Source, complete evidence & limitations', {exact:true}).click();
  await expect(panel).toContainText('transparent-technical-v2');
  await expect(panel).toContainText('trigger close above 120');
  await expect(panel).toContainText('No qualifying completed-session event established.');
  for (const width of [390, 1440]) {
    await page.setViewportSize({width, height: 1000});
    for (const theme of ['light', 'dark']) {
      await page.evaluate(theme => {
        document.documentElement.classList.remove('light', 'dark');
        document.documentElement.classList.add(theme);
      }, theme);
      await expect.poll(() => page.evaluate(() => document.documentElement.scrollWidth <= innerWidth)).toBe(true);
      if (testInfo.project.name === 'chromium') {
        const result = await new AxeBuilder({page}).include('section[aria-label="SmartStock assessment"]').withTags(['wcag2a','wcag2aa','wcag21aa']).analyze();
        expect(result.violations).toEqual([]);
      }
    }
  }
  expect(errors).toEqual([]);
});

test('unavailable history and legacy responses render without invented metrics', async ({page}) => {
  await page.route('**/api/v1/stocks/TCS/assessment', route => route.fulfill({json: {
    symbol:'TCS',status:'UNAVAILABLE',stance:'Insufficient data',summary:'Historical observations are stale.',
    supporting_signals:[],risks:['Source history is stale.'],what_changes_it:[],notice:'No substitute signal.',
  }}));
  await page.goto('/stocks/TCS');
  const panel = page.getByRole('region', {name:'SmartStock assessment',exact:true});
  await expect(panel).toContainText('Insufficient data');
  await expect(panel).not.toContainText('Historical support & resistance');
  await expect(panel).not.toContainText('SMA200');
  await expect(panel).toContainText('Insufficient data for measurable monitoring conditions.');
});
