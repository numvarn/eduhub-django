# ทดสอบ Webhook ด้วยข้อมูลจำลองจาก Dialogflow
from django.contrib.auth import get_user_model
from django.test import Client
from accounts.models import ApiToken

bot, created = get_user_model().objects.get_or_create(
    username="chatbot"
)
if created:
    bot.set_unusable_password()
    bot.save()
key = ApiToken.issue(bot, "Dialogflow")
url, kind = "/api/v1/webhooks/chatbot", "application/json"

def ask(intent, keyword="", token=key):
    body = {"queryResult": {
        "intent": {"displayName": intent},
        "parameters": {"keyword": keyword},
    }}
    client = Client(headers={
        "host": "localhost",
        "Authorization": f"Bearer {token}",
    })
    response = client.post(url, body, kind)
    data = response.json()
    if response.status_code == 200:
        message = data["fulfillmentMessages"][0]
        data = message["text"]["text"][0]
    print(response.status_code, data)

ask("search-course", "การพัฒนา")
ask("search-course", "CS303")
ask("search-course")
ask("book-hotel")
ask("search-course", "CS202", token="wrong")
