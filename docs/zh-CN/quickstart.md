# A2EO v0.4.4 中文 Quickstart

目标：先在 10 分钟内理解并跑通 A2EO，再决定是否读规范。

## 1. 安装

```bash
git clone https://github.com/Kafalah/a2eo.git
cd a2eo
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
python -m pip install -U pip
python -m pip install -e .
a2eo happy
```

## 2. 先记住两个规则

1. `RESERVED` 表示“外部结果未知”，不能解释成“ERP 没有执行”。
2. Agent 能调用某个能力，不代表它被授权执行这一笔真实企业操作。

## 3. 验证发布基线

```bash
python scripts/run_core_gate.py
python scripts/run_enterprise_interop_gate.py
bash scripts/run_integration_gate.sh
```

目标：`85 Core + 72 Enterprise Interop + 34 Integration = 191 tests`。

## 4. 从 AIP 进入 A2EO

真实系统中，AIP 身份层先完成 AIC / CAI / mTLS 等验证，然后把“验证结果”交给 A2EO：

```python
from bindings.aip import AIPTrustContext

ctx = AIPTrustContext(
    authenticated_aic="你的已验证AIC",
    message_sender_id="AIP消息senderId",
    identity_verified=True,
    authentication_method="CAI/mTLS",
    protocol_version="02.01",
    acps_release="2.1.0",
)
ctx.validate()
```

A2EO 不负责伪造或替代 AIP 的证书验证；它负责把可信主体稳定映射到 Delegation、Effect、Audit 和企业执行语义。

下一步：[`concepts.md`](concepts.md) → [`aip-integration.md`](aip-integration.md) → [`erpnext-demo.md`](erpnext-demo.md)。
