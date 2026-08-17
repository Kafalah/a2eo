# Security Model v0.0.1

## Threats covered in the experiment

- unregistered Agent submits a quote
- Agent lacks required capability
- expired quote reused after approval delay
- duplicate PO command caused by retry
- supplier rejects PO after buyer decision
- transport cannot meet deadline
- human approval is bypassed
- partial delivery is incorrectly treated as complete
- audit record is modified after execution

## Current controls

- in-memory identity registry
- capability checks
- explicit policy decision object
- idempotency store
- quote validity timestamps
- deadline validation
- human-approval gate
- hash-chained audit records

## Explicitly out of scope

- real OAuth/OIDC credentials
- cryptographic organization certificates
- payment
- invoice matching
- PLC/robot/physical device control
- hazardous material regulation
- production-grade key management
