# ERPNext reference Connector invariants — v0.4.4-alpha

1. Every Purchase Order mutation MUST carry the stable A2EO effect key in a configured ERPNext field.
2. The Connector MUST perform no hidden HTTP mutation retry.
3. HTTP timeout / transport error / non-2xx after a mutation request MUST be treated as unknown external outcome, not proof of rollback.
4. Lookup by effect key MAY confirm `FOUND` external truth.
5. Zero lookup matches MUST NOT be treated as authoritative proof of no effect in v0.4.4.
6. Multiple lookup matches MUST become `UNKNOWN` rather than choosing a record.
7. `supports_stable_idempotency_key` MUST remain false unless the operator explicitly asserts a real server-side uniqueness guarantee for the effect field.
8. A unique-key replay SHOULD resolve the existing Purchase Order before issuing another POST.
9. The reference Connector MUST NOT pretend generic Purchase Order deletion/cancellation is safe compensation.

Executable evidence: `tests/test_erpnext_connector_v044.py`.
