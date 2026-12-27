"""Regression tests for authentication, CSRF, CRUD, and ownership boundaries."""
from app import User, db
from werkzeug.security import generate_password_hash


def test_health_endpoint_returns_ok_and_security_headers(client):
    response = client.get("/health")

    assert response.status_code == 200
    assert response.get_json() == {"status": "ok"}
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"


def test_private_api_rejects_anonymous_requests(client):
    with client.session_transaction() as session:
        session.clear()

    response = client.get("/api/assignments")

    assert response.status_code == 401


def test_state_changing_api_requires_csrf_token(client):
    response = client.post(
        "/api/assignments",
        json={
            "title": "Operating Systems",
            "subject": "Computer Science",
            "due_date": "2027-01-15",
            "status": "Pending",
        },
    )

    assert response.status_code == 400
    assert response.get_json()["error"] == "CSRF validation failed."


def test_assignment_create_read_update_delete(client, csrf_headers):
    payload = {
        "title": "Prepare Python portfolio",
        "description": "Document the project",
        "subject": "Programming",
        "due_date": "2027-01-15",
        "status": "Pending",
    }

    created = client.post("/api/assignments", json=payload, headers=csrf_headers)
    assert created.status_code == 201
    assignment_id = created.get_json()["id"]

    listed = client.get("/api/assignments")
    assert listed.status_code == 200
    assert listed.get_json()["assignments"][0]["title"] == payload["title"]

    changed = {**payload, "title": "Updated Python portfolio", "status": "Completed"}
    updated = client.put(
        f"/api/assignments/{assignment_id}", json=changed, headers=csrf_headers
    )
    assert updated.status_code == 200
    assert updated.get_json()["title"] == changed["title"]

    deleted = client.delete(
        f"/api/assignments/{assignment_id}", headers=csrf_headers
    )
    assert deleted.status_code == 200
    assert client.get("/api/assignments").get_json()["assignments"] == []


def test_notes_and_tasks_can_be_created_and_task_completion_toggled(client, csrf_headers):
    note = client.post(
        "/api/notes",
        json={"title": "SQL joins", "subject": "Database", "content": "Practice joins"},
        headers=csrf_headers,
    )
    assert note.status_code == 201
    assert client.get("/api/notes").get_json()["notes"][0]["title"] == "SQL joins"

    task = client.post(
        "/api/tasks",
        json={
            "title": "Revise Flask",
            "description": "Review routes and sessions",
            "due_date": "2027-01-20",
        },
        headers=csrf_headers,
    )
    assert task.status_code == 201
    task_id = task.get_json()["id"]
    assert task.get_json()["completed"] is False

    toggled = client.post(f"/api/tasks/{task_id}/toggle", headers=csrf_headers)
    assert toggled.status_code == 200
    tasks = client.get("/api/tasks").get_json()["tasks"]
    assert tasks[0]["completed"] is True


def test_user_cannot_access_another_users_assignment(client, csrf_headers):
    with client.application.app_context():
        other_user = User(
            name="Other Student",
            email="other@example.test",
            password=generate_password_hash("another-password"),
        )
        db.session.add(other_user)
        db.session.commit()
        other_user_id = other_user.id

        # Create an assignment owned by the second account.
        from app import Assignment
        from datetime import date

        assignment = Assignment(
            title="Private assignment",
            description="Not yours",
            subject="Security",
            due_date=date(2027, 1, 15),
            status="Pending",
            user_id=other_user_id,
        )
        db.session.add(assignment)
        db.session.commit()
        assignment_id = assignment.id

    response = client.put(
        f"/api/assignments/{assignment_id}",
        json={
            "title": "Attempted edit",
            "description": "",
            "subject": "Security",
            "due_date": "2027-01-15",
            "status": "Pending",
        },
        headers=csrf_headers,
    )

    assert response.status_code == 404
