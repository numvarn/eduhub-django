# ไฟล์ eduhub/urls.py (ฉบับเต็ม เพิ่มหน้าติดต่อ)
from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from courses.views import ContactView, HomeView

from .api import api
from .health import healthz

urlpatterns = [
    path("admin/", admin.site.urls),
    path("", HomeView.as_view(), name="home"),
    path("contact/", ContactView.as_view(), name="contact"),
    path("courses/", include("courses.urls")),
    path("accounts/", include("accounts.urls")),
    path("api/v1/", api.urls),
    path("healthz/", healthz, name="healthz"),
]

urlpatterns += static(
    settings.MEDIA_URL, document_root=settings.MEDIA_ROOT
)

if settings.SHOW_TOOLBAR:
    from debug_toolbar.toolbar import debug_toolbar_urls
    urlpatterns += debug_toolbar_urls()
