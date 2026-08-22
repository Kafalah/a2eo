# Connector 开发

Connector 负责把 A2EO 已经确定的企业操作转换成具体系统调用。

一个 Connector 是否可靠，不取决于"API
能否调通"，而取决于它是否准确描述外部系统在成功、失败和结果不确定时的真实行为。

## 基本职责

Connector 应：

-   声明自己的 `connector_id` 和 `system_type`。
-   列出支持的 operations。
-   为每个 operation 单独声明恢复能力。
-   接收稳定 Effect 身份。
-   明确区分成功、明确拒绝和结果未知。
-   在支持时提供按 Effect 查询。
-   在支持时提供补偿或 dry run。

Connector 不负责授予企业权限。

## 写操作结果

写操作结果分为：

`COMPLETED`：已经确认外部操作完成。

`REJECTED`：已经确认操作被拒绝，并且目标副作用没有发生。

`UNKNOWN`：无法确定外部结果。

timeout、连接中断、响应丢失和调用后的 5xx
通常属于结果不确定，不能自动解释为 `REJECTED`。

## 禁止隐藏写操作重试

Connector 不应在内部对真实写接口进行无条件重试。

如果第一次请求已经在远端提交，而响应丢失，隐藏重试可能创建第二个业务对象。

只有在外部系统确实提供稳定服务端幂等时，才可以声明对应的重放能力。

## 查询能力

如果 Connector 支持按 effect key 查询，应明确声明
`supports_lookup_by_effect_key`。

查询返回 `NOT_FOUND` 不一定证明原操作没有发生。

只有外部系统的查询语义足够可靠，并且 Contract 明确声明
`not_found_proves_no_effect=true` 时，A2EO 才能把该结果作为强证据。

## 重复对象

如果同一个 effect key 查询到多个外部对象，Connector 应返回 `UNKNOWN`。

不能任意选择一个对象继续处理。

## 补偿

补偿能力需要单独声明。

前向创建操作支持幂等，不代表取消操作也支持幂等。补偿查询和 `NOT_FOUND`
的强度也需要独立定义。

## 参考实现

仓库中的 `connectors/erpnext.py` 和 `connectors/odoo.py` 用于展示
Connector Contract 的实现方式。

它们是参考实现，不代表对应厂商的官方认证，也不能替代部署环境对真实 ERP
行为的验证。

## 验证

完成 Connector 后，应运行适用的 Connector Conformance 和 Failure
Matrix。

无法构造的故障场景应明确标记为 skip，不能把未执行测试记录为通过。
