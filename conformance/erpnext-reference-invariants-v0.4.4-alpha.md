# ERPNext 参考 Connector 不变量

这些规则用于仓库中的 ERPNext 参考 Connector。

1.  每次 Purchase Order 写操作 MUST 把稳定 A2EO effect key 写入配置的
    ERPNext 字段。
2.  Connector MUST NOT 对真实写请求执行隐藏的 HTTP retry。
3.  写请求后的 timeout、transport error 或 non-2xx 不能被解释为远端
    rollback，结果应保持不确定。
4.  按 effect key 查询得到唯一对象时，可以使用 `FOUND` 确认外部事实。
5.  查询结果为零条时，当前参考 Connector 不把它作为 no-effect
    的权威证明。
6.  查询到多个匹配对象时，必须返回 `UNKNOWN`，不能任意选择一条。
7.  只有部署方能够证明真实服务端唯一约束时，才能声明
    `supports_stable_idempotency_key=true`。
8.  在已经具备真实唯一约束的环境中，重复执行前 SHOULD 先查询已有
    Purchase Order。
9.  参考 Connector 不把通用 Purchase Order 删除或取消描述为天然安全的
    compensation。
