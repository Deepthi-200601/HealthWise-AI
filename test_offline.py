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
        self.ui.button.side_effect = lambda label: "Back" not in label
        self.ui.columns.return_value = (MagicMock(), MagicMock())
        self.ui.text_input.return_value = "sample"
        self.ui.radio.return_value = "Login"
        self.http = MagicMock()
        self.admin = MagicMock()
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
        response.json.return_value = {"idToken": "placeholder"}
        runpy.run_path("app.py")
        self.assertTrue(self.ui.session_state.logged_in)
        self.assertEqual(self.http.post.call_args.kwargs["json"]["password"], "sample")

    def test_registration(self):
        self.ui.radio.return_value = "Register"
        runpy.run_path("app.py")
        self.admin.auth.create_user.assert_called_once()
        db = self.admin.firestore.client.return_value
        db.collection.return_value.document.return_value.set.assert_called_once()

    def test_protected_pages(self):
        for page in ("dashboard", "map_page", "chatbot_page"):
            with self.assertRaises(Stop):
                runpy.run_path(f"pages/{page}.py")

    def test_logout(self):
        self.ui.session_state.update(logged_in=True, map_obj="sample")
        self.ui.button.side_effect = lambda label: "Logout" in label
        runpy.run_path("pages/dashboard.py")
        self.assertFalse(self.ui.session_state)

    def test_meal_table(self):
        self.ui.session_state.logged_in = True
        self.ui.text_area.return_value = "Sample question"
        self.ui.checkbox.return_value = True
        response = self.http.post.return_value
        response.status_code = 200
        content = {"parts": [{"text": "Day 1, A, B, C, D"}]}
        response.json.return_value = {"candidates": [{"content": content}]}
        runpy.run_path("pages/chatbot_page.py")
        self.assertEqual(self.ui.table.call_args.args[0].shape, (1, 5))

    def test_map_fallback(self):
        self.ui.session_state.logged_in = True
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
        self.ui.session_state.logged_in = True
        self.ui.text_area.return_value = "  "
        runpy.run_path("pages/chatbot_page.py")
        self.http.post.assert_not_called()
