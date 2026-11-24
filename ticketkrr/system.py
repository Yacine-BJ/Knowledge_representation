"""File de tickets : ordonnancement (R10) et réévaluation."""
from __future__ import annotations

from dataclasses import dataclass, replace

from .backward import Proof, prove
from .engine import Decision, infer
from .model import DOMAINS, ROLE_RANK, Fact, Ticket

_CRITERIA = ("VIP", "urgence", "impact", "rôle", "ancienneté")


def _key(d: Decision) -> tuple:
    t = d.ticket
    return (-d.priority, -d.vip, -DOMAINS["Urgency"].index(t.urgency),
            -DOMAINS["Impact"].index(t.impact), -ROLE_RANK[t.requester], t.created_at)


def _criteria(d: Decision) -> tuple:
    return _key(d)[1:]


@dataclass
class Change:
    before: Decision
    after: Decision

    @property
    def diff(self) -> list[str]:
        b, a = self.before, self.after
        out = []
        for label, x, y in (("Priorité", b.priority.name, a.priority.name),
                            ("Affectation", b.level.name, a.level.name),
                            ("Escalade", b.escalated, a.escalated),
                            ("VIP", b.vip, a.vip)):
            if x != y:
                out.append(f"{label} : {x} -> {y}")
        ids_b = {f.rule.id for f in b.fired}
        ids_a = {f.rule.id for f in a.fired}
        if ids_b - ids_a:
            out.append("Règles qui ne se déclenchent plus : " + ", ".join(sorted(ids_b - ids_a)))
        if ids_a - ids_b:
            out.append("Nouvelles règles déclenchées : " + ", ".join(sorted(ids_a - ids_b)))
        return out


class TicketSystem:
    def __init__(self) -> None:
        self.tickets: dict[str, Ticket] = {}
        self.decisions: dict[str, Decision] = {}

    def add(self, ticket: Ticket) -> Decision:
        self.tickets[ticket.id] = ticket
        self.decisions[ticket.id] = infer(ticket)
        return self.decisions[ticket.id]

    def decision(self, tid: str) -> Decision:
        return self.decisions[tid]

    def update(self, tid: str, **changes) -> Change:
        """Change des faits de base : faits dérivés retirés, chaînage avant relancé."""
        before = self.decisions[tid]
        self.tickets[tid] = replace(self.tickets[tid], **changes)
        after = self.decisions[tid] = infer(self.tickets[tid])
        return Change(before, after)

    def why(self, tid: str, pred: str, value=True) -> Proof | None:
        return prove(self.tickets[tid], pred, value)

    # --- R10 : ordonnancement ---------------------------------------------
    def queue(self) -> list[Decision]:
        return sorted(self.decisions.values(), key=_key)

    def before(self, x: str, y: str) -> bool:
        return _key(self.decisions[x]) < _key(self.decisions[y])

    def before_facts(self) -> list[Fact]:
        """Before(x, y) pour tous les couples de même priorité (R10)."""
        ds = self.queue()
        return [Fact("Before", a.ticket.id, b.ticket.id)
                for i, a in enumerate(ds) for b in ds[i + 1:] if a.priority == b.priority]

    def why_before(self, x: str, y: str) -> str:
        a, b = self.decisions[x], self.decisions[y]
        if a.priority != b.priority:
            return f"{x} avant {y} : priorité {a.priority.name} > {b.priority.name}"
        for name, ca, cb in zip(_CRITERIA, _criteria(a), _criteria(b)):
            if ca != cb:
                first, second = (x, y) if ca < cb else (y, x)
                return f"R10 : {first} avant {second} (critère décisif : {name})"
        return f"R10 : égalité parfaite entre {x} et {y}"
