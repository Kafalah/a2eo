# AIP Binding v0.4.0-alpha / AIP 绑定

**Status: official v02.01 direct-RPC exact subset implemented; full AIP conformance NOT claimed.**

`wire_v0201.py` validates the official direct-RPC subset used by this release: Message, TaskCommand, TaskResult, TaskStatus, Product, DataItem and JSON-RPC RpcRequest/RpcResponse (`method: "rpc"`). `exact-wire-mapping-v0.4.0-alpha.json` records the exact implemented surface and explicit exclusions.

`identity.py` maps a trusted `authenticated_aic` to the A2EO delegation subject only after it exactly matches the wire `senderId`. This module does not implement CAI/mTLS itself; that trusted authentication layer remains separate.

Not yet verified: streaming, notification, group/MQ, complete reference SDK parity, official test vectors, certification.
