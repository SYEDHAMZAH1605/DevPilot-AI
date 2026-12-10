from pathlib import PurePosixPath
from typing import Literal

from pydantic import BaseModel, Field, field_validator


class PlannerInput(BaseModel):
    task: str = Field(min_length=1, max_length=20_000)


class PlanStep(BaseModel):
    title: str = Field(min_length=1, max_length=160)
    description: str = Field(min_length=1, max_length=2_000)


class PlannerOutput(BaseModel):
    summary: str = Field(min_length=1, max_length=2_000)
    steps: list[PlanStep] = Field(min_length=1, max_length=30)
    acceptance_criteria: list[str] = Field(min_length=1, max_length=30)


class CoderInput(BaseModel):
    task: str = Field(min_length=1, max_length=20_000)
    plan: PlannerOutput


class GeneratedFile(BaseModel):
    path: str = Field(min_length=1, max_length=500)
    content: str = Field(max_length=100_000)

    @field_validator("path")
    @classmethod
    def require_safe_relative_path(cls, value: str) -> str:
        value = value.strip()
        path = PurePosixPath(value)
        if (
            not value
            or "\\" in value
            or ":" in value
            or path.is_absolute()
            or any(part in {"", ".", ".."} for part in value.split("/"))
        ):
            raise ValueError("Generated file paths must be safe, relative paths.")
        return value


class CoderOutput(BaseModel):
    summary: str = Field(min_length=1, max_length=2_000)
    files: list[GeneratedFile] = Field(min_length=1, max_length=50)


class ReviewerInput(BaseModel):
    task: str = Field(min_length=1, max_length=20_000)
    plan: PlannerOutput
    files: list[GeneratedFile] = Field(min_length=1, max_length=50)


class ReviewerOutput(BaseModel):
    verdict: Literal["approved", "changes_requested"]
    summary: str = Field(min_length=1, max_length=2_000)
    findings: list[str] = Field(default_factory=list, max_length=50)
