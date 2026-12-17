# ไฟล์ courses/htmx.py
from urllib.parse import urlsplit

from django.contrib.auth.mixins import LoginRequiredMixin
from django.http import HttpRequest, HttpResponse
from django.utils.cache import patch_vary_headers

def is_htmx(request: HttpRequest) -> bool:
    """คำร้องขอจาก HTMX ที่ต้องการเพียงบางส่วนของหน้า"""
    headers = request.headers
    return (
        headers.get("HX-Request") == "true"
        and "HX-History-Restore-Request" not in headers
    )

class HtmxPartialMixin:
    """ตอบกลับเฉพาะพาร์เชียลเมื่อคำร้องขอมาจาก HTMX"""
    partial_name = "results"

    def get_template_names(self) -> list[str]:
        names = super().get_template_names()
        if is_htmx(self.request):
            return [f"{name}#{self.partial_name}"
                    for name in names]
        return names

    def render_to_response(self, context, **kwargs):
        response = super().render_to_response(
            context, **kwargs
        )
        patch_vary_headers(response, ["HX-Request"])
        return response

class HtmxLoginRequiredMixin(LoginRequiredMixin):
    """สั่งให้เบราว์เซอร์ไปหน้าเข้าสู่ระบบทั้งหน้า"""

    def handle_no_permission(self):
        response = super().handle_no_permission()
        if not is_htmx(self.request):
            return response
        login_url = urlsplit(response.url).path
        page = self.request.headers.get("HX-Current-URL", "/")
        target = f"{login_url}?next={urlsplit(page).path}"
        return HttpResponse(headers={"HX-Redirect": target})
