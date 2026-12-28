"""Mesa 3.x agents for MedGuard MAS."""
from mesa import Agent

class PatientAgent(Agent):
    def __init__(self, model, pid: str, med: str, co_med: str = "", target_slot: str = "Slot1"):
        super().__init__(model)
        self.pid = pid
        self.med = med
        self.co_med = co_med
        self.target_slot = target_slot
        self.done = False

    def step(self):
        if self.done:
            return
        self.model.submit_request(self.pid, self.med, self.co_med, self.target_slot)
        self.done = True
