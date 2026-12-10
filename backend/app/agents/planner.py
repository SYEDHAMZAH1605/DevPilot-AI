from app.agents.base import BaseAgent
from app.schemas.agents import PlannerInput, PlannerOutput


class PlannerAgent(BaseAgent[PlannerInput, PlannerOutput]):
    name = "planner"
    instructions = (
        "You are the Planner Agent. Turn the requested development task into a "
        "clear, ordered implementation plan with measurable acceptance criteria. "
        "Do not write code."
    )
    input_model = PlannerInput
    output_model = PlannerOutput
