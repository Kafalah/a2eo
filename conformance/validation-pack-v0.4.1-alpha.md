# A2EO Validation Pack v0.4.1-alpha

| MUST | Invariant | Machine evidence |
|---|---|---|
| Operation-local safety | No capability bleed | `test_per_operation_contract_prevents_capability_bleed` |
| Descriptor completeness | Missing/unknown version/system contract fails closed | `test_missing_operation_contract_fails_closed`, `test_machine_contract_roundtrip` |
| Response cannot grant retry | Reserved non-idempotent effect is not replayed | `test_response_retry_safe_cannot_upgrade_operation_contract` |
| Strong absence semantics | Non-idempotent retry only with explicit proof | `test_authoritative_absence_allows_non_idempotent_retry` |
| Known rejection != unknown | REJECTED closes FAILED; stale worker cannot finalize after lease loss | `test_definitive_rejection_closes_effect_failed`, HTTP rejection integration |
| Unknown network outcome | Response loss / timeout keeps RESERVED then reconcile | external HTTP integration tests |
| Human intervention | Trusted authority + tenant/action permission + evidence required | `tests/test_manual_control_v041.py` |
| No lookup | Manual intervention | unit + HTTP integration |
| Release integrity | Gate counts stay synchronized | `tests/test_release_consistency_v041.py`, `scripts/check_release_consistency.py` |
| Gate boundedness | Suite timeout + process-group cleanup + failed-start child cleanup | `scripts/gate_runner.py`, `tests/test_distributed_multiagent.py` |

AIP v02.01 exact-wire coverage is unchanged from v0.4.0-alpha in this release and remains an exact subset, not full conformance.
