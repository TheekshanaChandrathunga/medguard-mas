# MedGuard MAS

Multi-agent medication adherence and clinical alert simulator built with Mesa 3.x, Owlready2/SWRL, `rdflib`, and Streamlit.

## Architecture
- `ontology/reasoner.py` — Builds `medguard.owl`, defines SWRL rules, runs Pellet with deterministic Python fallback.
- `store/rdf_lock_store.py` — Loads RDF state with `rdflib`, enforces atomic slot locking, writes before/after Turtle snapshots.
- `sim/` — Mesa 3.x `MedGuardModel`, `PatientAgent`, and CSV/JSON telemetry export.
- `ui/app.py` — Streamlit dashboard for contention testing, trace inspection, and slot states.
- `demo/run_demo.py` — Headless CLI runner for reproducible logs and snapshots.
- `baselines/` — Reference notes and scripts for L4, L5, and P3 practicals.

## Windows Setup
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
python demo\run_demo.py
streamlit run ui\app.py
