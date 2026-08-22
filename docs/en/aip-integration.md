# AIP v2.1 Trust Context integration

A2EO v0.4.4 treats AIP as the primary China-facing binding while MCP/A2A remain compatible peer bindings. It consumes verified AIC/CAI/ACS identity evidence rather than reimplementing the AIP registry or certificate authority.

Two version axes are deliberately separate: ACPs ecosystem release `2.1.0` and AIP interaction protocol `02.01` (`ACPs-spec-AIP-v02.01`). `AIPTrustContext` fails closed on unverified identity, sender/AIC mismatch, CAI URI mismatch, inactive/mismatched ACS, and untrusted direct well-known ACS provenance.

ACS skills are advisory metadata only. Enterprise authority remains a trusted server-side A2EO Delegation/Policy decision.
