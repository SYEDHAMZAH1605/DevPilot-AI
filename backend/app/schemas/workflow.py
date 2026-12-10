from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, ConfigDict, Field, field_validator

from app.schemas.agents import CoderOutput, PlannerOutput, ReviewerOutput

WorkflowStatus = Literal[
    "pending",
    "running",
    "awaiting_approval",
    "completed",
    "changes_requested",
    "rejected",
    "failed",
]
AgentStatus = Literal["pending", "running", "completed", "failed"]


class WorkflowCreate(BaseModel):
    project_id: str = Field(min_length=1, max_length=36)
    task: str = Field(min_length=1, max_length=20_000)
    model: str | None = Field(default=None, min_length=1, max_length=128)

    @field_validator("task")
    @classmethod
    def task_must_not_be_blank(cls, value: str) -> str:
        value = value.strip()
        if not value:
            raise ValueError("Task cannot be blank.")
        return value

    @field_validator("model")
    @classmethod
    def model_must_not_be_blank(cls, value: str | None) -> str | None:
        if value is None:
            return None
        value = value.strip()
        if not value:
            raise ValueError("Model cannot be blank.")
        return value


class AgentExecutionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    agent_name: str
    status: AgentStatus
    attempt_count: int
    output: dict[str, Any] | None
    error: str | None
    started_at: datetime | None
    completed_at: datetime | None


class WorkflowAccepted(BaseModel):
    id: str
    status: WorkflowStatus


class WorkflowRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    project_id: str
    task: str
    model: str | None
    status: WorkflowStatus
    result: dict[str, Any] | None
    error: str | None
    created_at: datetime
    updated_at: datetime
    completed_at: datetime | None
    agents: list[AgentExecutionRead]


class WorkflowEventRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    event_type: str
    agent_name: str | None
    status: WorkflowStatus | AgentStatus
    message: str
    payload: dict[str, Any] | None
    created_at: datetime


class WorkflowApprovalRequest(BaseModel):
    approved: bool


class WorkflowApprovalResponse(BaseModel):
    id: str
    status: WorkflowStatus
    files_written: list[str] = Field(default_factory=list)


class WorkflowResult(BaseModel):
    plan: PlannerOutput
    code: CoderOutput
    review: ReviewerOutput
