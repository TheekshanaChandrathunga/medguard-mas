"""Headless CLI demo for generating CSV, JSON, and RDF snapshots."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from sim.model import MedGuardModel

def main():
    model = MedGuardModel(num_patients=6, seed=42, high_contention=True)
    print(f"[Reasoner] {model.reasoner_msg}")
    model.step()
    csv_path, json_path, summary = model.finalize()
    print("\n=== Summary ===")
    print(summary)
    print("\n=== Events ===")
    for e in model.telemetry.events:
        print(f"Step {e.step} | {e.patient_id} | {e.medication} + {e.co_medication} -> {e.routed_to} ({e.severity}) | {e.slot}: {e.status}")
    print(f"\nSaved: {csv_path}, {json_path}, outputs/before_run.ttl, outputs/after_run.ttl")

if __name__ == "__main__":
    main()
