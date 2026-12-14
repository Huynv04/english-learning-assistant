import os
from typing import Annotated

import psycopg
from fastapi import FastAPI, HTTPException, Response
from psycopg.rows import dict_row
from pydantic import BaseModel, StringConstraints

app = FastAPI(title="English Flashcard API")

Term = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
CardText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]


class CardInput(BaseModel):
    term: Term
    meaning: CardText
    example: CardText


class Card(CardInput):
    id: int


def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)


@app.post("/cards", response_model=Card, status_code=201)
def create_card(card: CardInput):
    with connect() as db:
        return db.execute(
            """
            INSERT INTO cards (term, meaning, example)
            VALUES (%s, %s, %s)
            RETURNING id, term, meaning, example
            """,
            (card.term, card.meaning, card.example),
        ).fetchone()


@app.get("/cards", response_model=list[Card])
def list_cards():
    with connect() as db:
        return db.execute(
            "SELECT id, term, meaning, example FROM cards ORDER BY id"
        ).fetchall()


@app.get("/cards/{card_id}", response_model=Card)
def get_card(card_id: int):
    with connect() as db:
        card = db.execute(
            "SELECT id, term, meaning, example FROM cards WHERE id = %s",
            (card_id,),
        ).fetchone()

    if card is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return card


@app.put("/cards/{card_id}", response_model=Card)
def update_card(card_id: int, card: CardInput):
    with connect() as db:
        updated = db.execute(
            """
            UPDATE cards SET term = %s, meaning = %s, example = %s
            WHERE id = %s
            RETURNING id, term, meaning, example
            """,
            (card.term, card.meaning, card.example, card_id),
        ).fetchone()

    if updated is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return updated


@app.delete("/cards/{card_id}", status_code=204)
def delete_card(card_id: int):
    with connect() as db:
        deleted = db.execute(
            "DELETE FROM cards WHERE id = %s RETURNING id",
            (card_id,),
        ).fetchone()

    if deleted is None:
        raise HTTPException(status_code=404, detail="Card not found")
    return Response(status_code=204)