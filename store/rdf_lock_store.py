"""Thread-safe RDF graph store with atomic check-and-set refill slot locking."""
import threading
from pathlib import Path
from typing import List, Dict
from rdflib import Graph, Namespace, Literal
from rdflib.namespace import XSD

NS = Namespace("http://example.org/medguard.owl#")

class RDFLockStore:
    def __init__(self, owl_path: str = "ontology/medguard.owl", snapshot_dir: str = "outputs"):
        self.lock = threading.Lock()
        self.owl_path = Path(owl_path)
        self.snapshot_dir = Path(snapshot_dir)
        self.snapshot_dir.mkdir(parents=True, exist_ok=True)
        self.graph = Graph()
        self.graph.parse(str(self.owl_path), format="xml")
        self.save_snapshot("before_run.ttl")

    def get_slot_states(self) -> Dict[str, bool]:
        states = {}
        for i in range(1, 4):
            slot_name = f"Slot{i}"
            slot_uri = NS[slot_name]
            vals = list(self.graph.objects(slot_uri, NS.isAvailable))
            states[slot_name] = bool(vals and vals[0].toPython())
        return states

    def try_reserve_slot(self, slot_name: str, agent_id: str) -> bool:
        with self.lock:
            slot_uri = NS[slot_name]
            vals = list(self.graph.objects(slot_uri, NS.isAvailable))
            available = bool(vals and vals[0].toPython())
            if not available:
                return False
            self.graph.set((slot_uri, NS.isAvailable, Literal(False, datatype=XSD.boolean)))
            return True

    def release_all_slots(self):
        with self.lock:
            for i in range(1, 4):
                slot_uri = NS[f"Slot{i}"]
                self.graph.set((slot_uri, NS.isAvailable, Literal(True, datatype=XSD.boolean)))

    def available_slots(self) -> List[str]:
        return [k for k, v in self.get_slot_states().items() if v]

    def save_snapshot(self, filename: str) -> Path:
        out = self.snapshot_dir / filename
        self.graph.serialize(destination=str(out), format="turtle")
        return out
