from openai import OpenAI
from pydantic import BaseModel


class FlashcardDraft(BaseModel):
    term: str
    meaning: str
    example: str


client = OpenAI()

term = "charge"
source = "Nina forgot to charge her phone before leaving home."

response = client.responses.parse(
    model="gpt-6.1-terra",
    instructions=(
        "Tạo một flashcard cho từ được yêu cầu. "
        "Giải thích nghĩa bằng tiếng Việt dựa trên câu nguồn. "
        "Giữ nguyên câu nguồn trong trường example."
    ),
    input=f"Từ cần học: {term}\nCâu nguồn: {source}",
    text_format=FlashcardDraft,
)

draft = response.output_parsed
if draft is None:
    raise RuntimeError(f"Chưa nhận được bản nháp. Trạng thái: {response.status}")

print(draft.model_dump_json(indent=2))