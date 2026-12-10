import logging
from collections.abc import Callable
from datetime import datetime, timezone
from pathlib import Path, PurePosixPath
from typing import Any, TypeVar

from sqlalchemy import select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.agents import CoderAgent, PlannerAgent, ReviewerAgent
from app.agents.base import AgentExecutionError, BaseAgent
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models import AgentExecution, WorkflowEvent, WorkflowRun
from app.providers.base import LLMProvider, ProviderNotConfiguredError, ProviderRequestError
from app.providers.factory import create_llm_provider
from app.schemas.agents import (
    CoderInput,
    CoderOutput,
    GeneratedFile,
    PlannerInput,
    PlannerOutput,
    ReviewerInput,
    ReviewerOutput,
)

logger = logging.getLogger(__name__)
TERMINAL_WORKFLOW_STATUSES = {"completed", "changes_requested", "rejected", "failed"}
InputType = TypeVar("InputType")
OutputType = TypeVar("OutputType")


class WorkflowApprovalError(RuntimeError):
    def __init__(self, status_code: int, detail: str) -> None:
        self.status_code = status_code
        self.detail = detail
        super().__init__(detail)


def publish_event(
    session: Session,
    workflow: WorkflowRun,
    *,
    event_type: str,
    status: str,
    message: str,
    agent_name: str | None = None,
    payload: dict[str, Any] | None = None,
) -> None:
    session.add(
        WorkflowEvent(
            workflow_id=workflow.id,
            event_type=event_type,
            agent_name=agent_name,
            status=status,
            message=message[:240],
            payload=payload,
        )
    )
    session.commit()


class WorkflowOrchestrator:
    def __init__(
        self,
        session_factory: Callable[[], Session] = SessionLocal,
        provider_factory: Callable[[], LLMProvider] = create_llm_provider,
    ) -> None:
        self._session_factory = session_factory
        self._provider_factory = provider_factory
        self._planner = PlannerAgent()
        self._coder = CoderAgent()
        self._reviewer = ReviewerAgent()

    async def execute(self, workflow_id: str) -> None:
        with self._session_factory() as session:
            workflow = session.get(WorkflowRun, workflow_id)
            if workflow is None or workflow.status != "pending":
                return

            workflow.status = "running"
            session.commit()
            publish_event(
                session,
                workflow,
                event_type="workflow_started",
                status="running",
                message="Workflow started.",
            )

            provider: LLMProvider | None = None
            try:
                provider = self._provider_factory()
                model = workflow.model or get_settings().gemini_model
                plan = await self._execute_agent(
                    session,
                    workflow,
                    provider,
                    self._planner,
                    PlannerInput(task=workflow.task),
                    model,
                )
                code = await self._execute_agent(
                    session,
                    workflow,
                    provider,
                    self._coder,
                    CoderInput(task=workflow.task, plan=plan),
                    model,
                )
                review = await self._execute_agent(
                    session,
                    workflow,
                    provider,
                    self._reviewer,
                    ReviewerInput(task=workflow.task, plan=plan, files=code.files),
                    model,
                )

                workflow.result = {
                    "plan": plan.model_dump(mode="json"),
                    "code": code.model_dump(mode="json"),
                    "review": review.model_dump(mode="json"),
                }
                if review.verdict == "approved":
                    workflow.status = "awaiting_approval"
                    event_type = "workflow_awaiting_approval"
                    message = "Review passed. Human approval is required before files are written."
                else:
                    workflow.status = "changes_requested"
                    workflow.completed_at = datetime.now(timezone.utc)
                    event_type = "workflow_changes_requested"
                    message = "Reviewer requested changes. No files have been written."
                session.commit()
                publish_event(
                    session,
                    workflow,
                    event_type=event_type,
                    status=workflow.status,
                    message=message,
                    payload={"file_count": len(code.files), "review_verdict": review.verdict},
                )
            except (ProviderNotConfiguredError, ProviderRequestError, AgentExecutionError) as exc:
                workflow.status = "failed"
                workflow.error = str(exc)
                workflow.completed_at = datetime.now(timezone.utc)
                session.commit()
                logger.warning("Workflow %s failed: %s", workflow.id, type(exc).__name__)
                publish_event(
                    session,
                    workflow,
                    event_type="workflow_failed",
                    status="failed",
                    message=str(exc),
                )
            finally:
                if provider is not None:
                    await provider.aclose()

    async def _execute_agent(
        self,
        session: Session,
        workflow: WorkflowRun,
        provider: LLMProvider,
        agent: BaseAgent[InputType, OutputType],
        agent_input: InputType,
        model: str,
    ) -> OutputType:
        now = datetime.now(timezone.utc)
        execution = AgentExecution(
            workflow_id=workflow.id,
            agent_name=agent.name,
            status="running",
            attempt_count=0,
            started_at=now,
        )
        session.add(execution)
        session.commit()
        publish_event(
            session,
            workflow,
            event_type="agent_started",
            agent_name=agent.name,
            status="running",
            message=f"{agent.name.title()} started.",
            payload={"max_attempts": agent.max_attempts},
        )

        def on_attempt(attempt: int, status: str, message: str) -> None:
            execution.attempt_count = attempt
            if status in {"completed", "failed"}:
                execution.status = status
            if status == "failed":
                execution.error = message
                execution.completed_at = datetime.now(timezone.utc)
            session.commit()
            publish_event(
                session,
                workflow,
                event_type="agent_attempt",
                agent_name=agent.name,
                status=status,
                message=message,
                payload={"attempt": attempt, "max_attempts": agent.max_attempts},
            )

        try:
            output, attempts = await agent.execute(
                provider,
                agent_input,
                model=model,
                on_attempt=on_attempt,
            )
        except AgentExecutionError as exc:
            execution.status = "failed"
            execution.attempt_count = exc.attempts
            execution.error = str(exc)
            execution.completed_at = datetime.now(timezone.utc)
            session.commit()
            raise

        execution.status = "completed"
        execution.attempt_count = attempts
        execution.output = output.model_dump(mode="json")
        execution.completed_at = datetime.now(timezone.utc)
        session.commit()
        publish_event(
            session,
            workflow,
            event_type="agent_completed",
            agent_name=agent.name,
            status="completed",
            message=f"{agent.name.title()} completed.",
            payload={"attempt": attempts},
        )
        return output


