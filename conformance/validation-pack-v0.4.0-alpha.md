# Enterprise Profile Validation Pack v0.4.0-alpha / 企业 Profile 验证包

Purpose: turn v0.4 normative MUSTs into evidence that can be re-run before community review or enterprise PoC.

| Requirement / 要求 | Invariant | Machine evidence |
|---|---|---|
| AIP direct RPC uses official v02.01 field/method subset | INV-AIP-001/002/003 | `tests/test_aip_wire_v0201.py` |
| Wire `senderId` is not trusted authority | INV-AIP-005/006 | `tests/test_aip_identity_mapping.py` |
| Connector recovery capability is explicit | INV-CON-004 | `tests/test_connector_spi_v04.py` |
| Ambiguous RESERVED is never blindly replayed | INV-CON-005 | `tests/test_connector_replay_regression_v04.py` |
| Declared connector capabilities cannot silently be unimplemented | INV-CON-006 | `tests/test_connector_spi_v04.py` |
| Connector operation scope is enforced | INV-CON-007 | `tests/test_connector_spi_v04.py` |
| Shadow Mode never falls back to live mutation | INV-CON-008 | `tests/test_enterprise_runtime_v04.py` |
| Reconciliation follows connector capability | INV-CON-009 | `tests/test_enterprise_runtime_v04.py` |

## Gate commands

```bash
python scripts/run_core_gate.py
python scripts/run_enterprise_interop_gate.py
bash scripts/run_integration_gate.sh
```

Current expected result: **85 + 27 + 24 = 136 PASS**.

## Evidence status labels

- **Implemented** — code exists.
- **Tested** — machine test executed in this package.
- **Mapped** — official concept/field mapped but not complete implementation.
- **Experimental** — reference behavior only.
- **Not Verified** — no evidence sufficient for a conformance claim.

## Current Not Verified items

Full AIP streaming/notification/group-MQ behavior; official SDK test vectors; CAI/mTLS authentication; real vendor ERP/WMS/TMS semantics; production HA/storage; external immutable evidence; official certification.
