# ไฟล์ eduhub/api.py
from django.core.exceptions import ValidationError
from django.http import HttpRequest, HttpResponse
from ninja import NinjaAPI
from ninja.errors import ValidationError as SchemaError
from courses.api import router as courses_router

api = NinjaAPI(title="EduHub API", version="1.0.0")
api.add_router("/courses", courses_router)

@api.exception_handler(ValidationError)
def on_validation_error(
    request: HttpRequest, exc: ValidationError
) -> HttpResponse:
    return api.create_response(
        request, {"errors": exc.message_dict}, status=422
    )

@api.exception_handler(SchemaError)
def on_schema_error(
    request: HttpRequest, exc: SchemaError
) -> HttpResponse:
    errors = {}
    for item in exc.errors:
        field = str(item["loc"][-1])
        errors.setdefault(field, []).append(item["msg"])
    return api.create_response(
        request, {"errors": errors}, status=422
    )
