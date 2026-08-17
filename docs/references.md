# Official References Used / 本版本使用的官方参考

Verified on 2026-08-15.

1. OpenAtom Foundation — **基于《人工智能 智能体互联》国标的AIP开源项目在AtomGit正式开源** (2026-07-07). Confirms GB/Z 185—2026 scope, AIP v2.1.0 reference implementation, and focus areas including overall framework, identity, discovery, interaction and tool invocation.
2. AtomGit `AIP-PUB/ACPs-community` — official project overview and v2.1.0 history. Confirms the seven GB/Z 185 parts and ACPs repository/module evolution.
3. AIP Community — **智能体互联系列国标草案的理解（6）：智能体交互**. Describes point-to-point, group and hybrid interaction modes and the data/message/task/session content elements.
4. Agent2Agent Protocol official documentation — current v1 task/agent-card concepts used by the experimental A2A adapter.
5. Model Context Protocol official specification — 2026-07-28 release used by the experimental MCP tool-binding subset.

6. AIP-PUB/ACPs-community `ACPs-spec-AIP-v02.01` — exact Message, TaskCommand, TaskResult, Product/DataItem and direct JSON-RPC `rpc` definitions used by the v0.4 executable subset.
7. AIP-PUB/ACPs-community `ACPs-spec-AIC-v02.01` and `ACPs-spec-ATR-v02.01` — AIC identity code and CAI-backed trusted-registration concepts used to define the trusted-AIC/delegation boundary.

The repository distinguishes **exact subset implementation** from **full official wire conformance**. v0.4 implements only the documented direct-RPC subset and retains explicit Not Verified status for the remaining official surface.
