# AIP Binding

AIP Binding 将 AIP 的可信身份和 direct RPC 对象映射到 A2EO。

## 主要职责

Binding 验证 wire `senderId` 与上游已经认证的 AIC
是否一致，并将可信身份映射为 A2EO Principal。

进入企业写操作后，A2EO 继续使用服务端 Delegation、Canonical
Operation、Effect 和 Connector 规则。

ACS skills 只表示能力描述，不能直接成为企业权限。

## 实现范围

当前源码覆盖 direct RPC 所需的
Message、TaskCommand、TaskResult、TaskStatus、Product、DataItem 和
JSON-RPC `rpc` 子集。

源码中的 `a2eo-cai://` 是 A2EO 自己的实验性引用格式，不是 AIP/ACPs 标准
URI。

完整说明见 `docs/zh-CN/06-AIP集成.md`。
