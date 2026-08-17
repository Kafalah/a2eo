# Connector Development / ERP-MES-WMS-TMS Connector 开发

A Connector translates a deterministic A2EO enterprise operation into a concrete external-system operation. Connector correctness is safety-critical because remote systems may commit even when the local runtime receives a timeout.

## 1. Start from an operation contract / 从 operation contract 开始

Do not declare a Connector globally “idempotent” or “retriable”. Answer these questions **per operation**:

1. Is there a stable idempotency/business key accepted by the target?
2. What is the key scope and retention window?
3. Can external truth be looked up by the same stable key/reference?
4. Is `NOT_FOUND` authoritative or eventually consistent?
5. Can the operation be asynchronous or partially successful?
6. Is it reversible? If yes, is cancellation a technical inverse or a new business operation?
7. Does compensation have its **own** idempotency and lookup guarantees?
8. Which external reference/evidence proves completion?

The machine/runtime model is in `connectors/capabilities.py`, `connectors/spi.py`, `connectors/contracts.py` and `connectors/sdk.py`.

## 2. Recovery modes / 恢复模式

A2EO derives recovery from evidence, not optimism:

- stable remote idempotency -> exact stable-key replay may be allowed;
- reliable lookup -> reconcile before replay;
- weak/evenually-consistent absence -> keep external truth unknown;
- no safe lookup/idempotency -> durable manual reconciliation.

## 3. Mutation rule / 副作用规则

Never hide automatic mutation retries inside an HTTP adapter. `connectors/http.py` intentionally turns transport ambiguity into `ConnectorTransportError`; the reliability runtime decides what the operation contract permits next.

## 4. Compensation / 补偿

Forward-operation safety does not imply cancellation safety. Compensation is a separate Effect with a separate stable key and contract.

## 5. Before claiming vendor compatibility / Vendor 兼容声明前

Require official vendor documentation and/or PoC evidence for the concrete operation behavior. A sandbox matching a generic ERP pattern is not SAP/用友/金蝶 compatibility proof.

Read next: `11-enterprise-safety-connector-contract-v0.4.1-zh-en.md`, `05-reconciliation-saga-guide-zh-en.md`, and `12-compensation-manual-resolution-v0.4.2-zh-en.md`.
