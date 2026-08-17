# v0.1.0-alpha Security Hardening / 安全加固说明

## Fixed / 已修复

- Tenant API keys are bound to tenant IDs; changing `X-Tenant-Id` no longer impersonates another tenant. / API Key 与租户绑定，修改租户头不能冒充其他租户。
- Agent Registry writes require a separate admin credential and endpoints are host-allowlisted. / Agent 注册表改为管理员权限，并限制 endpoint 主机白名单。
- Same Idempotency-Key + different body now returns a conflict. / 相同幂等键配不同请求体会冲突，不再静默复用旧任务。
- Task transitions use atomic legal-state guards; terminal states cannot be overwritten by late workers. / 状态迁移增加原子合法性保护，终态不可被迟到 Worker 覆盖。
- Remote responses are bound to trace/correlation/idempotency/sender/receiver/type and checked for freshness. / 远端响应校验链路、关联、幂等键、收发方、类型和时间新鲜度。
- Remote `message_id` replay is rejected per task. / 同一任务重复远端 message_id 会被识别为重放。
- Supplier approval now comes from the buyer-controlled registry; supplier self-assertion is ignored by Hosted flow. / 合格供应商资格来自采购方可信注册表，Hosted 不信任供应商自报资格。
- Auto-approval thresholds are server/tenant policy, not caller input. / 自动审批额度改成服务端/租户 Policy，调用方不能自己抬高阈值。
- Cross-object semantic checks reject wrong part/destination/origin/currency, negative and NaN/Infinity values. / 增加零件、目的地、起点、币种及异常数值的语义一致性校验。
- Hosted audit events use a SHA-256 hash chain and human actions fail closed when the chain is invalid. / Hosted 审计事件加入 SHA-256 哈希链，审批前发现审计链损坏则拒绝继续。
- SQLite connections are now explicitly closed. / 修复 SQLite 连接未关闭导致的资源泄漏。

## Deliberately not solved yet / 本版刻意未伪装解决

- Transport-level cryptographic Agent authentication (OAuth2/OIDC/mTLS/workload identity). / Agent 之间的 OAuth2/OIDC/mTLS/工作负载身份认证。
- Worker lease/crash recovery once irreversible side effects exist. / 存在不可逆副作用后的 Worker 租约与崩溃恢复。
- Durable external audit/WORM storage and digital signatures. / 外部不可变审计存储与数字签名。
- Rate limiting, secret rotation, HSM/KMS and production observability. / 限流、密钥轮换、HSM/KMS 与生产监控。

The current hash chain detects ordinary tampering but a database administrator who can rewrite all rows and hashes remains outside this preview's trust model. / 当前哈希链可检测一般篡改，但拥有完整数据库重写能力的管理员仍在本预览版信任模型之外。
