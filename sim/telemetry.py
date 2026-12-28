"""Structured telemetry logger for MedGuard MAS."""
import csv
import json
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import List

@dataclass
class TelemetryEvent:
    step: int
    patient_id: str
    medication: str
    co_medication: str
    severity: str
    routed_to: str
    slot: str
    status: str
    engine: str
    reason: str

class TelemetryLogger:
    def __init__(self, out_dir: str = "outputs"):
        self.out_dir = Path(out_dir)
        self.out_dir.mkdir(parents=True, exist_ok=True)
        self.events: List[TelemetryEvent] = []

    def log(self, event: TelemetryEvent):
        self.events.append(event)

    def to_dicts(self):
        return [asdict(e) for e in self.events]

    def export(self):
        csv_path = self.out_dir / "events.csv"
        json_path = self.out_dir / "summary.json"
        if self.events:
            with open(csv_path, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=list(asdict(self.events[0]).keys()))
                writer.writeheader()
                writer.writerows(self.to_dicts())
        summary = {
            "total_events": len(self.events),
            "reserved": sum(1 for e in self.events if e.status == "RESERVED"),
            "escalated": sum(1 for e in self.events if e.routed_to == "pharmacist_1"),
            "cold_chain": sum(1 for e in self.events if e.routed_to == "cold_courier_1"),
            "conflicts_prevented": sum(1 for e in self.events if e.status == "CONFLICT_PREVENTED"),
        }
        with open(json_path, "w", encoding="utf-8") as f:
            json.dump(summary, f, indent=2)
        return csv_path, json_path, summary
