"""Faits de base, domaines et ticket."""
from __future__ import annotations

import itertools
from dataclasses import dataclass, field
from enum import IntEnum
from typing import Any, NamedTuple


class Priority(IntEnum):
    Low = 0
    Medium = 1
    High = 2
    Critical = 3


class Level(IntEnum):
    L1 = 1
    L2 = 2
    L3 = 3


SCALE = ("low", "medium", "high")
DOMAINS: dict[str, tuple[str, ...]] = {
    "Impact": SCALE,
    "Complexity": SCALE,
    "Urgency": SCALE,
    "Criticality": SCALE,
    "ServiceStatus": ("operational", "degraded", "down"),
    "Requester": ("employee", "manager", "director", "ceo"),
    "RequestedLevel": ("L1", "L2", "L3"),
}
BASE_PREDICATES = frozenset(DOMAINS)
ROLE_RANK = {"employee": 0, "manager": 1, "director": 2, "ceo": 3}


def show(value: Any) -> str:
    if isinstance(value, (Priority, Level)):
        return value.name
    return str(value)


class Fact(NamedTuple):
    pred: str
    tid: str
    value: Any = True

    def __str__(self) -> str:
        if self.value is True:
            return f"{self.pred}({self.tid})"
        return f"{self.pred}({self.tid}, {show(self.value)})"


_creation = itertools.count(1)


@dataclass
class Ticket:
    id: str
    impact: str = "low"
    complexity: str = "low"
    service_status: str = "operational"
    urgency: str = "medium"
    requester: str = "employee"
    requested_level: str = "L1"
    criticality: str = "low"
    created_at: int = field(default_factory=lambda: next(_creation))

    def facts(self) -> list[Fact]:
        return [
            Fact("Impact", self.id, self.impact),
            Fact("Complexity", self.id, self.complexity),
            Fact("ServiceStatus", self.id, self.service_status),
            Fact("Urgency", self.id, self.urgency),
            Fact("Requester", self.id, self.requester),
            Fact("RequestedLevel", self.id, self.requested_level),
            Fact("Criticality", self.id, self.criticality),
        ]

    def domain_violations(self) -> list[str]:
        return [
            f"{f.pred}({f.tid}, {f.value}) hors domaine {set(DOMAINS[f.pred])}"
            for f in self.facts()
            if f.value not in DOMAINS[f.pred]
        ]
