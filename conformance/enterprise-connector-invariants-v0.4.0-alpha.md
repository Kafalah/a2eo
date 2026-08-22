# 企业 Connector 不变量

## INV-CON-004 明确声明恢复能力

执行写操作的 Connector MUST 明确声明 `ConnectorCapabilities`。

运行时不能默认认为该操作可以安全重放。

## INV-CON-005 RESERVED 不盲目重放

已有 `RESERVED` Effect 且稳定幂等没有被证明时，MUST NOT
再次发送同一外部写操作。

## INV-CON-006 能力声明必须真实

Connector 声明支持 lookup、compensation 或 dry run
时，实际实现必须提供对应能力。

缺少实现时 SDK 必须拒绝继续，而不是自动降级。

## INV-CON-007 Operation 范围

Connector MUST 拒绝 Descriptor 中没有声明的 operation。

## INV-CON-008 Shadow Mode 不执行真实写操作

Shadow Mode MUST NOT 调用真实 `execute()`。

没有 dry run 能力时，只能产生 proposal 和证据。

## INV-CON-009 根据能力进行对账

不支持 lookup 时，结果不确定的操作进入人工处置。

`FOUND` 可以确认外部结果。

`NOT_FOUND` 只有在 Contract 提供足够保证时才能支持后续自动恢复。

`UNKNOWN` 继续保持不确定。
