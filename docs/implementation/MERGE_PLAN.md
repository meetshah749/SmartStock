# Review and merge dependencies

No PR is merged automatically. Completion of the eleven-phase rollout is not claimed.

1. [PR #7](https://github.com/meetshah749/SmartStock/pull/7): integrate the Phase 1
   foundation into `main`. PR #4 was merged into the audit branch **after** #3 merged
   audit into main, so main still lacks that foundation. #7 bridges this gap.
2. [PR #5](https://github.com/meetshah749/SmartStock/pull/5): market discovery,
   private Upstox adapter, proxy and watchlists. Currently based on Phase 1.
3. [PR #6](https://github.com/meetshah749/SmartStock/pull/6): partial research
   indicators and statement normalization. Based on Phase 2.
4. [PR #8](https://github.com/meetshah749/SmartStock/pull/8): financial integrity,
   idempotency and session revocation; based on Phase 3. Apply its two additive
   migrations before deployment. Existing development data was not migrated/reset.
5. [PR #9](https://github.com/meetshah749/SmartStock/pull/9): provider-aware
   backtesting and explicit adjustment consent, stacked on integrity work.
6. [PR #10](https://github.com/meetshah749/SmartStock/pull/10): Phase 3–7 coding
   batch, stacked on #9. Additive research/workspace migration and new UI; no
   Playwright acceptance per the user's preference. Real feed/model acceptance
   and documented internal gaps remain open.

After each parent lands, retarget/rebase the next child onto updated main and
check its diff and required checks before merging. Avoid squash/rebase of stacked
parents without rebasing descendants; otherwise inherited changes may reappear.
Keep draft status until each PR's stated scope is reviewed. Live Upstox and licensed
fundamentals/news/event acceptance remain external blockers. Internal unfinished
features across phases 3–11 remain work, not merely credential blockers.
