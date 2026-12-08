# Phase 2: Archive and migration

**Goal:** the archive works in this app with all of the live archive's data.

## Tasks

- [x] **API and pages:** School → Course → Semester (`Itr`) → Files, with search, upload, comments and reports.
- [x] **Approval:** new courses and semesters need an admin. Uploaded files appear at once and can be reported, as in `arc`.
- [x] **Upload safety:** allow only document and image types, with a size limit. Login tokens are readable by scripts on this origin, so an uploaded HTML or SVG file must never render in the app. nginx sends everything but PDFs and images as a download.
- [x] `Course`, `Itr` and `Report` email the admins inside `save()`, on every save while unapproved. Move that out, so that an SMTP failure can't break a request.
- [x] **`manage.py import_arc`** (below).

## The live archive (`sdgniser/arc`)

Live at `http://10.26.152.71/arc/` (the `10.0.2.35` in its code is out of date). Django 2.2, Postgres, Apache on Debian. The user can log in to the server. Tables are `main_*` and `authtools_user`. Its URLs are `/arc/s/<school>/`, `/arc/c/<code>/`, `/arc/c/<code>/<year>/<season>/` and `/arc/f/<source>/<file>`.

| In `arc` | Here |
|---|---|
| `authtools_user` | `app.User`; emails lowercased, so report any collisions |
| `Profile.batch`, a number | `Batch` foreign key |
| `Profile.prog`, free text up to 128 characters | fixed choices; unmatched becomes `Others` |
| `Course.op` → `User` | → `Profile` |
| `Item.fl` = `Name.pdf` | `arc/files/Name.pdf` |
| `Count`, recommendations, reports, staff rights | not imported |
| Accounts never confirmed (inactive, never logged in, own nothing) | not imported, so the address can sign up |

## The import

`backend/archive/importer.py`, run with `manage.py import_arc`.

- Rows are matched by email, course code, course and semester, or file name. **Not by ID**, which the first plan said: people who join here before the final import would collide with archive users.
- Running it again adds what's missing and never changes what's here, including passwords.
- Nobody becomes an admin. It lists who was one.
- Old password hashes are copied unchanged and still work.

To run it, with the dump and media in `~/arc-data`:

```bash
docker run -d --name niser-arc-legacy --network app_default -e POSTGRES_HOST_AUTH_METHOD=trust -e POSTGRES_DB=arc -v ~/arc-data/archive.dump:/archive.dump:ro postgres:17-alpine
# Wait a few seconds for it to start.
docker exec niser-arc-legacy pg_restore -U postgres -d arc --no-owner --no-privileges /archive.dump
docker compose run --rm -v ~/arc-data/media:/arc-media:ro backend python manage.py import_arc postgres://postgres@niser-arc-legacy/arc /arc-media --dry-run
# Then again without --dry-run. Afterwards:
docker rm -fv niser-arc-legacy
```

The network is `app_default` because the project folder is called `app`. The dump holds personal data: keep it outside the project.

**Rehearsed on 2026-12-08** with the real dump: 58 of 93 users, 8 schools, 113 courses, 305 semesters, 934 of 936 files, 3 comments. Every file matched its original, and a second run added nothing.

## About the data

- 852 files came from one bulk import, which called nearly every semester "Fall", and used year `0000` and instructor "Unknown" when it couldn't tell. The app shows "Year unknown" and hides the instructor. Many "Fall" labels must be wrong. The original names, kept in `Item.desc` as "Imported from ...", sometimes say more.
- Two items have no file: "EndSem" in M208, Spring 2026 (`ThinOldFrog.jpg`) and "MidSem" in M302, Fall 2025 (`FarRichRat.jpg`). There may be copies in `Projects/archive/Backup/media` on the server.
- 10 active accounts have addresses outside NISER. They keep working, though new ones can't sign up.

## Still open

- [ ] An old account logs in with its old password. Tested with a made-up account; needs a real person.
- [ ] Files open from the APK on a real phone.
- [ ] `MODERATOR_EMAILS` in `.env`, so that someone hears about reports and suggestions.
