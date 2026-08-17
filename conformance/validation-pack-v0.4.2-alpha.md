# A2EO v0.4.2-alpha Validation Pack

**Copyright 2026 Kafalah — Apache-2.0**

## Verified gates

- Core: **85**
- Enterprise Interop: **51**
- Integration: **34**
- Total expected baseline: **169**

## New v0.4.2 mappings

| Invariant | Test evidence |
|---|---|
| Compensation is a first-class Effect | `test_compensation_is_first_class_effect_and_replay_is_idempotent` |
| Completed compensation rejects changed intent/key | `test_completed_compensation_replay_rejects_changed_intent_or_key` |
| Forward retry safety does not bleed into compensation | `test_reserved_compensation_never_inherits_forward_retry_safety` |
| Compensation lookup FOUND can recover post-commit uncertainty | unit + external HTTP compensation tests |
| Weak compensation NOT_FOUND fails closed | unit + external HTTP compensation tests |
| No compensation lookup opens durable manual intervention | external HTTP compensation test |
| Stale worker cannot finalize compensation | `test_stale_worker_cannot_finalize_compensation` |
| `ABORT_UNRESOLVED` preserves unknown truth | `test_manual_intervention_is_durable_idempotent_and_unresolved_stays_unknown` |
| CI runs all three gates and release metadata is consistent | `test_release_consistency_v042.py` |

## Claim boundary

This validation pack proves repository behavior against project-defined tests. It is **not** official AIP certification, vendor ERP compatibility certification, enterprise security certification or production readiness evidence.
