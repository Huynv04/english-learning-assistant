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

def test_list_cards_rejects_limit_below_minimum():
    response = client.get("/cards", params={"limit": 0})

    assert response.status_code == 422
    assert any(
        error["loc"] == ["query", "limit"]
        for error in response.json()["detail"]
    )

def test_list_cards_returns_first_two_cards():
    created_ids = []

    try:
        # Chuẩn bị ít nhất ba thẻ để bài test thật sự kiểm tra được LIMIT.
        for _ in range(3):
            response = client.post("/cards", json=CARD)
            assert response.status_code == 201
            created_ids.append(response.json()["id"])

        all_response = client.get("/cards")
        limited_response = client.get("/cards", params={"limit": 2})

        assert all_response.status_code == 200
        assert limited_response.status_code == 200

        all_ids = [card["id"] for card in all_response.json()]
        limited_ids = [card["id"] for card in limited_response.json()]

        assert all(card_id in all_ids for card_id in created_ids)
        assert all_ids == sorted(all_ids)
        assert limited_ids == sorted(all_ids)[:2]
    finally:
        for card_id in created_ids:
            client.delete(f"/cards/{card_id}")

def test_create_card_draft_returns_flashcard():
    source = "Nina forgot to charge her phone before leaving home."

    response = client.post(
        "/cards/draft",
        json={"term": "charge", "source": source},
    )

    assert response.status_code == 200
    assert response.json() == {
        "term": "charge",
        "meaning": "sạc pin",
        "example": source,
    }