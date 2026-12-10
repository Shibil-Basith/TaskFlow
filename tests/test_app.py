import pytest
from app import create_app, db

@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DATABASE_URL", f"sqlite:///{tmp_path / 'test.db'}")
    application = create_app()
    application.config.update(TESTING=True)
    with application.test_client() as test_client:
        yield test_client
    with application.app_context():
        db.drop_all()

def test_health(client):
    response = client.get("/healthz")
    assert response.status_code == 200
    assert response.json["status"] == "ok"

def test_task_crud(client):
    created = client.post("/tasks", json={"title": "Finish project"})
    assert created.status_code == 201
    task_id = created.json["id"]
    assert len(client.get("/tasks").json) == 1
    updated = client.patch(f"/tasks/{task_id}", json={"completed": True})
    assert updated.json["completed"] is True
    assert client.delete(f"/tasks/{task_id}").status_code == 204
