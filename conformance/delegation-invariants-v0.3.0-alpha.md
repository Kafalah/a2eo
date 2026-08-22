# 委托授权不变量

## DEL-001 可信解析

写操作携带 `delegation_ref` 时，MUST 从可信授权系统或服务端存储解析
Grant。

Agent 自行提供的 Grant 内容 MUST NOT 直接作为权限来源。

## DEL-002 租户绑定

Delegation MUST NOT 跨越其签发的租户或组织信任域使用。

## DEL-003 主体绑定

当前 Agent 身份必须与 Grant 授权的 delegate subject 一致。

## DEL-004 操作范围

请求的企业 action 必须明确包含在 Grant 允许范围内。

## DEL-005 资源范围

执行前必须检查 resource scope。

## DEL-006 金额与币种

金额和币种限制必须由可信策略或 Grant 检查，不能由被委托 Agent 自己决定。

## DEL-007 过期

过期 Grant MUST 拒绝。

## DEL-008 撤销

已撤销 Grant MUST 拒绝，即使调用方仍持有原引用。

## DEL-009 授权证据

授权结果 SHOULD 记录 delegation reference 和 decision code。

证据不应暴露凭据和秘密。
