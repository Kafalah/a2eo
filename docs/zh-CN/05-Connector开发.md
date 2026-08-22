# 05｜Connector 开发

Connector 是 A2EO 与 ERP/MES/WMS/TMS 之间最危险也最有价值的边界。一个 Connector“能调通 API”远远不够。

## 每个 mutation 必须回答

- 外部系统是否支持稳定幂等键？
- 能否按 effect_key 或等价业务键查询？
- timeout 后能否判断外部是否已 commit？
- `NOT_FOUND` 是强一致证明还是弱查询结果？
- 取消/撤销是同步、异步还是不可逆？
- 多次查询是否可能返回多个匹配对象？
- 人工修复后如何把外部事实回写 A2EO？

## 禁止隐藏重试

Connector 不应在内部对真实 mutation 做无条件 retry。网络错误可能发生在“远端已经 commit、响应未返回”的窗口。

## Connector Outcome

尽量明确区分：

- `COMPLETED`：Connector 有证据确认外部结果；
- `REJECTED`：只有在能证明**没有副作用发生**时使用；
- 传输异常/模糊响应：抛出异常，让 Effect 保持 RESERVED。

## ERPNext 参考实现

查看 `connectors/erpnext.py` 和 [11 ERPNext 真实 Demo](11-ERPNext真实Demo.md)。它展示了稳定 effect key、外部查询、重复匹配歧义以及默认 fail-closed 的做法。
