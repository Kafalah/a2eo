# Project Governance / 项目治理

A2EO is currently a **maintainer-led open-source project**.

- Project owner / primary maintainer: **Kafalah**
- License: **Apache-2.0**
- Current governance stage: public experimental Alpha

This governance intentionally stays lightweight while the contributor base is small. It can evolve when repeat external contributors and maintainers exist.

## 1. Decision boundary / 决策边界

The Project Owner has final responsibility for:

- project/profile scope and architecture;
- normative protocol semantics and schemas;
- security/reliability invariants;
- conformance and compatibility claims;
- release acceptance and versioning;
- maintainer appointments/removal;
- public project statements and governance changes.

Community contributions are welcome, but merging a contribution does not automatically make it normative, certified, vendor-compatible or production-ready.

## 2. Roles / 社区角色

### User
Uses or evaluates the project and may open questions/issues.

### Contributor
Has an accepted code, documentation, test, protocol or enterprise-reality contribution.

### Repeat Contributor
Has multiple useful contributions and demonstrates familiarity with safety/claim boundaries.

### Reviewer
A trusted repeat contributor who may review selected areas. Review authority can be scoped and does not by itself grant release authority.

### Maintainer
Has sustained responsibility for repository areas, triage and review. Maintainer status is appointed by the Project Owner and recorded publicly.

The expected progression is:

`User -> Contributor -> Repeat Contributor -> Reviewer -> Maintainer`

There is no automatic promotion based on commit count, company affiliation or popularity.

## 3. Change classes / 变更类型

### Ordinary implementation/documentation change
May proceed through a normal Issue/PR if it does not change normative semantics or security guarantees.

### Normative/profile/security change
Should include:

1. problem statement / real scenario;
2. affected layer and trust boundary;
3. proposed semantics;
4. backward-compatibility impact;
5. positive tests;
6. negative/adversarial tests;
7. schema/spec/manual changes;
8. conformance/claim-status impact.

### Vendor compatibility claim
Requires evidence specific to the named vendor/system/version/operations. A generic sandbox or API resemblance is not sufficient.

### Release/governance change
Requires explicit Project Owner approval and version-controlled documentation.

## 4. Proposal flow / 提案流程

```text
Issue / Discussion
  -> problem + evidence
  -> design review
  -> implementation / spec update
  -> positive tests
  -> negative tests
  -> conformance/claim review
  -> merge
  -> release when accepted
```

Maintainers may request an issue/discussion before a large PR to prevent duplicated or mis-layered work.

## 5. Safety veto / 安全否决

A change should not merge merely because it is convenient or makes a happy-path demo pass. Maintainers may block changes that:

- convert unknown external outcomes into guessed success/failure;
- introduce blind mutation replay;
- trust agent-controlled identity/authority claims;
- weaken tenant/trust-domain boundaries;
- let SDK convenience bypass machine contract validation;
- expand conformance/vendor/production claims without evidence.

## 6. Records and transparency / 决策记录

Important decisions should be recoverable from repository artifacts: Issue/PR discussion, specification, schema, decision record, changelog, release notes or governance docs. Critical project knowledge should not exist only in private chat.

Security vulnerabilities and confidential enterprise information are exceptions and should use private handling under `SECURITY.md`.

## 7. Conflict resolution / 分歧处理

Technical disagreements should prefer reproducible evidence, primary standards sources, enterprise reality and explicit trade-offs. The Project Owner makes the final decision when consensus is unavailable. Important disputed decisions should record the rationale rather than silently discarding alternatives.

## 8. Governance evolution / 治理演进

A2EO will consider more distributed governance only when the community has sustained independent contributors/reviewers and the added process solves a real coordination problem. Committees will not be created merely to make the project appear mature.
