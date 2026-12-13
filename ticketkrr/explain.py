"""Format d'explication d'une décision (section 6)."""
from __future__ import annotations

from dataclasses import dataclass, field

from .engine import Decision, Firing
from .model import Fact, Level, Priority, show
from .rules import R10_DESCRIPTION


def _lits(premises: tuple[Fact, ...]) -> str:
    return " + ".join(f"{f.pred}({show(f.value)})" for f in premises)


def _line(d: Decision, fr: Firing, winners: list[str]) -> str:
    r = fr.rule
    if r.special == "escalation":
        assigned, requested = fr.premises
        return f"{assigned.value.name} > {requested.value} demandé -> Escalated"
    parts = []
    for f in fr.conclusions:
        if f.pred == "VIP":
            parts.append("VIP")
        elif f.pred == "PriorityAtLeast":
            if f.value == d.priority:
                parts.append(d.priority.name)
            else:
                parts.append(f"plancher {f.value.name} (dominé par {' et '.join(winners)})")
        elif f.pred == "AssignedAtLeast":
            parts.append(f.value.name if f.value == d.level else f"plancher {f.value.name}")
    return f"{_lits(fr.premises)} -> {' + '.join(parts)}"


def format_decision(d: Decision) -> str:
    t = d.ticket
    head = f"{t.id} : {d.priority.name}, affecté à {d.level.name}"
    if d.vip:
        head += ", VIP"
    head += ", escaladé" if d.escalated else ", non escaladé"
    head += f" (demandé : {t.requested_level})"
    winners = [f.rule.id for f in d.fired
               if any(c.pred == "PriorityAtLeast" and c.value == d.priority for c in f.conclusions)]
    lines = [head]
    lines += [f"  {fr.rule.id:<3} : {_line(d, fr, winners)}" for fr in d.fired]
    if d.priority == Priority.Low and not d.fired:
        lines.append("  (aucune règle déclenchée : priorité Low par défaut)")
    lines += [f"  ! VIOLATION : {v}" for v in d.violations]
    return "\n".join(lines)


def format_queue(decisions: list[Decision]) -> str:
    rows = [f"{i}. {d.ticket.id}  {d.priority.name:<8} {d.level.name}"
            + ("  VIP" if d.vip else "") for i, d in enumerate(decisions, 1)]
    return "\n".join(rows + ["", R10_DESCRIPTION])


@dataclass
class Proof:
    """Trace d'un fait : la règle qui l'a produit et les faits qui l'ont permis."""
    goal: Fact
    rule: str | None = None            # None = fait de base
    children: list["Proof"] = field(default_factory=list)

    def render(self, indent: int = 0) -> str:
        how = "fait de base" if self.rule is None else f"par {self.rule}"
        lines = [f"{'  ' * indent}{self.goal}  [{how}]"]
        lines += [c.render(indent + 1) for c in self.children]
        return "\n".join(lines)


def trace(d: Decision, pred: str, value=True) -> Proof | None:
    """Explique un fait déduit en remontant les règles mémorisées (pas de chaînage arrière)."""
    if pred == "Priority" and isinstance(value, str):
        value = Priority[value]
    if pred == "AssignedTo" and isinstance(value, str):
        value = Level[value]
    return _trace(d, Fact(pred, d.ticket.id, value))


def _trace(d: Decision, fact: Fact) -> Proof | None:
    if fact not in d.facts:
        return None
    deriv = d.facts[fact]
    if deriv is None:
        return Proof(fact)
    return Proof(fact, deriv.rule, [_trace(d, p) for p in deriv.premises])
