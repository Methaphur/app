# Phase 0: Foundations

**Goal:** a codebase that is safe to build on and runs with one command.

## Tasks

- [x] Stop `buildapp.sh` destroying uploads: it runs `rm -rf backend/static/*`, where uploads were saved. Separate `MEDIA_ROOT`, make `upload_to` relative to it, remove the script.
- [x] Stop ignoring migrations; add initial ones.
- [x] Read the secret key, debug flag, hosts and database from the environment.
- [x] Move to Django 5.2 LTS and current Pillow (the old pins predate Python 3.14).
- [x] Add `app.User`; drop `django-authtools`. Emails are stored in lowercase.
- [x] Move the archive word lists out of the build output, which was read at import.
- [x] Fix `__str__` on `lnf.Item` and `archive.SolItem`; set `TIME_ZONE` to `Asia/Kolkata`.
- [x] Add DRF, knox and CORS (only the APK's `http://localhost` origin).
- [x] Docker Compose: Postgres, Django, nginx.
- [x] GitHub Actions: tests, lint, builds.

## Done when

- `manage.py test` and `manage.py makemigrations --check` pass.
- `npm run lint` and `npm run build` pass in `frontend/`.
- `docker compose up --build` serves the frontend at `/`, the API at `/api/` and the admin at `/admin/`.
- An uploaded file survives rebuilding the containers.
