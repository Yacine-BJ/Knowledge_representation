# TicketKRR

<img src="docs/assets/banner.svg" alt="TicketKRR: explainable, rule-based priorities for IT tickets" width="100%">

A rule-based expert system that gives each IT ticket a priority, a support level and, where needed, an escalation. It then orders the queue and shows which rules led to each decision.

## How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/assets/architecture-dark.svg">
  <img src="docs/assets/architecture-light.svg" alt="A ticket goes through base rules, escalation rules and queue ordering, and ends with an explanation" width="100%">
</picture>

The engine uses forward chaining. It applies the rules in three strata until nothing new can be deduced, and keeps the highest priority and level reached.

| Rule | Condition | Conclusion |
|---|---|---|
| R1 | High impact and service down | Priority at least Critical |
| R2 | Service down | Priority at least High |
| R3 | High criticality and service degraded | Priority at least High |
| R4 | High urgency and high impact | Priority at least High |
| R5 | Requester is the CEO | VIP, priority at least High |
| R6 | Low impact and low complexity | Priority at least Low, level at least L1 |
| R7 | High complexity | Level at least L2 |
| R8 | Priority is Critical | Level at least L3 |
| R9 | Assigned level above the requested level | Escalated |
| R10 | Equal priority | VIP, then urgency, impact, role and age |

## Example

A service is down, with high impact and high complexity, and the requester asked for L1:

```python
from ticketkrr import Ticket, TicketSystem, format_decision

s = TicketSystem()
s.add(Ticket("T123", service_status="down", impact="high",
             complexity="high", requested_level="L1"))
print(format_decision(s.decision("T123")))
```

The ticket becomes Critical, goes to L3 and is escalated. The app and its explanations are in French:

```text
T123 : Critical, affecté à L3, escaladé (demandé : L1)
  R1  : Impact(high) + ServiceStatus(down) -> Critical
  R2  : ServiceStatus(down) -> plancher High (dominé par R1)
  R7  : Complexity(high) -> plancher L2
  R8  : Priority(Critical) -> L3
  R9  : L3 > L1 demandé -> Escalated
```

`s.why("T123", "Priority", "Critical").render()` traces a conclusion back to the facts behind it.

## Quick start

```bash
python -m venv .venv
source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt

streamlit run app.py        # web app
python main.py              # four scenarios in the console
python -m pytest            # tests
```

## Project layout

```text
app.py               Streamlit app
main.py              console demo
ticketkrr/
  model.py           facts, domains and tickets
  rules.py           rules R1 to R10
  engine.py          forward chaining
  explain.py         explanations
  system.py          queue, ordering and re-evaluation
tests/               scenario tests
```

The full specification, in French, is in the PDF at the root of the repository.
