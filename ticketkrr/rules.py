"""Les règles du système.

Une règle = des conditions reliées par ET -> UNE seule conclusion.
Les règles ne font que déduire des planchers (PriorityAtLeast, AssignedAtLeast)
et des faits simples (VIP, Escalated). Ce qu'une règle ne sait pas faire est
fait en Python (engine.py / system.py) :
  - garder le maximum des planchers et appliquer la valeur par défaut ;
  - classer les tickets (R10, un tri multi-critères).

Strates : 1 = conditions sur les faits de base ; 2 = dépend de Priority (R8) ;
3 = dépend de AssignedTo (R9).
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
    concl: tuple[str, object]          # une seule conclusion
    stratum: int = 1
    special: str | None = None         # "escalation" pour R9


RULES: tuple[Rule, ...] = (
    Rule("R1", "Incident critique", "Priorité",
         (("Impact", "high"), ("ServiceStatus", "down")),
         ("PriorityAtLeast", Priority.Critical)),
    Rule("R2", "Service arrêté", "Priorité",
         (("ServiceStatus", "down"),),
         ("PriorityAtLeast", Priority.High)),
    Rule("R3", "Service critique dégradé", "Priorité",
         (("Criticality", "high"), ("ServiceStatus", "degraded")),
         ("PriorityAtLeast", Priority.High)),
    Rule("R4", "Urgence et fort impact", "Priorité",
         (("Urgency", "high"), ("Impact", "high")),
         ("PriorityAtLeast", Priority.High)),
    Rule("R5a", "Demandeur CEO : VIP", "Ordre",
         (("Requester", "ceo"),), ("VIP", True)),
    Rule("R5b", "Demandeur CEO : plancher High", "Priorité",
         (("Requester", "ceo"),), ("PriorityAtLeast", Priority.High)),
    Rule("R6a", "Ticket mineur : plancher Low", "Priorité",
         (("Impact", "low"), ("Complexity", "low")),
         ("PriorityAtLeast", Priority.Low)),
    Rule("R6b", "Ticket mineur : plancher L1", "Affectation",
         (("Impact", "low"), ("Complexity", "low")),
         ("AssignedAtLeast", Level.L1)),
    Rule("R7", "Forte complexité", "Affectation",
         (("Complexity", "high"),), ("AssignedAtLeast", Level.L2)),
    Rule("R8", "Escalade automatique", "Affectation",
         (("Priority", Priority.Critical),),
         ("AssignedAtLeast", Level.L3), stratum=2),
    Rule("R9", "Escalade détectée", "Escalade",
         (), ("Escalated", True), stratum=3, special="escalation"),
)

RULES_BY_ID = {r.id: r for r in RULES}

R10_DESCRIPTION = ("R10 (tri Python) : VIP, puis urgence, puis impact, "
                   "puis rôle (ceo > director > manager > employee), puis ancienneté")
