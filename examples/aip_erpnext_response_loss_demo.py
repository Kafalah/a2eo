# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import argparse
import asyncio
import json
import os
import tempfile
from pathlib import Path

from bindings.aip import AIPTrustContext
from connectors.erpnext import ERPNextPurchaseOrderConnector, PURCHASE_ORDER_CREATE
from connectors.http import ConnectorTransportError
from hosted.store import Store
from reliability.connector_runtime import execute_live_connector_effect, reconcile_connector_effect


class LoseFirstConfirmation:
    """Fault injector: let ERPNext commit, then drop the first successful confirmation."""

    def __init__(self, inner: ERPNextPurchaseOrderConnector):
        self.inner = inner
        self.descriptor = inner.descriptor
        self._lost = False

    async def execute(self, *, operation, effect_key, payload):
        result = await self.inner.execute(operation=operation, effect_key=effect_key, payload=payload)
        if not self._lost:
            self._lost = True
            raise ConnectorTransportError(
                "SIMULATED_RESPONSE_LOSS_AFTER_ERPNEXT_COMMIT: remote success deliberately hidden from A2EO"
            )
        return result

    async def lookup(self, *, operation, effect_key):
        return await self.inner.lookup(operation=operation, effect_key=effect_key)

    async def compensate(self, **kwargs):
        return await self.inner.compensate(**kwargs)

    async def lookup_compensation(self, **kwargs):
        return await self.inner.lookup_compensation(**kwargs)

    async def dry_run(self, **kwargs):
        return await self.inner.dry_run(**kwargs)


def env(name: str, default: str | None = None) -> str:
    value = os.getenv(name, default)
    if value is None or not value.strip():
        raise SystemExit(f"缺少环境变量 {name}")
    return value.strip()


async def run(args: argparse.Namespace) -> None:
    payload = json.loads(Path(args.payload).read_text(encoding="utf-8"))
    if not isinstance(payload, dict):
        raise SystemExit("--payload 必须是 JSON object")

    verified_aic = env("A2EO_AIP_VERIFIED_AIC")
    sender_id = env("A2EO_AIP_SENDER_ID", verified_aic)
    trust = AIPTrustContext(
        authenticated_aic=verified_aic,
        message_sender_id=sender_id,
        identity_verified=True,
        authentication_method=os.getenv("A2EO_AIP_AUTH_METHOD", "upstream-AIP-verified"),
        protocol_version="02.01",
        acps_release="2.1.0",
        cai_uri=os.getenv("A2EO_AIP_CAI_URI") or None,
        transport_security=os.getenv("A2EO_AIP_TRANSPORT_SECURITY") or None,
    )
    trust.validate()

    connector = ERPNextPurchaseOrderConnector(
        base_url=env("A2EO_ERPNEXT_BASE_URL"),
        api_key=env("A2EO_ERPNEXT_API_KEY"),
        api_secret=env("A2EO_ERPNEXT_API_SECRET"),
        effect_field=args.effect_field,
        effect_key_unique=args.effect_key_unique,
        timeout=args.timeout,
    )
    faulted = LoseFirstConfirmation(connector)

    with tempfile.TemporaryDirectory(prefix="a2eo-erpnext-demo-") as tmp:
        store = Store(f"{tmp}/a2eo.sqlite")
        task, _ = store.create_task(
            "demo-cn",
            {
                "operation": PURCHASE_ORDER_CREATE,
                "aip_principal": trust.audit_metadata(),
                "payload": payload,
            },
            args.effect_key,
        )
        claim = store.claim_next("demo-worker", lease_seconds=120)
        assert claim is not None

        print("[1/4] AIP trusted principal:", trust.principal())
        print("[2/4] 调用真实 ERPNext，并模拟‘远端已成功但响应丢失’...")
        try:
            await execute_live_connector_effect(
                store=store,
                task_id=task["task_id"],
                worker_id="demo-worker",
                lease_token=claim["lease_token"],
                connector=faulted,
                operation=PURCHASE_ORDER_CREATE,
                effect_key=args.effect_key,
                payload=payload,
            )
        except ConnectorTransportError as exc:
            print("      simulated loss:", exc)

        reserved = store.get_effect(task["task_id"], args.effect_key)
        print("[3/4] 本地 Effect 状态:", reserved["status"])
        if reserved["status"] != "RESERVED":
            raise SystemExit("安全断言失败：response loss 后 Effect 必须保持 RESERVED")

        result = await reconcile_connector_effect(
            store=store,
            task_id=task["task_id"],
            connector=connector,
            operation=PURCHASE_ORDER_CREATE,
            effect_key=args.effect_key,
        )
        print("[4/4] Reconcile:", result.outcome)
        print("      reason:", result.reason)
        print("      external_ref:", result.effect.get("external_ref"))
        print("      final_effect_status:", result.effect.get("status"))
        if result.outcome != "CONFIRMED":
            print("      intervention:", result.intervention)
            raise SystemExit("未能自动确认；请依据输出进行人工异常处理，不要盲目 retry")
        print("SUCCESS: ERPNext 原采购单已被确认，没有发出盲目重复创建。")


def main() -> None:
    parser = argparse.ArgumentParser(description="AIP -> A2EO -> ERPNext response-loss reconciliation demo")
    parser.add_argument("--payload", required=True, help="ERPNext Purchase Order JSON 文件")
    parser.add_argument("--effect-key", required=True, help="稳定 A2EO Effect Key")
    parser.add_argument("--effect-field", default="custom_a2eo_effect_key")
    parser.add_argument("--effect-key-unique", action="store_true", help="仅当 ERPNext 服务端字段确实为 Unique 时启用")
    parser.add_argument("--timeout", type=float, default=8.0)
    asyncio.run(run(parser.parse_args()))


if __name__ == "__main__":
    main()
