# ไฟล์ courses/tests/test_webhook.py
from accounts.models import ApiToken
from .base import CourseTestCase

class ChatbotWebhookTests(CourseTestCase):
    url = "/api/v1/webhooks/chatbot"

    def send(self, body, token=None):
        key = token or ApiToken.issue(self.student, "ทดสอบ")
        return self.client.post(
            self.url, body, content_type="application/json",
            headers={"Authorization": f"Bearer {key}"},
        )

    def body(self, intent, **params):
        return {"queryResult": {
            "intent": {"displayName": intent},
            "parameters": params,
        }}

    def text(self, response):
        message = response.json()["fulfillmentMessages"][0]
        return message["text"]["text"][0]

    def test_rejects_unknown_token(self):
        body = self.body("search-course", keyword="CS202")
        self.assertEqual(
            self.send(body, "wrong").status_code, 401
        )

    def test_rejects_malformed_body(self):
        self.assertEqual(self.send({}).status_code, 422)

    def test_hides_closed_course(self):
        self.make_course("CS303", is_active=False)
        body = self.body("search-course", keyword="CS303")
        self.assertIn("ไม่พบ", self.text(self.send(body)))

    def test_same_codes_as_api(self):
        self.make_course("CS203")
        self.make_course("CS303", is_active=False)
        body = self.body("search-course", keyword="CS")
        reply = self.text(self.send(body))
        items = self.client.get(
            "/api/v1/courses?q=CS"
        ).json()["items"]
        codes = {item["code"] for item in items}
        self.assertEqual(codes, {"CS202", "CS203"})
        for code in codes:
            self.assertIn(code, reply)
        self.assertNotIn("CS303", reply)

    def test_limits_list_but_reports_total(self):
        for code in ("CS203", "CS204", "CS205"):
            self.make_course(code)
        body = self.body("search-course", keyword="CS")
        reply = self.text(self.send(body))
        self.assertIn("พบ 4 รายวิชา", reply)
        self.assertEqual(len(reply.splitlines()), 4)

    def test_unknown_intent_gets_fallback(self):
        response = self.send(self.body("book-hotel"))
        self.assertEqual(response.status_code, 200)
        self.assertIn("ขออภัย", self.text(response))
