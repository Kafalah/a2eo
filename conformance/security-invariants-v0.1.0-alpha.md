# A2EO Security Invariants v0.1.0-alpha / 安全不变量

These are protocol-level requirements, not implementation preferences. / 以下是协议级要求，而非某种实现偏好。

1. **TENANT-001 — Tenant-bound identity / 租户身份绑定**  
   A caller MUST NOT select another tenant merely by changing a business header. Credentials MUST be bound to the tenant/principal at the transport authorization layer.

2. **IDEM-001 — Idempotent side effects / 副作用幂等**  
   Reusing an idempotency key with the same canonical request MUST reuse the prior operation. Reusing the key with a different request MUST fail with a conflict.

3. **STATE-001 — Monotonic legal transitions / 合法状态迁移**  
   Terminal states MUST NOT be overwritten by late worker results. State changes MUST use compare-and-set or an equivalent atomic transition guard.

4. **TRUST-001 — Trusted policy source / 策略必须来自可信源**  
   Supplier approval, spending thresholds, authorization and similar governance facts MUST NOT be accepted from the party being evaluated or from the request initiator.

5. **MSG-001 — Response binding / 响应绑定**  
   A remote response MUST match the expected trace, correlation, idempotency key, sender, receiver and message type before its payload is trusted.

6. **REPLAY-001 — Replay rejection / 重放拒绝**  
   A remote message identifier already accepted for a task MUST NOT be accepted again as a new response.

7. **SEM-001 — Cross-object semantic consistency / 跨对象语义一致性**  
   Part, supplier, route, destination, currency, quantity and time/cost values MUST be mutually consistent. Non-finite or impossible numeric values MUST be rejected.

8. **FAIL-001 — Fail closed / 故障关闭**  
   Missing or unverifiable policy/security dependencies MUST NOT silently degrade into authorization.

9. **AUDIT-001 — Evidence integrity / 审计证据完整性**  
   Security-relevant state changes MUST produce ordered evidence. Implementations SHOULD provide tamper-evident chaining; this does not replace external immutable storage/signatures.

10. **APPROVAL-001 — Fresh approval context / 审批上下文新鲜性**  
    Human approval MUST NOT authorize an expired quote or an unverifiable plan snapshot. Before a real side effect, the approved plan MUST be revalidated.
