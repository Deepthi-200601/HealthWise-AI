import time
import security
"""Run from the repository root with python -m unittest test_offline."""
import os
import runpy
import sys
import unittest
from unittest.mock import MagicMock, patch


import geopy.distance
import pandas


class Stop(BaseException):
    pass


class State(dict):
    __getattr__ = dict.__getitem__
    __setattr__ = dict.__setitem__


class OfflineTests(unittest.TestCase):
    def setUp(self):
        self.ui = MagicMock()
        self.ui.session_state = State()
        self.ui.cache_resource.side_effect = lambda function: function
        self.ui.stop.side_effect = Stop
        self.ui.button.side_effect = lambda label, **kwargs: "Back" not in label
        self.ui.columns.return_value = (MagicMock(), MagicMock())
        self.ui.text_input.side_effect = lambda label, **kw: (
            "sample@example.invalid" if label == "Email" else
            "sample-password" if "Password" in label else "sample")
        self.ui.number_input.return_value = 33
        self.enterContext(patch.dict(security._attempts, clear=True))
        self.ui.segmented_control.return_value = "Login"
        self.http = MagicMock()
        self.admin = MagicMock()
        self.admin.auth.verify_id_token.return_value = dict(uid="test", sub="test", exp=time.time()+600)
        self.geo = MagicMock()
        modules = {"streamlit": self.ui, "firebase_admin": self.admin,
                   "requests": self.http, "geopy.geocoders": self.geo,
                   "streamlit_folium": MagicMock(), "folium": MagicMock()}
        self.enterContext(patch.dict(sys.modules, modules))
        settings = dict.fromkeys(("GOOGLE_APPLICATION_CREDENTIALS", "FIREBASE_WEB_API_KEY",
                                  "GEMINI_API_KEY", "GEMINI_MODEL"), "placeholder")
        self.enterContext(patch.dict(os.environ, settings))

    def test_login_rejected(self):
        self.http.post.return_value.status_code = 400
        with self.assertRaises(Stop):
            runpy.run_path("app.py")
        self.assertFalse(self.ui.session_state.logged_in)
        self.ui.switch_page.assert_not_called()

    def test_login_success(self):
        response = self.http.post.return_value
        response.status_code = 200
        response.json.return_value = {"idToken": "placeholder", "localId":"test"}
        runpy.run_path("app.py")
        self.assertTrue(self.ui.session_state.logged_in)
        self.assertEqual(self.http.post.call_args.kwargs["json"]["password"], "sample-password")

    def test_registration(self):
        self.ui.segmented_control.return_value = "Register"
        runpy.run_path("app.py")
        self.admin.auth.create_user.assert_called_once()
        db = self.admin.firestore.client.return_value
        db.collection.return_value.document.return_value.set.assert_called_once()

    def test_protected_pages(self):
        for page in ("dashboard", "map_page", "chatbot_page"):
            with self.assertRaises(Stop):
                runpy.run_path(f"pages/{page}.py")

    def test_logout(self):
        self.signed_in()
        self.ui.session_state.map_obj = "sample"
        self.ui.button.side_effect = lambda label, **kwargs: "Logout" in label
        runpy.run_path("pages/dashboard.py")
        self.assertFalse(self.ui.session_state)

    def test_meal_table(self):
        self.signed_in()
        self.ui.text_area.return_value = "Sample question"
        self.ui.checkbox.return_value = True
        response = self.http.post.return_value
        response.status_code = 200
        content = {"parts": [{"text": "Day 1, A, B, C, D"}]}
        response.json.return_value = {"candidates": [{"content": content}]}
        runpy.run_path("pages/chatbot_page.py")
        self.assertEqual(self.ui.table.call_args.args[0].shape, (1, 5))

    def render_chat(self, answer, dietary=True):
        self.signed_in()
        self.ui.text_area.return_value = "Sample question"
        self.ui.checkbox.return_value = dietary
        response = self.http.post.return_value
        response.status_code = 200
        response.json.return_value = {"candidates": [{"content": {"parts": [{"text": answer}]}}]}
        runpy.run_path("pages/chatbot_page.py")
        self.ui.error.assert_not_called()

    def test_week_with_summary_and_repeated_headers(self):
        header = "Day, Breakfast, Lunch, Dinner, Snacks"
        rows = [f'Day {i}, "A, B", C, D, E' for i in range(1, 8)]
        self.render_chat("\n".join(["Introductory explanation.", header, *rows, header]))
        self.ui.markdown.assert_any_call("Introductory explanation.")
        table = self.ui.table.call_args.args[0]
        self.assertEqual(table.Day.tolist(), [f"Day {i}" for i in range(1, 8)])
        self.assertEqual(table.Breakfast.iloc[0], "A, B")
        self.ui.warning.assert_not_called()

    def test_partial_week_without_summary(self):
        self.render_chat("| Day | Breakfast | Lunch | Dinner | Snacks |\n"
                         "| Day 7 | A | B | C | D |\nDay 2, A, B, C, D\n"
                         "Day 2, E, F, G, H\nDay 3, A,, C, D\nDay 4, A\nDay 8, A, B, C, D")
        self.assertEqual(self.ui.table.call_args.args[0].Day.tolist(), ["Day 2", "Day 7"])
        self.ui.warning.assert_called_once()
        self.ui.success.assert_not_called()

    def test_unparseable_plan_preserves_text(self):
        answer = "Intro\nDay, Breakfast, Lunch, Dinner, Snacks\nDay 1, A, B"
        self.render_chat(answer)
        self.ui.table.assert_not_called()
        self.ui.markdown.assert_called_with(answer)

    def test_normal_chat_preserves_text(self):
        answer = "Example\nDay 1, A, B, C, D"
        self.render_chat(answer, dietary=False)
        self.ui.table.assert_not_called()
        self.ui.markdown.assert_called_with(answer)

    def test_map_fallback(self):
        self.signed_in()
        self.geo.Nominatim.return_value.geocode.return_value = None
        response = self.http.get.return_value
        response.status_code = 200
        node = {"tags": {"amenity": "hospital"}, "lat": 17.385, "lon": 78.4867}
        response.json.return_value = {"elements": [node]}
        runpy.run_path("pages/map_page.py")
        self.assertEqual(self.ui.session_state.places_list[0]["Distance (km)"], 0)


    def test_missing_token(self):
        response = self.http.post.return_value
        response.status_code = 200
        response.json.return_value = {}
        with self.assertRaises(Stop):
            runpy.run_path("app.py")
        self.assertFalse(self.ui.session_state.logged_in)
        self.ui.switch_page.assert_not_called()

    def test_blank_question_stays_local(self):
        self.signed_in()
        self.ui.text_area.return_value = "  "
        runpy.run_path("pages/chatbot_page.py")
        self.http.post.assert_not_called()

    def signed_in(self):
        self.ui.session_state.update(logged_in=True, uid="test", id_token="placeholder",
                                     last_active=time.monotonic())

    def test_invalid_login_claims(self):
        r = self.http.post.return_value
        r.status_code = 200
        r.json.return_value = {"idToken":"placeholder", "localId":"wrong"}
        with self.assertRaises(Stop):
            runpy.run_path("app.py")
        self.admin.auth.verify_id_token.assert_called_once_with("placeholder", check_revoked=True)
        self.assertFalse(self.ui.session_state.logged_in)

    def test_expired_revoked_or_incomplete_session(self):
        for reason in ("idle", "expired", "incomplete", "revoked"):
            self.signed_in()
            if reason == "idle":
                self.ui.session_state.last_active -= 1801
            elif reason == "expired":
                self.admin.auth.verify_id_token.return_value["exp"] = 0
            elif reason == "incomplete":
                del self.ui.session_state["uid"]
            else:
                self.admin.auth.verify_id_token.side_effect = ValueError()
            with self.assertRaises(Stop):
                runpy.run_path("pages/dashboard.py")
            self.assertFalse(self.ui.session_state)

    def test_attempt_limits(self):
        for action, limit in (("login", 5), ("register", 3)):
            with patch("security.time.monotonic", return_value=10) as clock:
                for _ in range(limit):
                    self.assertTrue(security.allowed(action, "Sample"))
                self.assertFalse(security.allowed(action, "sample"))
                clock.return_value = 311
                self.assertTrue(security.allowed(action, "sample"))

    def test_profile_failure(self):
        self.ui.segmented_control.return_value = "Register"
        db = self.admin.firestore.client.return_value
        db.collection.return_value.document.return_value.set.side_effect = RuntimeError()
        runpy.run_path("app.py")
        self.ui.warning.assert_called_once()
        self.ui.success.assert_not_called()
        self.admin.auth.delete_user.assert_not_called()

    def test_private_inputs(self):
        self.signed_in()
        self.ui.text_area.return_value = "test@example.invalid"
        runpy.run_path("pages/chatbot_page.py")
        self.http.post.assert_not_called()
        self.ui.text_input.side_effect = None
        self.ui.text_input.return_value = "x" * 101
        runpy.run_path("pages/map_page.py")
        self.geo.Nominatim.assert_not_called()

    def test_minimal_prompt(self):
        self.render_chat("Answer", dietary=False)
        payload = str(self.http.post.call_args.kwargs["json"])
        self.assertNotIn("Conditions:", payload)
        self.assertNotIn("Allergies:", payload)
