# TicketKRR — Priorisation de tickets IT par représentation des connaissances

Système expert à base de règles qui décide, pour chaque ticket IT, sa **priorité**
(Low / Medium / High / Critical), son **niveau d'affectation** (L1 / L2 / L3) et
une éventuelle **escalade**, puis ordonne la file de tickets. Chaque décision est
**explicable** : on peut savoir quelles règles ont tiré et pourquoi.

## Fonctionnalités

- **Chaînage avant** (`engine.py`) : applique les règles par strates jusqu'au point fixe et calcule la décision d'un ticket.
- **Chaînage arrière** (`backward.py`) : prouve un but (ex. « pourquoi Priority = Critical ? ») et renvoie la chaîne de preuve.
- **Explications** (`explain.py`) : rendu lisible des règles déclenchées et des preuves.
- **File de tickets** (`system.py`) : ordonnancement et réévaluation avant/après lors d'un changement de statut.
- **Interface Streamlit** (`app.py`) pour simuler l'arrivée de tickets.

## Les règles

| Règle | Nom | Condition | Conclusion |
|---|---|---|---|
| R1 | Incident critique | Impact high + service down | Priorité ≥ Critical |
| R2 | Service arrêté | service down | Priorité ≥ High |
| R3 | Service critique dégradé | Criticality high + service degraded | Priorité ≥ High |
| R4 | Urgence et fort impact | Urgency high + Impact high | Priorité ≥ High |
| R5 | Demandeur CEO | Requester = ceo | VIP, Priorité ≥ High |
| R6 | Ticket mineur | Impact low + Complexity low | Priorité ≥ Low, affecté ≥ L1 |
| R7 | Forte complexité | Complexity high | affecté ≥ L2 |
| R8 | Escalade automatique | Priorité = Critical | affecté ≥ L3 |
| R9 | Escalade détectée | niveau affecté > niveau demandé | Escalated |
| R10 | Départage | égalité de priorité | VIP > urgence > impact > rôle (ceo > director > manager > employee) > ancienneté |

Les règles sont organisées en strates : 1 = règles de base, 2 = règles dépendant de
`Priority` (R8), 3 = règles dépendant de `AssignedTo` (R9). R10 est appliquée sur la file.

## Structure du projet

```
app.py              Interface Streamlit
main.py             Démonstration console des scénarios
requirements.txt
ticketkrr/
  model.py          Faits, domaines, Ticket
  rules.py          Les règles R1–R10
  engine.py         Chaînage avant
  backward.py       Chaînage arrière / preuves
  explain.py        Format d'explication
  system.py         File de tickets, tri, réévaluation
tests/
  test_scenarios.py Tests des scénarios
```

## Installation

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

## Utilisation

Démonstration console (scénarios A à D : panne majeure, ticket du CEO, égalité, changement de statut) :

```bash
python main.py
```

Interface web :

```bash
streamlit run app.py
```

Tests :

```bash
pytest
```

## Exemple

```python
from ticketkrr import Ticket, TicketSystem, format_decision

s = TicketSystem()
s.add(Ticket("T123", service_status="down", impact="high",
             complexity="high", requested_level="L1"))
print(format_decision(s.decision("T123")))   # Critical, affecté L3, escalade
print(s.why("T123", "Priority", "Critical").render())
```
