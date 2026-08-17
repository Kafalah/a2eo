# Hosting Guide v0.1.0-alpha / 托管指南

This is a local/controlled-network alpha, not a production hosting recipe. / 本版本仅用于本地或受控网络实验，不是生产部署方案。

## Local / 本地

```bash
cp .env.example .env
# Replace all example secrets / 替换全部示例密钥
python scripts/run_hosted_preview.py
```

## Docker Compose / 容器草案

`deploy/docker-compose.yml` now uses Docker service DNS names (`supplier-a`, `supplier-b`, `logistics`, `policy`) instead of container-local `127.0.0.1`, and stores SQLite at `/data/a2eo.db` for Gateway/Worker shared persistence.

```bash
cp .env.example .env
# Replace API/admin secrets first.
cd deploy
docker compose up --build
```

The current environment used to build this package has no Docker daemon, so the Compose path has not been claimed as runtime-verified. / 当前构建环境无 Docker daemon，因此不宣称 Compose 已实际启动验证。

## Before any shared hosting / 任何共享托管前必须完成

- Replace static preview API keys with proper OAuth2/OIDC/workload identity or equivalent enterprise authentication.
- Add TLS/mTLS or network policy as appropriate.
- Move secrets to a secret manager/KMS and support rotation.
- Add rate limits and abuse controls.
- Add Worker lease/crash recovery with durable side-effect idempotency before real execution.
- Use durable/externally protected audit storage.
- Validate real ERP/WMS/TMS sandbox APIs before production integration.
