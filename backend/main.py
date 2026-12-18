import os
from typing import Annotated
from fastapi import Query
import psycopg
from fastapi import FastAPI, HTTPException, Response
from psycopg.rows import dict_row
from pydantic import BaseModel, StringConstraints

app = FastAPI(title="English Flashcard API")

Term = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=100)]
CardText = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=500)]

# BaseModel là lớp của Pydantic. 
# Viết CardInput(BaseModel) nghĩa là CardInput kế thừa BaseModel. 
# Nhờ đó, Pydantic đọc được các trường bạn khai báo và tự kiểm tra dữ liệu.

# Ví dụ, khi route nhận card: CardInput, FastAPI lấy JSON người dùng gửi
#  và kiểm tra theo mẫu này. Nếu thiếu meaning, API trả lỗi 422. 
#  Nếu dữ liệu hợp lệ, bạn đọc được các giá trị bằng card.term, card.meaning và card.example.
class CardInput(BaseModel):
    term: Term
    meaning: CardText
    example: CardText

#Card kế thừa CardInput và thêm trường mới: trường id
class Card(CardInput):
    id: int

class DraftRequest(BaseModel):
    term: Term
    source: CardText


# def connect(): khai báo hàm tên connect. Hàm không nhận tham số vì nó đọc cấu hình từ môi trường.
# os.environ["DATABASE_URL"] lấy chuỗi kết nối bạn đã đặt trong PowerShell. 
# Chuỗi này cho Psycopg biết địa chỉ máy chủ, cổng 5434, tên database và thông tin đăng nhập. 
# Nếu bạn chưa đặt biến này trong terminal đang chạy backend, Python sẽ báo KeyError.
# psycopg.connect(...) thực sự mở kết nối đến PostgreSQL.
# row_factory=dict_row quy định cách trả về từng dòng khi bạn chạy truy vấn. 
# Chẳng hạn, SELECT id, term FROM cards có thể trả về {"id": 1, "term": "put off"}
#  để bạn đọc bằng row["term"].
# return trả đối tượng kết nối cho đoạn code gọi hàm. Bạn dùng kết nối ấy để chạy SQL.
def connect():
    return psycopg.connect(os.environ["DATABASE_URL"], row_factory=dict_row)
#DATABASE_URL được bạn đặt trong PowerShell trước khi chạy FastAPI.
#  Với PostgreSQL đang chạy ở cổng 5434, lệnh của project bạn là:
#$env:DATABASE_URL = "postgresql://english_learning:english_learning_dev@127.0.0.1:5434/english_learning"

@app.post("/cards/draft", response_model=CardInput)
def create_card_draft(request: DraftRequest):
    return CardInput(
        term = request.term ,
        meaning= "sạc pin",
        example= request.source,
    )

@app.post("/cards", response_model=Card, status_code=201)
#card: CardInput là “tham số tên card, có kiểu CardInput”.
#- card là tên biến bạn dùng bên trong hàm, chẳng hạn card.term. 
# Bạn có thể đặt tên khác như new_card.
# CardInput là class bạn đã định nghĩa với ba trường term, meaning và example.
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


# @app.get("/cards", response_model=list[Card])
# def list_cards():
#     with connect() as db:
#         return db.execute(
#             "SELECT id, term, meaning, example FROM cards ORDER BY id"
#         ).fetchall()

#- int | None là kiểu của limit. Khi có giá trị hợp lệ, hàm nhận một số nguyên. 
# Khi bỏ qua tham số, hàm nhận None.
# Query(ge=1, le=100) là metadata mà FastAPI đọc để lấy limit từ query string và kiểm tra khoảng 1–100.
# = None là giá trị mặc định khi client không gửi limit.
@app.get("/cards", response_model=list[Card] )
def list_cards(limit: Annotated[int | None, Query(ge=1, le=100)] = None):
    with connect() as db:
        #Dấu phẩy bên trong (limit,) tạo một tuple có đúng một phần tử. 
        # Ví dụ, nếu limit = 10 thì (limit,) là (10,), còn (limit) chỉ là số 10. 
        # Psycopg dùng tuple này để lấy giá trị cho %s trong câu SQL.
        # Dấu phẩy bên ngoài (limit,), là dấu phẩy cuối danh sách đối số của execute(). 
        # Nó có thể bỏ. Cách viết này thường dùng khi mỗi đối số nằm trên một dòng.
         return db.execute(
               "SELECT id, term, meaning, example FROM cards ORDER BY id LIMIT %s",
        (limit,),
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