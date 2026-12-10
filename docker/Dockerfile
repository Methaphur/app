# Two images: "backend" runs Django, "web" is nginx with every built file.

FROM node:24-alpine AS frontend
WORKDIR /frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

FROM python:3.14-slim AS backend
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 \
    DJANGO_DEBUG=0 DJANGO_MEDIA_ROOT=/srv/media
WORKDIR /backend
COPY backend/requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt
COPY backend/ ./
RUN DJANGO_SECRET_KEY=only-for-this-step python manage.py collectstatic --noinput
RUN useradd --create-home niser && mkdir -p /srv/media && chown niser /srv/media
USER niser
CMD ["sh", "-c", "python manage.py migrate --noinput && python manage.py createcachetable && exec gunicorn app.wsgi --bind 0.0.0.0:8000 --workers 3 --access-logfile -"]

FROM nginx:stable-alpine AS web
COPY docker/nginx.conf /etc/nginx/conf.d/default.conf
COPY --from=backend /backend/staticfiles /srv/static
COPY --from=frontend /frontend/dist /srv/app
