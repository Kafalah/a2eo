# Binding Guide / AIP-A2A-MCP 绑定指南

A2EO does **not** replace AIP, A2A or MCP. Bindings are adapters at the project boundary; Core remains protocol-neutral.

## AIP Binding

`bindings/aip/wire_v0201.py` implements and tests the documented `ACPs-spec-AIP-v02.01` Direct RPC exact subset used by this repository. `bindings/aip/identity.py` requires trusted `authenticated_aic` to match the wire sender identity before delegation mapping.

Exact implemented/excluded surface: `bindings/aip/exact-wire-mapping-v0.4.0-alpha.json`. The v0.4.0 filename remains because this exact-wire baseline has not been broadened in v0.4.5. Full AIP conformance/certification remains Not Verified.

## A2A Binding

The A2A adapter maps A2EO structured operations into task/artifact/metadata concepts suitable for Agent-to-Agent collaboration. It exposes the A2EO implementation version separately from the Industrial & Logistics profile compatibility version.

## MCP Binding

The MCP adapter exposes a small deterministic task tool surface. It is an experimental mapping, not a claim that A2EO is an MCP replacement or that every MCP capability has been implemented.

## Design rule / 设计规则

If a new protocol binding is added, map it into existing Core semantics first. Do not add transport-specific states to Core merely because one protocol happens to expose them.
