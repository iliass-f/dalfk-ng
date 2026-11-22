import pytest
from app.config import Settings, get_settings
from app.main import create_app
from fastapi.testclient import TestClient
from pydantic import ValidationError


def test_health_route_reports_ok() -> None:
    client = TestClient(create_app(get_settings()))

    response = client.get("/api/health")

    assert response.status_code == 200
    assert response.json() == {
        "status": "ok",
        "service": "dalfk-ng",
        "environment": "test",
    }


def test_settings_fail_fast_when_required_values_are_missing(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.delenv("DALFK_DATABASE_URL", raising=False)
    monkeypatch.delenv("DALFK_SECRET_KEY", raising=False)

    with pytest.raises(ValidationError) as exc_info:
        Settings(_env_file=None)  # type: ignore[call-arg]

    missing = {str(error["loc"][0]) for error in exc_info.value.errors()}
    assert {"database_url", "secret_key"} <= missing


def test_production_hides_api_docs() -> None:
    settings = get_settings().model_copy(update={"environment": "production"})
    app = create_app(settings)

    assert app.docs_url is None
    assert app.openapi_url is None
