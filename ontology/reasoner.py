"""OWL/SWRL ontology builder and reasoner wrapper with deterministic Python fallback."""
from pathlib import Path
from typing import Dict, Any, Tuple
from owlready2 import World, Thing, ObjectProperty, DataProperty, Imp, sync_reasoner_pellet

class MedGuardOntology:
    def __init__(self, owl_path: str = "ontology/medguard.owl"):
        self.owl_path = Path(owl_path)
        self.world = World()
        self.onto = self.world.get_ontology("http://example.org/medguard.owl")
        self.pellet_available = False
        self.pellet_error = ""
        self._build_schema()
        self._populate_individuals()
        self._define_rules()
        self.owl_path.parent.mkdir(parents=True, exist_ok=True)
        self.onto.save(file=str(self.owl_path), format="rdfxml")

    def _build_schema(self):
        with self.onto:
            class Medication(Thing): ...
            class ColdChainMedication(Medication): ...
            class StandardMedication(Medication): ...
            class HighRiskPair(Thing): ...
            class AgentRole(Thing): ...
            class Patient(AgentRole): ...
            class Dispatcher(AgentRole): ...
            class Pharmacist(AgentRole): ...
            class ReminderBot(AgentRole): ...
            class ColdChainCourier(AgentRole): ...
            class RefillSlot(Thing): ...
            class AlertMessage(Thing): ...

            class hasInteractionWith(ObjectProperty):
                domain = [Medication]
                range = [Medication]
            class aboutMedication(ObjectProperty):
                domain = [AlertMessage]
                range = [Medication]
            class assignedTo(ObjectProperty):
                domain = [AlertMessage]
                range = [AgentRole]
            class requiresColdChain(DataProperty):
                domain = [Medication]
                range = [bool]
            class isHighRisk(DataProperty):
                domain = [Medication]
                range = [bool]
            class isAvailable(DataProperty):
                domain = [RefillSlot]
                range = [bool]

    def _populate_individuals(self):
        with self.onto:
            warfarin = self.onto.StandardMedication("Warfarin", requiresColdChain=[False], isHighRisk=[True])
            ibuprofen = self.onto.StandardMedication("Ibuprofen", requiresColdChain=[False], isHighRisk=[True])
            insulin = self.onto.ColdChainMedication("Insulin", requiresColdChain=[True], isHighRisk=[False])
            metformin = self.onto.StandardMedication("Metformin", requiresColdChain=[False], isHighRisk=[False])
            warfarin.hasInteractionWith = [ibuprofen]
            ibuprofen.hasInteractionWith = [warfarin]

            self.onto.Pharmacist("pharmacist_1")
            self.onto.ColdChainCourier("cold_courier_1")
            self.onto.ReminderBot("reminder_bot_1")
            self.onto.Dispatcher("dispatcher_1")

            for i in range(1, 4):
                self.onto.RefillSlot(f"Slot{i}", isAvailable=[True])

    def _define_rules(self):
        with self.onto:
            r_interaction = Imp()
            r_interaction.set_as_rule(
                "AlertMessage(?m) ^ aboutMedication(?m, ?d) ^ isHighRisk(?d, true) -> assignedTo(?m, pharmacist_1)"
            )
            r_cold = Imp()
            r_cold.set_as_rule(
                "AlertMessage(?m) ^ aboutMedication(?m, ?d) ^ ColdChainMedication(?d) -> assignedTo(?m, cold_courier_1)"
            )

    def try_reason(self) -> Tuple[bool, str]:
        try:
            sync_reasoner_pellet(self.world, infer_property_values=True, debug=0)
            self.pellet_available = True
            self.pellet_error = ""
            return True, "Pellet reasoner ran successfully."
        except Exception as exc:
            self.pellet_available = False
            self.pellet_error = str(exc).splitlines()[0]
            return False, f"Pellet unavailable (using deterministic fallback): {self.pellet_error}"

    def classify_and_route(self, med_name: str, co_med_name: str = "") -> Dict[str, Any]:
        med = getattr(self.onto, med_name, None)
        if med is None:
            return {"route": "reminder_bot_1", "reason": "Unknown medication default", "engine": "fallback", "severity": "LOW"}

        # Check explicit OWL interaction pair
        interaction = False
        if co_med_name:
            co_med = getattr(self.onto, co_med_name, None)
            if co_med and co_med in getattr(med, "hasInteractionWith", []):
                interaction = True

        is_cold = bool(getattr(med, "requiresColdChain", [False])[0]) or (self.onto.ColdChainMedication in med.is_a)
        is_risk = bool(getattr(med, "isHighRisk", [False])[0]) or interaction

        engine = "pellet" if self.pellet_available else "deterministic_fallback"
        if interaction or is_risk:
            return {
                "route": "pharmacist_1",
                "reason": f"High-risk interaction ({med_name} + {co_med_name})" if interaction else f"High-risk medication ({med_name})",
                "engine": engine,
                "severity": "CRITICAL",
            }
        if is_cold:
            return {
                "route": "cold_courier_1",
                "reason": f"Cold-chain storage required ({med_name})",
                "engine": engine,
                "severity": "HIGH",
            }
        return {
            "route": "reminder_bot_1",
            "reason": f"Standard adherence reminder ({med_name})",
            "engine": engine,
            "severity": "LOW",
        }
