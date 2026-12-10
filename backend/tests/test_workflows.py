import json
import tempfile
import unittest
from pathlib import Path
from typing import Sequence

from sqlalchemy import create_engine, select
from sqlalchemy.orm import sessionmaker

from app import models
from app.db.base import Base
from app.models import AgentExecution, Project, WorkflowEvent, WorkflowRun
from app.providers.base import LLMMessage, LLMProvider, ProviderRequestError
from app.schemas.agents import CoderOutput
from app.services.workflows import WorkflowOrchestrator, WorkflowApprovalError, approve_workflow

PLAN = {
    "summary": "Add the requested feature.",
    "steps": [{"title": "Implement feature", "description": "Create the feature file."}],
    "acceptance_criteria": ["The feature file is present."],
}
CODE = {
    "summary": "Created a feature module.",
    "files": [{"path": "src/feature.py", "content": "def feature():\n    return True\n"}],
}
REVIEW = {"verdict": "approved", "summary": "The proposed change meets the plan.", "findings": []}


class MockProvider(LLMProvider):
    def __init__(self, responses: list[str | Exception]) -> None:
        self.responses = responses
        self.calls: list[tuple[Sequence[LLMMessage], str]] = []
        self.closed = False

    async def generate_response(self, messages: Sequence[LLMMessage], *, model: str) -> str:
        self.calls.append((messages, model))
        response = self.responses.pop(0)
        if isinstance(response, Exception):
            raise response
        return response

    async def aclose(self) -> None:
        self.closed = True


