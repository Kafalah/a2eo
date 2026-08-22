# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

import tempfile
import unittest
from datetime import datetime, timedelta, timezone

from bindings.aip.trust import (
    AIPTrustBindingError,
    AIPTrustContext,
    TrustedACS,
    authorize_aip_trust_context,
)
from hosted.store import Store


AIC = "1.2.156.3088.1.1.34C2.478BDF.3GF546.0JU4"
OTHER_AIC = "1.2.156.3088.1.1.34C2.478BDF.3GF546.0JU5"


def acs_doc(*, aic: str = AIC, active: bool = True) -> dict:
    return {
        "aic": aic,
        "active": active,
        "protocolVersion": "02.01",
        "name": "采购智能体",
        "entityUserId": "factory-a-procurement",
        "securitySchemes": {"mtls": {"type": "mutualTLS"}, "oauth": {"type": "oauth2"}},
        "skills": [{"id": "purchase.create", "name": "Create PO"}],
    }


def context(**overrides) -> AIPTrustContext:
    values = {
        "authenticated_aic": AIC,
        "message_sender_id": AIC,
        "identity_verified": True,
        "authentication_method": "CAI/mTLS",
        "cai_uri": f"a2eo-cai://{AIC}",
        "transport_security": "TLS1.3+mTLS",
        "acs": TrustedACS.from_document(acs_doc(), source="registry"),
    }
    values.update(overrides)
    return AIPTrustContext(**values)


class AIPTrustContextV044Tests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.store = Store(f"{self.tmp.name}/db.sqlite")
        self.store.put_delegation({
            "grant_id": "grant-aip-v044",
            "tenant_id": "tenant-cn",
            "issuer_principal": "procurement-manager",
            "delegate_agent_id": AIC,
            "allowed_actions": ["purchase_order.create"],
            "resource_prefixes": ["cn/factory-a/"],
            "max_amount": 100000,
            "currency": "CNY",
            "expires_at": (datetime.now(timezone.utc) + timedelta(hours=1)).isoformat().replace("+00:00", "Z"),
        })

    def tearDown(self):
        self.tmp.cleanup()

    def test_verified_aip_context_projects_stable_principal(self):
        ctx = context()
        self.assertEqual(ctx.delegation_subject(), AIC)
        self.assertEqual(ctx.principal()["principal_type"], "AIP_AGENT")
        self.assertEqual(ctx.principal()["protocol_version"], "02.01")
        self.assertEqual(ctx.principal()["acps_release"], "2.1.0")

    def test_unverified_transport_identity_fails_closed(self):
        with self.assertRaises(AIPTrustBindingError):
            context(identity_verified=False).validate()

    def test_wire_sender_cannot_impersonate_verified_aic(self):
        with self.assertRaises(AIPTrustBindingError):
            context(message_sender_id=OTHER_AIC).validate()

    def test_cai_uri_is_bound_to_authenticated_aic(self):
        with self.assertRaises(AIPTrustBindingError):
            context(cai_uri=f"a2eo-cai://{OTHER_AIC}").validate()

    def test_registry_acs_is_bound_and_inactive_acs_fails_closed(self):
        context(acs=TrustedACS.from_document(acs_doc(), source="discovery")).validate()
        with self.assertRaises(AIPTrustBindingError):
            context(acs=TrustedACS.from_document(acs_doc(active=False), source="registry")).validate()

    def test_acs_aic_mismatch_fails_closed(self):
        with self.assertRaises(AIPTrustBindingError):
            context(acs=TrustedACS.from_document(acs_doc(aic=OTHER_AIC), source="registry")).validate()

    def test_direct_well_known_acs_is_not_a_trusted_identity_source(self):
        with self.assertRaises(AIPTrustBindingError):
            TrustedACS.from_document(acs_doc(), source="well-known")

    def test_acps_release_and_aip_wire_version_are_separate(self):
        ctx = context()
        self.assertEqual(ctx.acps_release, "2.1.0")
        self.assertEqual(ctx.protocol_version, "02.01")
        with self.assertRaises(AIPTrustBindingError):
            context(protocol_version="2.1.0").validate()

    def test_acs_skills_never_become_enterprise_authority(self):
        decision = authorize_aip_trust_context(
            self.store,
            delegation_ref="missing-grant",
            tenant_id="tenant-cn",
            trust_context=context(),
            action="purchase_order.create",
            resource_id="cn/factory-a/PO/001",
            amount=500,
            currency="CNY",
        )
        self.assertFalse(decision.allowed)
        self.assertEqual(decision.code, "DELEGATION_NOT_FOUND")

    def test_verified_subject_plus_server_side_grant_authorizes(self):
        decision = authorize_aip_trust_context(
            self.store,
            delegation_ref="grant-aip-v044",
            tenant_id="tenant-cn",
            trust_context=context(),
            action="purchase_order.create",
            resource_id="cn/factory-a/PO/001",
            amount=500,
            currency="CNY",
        )
        self.assertTrue(decision.allowed)

    def test_audit_projection_contains_no_credential_material(self):
        audit = context().audit_metadata()
        blob = repr(audit).lower()
        self.assertNotIn("private", blob)
        self.assertNotIn("secret", blob)
        self.assertNotIn("certificate", blob)
        self.assertEqual(audit["acs"]["skill_ids_advisory"], ["purchase.create"])

    def test_group_and_mq_channels_carry_identity_without_changing_authority(self):
        for channel in ("group", "hybrid", "mq-inbox"):
            ctx = context(channel=channel)
            self.assertEqual(ctx.delegation_subject(), AIC)
            self.assertEqual(ctx.audit_metadata()["channel"], channel)


if __name__ == "__main__":
    unittest.main()
