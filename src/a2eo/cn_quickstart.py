# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import asyncio
import sqlite3
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

from bindings.aip import AIPTrustContext, TrustedACS
from connectors.fake import InMemoryProcurementConnector
from hosted.store import Store
from reliability.delegated_execution import create_purchase_order_with_aip_trust

AIC = "1.2.156.3088.1.1.34C2.478BDF.3GF546.0JU4"


def _expires_in(hours: int = 1) -> str:
    return (datetime.now(timezone.utc) + timedelta(hours=hours)).isoformat().replace("+00:00", "Z")


def run_cn_quickstart() -> dict[str, Any]:
    """Run a zero-external-dependency Chinese onboarding scenario."""
    with tempfile.TemporaryDirectory(prefix="a2eo-cn-") as tmp:
        store = Store(str(Path(tmp) / "quickstart.sqlite"))
        store.put_delegation({
            "grant_id": "grant-cn-quickstart",
            "tenant_id": "tenant-demo-cn",
            "issuer_principal": "采购主管:demo-manager",
            "delegate_agent_id": AIC,
            "allowed_actions": ["purchase_order.create"],
            "resource_prefixes": ["cn/demo-factory/"],
            "max_amount": 10000,
            "currency": "CNY",
            "expires_at": _expires_in(),
            "metadata": {"purpose": "A2EO 中文快速开始"},
        })
        task, _ = store.create_task(
            "tenant-demo-cn",
            {"intent": "采购 10 个演示零件", "amount": 880, "currency": "CNY"},
            "cn-quickstart-001",
        )
        claimed = store.claim_next("cn-quickstart-worker", lease_seconds=60)
        assert claimed is not None

        acs = TrustedACS.from_document({
            "aic": AIC,
            "active": True,
            "protocolVersion": "02.01",
            "name": "演示采购智能体",
            "entityUserId": "demo-procurement-agent",
            "securitySchemes": {"mtls": {"type": "mutualTLS"}},
            "skills": [{"id": "purchase_order.create", "name": "创建采购单"}],
        }, source="registry")
        trust = AIPTrustContext(
            authenticated_aic=AIC,
            message_sender_id=AIC,
            identity_verified=True,
            authentication_method="demo-upstream-verified-CAI/mTLS",
            cai_uri=f"a2eo-cai://{AIC}",
            transport_security="demo-TLS1.3+mTLS",
            acs=acs,
        )
        connector = InMemoryProcurementConnector()
        effect = asyncio.run(create_purchase_order_with_aip_trust(
            store=store,
            connector=connector,
            task_id=task["task_id"],
            worker_id="cn-quickstart-worker",
            lease_token=claimed["lease_token"],
            delegation_ref="grant-cn-quickstart",
            tenant_id="tenant-demo-cn",
            trust_context=trust,
            resource_id="cn/demo-factory/PO/quickstart-001",
            amount=880,
            currency="CNY",
            payload={"supplier": "演示供应商", "item": "演示零件", "qty": 10, "amount": 880, "currency": "CNY"},
        ))
        events = store.events(task["task_id"])
        return {
            "ok": effect["status"] == "COMPLETED" and store.verify_event_chain(task["task_id"]),
            "task_id": task["task_id"],
            "agent_aic": AIC,
            "delegation_issuer": effect["execution_context"]["delegation"]["issuer_principal"],
            "authorization": effect["execution_context"]["authorization"],
            "effect_key": effect["effect_key"],
            "effect_status": effect["status"],
            "external_ref": effect["external_ref"],
            "evidence_hash": effect["execution_context"]["evidence_hash"],
            "event_chain_valid": store.verify_event_chain(task["task_id"]),
            "events": [e["type"] for e in events],
            "note": "这是本地教学 Connector，不代表 ERPNext/AIP 官方认证或生产部署。",
        }


def render_cn_quickstart(result: dict[str, Any]) -> str:
    auth = result["authorization"]
    status = "✅ 已跑通" if result["ok"] else "❌ 未通过"
    return "\n".join([
        "A2EO 中文 10 分钟快速验证",
        "=" * 34,
        f"结果：{status}",
        "",
        "你刚刚验证了这条完整链路：",
        "AIP可信身份 → A2EO服务端委托 → 企业操作授权 → Effect → 外部系统 → 审计证据",
        "",
        f"1. AIP Agent AIC：{result['agent_aic']}",
        f"2. 代表/授权来源：{result['delegation_issuer']}",
        f"3. 本次授权：{auth['allowed']} ({auth['code']})",
        f"4. Effect 状态：{result['effect_status']}",
        f"5. 外部对象：{result['external_ref']}",
        f"6. 证据哈希：{result['evidence_hash'][:16]}…",
        f"7. 审计链校验：{result['event_chain_valid']}",
        "",
        "关键规则：ACS 里的 skill 只是能力描述，不等于企业授权；真正权限来自 A2EO 服务端委托/策略。",
        "下一步：阅读 docs/zh-CN/01-快速开始.md，然后再运行 ERPNext 真实故障 Demo。",
        "",
        result["note"],
    ])


def run_doctor() -> dict[str, Any]:
    checks: list[dict[str, Any]] = []
    def add(name: str, ok: bool, detail: str) -> None:
        checks.append({"name": name, "ok": bool(ok), "detail": detail})

    add("Python 版本", sys.version_info >= (3, 11), sys.version.split()[0] + "（要求 >= 3.11）")
    try:
        import jsonschema  # noqa: F401
        add("jsonschema", True, "已安装")
    except Exception as exc:
        add("jsonschema", False, repr(exc))
    try:
        import httpx  # noqa: F401
        add("httpx", True, "已安装")
    except Exception as exc:
        add("httpx", False, repr(exc))
    try:
        with tempfile.TemporaryDirectory(prefix="a2eo-doctor-") as tmp:
            db = Path(tmp) / "doctor.sqlite"
            con = sqlite3.connect(db); con.execute("select 1"); con.close()
        add("SQLite/临时目录", True, "可创建本地状态库")
    except Exception as exc:
        add("SQLite/临时目录", False, repr(exc))
    return {"ok": all(c["ok"] for c in checks), "checks": checks}


def render_doctor(result: dict[str, Any]) -> str:
    lines = ["A2EO 环境诊断", "=" * 24]
    for check in result["checks"]:
        lines.append(f"{'✅' if check['ok'] else '❌'} {check['name']}：{check['detail']}")
    lines += ["", "诊断结果：" + ("可以继续运行 `a2eo cn-quickstart`。" if result["ok"] else "请先修复上面的失败项。")]
    return "\n".join(lines)
