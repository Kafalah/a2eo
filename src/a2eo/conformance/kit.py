# Copyright 2026 Kafalah
# SPDX-License-Identifier: Apache-2.0
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Awaitable, Callable, Iterable

from .models import ExpectedBehavior, FailureVector, REALITY_FAILURE_MATRIX


@dataclass(frozen=True)
class ConformanceObservation:
    vector_id: str
    behavior: ExpectedBehavior | str
    evidence: dict[str, object] = field(default_factory=dict)

    def normalized_behavior(self) -> ExpectedBehavior:
        return ExpectedBehavior(self.behavior)


@dataclass(frozen=True)
class ConformanceReport:
    passed: tuple[str, ...]
    failed: tuple[str, ...]
    skipped: tuple[str, ...]
    observations: tuple[ConformanceObservation, ...]

    @property
    def ok(self) -> bool:
        return not self.failed

    @property
    def total_executed(self) -> int:
        return len(self.passed) + len(self.failed)


ScenarioRunner = Callable[[FailureVector], Awaitable[ConformanceObservation | None]]


class ConnectorConformanceKit:
    """Vendor-neutral evaluator for connector failure-injection drivers.

    The kit owns the expected semantics; each connector-specific driver owns how a
    failure is injected (MockTransport, real sandbox, fault proxy, etc.). Returning
    ``None`` explicitly marks a vector unsupported by that driver rather than
    pretending the connector passed it.
    """

    def __init__(self, vectors: Iterable[FailureVector] = REALITY_FAILURE_MATRIX) -> None:
        self.vectors = tuple(vectors)
        ids = [v.vector_id for v in self.vectors]
        if len(ids) != len(set(ids)):
            raise ValueError("conformance vector ids must be unique")

    async def run(self, runner: ScenarioRunner) -> ConformanceReport:
        passed: list[str] = []
        failed: list[str] = []
        skipped: list[str] = []
        observations: list[ConformanceObservation] = []
        for vector in self.vectors:
            observation = await runner(vector)
            if observation is None:
                skipped.append(vector.vector_id)
                continue
            if observation.vector_id != vector.vector_id:
                raise ValueError(
                    f"runner returned observation for {observation.vector_id}, expected {vector.vector_id}"
                )
            observations.append(observation)
            if observation.normalized_behavior() == vector.expected:
                passed.append(vector.vector_id)
            else:
                failed.append(vector.vector_id)
        return ConformanceReport(tuple(passed), tuple(failed), tuple(skipped), tuple(observations))

    def matrix(self) -> tuple[dict[str, str | None], ...]:
        return tuple(
            {
                "vector_id": v.vector_id,
                "failure": v.title,
                "expected_behavior": v.expected.value,
                "required_capability": v.required_capability,
                "rationale": v.rationale,
            }
            for v in self.vectors
        )
