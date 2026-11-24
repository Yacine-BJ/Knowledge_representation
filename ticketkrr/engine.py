"""Chaînage avant : calcule la décision d'un ticket (section 5)."""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import Fact, Level, Priority, Ticket
from .rules import RULES, Rule


@dataclass
class Derivation:
    rule: str                      # id de règle, ou "défaut"
    premises: tuple[Fact, ...]


@dataclass
class Firing:
    rule: Rule
    premises: tuple[Fact, ...]
    conclusions: tuple[Fact, ...]


@dataclass
class Decision:
    ticket: Ticket
    priority: Priority
    level: Level
    escalated: bool
    vip: bool
    facts: dict[Fact, Derivation | None]   # None = fait de base
    fired: list[Firing] = field(default_factory=list)
    violations: list[str] = field(default_factory=list)

    @property
    def requested(self) -> Level:
        return Level[self.ticket.requested_level]

    def derived_facts(self) -> dict[Fact, Derivation]:
        return {f: d for f, d in self.facts.items() if d is not None}


def _match(rule: Rule, wm: dict, tid: str) -> tuple[Fact, ...] | None:
    """Renvoie les prémisses si toutes les conditions sont vraies, sinon None."""
    if rule.special == "escalation":  # R9 : AssignedTo(L) ∧ RequestedLevel(L0) ∧ L > L0
        assigned = next(f for f in wm if f.pred == "AssignedTo")
        requested = next(f for f in wm if f.pred == "RequestedLevel")
        if assigned.value > Level[requested.value]:
            return (assigned, requested)
        return None
    premises = []
    for pred, value in rule.conds:
        fact = Fact(pred, tid, value)
        if fact not in wm:
            return None
        premises.append(fact)
    return tuple(premises)


def _resolve(wm: dict, tid: str) -> None:
    """Résolution des conflits : plus haut plancher ; défauts Low et L1."""
    for pred, floor_pred, default, final in (
        ("Priority", "PriorityAtLeast", Priority.Low, Priority),
        ("AssignedTo", "AssignedAtLeast", Level.L1, Level),
    ):
        for old in [f for f in wm if f.pred == pred]:
            del wm[old]
        floors = [f for f in wm if f.pred == floor_pred]
        if floors:
            top = max(f.value for f in floors)
            winners = tuple(f for f in floors if f.value == top)
            wm[Fact(pred, tid, final(top))] = Derivation(
                "+".join(sorted(wm[w].rule for w in winners)), winners)
        else:
            wm[Fact(pred, tid, default)] = Derivation("défaut", ())


def infer(ticket: Ticket) -> Decision:
    violations = ticket.domain_violations()
    tid = ticket.id
    wm: dict[Fact, Derivation | None] = {f: None for f in ticket.facts()}
    fired: list[Firing] = []
    if violations:
        return Decision(ticket, Priority.Low, Level.L1, False, False, wm, fired, violations)

    _resolve(wm, tid)
    done: set[str] = set()
    for stratum in (1, 2, 3):
        changed = True
        while changed:  # point fixe de la strate
            changed = False
            for rule in (r for r in RULES if r.stratum == stratum and r.id not in done):
                premises = _match(rule, wm, tid)
                if premises is None:
                    continue
                done.add(rule.id)
                concl = tuple(Fact(p, tid, v) for p, v in rule.concl)
                for fact in concl:
                    wm[fact] = Derivation(rule.id, premises)
                fired.append(Firing(rule, premises, concl))
                changed = True
            if changed:
                _resolve(wm, tid)

    priority = next(f.value for f in wm if f.pred == "Priority")
    level = next(f.value for f in wm if f.pred == "AssignedTo")
    decision = Decision(
        ticket, priority, level,
        escalated=Fact("Escalated", tid, True) in wm,
        vip=Fact("VIP", tid, True) in wm,
        facts=wm, fired=fired,
    )
    decision.violations = check_consistency(decision)
    return decision


def check_consistency(d: Decision) -> list[str]:
    """Contraintes de cohérence de la section 4."""
    v = list(d.ticket.domain_violations())
    tid = d.ticket.id
    if sum(f.pred == "Priority" for f in d.facts) != 1:
        v.append(f"{tid} n'a pas exactement une priorité")
    if sum(f.pred == "AssignedTo" for f in d.facts) != 1:
        v.append(f"{tid} n'a pas exactement un niveau d'affectation")
    if d.ticket.service_status == "down" and d.priority == Priority.Low:
        v.append(f"{tid} : ServiceDown ne peut pas avoir la priorité Low")
    if d.priority == Priority.Critical and d.level != Level.L3:
        v.append(f"{tid} : Critical doit être affecté à L3")
    return v
