# Connector 与对账不变量

## CON-001 稳定 Effect Key

每个外部写操作 MUST 使用稳定 `effect_key`。该 key 不随 Worker
重试次数变化。

## CON-002 能力声明

Connector 必须明确声明是否支持稳定幂等、按 Effect 查询和补偿。

## CON-003 禁止盲目重试

写操作结果未知且下游幂等未被证明时，运行时 MUST NOT 直接再次执行。

## CON-004 先对账再决定恢复

支持按 Effect 查询时，崩溃或网络异常后的恢复 SHOULD
先查询外部事实，再决定是否需要后续动作。

## CON-005 外部事实可以确认本地 Effect

可靠查询得到外部对象时，可以使用外部引用和证据确认本地 Effect。

## CON-006 UNKNOWN 保持不确定

`UNKNOWN` MUST NOT 通过猜测改成成功或失败。

系统需要继续获取证据或进入人工处置。

## CON-007 补偿具有业务语义

补偿必须由明确业务操作实现，不能假设为通用 rollback。

## CON-008 Connector 与 Core 分离

ERP、WMS、TMS 等具体系统细节应留在 Connector。

Core 只定义执行行为和安全要求。
