# Hosting & Enterprise PoC / 托管与企业 PoC

A2EO's hosted/distributed assets are reference implementations for validating semantics and failure windows. They are not a production control plane.

## Recommended PoC progression / 推荐 PoC 阶段

1. **Offline simulation** — fake systems, no external side effects.
2. **Shadow mode** — read/query real systems and compare recommendations; do not mutate.
3. **Approval mode** — prepare a proposed action, then require trusted human authorization before mutation.
4. **Limited autonomy** — only low-risk, explicitly delegated operations whose Connector recovery contract is evidenced.

## Before the first real mutation / 第一次真实写操作前

Require all of the following:

- trusted Agent/workload and human identity source;
- explicit delegation + authorization + policy;
- stable Effect identity;
- operation-level idempotency/lookup evidence;
- known handling for timeout/response loss/eventual consistency;
- evidence retention and external reference strategy;
- compensation/manual recovery plan;
- tenant and secret isolation;
- explicit rollback/stop procedure for the PoC itself.

## What to measure / PoC 要验证什么

A useful PoC produces evidence, not a marketing screenshot. Record Agent-proposed action, human/existing-system action, policy result, external outcome, difference/reason and reconciliation result.

See `docs/poc/`, `docs/hosting-guide-zh-en.md`, `SECURITY.md` and `ROADMAP.md`.
