"""Démonstration : les 4 scénarios de la spécification (section 7)."""
from ticketkrr import Ticket, TicketSystem, format_decision, format_queue


def title(s: str) -> None:
    print(f"\n=== {s} ===")


def main() -> None:
    # A. Panne majeure
    title("A. Panne majeure")
    s = TicketSystem()
    s.add(Ticket("T123", service_status="down", impact="high", complexity="high",
                 requested_level="L1"))
    print(format_decision(s.decision("T123")))
    print("\nPourquoi Critical ?")
    print(s.why("T123", "Priority", "Critical").render())

    # D. Changement de statut (sur le même ticket)
    title("D. T123 repasse de down à degraded, criticité high")
    change = s.update("T123", service_status="degraded", criticality="high")
    print(format_decision(change.after))
    print("\nAvant/après :")
    print("\n".join("  " + line for line in change.diff))

    # B. Ticket du CEO
    title("B. Ticket du CEO")
    s = TicketSystem()
    s.add(Ticket("T200", requester="ceo", impact="low", complexity="low",
                 service_status="operational"))
    print(format_decision(s.decision("T200")))

    # C. Égalité
    title("C. Égalité")
    s = TicketSystem()
    s.add(Ticket("T301", requester="manager", urgency="medium", impact="medium",
                 criticality="high", service_status="degraded", created_at=1))
    s.add(Ticket("T302", requester="employee", urgency="high", impact="medium",
                 criticality="high", service_status="degraded", created_at=2))
    for tid in ("T301", "T302"):
        print(format_decision(s.decision(tid)))
    print()
    print(format_queue(s.queue()))
    print(s.why_before("T302", "T301"))


if __name__ == "__main__":
    main()
