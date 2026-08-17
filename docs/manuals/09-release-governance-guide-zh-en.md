# Release & Governance / 发布与治理

A public release is a claim about a specific source tree. Release evidence must therefore be generated from that exact tree and must not be reconstructed by editing old logs.

## Required release sequence / 发布顺序

1. finish code/docs changes;
2. run Core, Enterprise Interop and Integration independently;
3. verify zero project process residue;
4. run `check_release_consistency.py` and `compileall`;
5. build wheel/sdist from the final tree;
6. verify wheel metadata, license files, entry point and schema payload;
7. clean runtime caches/build directories from the source archive;
8. generate source ZIP + wheel/sdist checksums externally;
9. push the exact tree to the public repository;
10. require public CI green on the exact commit before tagging/publishing.

## Governance rules / 治理规则

- every new normative MUST should map to an invariant/test;
- breaking semantics belong in CHANGELOG/decision records;
- public compatibility claims must follow evidence, never precede it;
- security reports remain private;
- historical reports are engineering history, not current execution proof;
- versioned older invariants may remain active when semantics are unchanged.

## Commercial boundary / 商业边界

The open project can remain the shared Profile/Schema/basic SDK/reference/conformance/docs layer. Enterprise gateways, vendor-specific connectors, private deployment, advanced policy/audit/HA/SLA/support can evolve separately without weakening the open safety semantics.

For the actual GitHub/PyPI steps see `docs/public-release-guide-zh-en.md`.
