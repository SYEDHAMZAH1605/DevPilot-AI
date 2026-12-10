from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Literal, Sequence


@dataclass(frozen=True)
class LLMMessage:
    role: Literal["system", "user", "assistant"]
    content: str


class LLMProvider(ABC):
    @abstractmethod
    async def generate_response(self, messages: Sequence[LLMMessage], *, model: str) -> str:
        raise NotImplementedError

    async def aclose(self) -> None:
        return None


class ProviderNotConfiguredError(RuntimeError):
    pass


class ProviderRequestError(RuntimeError):
    pass
