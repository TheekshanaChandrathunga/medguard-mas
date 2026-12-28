"""Mesa 3.x MedGuard simulation model."""
import random
from mesa import Model
from mesa.space import MultiGrid
from ontology.reasoner import MedGuardOntology
from store.rdf_lock_store import RDFLockStore
from sim.agents import PatientAgent
from sim.telemetry import TelemetryLogger, TelemetryEvent

SCENARIOS = [
    ("P01", "Warfarin", "Ibuprofen", "Slot1"),
    ("P02", "Insulin", "", "Slot1"),
    ("P03", "Insulin", "", "Slot2"),
    ("P04", "Metformin", "", "Slot3"),
    ("P05", "Warfarin", "Ibuprofen", "Slot2"),
    ("P06", "Metformin", "", "Slot1"),
]

class MedGuardModel(Model):
    def __init__(self, num_patients: int = 6, seed: int = 42, high_contention: bool = True):
        super().__init__(seed=seed)
        self.grid = MultiGrid(5, 5, torus=False)
        self.onto = MedGuardOntology()
        self.pellet_ok, self.reasoner_msg = self.onto.try_reason()
        self.store = RDFLockStore()
        self.telemetry = TelemetryLogger()
        self.high_contention = high_contention
        self.rng = random.Random(seed)

        for i in range(num_patients):
            if i < len(SCENARIOS):
                pid, med, co_med, slot = SCENARIOS[i]
            else:
                pid = f"P{i+1:02d}"
                med, co_med = self.rng.choice([
                    ("Warfarin", "Ibuprofen"),
                    ("Insulin", ""),
                    ("Metformin", ""),
                ])
                slot = "Slot1" if high_contention else self.rng.choice(["Slot1", "Slot2", "Slot3"])
            if high_contention and i >= 2:
                slot = "Slot1"
            a = PatientAgent(self, pid, med, co_med, slot)
            self.grid.place_agent(a, (self.rng.randrange(5), self.rng.randrange(5)))

    def submit_request(self, pid: str, med: str, co_med: str, slot: str):
        decision = self.onto.classify_and_route(med, co_med)
        reserved = self.store.try_reserve_slot(slot, pid)
        status = "RESERVED" if reserved else "CONFLICT_PREVENTED"
        self.telemetry.log(
            TelemetryEvent(
                step=self.steps,
                patient_id=pid,
                medication=med,
                co_medication=co_med or "-",
                severity=decision["severity"],
                routed_to=decision["route"],
                slot=slot,
                status=status,
                engine=decision["engine"],
                reason=decision["reason"],
            )
        )

    def step(self):
        self.agents.shuffle_do("step")

    def finalize(self):
        self.store.save_snapshot("after_run.ttl")
        return self.telemetry.export()
