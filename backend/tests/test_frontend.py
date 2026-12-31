import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.frontend import serve_frontend


@pytest.fixture
def pages(tmp_path):
    """A small app serving a pretend React build, so tests don't need npm."""
    build_folder = tmp_path / "dist"
    (build_folder / "assets").mkdir(parents=True)
    (build_folder / "index.html").write_text("REACT PAGE")
    (build_folder / "assets" / "app.js").write_text("SCRIPT")
    (build_folder / "sw.js").write_text("SERVICE WORKER")
    (tmp_path / "secret.txt").write_text("SECRET")

    app = FastAPI()
    serve_frontend(app, build_folder)
    return TestClient(app)


@pytest.mark.parametrize("path", ["/", "/umhlanga", "/umhlanga/kitchen"])
def test_opening_or_refreshing_any_page_loads_react(pages, path):
    response = pages.get(path)

    assert response.status_code == 200
    assert response.text == "REACT PAGE"


def test_built_files_are_served(pages):
    assert pages.get("/assets/app.js").text == "SCRIPT"


def test_offline_script_is_served_and_always_checked_for_changes(pages):
    response = pages.get("/sw.js")

    assert response.text == "SERVICE WORKER"
    assert "javascript" in response.headers["content-type"]
    assert response.headers["cache-control"] == "no-cache"


def test_unknown_api_address_is_an_error_not_a_page(pages):
    assert pages.get("/api/nothing-here").status_code == 404


@pytest.mark.parametrize(
    "path", ["/%2e%2e/secret.txt", "/assets/%2e%2e/%2e%2e/secret.txt"]
)
def test_other_files_on_the_server_cannot_be_read(pages, path):
    assert "SECRET" not in pages.get(path).text


def test_api_still_works_when_react_is_not_built(tmp_path):
    app = FastAPI()
    serve_frontend(app, tmp_path / "missing")

    assert TestClient(app).get("/").status_code == 404
