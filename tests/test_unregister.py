import unittest

from fastapi.testclient import TestClient

from src.app import activities, app


class UnregisterTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
        self.participants = activities["Chess Club"]["participants"]
        self.original_participants = self.participants.copy()

    def tearDown(self):
        self.participants[:] = self.original_participants
        self.client.close()

    def test_unregister_removes_all_matching_entries_only_from_activity(self):
        email = "student+chess@example.com"
        self.participants[:] = [email, "other@example.com", email]
        other_activity = activities["Programming Class"]["participants"].copy()
        response = self.client.delete(
            "/activities/Chess%20Club/signup", params={"email": email}
        )
        self.assertEqual(response.status_code, 200)
        self.assertEqual(self.participants, ["other@example.com"])
        self.assertEqual(activities["Programming Class"]["participants"], other_activity)
        self.assertEqual(
            self.client.get("/activities").json()["Chess Club"]["participants"],
            ["other@example.com"],
        )

    def test_unknown_activity_or_unregistered_student_returns_not_found(self):
        for activity, email in (
            ("Unknown", "student@example.com"),
            ("Chess Club", "not-signed-up@example.com"),
        ):
            with self.subTest(activity=activity):
                response = self.client.delete(
                    f"/activities/{activity}/signup", params={"email": email}
                )
                self.assertEqual(response.status_code, 404)
                self.assertEqual(self.participants, self.original_participants)


if __name__ == "__main__":
    unittest.main()
