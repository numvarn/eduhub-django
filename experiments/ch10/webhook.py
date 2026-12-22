# ไฟล์ courses/webhook.py
from django.http import HttpRequest
from ninja import Field, Router, Schema
from accounts.auth import TokenAuth
from .services import search_courses

router = Router(tags=["แชตบอต"], auth=TokenAuth())
MAX_ITEMS = 3

class IntentIn(Schema):
    name: str = Field(alias="displayName")

class QueryIn(Schema):
    intent: IntentIn
    parameters: dict = {}

class WebhookIn(Schema):
    query: QueryIn = Field(alias="queryResult")

def reply_search(params: dict) -> str:
    keyword = str(params.get("keyword") or "").strip()
    if not keyword:
        return "ต้องการค้นหารายวิชาเรื่องใด"
    courses = search_courses(keyword).order_by("code")
    total = courses.count()
    if total == 0:
        return f"ไม่พบรายวิชาที่ตรงกับ {keyword}"
    lines = [f"พบ {total} รายวิชา"]
    for course in courses[:MAX_ITEMS]:
        lines.append(f"{course.code} {course.title}")
    return "\n".join(lines)

REPLIES = {"search-course": reply_search}

@router.post("/chatbot")
def chatbot(request: HttpRequest, payload: WebhookIn):
    """รับเจตนาจาก Dialogflow แล้วตอบเป็นข้อความ"""
    query = payload.query
    reply = REPLIES.get(query.intent.name)
    if reply:
        text = reply(query.parameters)
    else:
        text = "ขออภัย ยังไม่มีข้อมูลเรื่องนี้"
    message = {"text": {"text": [text]}}
    return {"fulfillmentMessages": [message]}
