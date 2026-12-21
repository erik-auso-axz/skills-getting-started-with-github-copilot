import copy

import pytest
from fastapi.testclient import TestClient

from src.app import activities, app


@pytest.fixture
def client():
    original_activities = copy.deepcopy(activities)
    with TestClient(app) as test_client:
        yield test_client
    activities.clear()
    activities.update(original_activities)


def test_root_redirects_to_static_index(client):
    # Arrange
    expected_location = "/static/index.html"

    # Act
    response = client.get("/", follow_redirects=False)

    # Assert
    assert response.status_code == 307
    assert response.headers["location"] == expected_location


def test_get_activities_returns_activity_details(client):
    # Arrange
    expected_activity = activities["Chess Club"]

    # Act
    response = client.get("/activities")

    # Assert
    assert response.status_code == 200
    assert response.json()["Chess Club"] == expected_activity


def test_signup_adds_student_to_activity(client):
    # Arrange
    activity_name = "Chess Club"
    email = "new.student@mergington.edu"

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup", params={"email": email}
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Signed up {email} for {activity_name}"
    }
    assert email in activities[activity_name]["participants"]


def test_signup_rejects_duplicate_student(client):
    # Arrange
    activity_name = "Chess Club"
    email = activities[activity_name]["participants"][0]
    original_participants = activities[activity_name]["participants"].copy()

    # Act
    response = client.post(
        f"/activities/{activity_name}/signup", params={"email": email}
    )

    # Assert
    assert response.status_code == 400
    assert response.json()["detail"] == "Student already signed up for this activity"
    assert activities[activity_name]["participants"] == original_participants


@pytest.mark.parametrize(
    ("activity_name", "email"),
    [
        ("Unknown Activity", "student@mergington.edu"),
        ("Chess Club", None),
    ],
)
def test_signup_rejects_unknown_activity_or_missing_email(client, activity_name, email):
    # Arrange
    params = {} if email is None else {"email": email}

    # Act
    response = client.post(f"/activities/{activity_name}/signup", params=params)

    # Assert
    expected_status = 422 if email is None else 404
    assert response.status_code == expected_status


def test_unregister_removes_student_from_only_selected_activity(client):
    # Arrange
    activity_name = "Chess Club"
    email = "student+chess@example.com"
    activities[activity_name]["participants"] = [email, "other@example.com", email]
    other_activity_participants = activities["Programming Class"]["participants"].copy()

    # Act
    response = client.delete(
        f"/activities/{activity_name}/signup", params={"email": email}
    )

    # Assert
    assert response.status_code == 200
    assert response.json() == {
        "message": f"Unregistered {email} from {activity_name}"
    }
    assert activities[activity_name]["participants"] == ["other@example.com"]
    assert (
        activities["Programming Class"]["participants"]
        == other_activity_participants
    )


@pytest.mark.parametrize(
    ("activity_name", "email"),
    [
        ("Unknown Activity", "student@mergington.edu"),
        ("Chess Club", "not-signed-up@mergington.edu"),
        ("Chess Club", None),
    ],
)
def test_unregister_rejects_unknown_activity_missing_participant_or_email(
    client, activity_name, email
):
    # Arrange
    params = {} if email is None else {"email": email}

    # Act
    response = client.delete(f"/activities/{activity_name}/signup", params=params)

    # Assert
    expected_status = 422 if email is None else 404
    assert response.status_code == expected_status
