# Review and merge dependencies

The user authorized PR merges on 4 December 2026. Completion of the eleven-phase
rollout is not claimed. The numbered chain below describes the historical stack.

Latest remote inspection: #7 merged into main; #5/#6/#8/#9 merged only into their
respective parent branches. #10 is retargeted to main and its branch includes
origin/main via a content-conflict-free merge. Integrate #10 with a merge commit
after current checks pass, preserving all earlier commits. Later work starts from
the integrated main. Do not try to merge the already-closed parent PRs again.

Executed: #10 merged into main as c2c1efd after backend/frontend CI success. The
old dependency chain is resolved. Phase 8 continuation is on
modernization/phase-8-virtual-trading, based on that integrated main, with local
147-test accounting/ML and 44-test browser acceptance plus 4 final browser rechecks.
Merge its PR with a merge commit after current CI passes. Later work starts from
updated main; no re-merging of the historical stack is needed.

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