def approve_workflow(
    session: Session,
    workflow: WorkflowRun,
    *,
    approved: bool,
    workspace_root: str,
) -> list[str]:
    if workflow.status != "awaiting_approval":
        raise WorkflowApprovalError(409, "Workflow is not awaiting approval.")

    if not approved:
        workflow.status = "rejected"
        workflow.completed_at = datetime.now(timezone.utc)
        session.commit()
        publish_event(
            session,
            workflow,
            event_type="workflow_rejected",
            status="rejected",
            message="Generated files were rejected. No files were written.",
        )
        return []

    coder_execution = session.scalar(
        select(AgentExecution).where(
            AgentExecution.workflow_id == workflow.id,
            AgentExecution.agent_name == "coder",
            AgentExecution.status == "completed",
        )
    )
    if coder_execution is None or coder_execution.output is None:
        raise WorkflowApprovalError(409, "Workflow has no validated generated files to approve.")

    try:
        coder_output = CoderOutput.model_validate(coder_execution.output)
    except ValueError as exc:
        logger.error("Stored coder output for workflow %s failed validation.", workflow.id)
        raise WorkflowApprovalError(409, "Stored generated files failed validation.") from exc

    root = Path(workspace_root).expanduser().resolve()
    project_root = (root / workflow.project_id).resolve()
    if not project_root.is_relative_to(root):
        raise WorkflowApprovalError(400, "Project workspace path is invalid.")

    targets: list[tuple[Path, GeneratedFile]] = []
    seen_paths: set[str] = set()
    for generated_file in coder_output.files:
        relative_path = PurePosixPath(generated_file.path)
        normalized_path = relative_path.as_posix()
        if normalized_path in seen_paths:
            raise WorkflowApprovalError(422, "Generated files contain duplicate paths.")
        seen_paths.add(normalized_path)

        target = (project_root / Path(*relative_path.parts)).resolve()
        if not target.is_relative_to(project_root):
            raise WorkflowApprovalError(400, "Generated file path is outside the project workspace.")
        if target.exists():
            raise WorkflowApprovalError(
                409,
                f"File already exists: {normalized_path}. Existing files are never overwritten.",
            )
        targets.append((target, generated_file))

    written: list[Path] = []
    try:
        for target, generated_file in targets:
            target.parent.mkdir(parents=True, exist_ok=True)
            with target.open("x", encoding="utf-8", newline="") as output_file:
                written.append(target)
                output_file.write(generated_file.content)
    except OSError as exc:
        for target in reversed(written):
            try:
                target.unlink(missing_ok=True)
            except OSError:
                logger.exception("Could not roll back a partial workflow file write.")
        logger.error("File approval write failed for workflow %s (%s).", workflow.id, type(exc).__name__)
        raise WorkflowApprovalError(500, "Approved files could not be written.") from exc

    relative_paths = [generated_file.path for _, generated_file in targets]
    workflow.status = "completed"
    workflow.completed_at = datetime.now(timezone.utc)
    try:
        session.commit()
    except SQLAlchemyError as exc:
        session.rollback()
        for target in reversed(written):
            try:
                target.unlink(missing_ok=True)
            except OSError:
                logger.exception("Could not roll back an approved file after a database failure.")
        logger.error("Approval state could not be stored for workflow %s.", workflow.id)
        raise WorkflowApprovalError(500, "Approval could not be recorded.") from exc
    publish_event(
        session,
        workflow,
        event_type="workflow_approved",
        status="completed",
        message="Human approval received; generated files were written.",
        payload={"files_written": relative_paths},
    )
    return relative_paths
