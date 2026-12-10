import json
import logging
from typing import Callable, Generic, TypeVar

from pydantic import BaseModel, ValidationError

from app.providers.base import LLMMessage, LLMProvider, ProviderRequestError

logger = logging.getLogger(__name__)
InputModel = TypeVar("InputModel", bound=BaseModel)
OutputModel = TypeVar("OutputModel", bound=BaseModel)
MAX_AGENT_ATTEMPTS = 2
AttemptCallback = Callable[[int, str, str], None]


class AgentExecutionError(RuntimeError):
    def __init__(self, agent_name: str, attempts: int) -> None:
        self.agent_name = agent_name
        self.attempts = attempts
        super().__init__(f"{agent_name} failed after {attempts} attempts.")


class BaseAgent(Generic[InputModel, OutputModel]):
    name: str
    instructions: str
    input_model: type[InputModel]
    output_model: type[OutputModel]
    max_attempts = MAX_AGENT_ATTEMPTS

    async def execute(
        self,
        provider: LLMProvider,
        data: InputModel,
        *,
        model: str,
        on_attempt: AttemptCallback,
    ) -> tuple[OutputModel, int]:
        prompt = (
            "Return only a JSON object matching the supplied output schema. "
            "Do not wrap the JSON in Markdown.\n"
            f"Input JSON:\n{data.model_dump_json()}\n"
            f"Output JSON schema:\n{json.dumps(self.output_model.model_json_schema())}"
        )
        for attempt in range(1, self.max_attempts + 1):
            on_attempt(attempt, "running", f"{self.name} attempt {attempt} of {self.max_attempts}.")
            try:
                raw_output = await provider.generate_response(
                    [
                        LLMMessage(role="system", content=self.instructions),
                        LLMMessage(role="user", content=prompt),
                    ],
                    model=model,
                )
                output = self.output_model.model_validate_json(raw_output)
            except (ProviderRequestError, ValidationError) as exc:
                logger.warning(
                    "%s attempt %s failed (%s).",
                    self.name,
                    attempt,
                    type(exc).__name__,
                )
                exhausted = attempt == self.max_attempts
                on_attempt(
                    attempt,
                    "failed" if exhausted else "running",
                    f"{self.name} attempt failed; "
                    + ("retry limit reached." if exhausted else "retrying."),
                )
                if exhausted:
                    raise AgentExecutionError(self.name, attempt) from exc
                continue

            on_attempt(attempt, "completed", f"{self.name} completed.")
            return output, attempt

        raise AgentExecutionError(self.name, self.max_attempts)
