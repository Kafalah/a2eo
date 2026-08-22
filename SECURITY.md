# Security Policy / 安全说明

**Copyright 2026 Kafalah — Apache-2.0**

A2EO v0.4.5-alpha is experimental open-source research/reference software. Do **not** use this alpha for unattended real purchasing, payment, production control, PLC/robot control, or as a substitute for enterprise IAM/security review.

## Security boundary / 安全边界

A2EO keeps the following trust path:

`Structured Intent -> Schema/Semantic Validation -> Trusted Identity/Delegation -> Authorization -> Policy -> Human Approval when required -> Deterministic Executor -> Enterprise Connector -> Evidence`

Key rules:

- Agent capability is not authorization.
- Message-carried identity/delegation/approval claims are not automatically trusted.
- External mutations use a stable Effect ledger and fail closed on ambiguous outcomes.
- `RESERVED` means **external outcome unknown**.
- Compensation/cancellation is another external side effect; it has its own recovery contract and uncertainty window.
- Forward retry guarantees never automatically authorize compensation retry.
- Weak/eventually-consistent `NOT_FOUND` is not proof of no effect.
- Human exceptional resolution requires trusted authority, matching trust domain/tenant, explicit permission, authentication context and evidence.
- `ABORT_UNRESOLVED` preserves `UNRESOLVED`; unknown truth must not be rewritten as a convenient failure.
- Stale workers may not finalize remote-call outcomes after losing lease/fencing ownership.

Normative/review material includes:

- `conformance/security-invariants-v0.1.0-alpha.md`
- `conformance/reliability-invariants-v0.2.0-alpha.md`
- `conformance/delegation-invariants-v0.3.0-alpha.md`
- `conformance/enterprise-connector-invariants-v0.4.0-alpha.md`
- `conformance/enterprise-safety-invariants-v0.4.1-alpha.md`
- `conformance/compensation-manual-invariants-v0.4.2-alpha.md`

## Development defaults / 开发默认配置

The literal defaults `dev-secret-change-me` and `dev-admin-change-me`, local SQLite stores, test-fault headers, deterministic sandboxes and local HTTP services are for development/conformance only. The Hosted info surface warns when those development defaults are active. They are not production security controls. Never publish real credentials or enterprise data in `.env`, reports, fixtures, issues, or example configuration.

## Reporting a vulnerability / 漏洞报告

For the public GitHub repository, enable and prefer **Private Vulnerability Reporting / Security Advisories**. Do not post credentials, private enterprise data, or step-by-step exploitation details for a real deployment in a public issue or Discussion.

Before the repository setting is enabled, contact the repository maintainer through the owner profile before public disclosure. The current maintainer identifier is **Kafalah**. See `docs/public-release-guide-zh-en.md` for the required publication setting.

No response-time/SLA commitment is claimed for this alpha.

## Supported versions / 支持范围

Only the latest repository alpha receives active development attention. Historical alpha packages remain research artifacts and may contain known limitations already fixed in later versions.
