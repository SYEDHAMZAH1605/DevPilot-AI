import unittest

from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.deps import get_db
from app.db.base import Base
from app.db.session import engine as app_engine
from app.main import app
from app.models import Project, WorkflowEvent, WorkflowRun
from app.api.routes import workflows as workflow_routes


class WorkflowEventStreamTests(unittest.TestCase):
    @classmethod
    def tearDownClass(cls) -> None:
        app_engine.dispose()

    def setUp(self) -> None:
        self.engine = create_engine(
            "sqlite://",
            connect_args={"check_same_thread": False},
            poolclass=StaticPool,
        )
        self.session_factory = sessionmaker(bind=self.engine, expire_on_commit=False)
        Base.metadata.create_all(self.engine)
        with self.session_factory() as session:
            project = Project(name="SSE test")
            session.add(project)
            session.flush()
            workflow = WorkflowRun(
                project_id=project.id,
                task="Test status streaming.",
                status="completed",
            )
            session.add(workflow)
            session.flush()
            session.add(
                WorkflowEvent(
                    workflow_id=workflow.id,
                    event_type="workflow_completed",
                    status="completed",
                    message="Workflow completed.",
                )
            )
            session.commit()
            self.workflow_id = workflow.id

        def override_get_db():
            with self.session_factory() as session:
                yield session

        app.dependency_overrides[get_db] = override_get_db
        self.previous_session_local = workflow_routes.SessionLocal
        workflow_routes.SessionLocal = self.session_factory

    def tearDown(self) -> None:
        workflow_routes.SessionLocal = self.previous_session_local
        app.dependency_overrides.clear()
        self.engine.dispose()

    def test_sse_stream_replays_persisted_status_events(self) -> None:
        with TestClient(app) as client:
            response = client.get(f"/api/workflows/{self.workflow_id}/events")

        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.headers["content-type"].startswith("text/event-stream"))
        self.assertIn("event: workflow_completed", response.text)
        self.assertIn('"message":"Workflow completed."', response.text)
        self.assertIn("id: 1", response.text)

    def test_sse_stream_supports_last_event_id_replay(self) -> None:
        with self.session_factory() as session:
            session.add(
                WorkflowEvent(
                    workflow_id=self.workflow_id,
                    event_type="workflow_approved",
                    status="completed",
                    message="Approval recorded.",
                )
            )
            session.commit()

        with TestClient(app) as client:
            response = client.get(
                f"/api/workflows/{self.workflow_id}/events",
                headers={"Last-Event-ID": "1"},
            )

        self.assertEqual(response.status_code, 200)
        self.assertNotIn("workflow_completed", response.text)
        self.assertIn("event: workflow_approved", response.text)

    def test_sse_rejects_invalid_last_event_id(self) -> None:
        with TestClient(app) as client:
            response = client.get(
                f"/api/workflows/{self.workflow_id}/events",
                headers={"Last-Event-ID": "invalid"},
            )

        self.assertEqual(response.status_code, 400)


if __name__ == "__main__":
    unittest.main()
