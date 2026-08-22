# ERPNext × AIP × A2EO 真实故障 Demo

## 目标

验证最关键的企业事故：**ERPNext 已创建 Purchase Order，但 Agent 收不到响应**。A2EO 应保留 `RESERVED`，随后按稳定 effect key reconcile，找到原单并 `CONFIRMED`，而不是盲目创建第二张单。

## 1. ERPNext 端准备稳定字段

在 `Purchase Order` DocType 新增一个 Data 类型自定义字段：

```text
Fieldname: custom_a2eo_effect_key
Label: A2EO Effect Key
```

推荐把它配置为 **Unique**。只有实际存在服务端唯一约束时，Demo / Connector 才可以使用 `--effect-key-unique`；否则保持默认 false。

为什么不能偷懒：普通“先查询、再创建”存在并发窗口，查询不到并不能证明另一请求没有刚刚提交。唯一约束才是可以声明稳定去重保证的重要组成部分。

## 2. 准备 Token Auth

为 ERPNext API 用户生成 API Key / API Secret，并确保其角色拥有 Purchase Order 创建和读取权限。不要把 Secret 提交到 Git。

```bash
export A2EO_ERPNEXT_BASE_URL='https://erp.example.cn'
export A2EO_ERPNEXT_API_KEY='...'
export A2EO_ERPNEXT_API_SECRET='...'
export A2EO_AIP_VERIFIED_AIC='1.2.156....'
export A2EO_AIP_SENDER_ID='1.2.156....'
```

## 3. 准备 Purchase Order JSON

`/tmp/po.json`：

```json
{
  "supplier": "供应商A",
  "company": "示例制造有限公司",
  "transaction_date": "2026-08-19",
  "schedule_date": "2026-08-25",
  "items": [
    {
      "item_code": "MAT-001",
      "qty": 10,
      "schedule_date": "2026-08-25"
    }
  ]
}
```

字段仍需满足你自己 ERPNext 实例的 DocType / Workflow 约束。

## 4. 执行真实 response-loss 演示

```bash
python examples/aip_erpnext_response_loss_demo.py \
  --payload /tmp/po.json \
  --effect-key demo-po-20260819-001
```

如果你的自定义字段已经确实配置了唯一约束：

```bash
python examples/aip_erpnext_response_loss_demo.py \
  --payload /tmp/po.json \
  --effect-key demo-po-20260819-001 \
  --effect-key-unique
```

脚本会：

1. 构造一个“由上游 AIP 身份边界已经验证”的 `AIPTrustContext`；
2. 创建 A2EO task / Effect；
3. 真正调用 ERPNext 创建 Purchase Order；
4. 在远端成功后故意丢弃第一次成功响应，模拟 response lost；
5. 检查本地 Effect 仍为 `RESERVED`；
6. 调用 ERPNext lookup；
7. 找到同一个 `custom_a2eo_effect_key`；
8. A2EO 将外部事实收敛为 `CONFIRMED`。

> Demo 不验证 CAI 证书本身。`A2EO_AIP_VERIFIED_AIC` 表示“上游 AIP Gateway 已经完成身份验证后的结果”。不要把这个示例环境变量当成生产认证机制。

## 5. 安全预期

- 0 个匹配：若没有更强外部保证，进入人工异常闭环，不默认自动 retry；
- 1 个匹配：`FOUND → CONFIRMED`；
- 2 个及以上匹配：`UNKNOWN → MANUAL_REVIEW`，因为外部系统已经出现重复事实，A2EO 不猜哪一张是真的。
