import asyncio
import json
import logging
from collections.abc import AsyncIterator

from fastapi import APIRouter, BackgroundTasks, Depends, Header, HTTPException, Query, status
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps import get_db
from app.core.config import get_settings
from app.db.session import SessionLocal
from app.models import Project, WorkflowEvent, WorkflowRun
from app.schemas.workflow import (
    WorkflowAccepted,
    WorkflowApprovalRequest,
    WorkflowApprovalResponse,
    WorkflowEventRead,
    WorkflowCreate,
    WorkflowRead,
)
from app.services.workflows import (
    TERMINAL_WORKFLOW_STATUSES,
    WorkflowApprovalError,
    WorkflowOrchestrator,
    approve_workflow,
)

logger = logging.getLogger(__name__)
router = APIRouter(prefix="/workflows", tags=["workflows"])
orchestrator = WorkflowOrchestrator()


@router.post(
    "",
    response_model=WorkflowAccepted,
    status_code=status.HTTP_202_ACCEPTED,
    summary="Start a sequential agent workflow",
    description=(
        "Starts Planner, Coder, and Reviewer in sequence. Generated files remain "
        "stored as proposals until a human approves them."
    ),
)
def create_workflow(
    request: WorkflowCreate,
    background_tasks: BackgroundTasks,
    session: Session = Depends(get_db),
) -> WorkflowAccepted:
    project = session.get(Project, request.project_id)
    if project is None:
        raise HTTPException(status_code=404, detail="Project not found.")

    workflow = WorkflowRun(
        project_id=project.id,
        task=request.task.strip(),
        model=request.model.strip() if request.model else None,
        status="pending",
    )
    session.add(workflow)
    session.commit()
    session.refresh(workflow)
    background_tasks.add_task(orchestrator.execute, workflow.id)
    return WorkflowAccepted(id=workflow.id, status="pending")


@router.get(
    "/{workflow_id}",
    response_model=WorkflowRead,
    summary="Get workflow status and results",
)
def get_workflow(
    workflow_id: str,
    session: Session = Depends(get_db),
) -> WorkflowRead:
    workflow = session.scalar(
        select(WorkflowRun)
        .options(selectinload(WorkflowRun.agents))
        .where(WorkflowRun.id == workflow_id)
    )
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    return WorkflowRead.model_validate(workflow)


@router.get(
    "/{workflow_id}/events",
    response_class=StreamingResponse,
    summary="Stream workflow status updates",
    description="Streams persisted workflow and agent status events using Server-Sent Events.",
    responses={
        status.HTTP_200_OK: {
            "description": "Workflow status events.",
            "content": {"text/event-stream": {"schema": {"type": "string"}}},
        }
    },
)
def stream_workflow_events(
    workflow_id: str,
    after_id: int = Query(default=0, ge=0),
    last_event_id: str | None = Header(default=None, alias="Last-Event-ID"),
    session: Session = Depends(get_db),
) -> StreamingResponse:
    if session.get(WorkflowRun, workflow_id) is None:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    if last_event_id is not None:
        try:
            cursor = int(last_event_id)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail="Last-Event-ID must be an integer.") from exc
        if cursor < 0:
            raise HTTPException(status_code=400, detail="Last-Event-ID cannot be negative.")
    else:
        cursor = after_id

    async def event_stream() -> AsyncIterator[str]:
        current_cursor = cursor
        while True:
            with SessionLocal() as stream_session:
                events = stream_session.scalars(
                    select(WorkflowEvent)
                    .where(
                        WorkflowEvent.workflow_id == workflow_id,
                        WorkflowEvent.id > current_cursor,
                    )
                    .order_by(WorkflowEvent.id)
                ).all()
                workflow = stream_session.get(WorkflowRun, workflow_id)
                workflow_status = workflow.status if workflow is not None else "failed"

            for event in events:
                event_data = WorkflowEventRead.model_validate(event).model_dump(mode="json")
                yield (
                    f"id: {event.id}\n"
                    f"event: {event.event_type}\n"
                    f"data: {json.dumps(event_data, separators=(',', ':'))}\n\n"
                )
                current_cursor = event.id

            if workflow_status in TERMINAL_WORKFLOW_STATUSES and not events:
                break
            if not events:
                yield ": keep-alive\n\n"
            await asyncio.sleep(0.5)

    return StreamingResponse(
        event_stream(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )


@router.post(
    "/{workflow_id}/approval",
    response_model=WorkflowApprovalResponse,
    summary="Approve or reject generated files",
    description=(
        "Approving writes the validated proposed files into the project's isolated "
        "workspace folder. Existing files are never overwritten."
    ),
)
def decide_workflow_approval(
    workflow_id: str,
    request: WorkflowApprovalRequest,
    session: Session = Depends(get_db),
) -> WorkflowApprovalResponse:
    workflow = session.get(WorkflowRun, workflow_id)
    if workflow is None:
        raise HTTPException(status_code=404, detail="Workflow not found.")
    try:
        files_written = approve_workflow(
            session,
            workflow,
            approved=request.approved,
            workspace_root=get_settings().workspace_root,
        )
    except WorkflowApprovalError as exc:
        raise HTTPException(status_code=exc.status_code, detail=exc.detail) from exc
    return WorkflowApprovalResponse(
        id=workflow.id,
        status=workflow.status,
        files_written=files_written,
    )
