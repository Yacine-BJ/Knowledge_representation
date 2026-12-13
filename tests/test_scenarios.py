from ticketkrr import Level, Priority, Ticket, TicketSystem, infer, trace


def fired(d):
    return [f.rule.id for f in d.fired]


def test_a_panne_majeure():
    d = infer(Ticket("T123", service_status="down", impact="high", complexity="high"))
    assert (d.priority, d.level, d.escalated) == (Priority.Critical, Level.L3, True)
    assert fired(d) == ["R1", "R2", "R7", "R8", "R9"]
    assert not d.violations


def test_b_ceo():
    d = infer(Ticket("T200", requester="ceo", impact="low", complexity="low"))
    assert (d.priority, d.level, d.vip, d.escalated) == (Priority.High, Level.L1, True, False)
    assert fired(d) == ["R5a", "R5b", "R6a", "R6b"]


def test_c_egalite():
    s = TicketSystem()
    kw = dict(impact="medium", criticality="high", service_status="degraded")
    s.add(Ticket("T301", requester="manager", urgency="medium", created_at=1, **kw))
    s.add(Ticket("T302", requester="employee", urgency="high", created_at=2, **kw))
    for tid in ("T301", "T302"):
        assert fired(s.decision(tid)) == ["R3"]
        assert s.decision(tid).priority == Priority.High
    assert [d.ticket.id for d in s.queue()] == ["T302", "T301"]
    assert s.before("T302", "T301")


def test_d_changement_de_statut():
    s = TicketSystem()
    s.add(Ticket("T123", service_status="down", impact="high", complexity="high"))
    change = s.update("T123", service_status="degraded", criticality="high")
    d = change.after
    assert (d.priority, d.level, d.escalated) == (Priority.High, Level.L2, True)
    assert fired(d) == ["R3", "R7", "R9"]
    assert {"R1", "R2", "R8"} <= {f.rule.id for f in change.before.fired}


def test_aucune_regle_donne_low():
    d = infer(Ticket("T1", impact="medium", complexity="medium"))
    assert (d.priority, d.level) == (Priority.Low, Level.L1)


def test_une_conclusion_par_regle():
    from ticketkrr.rules import RULES
    assert all(isinstance(r.concl, tuple) and len(r.concl) == 2 and isinstance(r.concl[0], str)
               for r in RULES)


def test_un_seul_niveau_et_une_seule_priorite():
    d = infer(Ticket("T123", service_status="down", impact="high", complexity="high"))
    assert sum(f.pred == "AssignedTo" for f in d.facts) == 1
    assert sum(f.pred == "Priority" for f in d.facts) == 1
    assert sum(f.pred == "PriorityAtLeast" for f in d.facts) == 2  # R1 et R2 restent


def test_tracabilite():
    d = infer(Ticket("T123", service_status="down", impact="high", complexity="high"))
    proof = trace(d, "Priority", "Critical")
    assert proof is not None and "par R1" in proof.render()
    assert trace(d, "Priority", "High") is None
    assert trace(d, "Escalated") is not None
    assert trace(infer(Ticket("T9")), "Priority", "Critical") is None


def test_domaine_invalide():
    d = infer(Ticket("T1", impact="enorme"))
    assert d.violations
