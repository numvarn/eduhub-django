# ไฟล์ accounts/auth.py
from django.http import HttpRequest
from ninja.security import HttpBearer
from .models import ApiToken, User

class TokenAuth(HttpBearer):
    """ตรวจโทเค็นจากส่วนหัว Authorization"""

    def authenticate(
        self, request: HttpRequest, token: str
    ) -> User | None:
        found = ApiToken.objects.select_related("user").filter(
            digest=ApiToken.make_digest(token),
            user__is_active=True,
        ).first()
        return found.user if found else None
