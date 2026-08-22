# 12｜部署与企业 PoC

A2EO Alpha 适合做可控 PoC，不适合直接接生产高风险动作。

## 推荐顺序

1. 本地 `a2eo doctor` + `a2eo cn-quickstart`；
2. Sandbox Connector 跑异常场景；
3. 开发/测试 ERPNext 接入；
4. 只读业务数据验证；
5. 低风险 mutation + 人工审批；
6. 故障注入：timeout、response loss、Worker crash、重复消息；
7. 对账与人工恢复演练；
8. 再决定是否进入更真实环境。

## PoC 必须记录

- 上游身份验证由谁完成；
- 企业 Delegation/Policy 在哪里保存；
- Effect ledger 使用什么持久化数据库；
- Connector 的幂等与查询能力；
- 哪些错误是“明确未发生”，哪些是“未知”；
- 人工异常负责人；
- 审计与日志保留策略；
- 数据脱敏与凭据管理。

Docker 示例仍位于 `deploy/`，但生产部署必须自行补足数据库高可用、密钥、网络边界、备份、监控与变更治理。
