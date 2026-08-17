# A2A Binding Alpha / A2A 绑定 Alpha

`adapter.py` maps the A2EO Core procurement task to A2A v1 HTTP+JSON concepts:

- Agent Card: `/.well-known/agent-card.json`
- SendMessage-like endpoint: `POST /a2a/v1/message:send`
- GetTask: `GET /a2a/v1/tasks/{task_id}`
- ListTasks: `GET /a2a/v1/tasks`
- CancelTask: `POST /a2a/v1/tasks/{task_id}:cancel`
- A2EO extension URI: `urn:a2eo:profile:industrial-procurement-logistics:v0.2`
- Structured result → A2A Artifact

**Status:** executable interoperability alpha, **not an A2A conformance certification**. Streaming, task subscription and push-notification operations are not implemented in this alpha and the Agent Card advertises those capabilities as false.

Core procurement/business semantics stay in A2EO; A2A supplies agent-to-agent interaction/task semantics.
