"""Les 10 règles du système (section 3 de la spécification).

Une règle = conditions (littéraux sur le ticket) -> conclusions.
Strates : 1 = règles de base, 2 = règles dépendant de Priority (R8),
3 = règles dépendant de AssignedTo (R9).
R10 (ordonnancement) est appliquée par ``system.py`` sur la file.
"""
from __future__ import annotations

from dataclasses import dataclass

from .model import Level, Priority


@dataclass(frozen=True)
class Rule:
    id: str
    name: str
    family: str
    conds: tuple[tuple[str, object], ...]
    concl: tuple[tuple[str, object], ...]
    stratum: int = 1
    special: str | None = None  # "escalation" pour R9


RULES: tuple[Rule, ...] = (
    Rule("R1", "Incident critique", "Priorité",
         (("Impact", "high"), ("ServiceStatus", "down")),
         (("PriorityAtLeast", Priority.Critical),)),
    Rule("R2", "Service arrêté", "Priorité",
         (("ServiceStatus", "down"),),
         (("PriorityAtLeast", Priority.High),)),
    Rule("R3", "Service critique dégradé", "Priorité",
         (("Criticality", "high"), ("ServiceStatus", "degraded")),
         (("PriorityAtLeast", Priority.High),)),
    Rule("R4", "Urgence et fort impact", "Priorité",
         (("Urgency", "high"), ("Impact", "high")),
         (("PriorityAtLeast", Priority.High),)),
    Rule("R5", "Demandeur CEO", "Priorité / ordre",
         (("Requester", "ceo"),),
         (("VIP", True), ("PriorityAtLeast", Priority.High))),
    Rule("R6", "Ticket mineur", "Priorité / affectation",
         (("Impact", "low"), ("Complexity", "low")),
         (("PriorityAtLeast", Priority.Low), ("AssignedAtLeast", Level.L1))),
    Rule("R7", "Forte complexité", "Affectation",
         (("Complexity", "high"),),
         (("AssignedAtLeast", Level.L2),)),
    Rule("R8", "Escalade automatique", "Affectation",
         (("Priority", Priority.Critical),),
         (("AssignedAtLeast", Level.L3),), stratum=2),
    Rule("R9", "Escalade détectée", "Escalade",
         (), (("Escalated", True),), stratum=3, special="escalation"),
)

RULES_BY_ID = {r.id: r for r in RULES}

R10_DESCRIPTION = ("R10 Départage des égalités : VIP, puis urgence, puis impact, "
                   "puis rôle (ceo > director > manager > employee), puis ancienneté")
