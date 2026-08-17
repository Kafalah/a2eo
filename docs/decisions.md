# Decision Log

## D-001 Core profile is binding-independent
Reason: business semantics should survive changes in AIP/A2A/MCP transport details.

## D-002 RFQ is optional
Reason: known source / valid contract paths may create a PO without competitive RFQ.

## D-003 Supplier acknowledgment is optional
Reason: enterprise policy may or may not require explicit supplier acknowledgment.

## D-004 ASN is optional
Reason: goods can be received without an ASN; shipment notice and goods receipt are different facts.

## D-005 Payment excluded from v0.0.1
Reason: keep the first closed loop bounded to procurement + logistics fulfillment.

## D-006 Policy engine is deterministic, not an Agent
Reason: execution authorization should not depend on probabilistic model behavior.

## D-007 Schemas must execute, not decorate
Reason: every domain object used in the happy path is validated at runtime, and cross-component messages pass through a schema-validated local message bus.


## D-008 Connector replay safety is declared, never inferred
Reason: a real ERP/TMS may accept a mutation while the local worker crashes. Automatic replay is allowed only when the connector explicitly guarantees stable-key idempotency.

## D-009 AIP senderId is not authorization
Reason: `senderId` is a message claim. A trusted authenticated AIC must match it before that AIC can become the A2EO delegation subject. Authentication still does not bypass delegation.

## D-010 Shadow Mode has no live-execution fallback
Reason: first enterprise validation must be observational. If deterministic dry-run is unavailable, Shadow Mode records proposal-only evidence instead of mutating the enterprise system.
