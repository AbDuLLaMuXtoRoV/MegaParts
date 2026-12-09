import pytest
from starlette.testclient import TestClient

from app.main import settings

TEST_ADMIN_PASSWORD = "test-admin-password"


@pytest.fixture(autouse=True)
def admin_password():
    """Every test runs with a known admin password, independent of the local .env."""
    previous = settings.admin_password
    settings.admin_password = TEST_ADMIN_PASSWORD
    yield TEST_ADMIN_PASSWORD
    settings.admin_password = previous


def admin_login(client: TestClient) -> None:
    response = client.post(
        "/api/admin/login",
        json={"username": settings.admin_username, "password": TEST_ADMIN_PASSWORD},
    )
    assert response.status_code == 200, response.text


@pytest.fixture(autouse=True)
def no_sms(monkeypatch):
    """SMS sign-in is off unless a test switches it on, whatever the local .env says."""
    monkeypatch.setattr(settings, "sms_provider", "")


@pytest.fixture(autouse=True)
def no_telegram(monkeypatch):
    """Tests never reach the real bot from the local .env: no listener, no token, no https
    address, and bot messages are kept in a list instead of sent."""
    from app import tg_app

    monkeypatch.setattr(settings, "telegram_polling", False)
    monkeypatch.setattr(settings, "telegram_bot_token", "")
    monkeypatch.setattr(settings, "public_url", "")
    monkeypatch.delenv("RENDER_EXTERNAL_URL", raising=False)
    sent: list = []
    monkeypatch.setattr(tg_app, "dispatch", sent.extend)
    return sent
