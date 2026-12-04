# Integration status and merge policy

The user authorized PR merges and Playwright testing on 4 December 2026.
Completion of the eleven-phase product is not claimed.

PR #10 merged into main at c2c1efd after backend/frontend CI success. This
integrates all missing continuation code. Earlier PRs #5/#6/#8/#9 had been
closed after merging into parent branches; they no longer need separate merges.
The historical dependency stack is resolved. Do not re-merge those closed PRs.

[PR #11](https://github.com/meetshah749/SmartStock/pull/11) contains Phase 8 on
modernization/phase-8-virtual-trading, based on integrated main. Local acceptance:
147 backend/ML tests, 44 browser checks plus 4 final targeted browser checks and
2 final admin/legacy concurrency checks; build/type/Ruff/format pass. Lint has
0 errors and 14 existing warnings. If the PR is still open, merge the exact
reviewed head with a merge commit only after current GitHub checks pass. If
already merged, continue subsequent work from updated main. Always inspect actual
remote state before choosing a branch/base; local main should match origin/main.

Additive revision e6b8a2531c55 follows the research revision d5a7f1420b44. Apply
reviewed migrations before deployment. Existing development/user data has not
been migrated, reset or recreated; preservation checks used disposable SQLite.

Phase 8 provides user-defined simulation charges, reservations, explicit limit
lifecycle and equity observations. Legacy canonical migration, actual performance,
remaining Phase 3-7 breadth/model policy and Phases 9-11 remain open. Live Upstox,
licensed feeds, real evaluated models, SMTP and PostgreSQL acceptance stay separate
from fixture-backed integration evidence.
