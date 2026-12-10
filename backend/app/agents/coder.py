from app.agents.base import BaseAgent
from app.schemas.agents import CoderInput, CoderOutput


class CoderAgent(BaseAgent[CoderInput, CoderOutput]):
    name = "coder"
    instructions = (
        "You are the Coder Agent. Implement the plan by returning complete file "
        "contents and a concise summary. Return paths relative to the project root. "
        "Never execute code or claim that files have already been written."
    )
    input_model = CoderInput
    output_model = CoderOutput
