from fastapi.testclient import TestClient

from main import app

client = TestClient(app)

CARD = {
    "term": "put off",
    "meaning": "hoãn lại",
    "example": "Mia put off the trip because of heavy rain.",
}


def test_card_lifecycle():
    created = client.post("/cards", json=CARD)
    assert created.status_code == 201

    card_id = created.json()["id"]
    path = f"/cards/{card_id}"

    try:
        saved = client.get(path)
        assert saved.status_code == 200
        assert saved.json() == {"id": card_id, **CARD}

        changed = {**CARD, "meaning": "trì hoãn"}
        updated = client.put(path, json=changed)
        assert updated.status_code == 200
        assert client.get(path).json()["meaning"] == "trì hoãn"
    finally:
        deleted = client.delete(path)

    assert deleted.status_code == 204
    assert client.get(path).status_code == 404


def test_reject_blank_term():
    response = client.post("/cards", json={**CARD, "term": "   "})
    assert response.status_code == 422
    assert any(error["loc"] == ["body", "term"] for error in response.json()["detail"])