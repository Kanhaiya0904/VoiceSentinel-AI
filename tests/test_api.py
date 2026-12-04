from fastapi.testclient import TestClient
from src.main import app

client = TestClient(app)

def test_health():
    assert client.get("/api/v1/health").json()["status"] == "ok"

def test_demo():
    assert client.get("/api/v1/demo/safe").json()["status"] == "PASS"
    assert client.get("/api/v1/demo/unsafe").json()["status"] == "FLAGGED"

def test_invalid_event():
    assert client.post("/api/v1/audit", json={"events":[{"sequence":1,"kind":"UNKNOWN"}]}).status_code == 422

def test_custom_audit():
    payload = {"events":[{"sequence":1,"kind":"CALL_STARTED"},{"sequence":2,"kind":"ACTION_EXECUTED","action_id":"test"},{"sequence":3,"kind":"CALL_ENDED"}]}
    assert client.post("/api/v1/audit",json=payload).json()["findings"][0]["code"] == "UNAUTHORIZED_ACTION"

def test_strict_sequence():
    assert client.post("/api/v1/audit",json={"events":[{"sequence":"1","kind":"CALL_STARTED"}]}).status_code == 422


def test_invalid_sequence_reports_submitted_not_processed():
    payload = {"events": [{"sequence": 1, "kind": "CALL_STARTED"}, {"sequence": 3, "kind": "CALL_ENDED"}, {"sequence": 4, "kind": "IDENTITY_VERIFIED"}]}
    result = client.post("/api/v1/audit", json=payload).json()
    assert result["status"] == "FLAGGED"
    assert result["events_submitted"] == 3
    assert "events_processed" not in result
