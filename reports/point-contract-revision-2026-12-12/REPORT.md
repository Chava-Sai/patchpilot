# Corrected geometry proposal — 12 December 2026

**Assistant-authored development revision.** This follows an additional invariant failure on the already exposed V4 case. It is not a fresh local-model result and uses no new local-model calls. No independent human acceptance is claimed.

The original local-model proposal bypassed all complex-coordinate checks when evaluate=False. That admits Point(I, 0), violating the rejection preserved by the original implementation. The revision checks numeric coordinate realness through existing assumptions instead of evaluating im(a), so it supports disabled evaluation while retaining the domain invariant.

The revision passes the official issue test and all 11 designated existing tests. It also passes 26 additional real/non-real coordinate checks with evaluation enabled and disabled. The original local-model proposal fails the additional check; the original baseline preserves the invariant. Exact outputs, source commit and patch hash are retained.

The frozen V4 patch and grade are unchanged, its original proposal is marked request changes, and this revision remains a separate unmerged proposal for human review.
