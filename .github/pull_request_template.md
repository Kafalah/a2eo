## What changed / 修改内容

Describe one coherent change and why it is needed.

## Change class / 变更类型

- [ ] Documentation only
- [ ] Implementation/refactor without normative semantic change
- [ ] Protocol/Profile/Schema semantic change
- [ ] Security/Reliability change
- [ ] Connector/SDK change
- [ ] Release/CI/Governance change

## Safety and claim impact / 安全与声明影响

- What external side effects/trust boundaries are affected?
- Does this change retry/reconciliation/compensation behavior?
- Does it expand any Implemented/Tested/Verified/Compatibility claim? If yes, show evidence.

## Verification / 验证

- [ ] Relevant positive tests added/updated
- [ ] Relevant negative/adversarial tests added/updated
- [ ] Core Gate passes (if affected)
- [ ] Enterprise Interop Gate passes (if affected)
- [ ] Integration Gate passes (if affected)
- [ ] `python scripts/check_release_consistency.py` passes
- [ ] Spec/schema/manual/changelog updated when behavior changed

## Security / 安全

- [ ] This PR contains no credentials, confidential enterprise data or public exploit details.
- [ ] Unknown external outcomes are not guessed into success/failure.
