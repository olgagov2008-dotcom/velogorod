import os
import sys
import tempfile

import pytest

TMP = tempfile.mkdtemp()
os.environ["VELO_DB"] = os.path.join(TMP, "test.db")
os.environ["VELO_LOG"] = os.path.join(TMP, "app.log")
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src", "backend"))

import app as app_module  # noqa: E402
import db  # noqa: E402


@pytest.fixture()
def client():
    if os.path.exists(os.environ["VELO_DB"]):
        os.remove(os.environ["VELO_DB"])
    db.init_db(with_seed=True)
    app_module.app.config["TESTING"] = False   # проверяем и страницы с ошибками 500
    return app_module.app.test_client()


@pytest.fixture()
def admin(client):
    client.post("/login", data={"login": "admin", "password": "admin123"})
    return client


@pytest.fixture()
def user(client):
    client.post("/login", data={"login": "ivanov", "password": "client123"})
    return client
