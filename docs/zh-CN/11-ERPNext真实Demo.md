# 11｜ERPNext 真实故障 Demo

这一 Demo 用于验证 A2EO 最核心的问题：**ERP 已 commit，但响应丢失。**

## 前置条件

你需要自己可控的 ERPNext/Frappe 实例、API Key/Secret，并为 Purchase Order 添加用于保存稳定 effect key 的自定义字段。建议仅在开发/测试实例运行。

不要把凭据写入仓库。使用环境变量或本地 `.env`。

## 核心场景

```text
AIP Agent
  ↓
A2EO Trust + Delegation + Authorization
  ↓
RESERVE Effect
  ↓
ERPNext 创建 Purchase Order（实际成功）
  ↓
人为丢弃第一次成功响应
  ↓
A2EO 本地只知道 UNKNOWN
  ↓
按 effect_key 查询 ERPNext
  ↓
找到原 Purchase Order
  ↓
确认原 Effect，而不是创建第二张订单
```

入口脚本：

```bash
python examples/aip_erpnext_response_loss_demo.py
```

详细环境变量和业务前置数据请查看脚本及 `connectors/erpnext.py`。

## 为什么默认不能自动 retry

仅仅“可以按自定义字段查询”不代表字段具有唯一约束，也不代表查询是强一致。如果 ERPNext 端没有可靠唯一性保证，A2EO 默认 fail-closed。真实系统安全优先于 Demo 看起来顺滑。