class WorkflowTests(unittest.IsolatedAsyncioTestCase):
    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        self.root = Path(self.temp_dir.name)
        self.engine = create_engine(f"sqlite:///{self.root / 'test.db'}")
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        Base.metadata.create_all(self.engine)
        with self.session_factory() as session:
            project = Project(name="Workflow test")
            session.add(project)
            session.flush()
            workflow = WorkflowRun(
                project_id=project.id,
                task="Create a small feature.",
                model="mock-model",
                status="pending",
            )
            session.add(workflow)
            session.commit()
            self.project_id = project.id
            self.workflow_id = workflow.id
        self.workspace = self.root / "workspace"

    def tearDown(self) -> None:
        self.engine.dispose()
        self.temp_dir.cleanup()

    @staticmethod
    def responses() -> list[str]:
        return [json.dumps(PLAN), json.dumps(CODE), json.dumps(REVIEW)]

    async def test_runs_agents_sequentially_and_waits_for_approval(self) -> None:
        provider = MockProvider(self.responses())
        orchestrator = WorkflowOrchestrator(
            session_factory=self.session_factory,
            provider_factory=lambda: provider,
        )

        await orchestrator.execute(self.workflow_id)

        with self.session_factory() as session:
            workflow = session.get(WorkflowRun, self.workflow_id)
            agents = session.scalars(
                select(AgentExecution)
                .where(AgentExecution.workflow_id == self.workflow_id)
                .order_by(AgentExecution.id)
            ).all()
            events = session.scalars(
                select(WorkflowEvent)
                .where(WorkflowEvent.workflow_id == self.workflow_id)
                .order_by(WorkflowEvent.id)
            ).all()
            self.assertEqual(workflow.status, "awaiting_approval")
            self.assertEqual(
                [agent.agent_name for agent in agents],
                ["planner", "coder", "reviewer"],
            )
            self.assertTrue(all(agent.status == "completed" for agent in agents))
            self.assertEqual(workflow.result["review"]["verdict"], "approved")
            self.assertEqual(events[-1].event_type, "workflow_awaiting_approval")
            self.assertEqual(
                [call[1] for call in provider.calls],
                ["mock-model", "mock-model", "mock-model"],
            )
        self.assertFalse((self.workspace / self.project_id / "src" / "feature.py").exists())
        self.assertTrue(provider.closed)

    async def test_retries_invalid_structured_output_with_a_fixed_limit(self) -> None:
        provider = MockProvider(["not-json", *self.responses()])
        orchestrator = WorkflowOrchestrator(
            session_factory=self.session_factory,
            provider_factory=lambda: provider,
        )

        await orchestrator.execute(self.workflow_id)

        with self.session_factory() as session:
            planner = session.scalar(
                select(AgentExecution).where(
                    AgentExecution.workflow_id == self.workflow_id,
                    AgentExecution.agent_name == "planner",
                )
            )
            self.assertEqual(planner.status, "completed")
            self.assertEqual(planner.attempt_count, 2)
            retry_events = session.scalars(
                select(WorkflowEvent).where(
                    WorkflowEvent.workflow_id == self.workflow_id,
                    WorkflowEvent.event_type == "agent_attempt",
                )
            ).all()
            self.assertTrue(any("retrying" in event.message for event in retry_events))

    async def test_exhausted_model_failures_mark_workflow_failed(self) -> None:
        provider = MockProvider(
            [
                ProviderRequestError("provider unavailable"),
                ProviderRequestError("provider unavailable"),
            ]
        )
        orchestrator = WorkflowOrchestrator(
            session_factory=self.session_factory,
            provider_factory=lambda: provider,
        )

        await orchestrator.execute(self.workflow_id)

        with self.session_factory() as session:
            workflow = session.get(WorkflowRun, self.workflow_id)
            planner = session.scalar(
                select(AgentExecution).where(
                    AgentExecution.workflow_id == self.workflow_id,
                    AgentExecution.agent_name == "planner",
                )
            )
            self.assertEqual(workflow.status, "failed")
            self.assertEqual(planner.status, "failed")
            self.assertEqual(planner.attempt_count, 2)
            self.assertEqual(
                session.scalar(
                    select(AgentExecution).where(
                        AgentExecution.workflow_id == self.workflow_id,
                        AgentExecution.agent_name == "coder",
                    )
                ),
                None,
            )
            self.assertFalse((self.workspace / self.project_id).exists())

    async def test_reviewer_changes_request_stops_before_approval(self) -> None:
        review_with_changes = {
            "verdict": "changes_requested",
            "summary": "One issue remains.",
            "findings": ["Add error handling."],
        }
        provider = MockProvider([json.dumps(PLAN), json.dumps(CODE), json.dumps(review_with_changes)])
        orchestrator = WorkflowOrchestrator(
            session_factory=self.session_factory,
            provider_factory=lambda: provider,
        )

        await orchestrator.execute(self.workflow_id)

        with self.session_factory() as session:
            workflow = session.get(WorkflowRun, self.workflow_id)
            self.assertEqual(workflow.status, "changes_requested")
        self.assertFalse((self.workspace / self.project_id).exists())

    async def test_approval_is_the_only_path_that_writes_files(self) -> None:
        provider = MockProvider(self.responses())
        orchestrator = WorkflowOrchestrator(
            session_factory=self.session_factory,
            provider_factory=lambda: provider,
        )
        await orchestrator.execute(self.workflow_id)
        destination = self.workspace / self.project_id / "src" / "feature.py"
        self.assertFalse(destination.exists())

        with self.session_factory() as session:
            workflow = session.get(WorkflowRun, self.workflow_id)
            written = approve_workflow(
                session,
                workflow,
                approved=True,
                workspace_root=str(self.workspace),
            )
            self.assertEqual(written, ["src/feature.py"])
            self.assertEqual(workflow.status, "completed")
        self.assertEqual(destination.read_text(encoding="utf-8"), CODE["files"][0]["content"])

    async def test_rejection_does_not_write_files(self) -> None:
        provider = MockProvider(self.responses())
        orchestrator = WorkflowOrchestrator(
            session_factory=self.session_factory,
            provider_factory=lambda: provider,
        )
        await orchestrator.execute(self.workflow_id)

        with self.session_factory() as session:
            workflow = session.get(WorkflowRun, self.workflow_id)
            files_written = approve_workflow(
                session,
                workflow,
                approved=False,
                workspace_root=str(self.workspace),
            )
            self.assertEqual(files_written, [])
            self.assertEqual(workflow.status, "rejected")
        self.assertFalse((self.workspace / self.project_id).exists())

    async def test_approval_never_overwrites_existing_files(self) -> None:
        provider = MockProvider(self.responses())
        orchestrator = WorkflowOrchestrator(
            session_factory=self.session_factory,
            provider_factory=lambda: provider,
        )
        await orchestrator.execute(self.workflow_id)
        destination = self.workspace / self.project_id / "src" / "feature.py"
        destination.parent.mkdir(parents=True)
        destination.write_text("keep this file", encoding="utf-8")

        with self.session_factory() as session:
            workflow = session.get(WorkflowRun, self.workflow_id)
            with self.assertRaises(WorkflowApprovalError) as raised:
                approve_workflow(
                    session,
                    workflow,
                    approved=True,
                    workspace_root=str(self.workspace),
                )
        self.assertEqual(raised.exception.status_code, 409)
        self.assertEqual(destination.read_text(encoding="utf-8"), "keep this file")

    def test_generated_file_schema_rejects_traversal_paths(self) -> None:
        with self.assertRaises(ValueError):
            CoderOutput.model_validate(
                {
                    "summary": "Invalid path test",
                    "files": [{"path": "../outside.py", "content": "unsafe"}],
                }
            )


if __name__ == "__main__":
    unittest.main()
