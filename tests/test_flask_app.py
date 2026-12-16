import os
import sys
from unittest import mock

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))

import flask_app  # noqa: E402  (importing must not start the server)


def test_health():
    assert flask_app.app.test_client().get("/health").get_json() == {"status": "ok"}


def test_issues_maps_rows():
    conn = mock.MagicMock()
    conn.cursor.return_value.fetchall.return_value = [(1, "t", "bug")]
    with mock.patch.object(flask_app, "get_connection", return_value=conn):
        resp = flask_app.app.test_client().get("/issues")
    assert resp.get_json() == [{"id": 1, "title": "t", "program_name": "bug"}]
    conn.close.assert_called_once()


def test_issues_db_down_returns_503():
    err = flask_app.mysql.connector.Error("down")
    with mock.patch.object(flask_app, "get_connection", side_effect=err):
        assert flask_app.app.test_client().get("/issues").status_code == 503
