# ไฟล์ Dockerfile
FROM python:3.13-slim AS builder
RUN python -m venv /venv
COPY requirements.txt .
RUN /venv/bin/pip install --no-cache-dir -r requirements.txt

FROM python:3.13-slim
ENV PATH="/venv/bin:$PATH" \
    PYTHONUNBUFFERED=1 \
    DJANGO_SETTINGS_MODULE=eduhub.settings.prod \
    PORT=8000
RUN useradd --create-home --uid 1000 app
WORKDIR /app
COPY --from=builder /venv /venv
COPY . .
RUN SECRET_KEY=build ALLOWED_HOSTS=build MAIL_HOST=build \
    CONTACT_EMAIL=build SITE_URL=build \
    python manage.py collectstatic --noinput \
    && mkdir -p media && chown app:app media
USER app
EXPOSE 8000
CMD ["gunicorn", "eduhub.wsgi", "--access-logfile", "-"]
