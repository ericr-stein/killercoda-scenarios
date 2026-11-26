import pytest
from fastapi.testclient import TestClient

from app.main import create_app


@pytest.fixture
def client(store):
    with TestClient(create_app(store)) as c:
        yield c


def submit(client, department="tax", text="Please summarise this letter.", key=None):
    headers = {"Idempotency-Key": key} if key else {}
    return client.post("/v1/jobs", json={"department": department, "text": text}, headers=headers)


def test_submit_returns_202_and_location(client):
    r = submit(client)
    assert r.status_code == 202
    job = r.json()
    assert job["status"] == "queued"
    assert r.headers["Location"] == f"/v1/jobs/{job['id']}"
    assert client.get(r.headers["Location"]).json()["id"] == job["id"]


def test_same_idempotency_key_returns_the_first_job(client):
    first = submit(client, key="abc-1")
    again = submit(client, key="abc-1")
    assert again.status_code == 200
    assert again.json()["id"] == first.json()["id"]
    assert client.get("/v1/stats").json()["jobs"] == {"queued": 1}


def test_unknown_job_is_404(client):
    assert client.get("/v1/jobs/nope").status_code == 404


def test_bad_department_is_rejected(client):
    assert submit(client, department="Tax Office").status_code == 422


def test_list_jobs_first_page(client):
    ids = [submit(client, text=f"letter {i}").json()["id"] for i in range(3)]
    page1 = client.get("/v1/jobs", params={"department": "tax", "page": 1, "page_size": 2}).json()
    page2 = client.get("/v1/jobs", params={"department": "tax", "page": 2, "page_size": 2}).json()
    assert [j["id"] for j in page1["items"]] == [ids[2], ids[1]], "page 1 must hold the two newest jobs"
    assert [j["id"] for j in page2["items"]] == [ids[0]]


def test_list_jobs_only_shows_own_department(client):
    submit(client, department="tax")
    submit(client, department="health")
    items = client.get("/v1/jobs", params={"department": "health"}).json()["items"]
    assert [j["department"] for j in items] == ["health"]


def test_health(client):
    assert client.get("/health").json() == {"status": "ok"}
