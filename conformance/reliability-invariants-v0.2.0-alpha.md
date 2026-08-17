# A2EO v0.2.0-alpha Reliability Invariants / 可靠性不变量

These are normative alpha requirements. `MUST` means a conforming implementation is required to satisfy the rule. / 以下为 Alpha 规范性要求，`MUST` 表示符合实现必须满足。

1. **REL-001 Lease ownership** — A worker MUST hold a live task lease before performing task work. / Worker 执行任务前必须持有有效租约。
2. **REL-002 Fencing** — Every lease reclaim MUST advance a monotonically increasing fencing token; stale tokens MUST NOT commit task state. / 重领租约必须递增栅栏令牌，旧令牌不得写入状态。
3. **REL-003 External-call fencing** — Lease ownership MUST be checked before and after an external Agent/system call. / 外部调用前后都必须重新校验租约。
4. **REL-004 Heartbeat** — A heartbeat MAY extend only a currently live lease owned by the same worker/token. / 心跳只能续期当前 Worker 自己仍有效的租约。
5. **REL-005 Bounded retries** — Repeated worker crashes MUST eventually stop automatic retries and fail closed. / Worker 反复崩溃必须有重试上限并最终安全失败。
6. **REL-006 Side-effect reservation** — Any operation with an external business side effect MUST reserve a stable effect key before invocation. / 产生外部业务副作用前必须预留稳定 effect key。
7. **REL-007 Effect request integrity** — Reusing an effect key with a different request body MUST be rejected. / 同一 effect key 不得对应不同请求体。
8. **REL-008 Ambiguity is explicit** — `RESERVED` without a confirmed result MUST be treated as an ambiguous external outcome, not as proof that nothing happened. / RESERVED 未确认结果代表“外部结果不确定”，不得当作“未执行”。
9. **REL-009 Safe replay** — An ambiguous effect MUST NOT be automatically replayed unless the downstream system is proven to deduplicate the same stable key. / 下游未证明同键去重时，不得自动重放结果不确定的副作用。
10. **REL-010 Completed replay** — Repeating a completed effect with the same key/body MUST return the recorded result without invoking downstream again. / 已完成 effect 重试必须复用记录，不得再次调用下游。
11. **REL-011 Compensation explicitness** — Compensation MUST be an explicit business action; it MUST NOT be assumed to restore the exact prior world state. / 补偿必须是显式业务动作，不得假设完全回到原状态。
12. **REL-012 Reverse Saga order** — When a workflow requires compensation, completed effects SHOULD be compensated in reverse dependency/order unless the domain defines another safe order. / Saga 默认按逆序补偿，除非领域规则定义更安全顺序。
13. **REL-013 Missing compensation handler** — A missing/failed compensation handler MUST stop automatic compensation and raise an auditable failure. / 缺少或失败的补偿处理器必须停止自动补偿并留下审计失败。
14. **REL-014 Internal fencing secrecy** — Worker IDs, fencing tokens and lease timestamps MUST NOT be exposed through tenant-facing Core/A2A/MCP task representations. / Worker 身份、栅栏令牌、租约时间不得通过租户 Core/A2A/MCP 任务视图暴露。

Reference tests: `tests/test_reliability.py`, `tests/test_effect_execution_safety.py`, `tests/test_mcp_binding.py`, `tests/test_a2a_binding.py`.
