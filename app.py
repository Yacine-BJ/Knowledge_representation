"""Interface Streamlit : simuler l'arrivée de tickets IT.

Lancer :  streamlit run app.py
"""
import streamlit as st

from ticketkrr import Ticket, TicketSystem, format_decision
from ticketkrr.model import DOMAINS

st.set_page_config(page_title="Priorisation des tickets IT", layout="wide")

if "system" not in st.session_state:
    st.session_state.system = TicketSystem()
system: TicketSystem = st.session_state.system

SCENARIOS = {
    "A. Panne majeure": [
        dict(id="T123", service_status="down", impact="high", complexity="high",
             requested_level="L1")],
    "B. Ticket du CEO": [
        dict(id="T200", requester="ceo", impact="low", complexity="low")],
    "C. Égalité": [
        dict(id="T301", requester="manager", urgency="medium", impact="medium",
             criticality="high", service_status="degraded"),
        dict(id="T302", requester="employee", urgency="high", impact="medium",
             criticality="high", service_status="degraded")],
}


def load_scenario(name: str) -> None:
    st.session_state.system = TicketSystem()
    for kw in SCENARIOS[name]:
        st.session_state.system.add(Ticket(**kw))
    st.session_state.change = None


st.title("Système intelligent de priorisation des tickets IT")

# ---------------------------------------------------------------- barre latérale
with st.sidebar:
    st.header("Scénarios")
    for name in SCENARIOS:
        if st.button(name, width="stretch"):
            load_scenario(name)
            st.rerun()
    if st.button("Vider la file", width="stretch"):
        st.session_state.system = TicketSystem()
        st.session_state.change = None
        st.rerun()

    st.header("Nouveau ticket")
    with st.form("new_ticket", clear_on_submit=False):
        n = len(system.tickets) + 1
        tid = st.text_input("Identifiant", value=f"T{n:03d}")
        status = st.selectbox("Statut du service", DOMAINS["ServiceStatus"])
        impact = st.selectbox("Impact", DOMAINS["Impact"])
        complexity = st.selectbox("Complexité", DOMAINS["Complexity"])
        urgency = st.selectbox("Urgence", DOMAINS["Urgency"], index=1)
        criticality = st.selectbox("Criticité du service", DOMAINS["Criticality"])
        requester = st.selectbox("Demandeur", DOMAINS["Requester"])
        requested = st.selectbox("Niveau demandé", DOMAINS["RequestedLevel"])
        if st.form_submit_button("Soumettre", type="primary"):
            if not tid.strip() or tid in system.tickets:
                st.error("Identifiant vide ou déjà utilisé.")
            else:
                system.add(Ticket(tid.strip(), impact, complexity, status, urgency,
                                  requester, requested, criticality))
                st.session_state.change = None
                st.rerun()

# ---------------------------------------------------------------- contenu
if not system.tickets:
    st.info("Aucun ticket. Choisissez un scénario ou créez un ticket dans la barre latérale.")
    st.stop()

left, right = st.columns([1, 1])

with left:
    st.subheader("File de traitement (R10)")
    rows = [{"Ordre": i, "Ticket": d.ticket.id, "Priorité": d.priority.name,
             "Équipe": d.level.name, "VIP": d.vip, "Escaladé": d.escalated,
             "Demandé": d.ticket.requested_level}
            for i, d in enumerate(system.queue(), 1)]
    st.dataframe(rows, hide_index=True, width="stretch")
    ids = [d.ticket.id for d in system.queue()]
    if len(ids) >= 2:
        st.caption("Premier ticket à traiter : " + ids[0])
        pair = st.columns(2)
        x = pair[0].selectbox("Pourquoi ce ticket…", ids, key="bx")
        y = pair[1].selectbox("…avant celui-ci ?", [i for i in ids if i != x], key="by")
        st.write(system.why_before(x, y) if system.before(x, y)
                 else f"{x} ne passe pas avant {y} ; " + system.why_before(y, x))

with right:
    st.subheader("Décision et explication")
    selected = st.selectbox("Ticket", ids, key="selected")
    decision = system.decision(selected)
    c = st.columns(4)
    c[0].metric("Priorité", decision.priority.name)
    c[1].metric("Équipe", decision.level.name)
    c[2].metric("Escalader ?", "Oui" if decision.escalated else "Non")
    c[3].metric("VIP", "Oui" if decision.vip else "Non")
    st.code(format_decision(decision), language=None)
    for v in decision.violations:
        st.error(v)

    st.markdown("**Pourquoi… ? (chaînage arrière)**")
    goal = st.selectbox("But à prouver", ["Priority = Critical", "Priority = High",
                                          "AssignedTo = L3", "Escalated"], key="goal")
    pred, _, val = goal.partition(" = ")
    proof = system.why(selected, pred, val or True)
    st.code(proof.render() if proof else "Non prouvable : ce fait n'est pas dérivé pour ce ticket.",
            language=None)

# ---------------------------------------------------------------- réévaluation
st.divider()
st.subheader("Et si l'entrée change ? (réévaluation)")
t = system.tickets[selected]
cols = st.columns(5)
new = {
    "service_status": cols[0].selectbox("Statut", DOMAINS["ServiceStatus"],
                                        index=DOMAINS["ServiceStatus"].index(t.service_status)),
    "impact": cols[1].selectbox("Impact ", DOMAINS["Impact"],
                                index=DOMAINS["Impact"].index(t.impact)),
    "urgency": cols[2].selectbox("Urgence ", DOMAINS["Urgency"],
                                 index=DOMAINS["Urgency"].index(t.urgency)),
    "criticality": cols[3].selectbox("Criticité ", DOMAINS["Criticality"],
                                     index=DOMAINS["Criticality"].index(t.criticality)),
    "complexity": cols[4].selectbox("Complexité ", DOMAINS["Complexity"],
                                    index=DOMAINS["Complexity"].index(t.complexity)),
}
if st.button(f"Recalculer {selected}"):
    st.session_state.change = (selected, system.update(selected, **new))
    st.rerun()

change = st.session_state.get("change")
if change:
    tid_c, ch = change
    st.markdown(f"**Comparaison avant/après pour {tid_c}**")
    if ch.diff:
        for line in ch.diff:
            st.write("• " + line)
    else:
        st.write("Aucun changement de décision.")
    b, a = st.columns(2)
    b.caption("Avant")
    b.code(format_decision(ch.before), language=None)
    a.caption("Après")
    a.code(format_decision(ch.after), language=None)
