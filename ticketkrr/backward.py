"""Chaînage arrière : prouve un but et renvoie la chaîne de preuve."""
from __future__ import annotations

from dataclasses import dataclass, field

from .model import BASE_PREDICATES, Fact, Level, Priority, Ticket
from .rules import RULES


@dataclass
class Proof:
    goal: Fact
    rule: str | None = None            # None = fait de base
    children: list["Proof"] = field(default_factory=list)

    def render(self, indent: int = 0) -> str:
        pad = "  " * indent
        how = "fait de base" if self.rule is None else f"par {self.rule}"
        lines = [f"{pad}{self.goal}  [{how}]"]
        lines += [c.render(indent + 1) for c in self.children]
        return "\n".join(lines)


_FLOOR = {"Priority": ("PriorityAtLeast", Priority), "AssignedTo": ("AssignedAtLeast", Level)}


def prove(ticket: Ticket, pred: str, value=True) -> Proof | None:
    """Prouve ``pred(ticket, value)`` ; None si le but n'est pas dérivable."""
    if isinstance(value, str) and pred in ("Priority",):
        value = Priority[value]
    if isinstance(value, str) and pred == "AssignedTo":
        value = Level[value]
    return _prove(pred, value, ticket.id, set(ticket.facts()))


def _prove_conds(rule, tid, base) -> list[Proof] | None:
    children = []
    for pred, value in rule.conds:
        sub = _prove(pred, value, tid, base)
        if sub is None:
            return None
        children.append(sub)
    return children


def _at_least(floor_pred, value, tid, base) -> Proof | None:
    goal = Fact(floor_pred, tid, value)
    if value == min(type(value)):  # Low / L1 : plancher par défaut
        return Proof(goal, "défaut")
    for rule in RULES:
        if rule.special:
            continue
        if not any(p == floor_pred and v >= value for p, v in rule.concl):
            continue
        children = _prove_conds(rule, tid, base)
        if children is not None:
            return Proof(goal, rule.id, children)
    return None


def _prove(pred, value, tid, base) -> Proof | None:
    if pred in BASE_PREDICATES:
        fact = Fact(pred, tid, value)
        return Proof(fact) if fact in base else None

    if pred in _FLOOR:  # Priority / AssignedTo : plancher p atteint, p+1 non atteint
        floor_pred, enum = _FLOOR[pred]
        sub = _at_least(floor_pred, value, tid, base)
        if sub is None:
            return None
        if value < max(enum) and _at_least(floor_pred, enum(value + 1), tid, base):
            return None
        return Proof(Fact(pred, tid, value), "résolution (plus haut plancher)", [sub])

    if pred in ("PriorityAtLeast", "AssignedAtLeast"):
        return _at_least(pred, value, tid, base)

    if pred == "VIP":
        for rule in RULES:
            if ("VIP", True) in rule.concl:
                children = _prove_conds(rule, tid, base)
                if children is not None:
                    return Proof(Fact("VIP", tid), rule.id, children)
        return None

    if pred == "Escalated":  # R9 : un plancher d'affectation > niveau demandé
        req = next(f for f in base if f.pred == "RequestedLevel")
        for level in sorted(Level, reverse=True):
            if level > Level[req.value]:
                sub = _at_least("AssignedAtLeast", level, tid, base)
                if sub:
                    return Proof(Fact("Escalated", tid), "R9", [sub, Proof(req)])
        return None
    return None
