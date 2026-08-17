# Hosted API Guide / 托管 API 指南

## Authentication / 认证

Preview:

```http
X-API-Key: <secret>
X-Tenant-Id: demo-tenant
```

`X-Tenant-Id` 当前只是数据命名空间，不与 API Key 身份绑定。不要把它描述成生产多租户认证。

## Idempotency / 幂等

创建任务可传：

```http
Idempotency-Key: <client-generated-key>
```

同一个 tenant 下重复使用同一个 key 会返回原 task，并标记：

```json
{"idempotent_replay": true}
```

## Endpoints / 端点

| Method | Path | 中文 |
|---|---|---|
| GET | `/healthz` | 存活检查 |
| GET | `/readyz` | 就绪检查 |
| GET | `/v1/info` | 服务信息 |
| POST | `/v1/tasks/procurement` | 创建采购协同任务 |
| GET | `/v1/tasks` | 当前 tenant 任务列表 |
| GET | `/v1/tasks/{id}` | 任务状态/结果 |
| GET | `/v1/tasks/{id}/events` | 任务事件轨迹 |
| POST | `/v1/tasks/{id}/approve` | 人工批准 |
| POST | `/v1/tasks/{id}/reject` | 人工拒绝 |
| POST | `/v1/tasks/{id}/cancel` | Preview 限制条件下取消 |
| GET | `/v1/agents` | Agent 注册表 |
| POST | `/v1/agents` | 注册/更新 Agent（Preview admin model） |

## Business completion vs system failure / 业务完成与系统失败

- `TASK_STATE_COMPLETED + outcome=ACCEPT`: 得到自动允许方案。
- `TASK_STATE_COMPLETED + outcome=NO_FEASIBLE_PLAN`: 业务正常执行完，但没有合格方案。
- `TASK_STATE_INPUT_REQUIRED`: 需要人工审批。
- `TASK_STATE_REJECTED`: 人工拒绝或后续可扩展的业务拒绝。
- `TASK_STATE_FAILED`: Worker/配置/系统异常。
