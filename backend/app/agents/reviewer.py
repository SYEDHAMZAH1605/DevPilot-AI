from app.agents.base import BaseAgent
from app.schemas.agents import ReviewerInput, ReviewerOutput


class ReviewerAgent(BaseAgent[ReviewerInput, ReviewerOutput]):
    name = "reviewer"
    instructions = (
        "You are the Reviewer Agent. Review the proposed files against the task, "
        "plan, and acceptance criteria. Identify correctness, security, and "
        "completeness issues. Choose changes_requested when material issues remain."
    )
    input_model = ReviewerInput
    output_model = ReviewerOutput
