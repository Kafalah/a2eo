# MCP 2026-07-28 Binding Alpha / MCP 2026-07-28 绑定 Alpha

Endpoint: `POST /mcp`

Implemented subset:

- `server/discover`
- `tools/list`
- `tools/call`
- strict `MCP-Protocol-Version`, `Mcp-Method`, and applicable `Mcp-Name` header/body validation
- `-32020 HeaderMismatch` and `-32022 UnsupportedProtocolVersion` behavior for the implemented transport checks

Tools:

1. `a2eo_create_procurement_task`
2. `a2eo_get_task`
3. `a2eo_cancel_task`

Tools return both `structuredContent` and a text JSON representation. Task IDs are opaque handles and authorization is checked on every call.

**Status:** experimental MCP 2026-07-28 tool-binding subset, not a claim of complete MCP implementation or certification. It intentionally does not expose real PO/payment side effects.
