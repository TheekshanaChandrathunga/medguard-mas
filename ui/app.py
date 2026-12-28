"""Streamlit UI for MedGuard MAS."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pandas as pd
import streamlit as st
from sim.model import MedGuardModel

st.set_page_config(page_title="MedGuard MAS", layout="wide")
st.title("MedGuard MAS — Medication Adherence & Clinical Alert Simulator")
st.caption("Mesa 3.x + Owlready2/SWRL + rdflib atomic slot locking")

with st.sidebar:
    st.header("Simulation Controls")
    num_patients = st.slider("Number of Patients", 3, 20, 6)
    seed = st.number_input("Random Seed", value=42, step=1)
    high_contention = st.checkbox("High Contention (target Slot1)", value=True)
    run_btn = st.button("Run Simulation", type="primary")

if run_btn:
    model = MedGuardModel(num_patients=int(num_patients), seed=int(seed), high_contention=high_contention)
    model.step()
    csv_path, json_path, summary = model.finalize()

    st.info(f"Reasoner Status: {model.reasoner_msg}")

    c1, c2, c3, c4, c5 = st.columns(5)
    c1.metric("Total Requests", summary["total_events"])
    c2.metric("Reserved Slots", summary["reserved"])
    c3.metric("Pharmacist Escalations", summary["escalated"])
    c4.metric("Cold-Chain Routes", summary["cold_chain"])
    c5.metric("Conflicts Prevented", summary["conflicts_prevented"])

    df = pd.DataFrame(model.telemetry.to_dicts())
    st.subheader("Dispatch & Escalation Trace")
    st.dataframe(df, use_container_width=True)

    st.subheader("RDF Slot States (After Run)")
    st.json(model.store.get_slot_states())

    st.success(f"Exported: {csv_path} and {json_path}")
else:
    st.write("Configure parameters on the left and click **Run Simulation**.")
