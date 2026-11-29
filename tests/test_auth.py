import unittest
from unittest.mock import patch

from fastapi import HTTPException, Request, Response
from fastapi.routing import APIRoute

from src.app import TeacherLogin, app, login
from src.auth import (
    SESSION_MAX_AGE,
    create_session_token,
    get_session_username,
    hash_password,
    require_teacher,
    verify_password,
)


class TeacherAuthTests(unittest.TestCase):
    def test_password_hash_accepts_only_original_password(self):
        credentials = hash_password("a-long-teacher-password")

        self.assertTrue(verify_password("a-long-teacher-password", credentials))
        self.assertFalse(verify_password("a-different-password", credentials))
        self.assertNotIn("a-long-teacher-password", credentials.values())

    def test_session_token_is_signed_and_expires(self):
        token = create_session_token("teacher-one", now=1000)

        self.assertEqual(get_session_username(token, now=1001), "teacher-one")
        self.assertIsNone(
            get_session_username(token, now=1000 + SESSION_MAX_AGE)
        )
        self.assertIsNone(get_session_username(token + "tampered", now=1001))
        self.assertIsNone(get_session_username("invalid", now=1001))

    def test_teacher_dependency_rejects_anonymous_requests(self):
        request = Request({"type": "http", "headers": []})

        with self.assertRaises(HTTPException) as error:
            require_teacher(request)

        self.assertEqual(error.exception.status_code, 401)

    def test_registration_routes_require_teacher_dependency(self):
        for path, method in (
            ("/activities/{activity_name}/signup", "POST"),
            ("/activities/{activity_name}/unregister", "DELETE"),
        ):
            route = next(
                route
                for route in app.routes
                if isinstance(route, APIRoute)
                and route.path == path
                and method in route.methods
            )
            dependency_calls = [
                dependency.call for dependency in route.dependant.dependencies
            ]
            self.assertIn(require_teacher, dependency_calls)

    def test_teacher_dependency_accepts_a_valid_teacher_session(self):
        token = create_session_token("teacher-one")
        request = Request(
            {
                "type": "http",
                "headers": [
                    (b"cookie", f"teacher_session={token}".encode("ascii")),
                ],
            }
        )

        with patch("src.auth.load_teachers", return_value={"teacher-one": {}}):
            self.assertEqual(require_teacher(request), "teacher-one")

    def test_login_sets_an_http_only_teacher_cookie(self):
        credentials = hash_password("a-long-teacher-password")
        request = Request(
            {
                "type": "http",
                "scheme": "http",
                "method": "POST",
                "path": "/auth/login",
                "query_string": b"",
                "headers": [],
                "server": ("testserver", 80),
            }
        )
        response = Response()

        with patch("src.app.load_teachers", return_value={"teacher-one": credentials}):
            result = login(
                TeacherLogin(
                    username="teacher-one",
                    password="a-long-teacher-password",
                ),
                request,
                response,
            )

        self.assertEqual(result["username"], "teacher-one")
        set_cookie = response.headers["set-cookie"]
        self.assertIn("HttpOnly", set_cookie)
        self.assertIn("SameSite=strict", set_cookie)


if __name__ == "__main__":
    unittest.main()
