# Phase 2: Archive and migration

**Goal:** the archive works in this app with all of the live archive's data.

## Tasks

- [x] **API and pages:** School → Course → Semester (`Itr`) → Files, with search, upload, comments and reports.
- [x] **Approval:** new courses and semesters needed an admin until 2026-12-10. Since then, at the user's request, they appear at once, like files. Moderators get an email about each, and can fix one or hide it by unticking Appr in the admin. Suggestions made before then still wait there. Files can be reported, as in `arc`.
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

## Recovered files and new course codes

The old archive's disk failed. Someone sorted the recovered PDFs by course, and 852 of them became its bulk import. The whole recovered folder (`~/Downloads/SDG_NISER`, 1,411 files) was compared with the archive on 2026-12-09:

- 846 of the 852 are in it byte for byte. Six of the archive's own files aren't in the folder.
- The bulk import skipped every cross-listed name (`p304&p704_…`), the JPGs, the DOCX files and the CS folder.
- `unknown_files` (306 files) had no course in their names. Claude proposed one for each from its content, by text or OCR.

**Two sheets**, outside the repo in `~/arc-data/recovery/`, with a README on how to review them:

| Sheet | What | State on 2026-12-09 |
|---|---|---|
| `courses.csv` | Old code to new code, from `~/Documents/NISER Docs/…2024batch…Syllabus.pdf`, matched by name | 103 to re-code, 10 to keep (no new equivalent, such as P304), 23 new, 6 whose files go into another course |
| `manifest.csv` | One row per distinct file: `include`, course, name, semester, year, note | 197 yes, 304 to check, 883 no (already in the archive, near-copies, `desktop.ini`) |

**Waiting for the user's review.** The rows marked `check` need a person, and so do the medium and low course matches.

**Then, in this order**, with a dry run first each time. Mount the sheets and the folder read-only:

```bash
docker compose run --rm -v ~/arc-data/recovery:/sheets:ro backend python manage.py recode_courses /sheets/courses.csv --dry-run
docker compose run --rm -v ~/arc-data/recovery:/sheets:ro -v ~/Downloads/SDG_NISER:/recovered:ro \
  backend python manage.py import_files /sheets/manifest.csv /recovered --dry-run
```

- **`recode_courses`:** gives a course its new code and keeps the old one in `Course.old_code`. It never merges two courses.
- **`import_files`:** follows the upload rules. It skips any file already here byte for byte, and finds courses by either code. The 69 MB novel needs `--allow-large`.
- **Running again:** both are safe to run again, which is how they're run at the switch-over.
- **Rehearsed on 2026-12-09** on a throwaway stack loaded with the real dump: 103 courses re-coded, 197 files added, and a second run of each changed nothing.
- **Pages and search:** a course opens at `/archive/<old code>` too. Search finds it by either code, and the page shows "Formerly P303".
- **Run on 8080 on 2026-12-09**, before the sheets were reviewed, after a backup in `~/arc-data/backup-2026-12-09/`: 103 courses re-coded, the 197 `yes` files added (now 132 courses, 1,131 files). Then, at the user's request, the 279 `check` rows that had a proposed course went in unconfirmed, with `--allow-large` for the novel: 136 courses, 1,410 files. Their `why` column starts "Imported unconfirmed"; the sheet before that is `manifest-before-check-import.csv`. 25 rows with no course are still `check`.

## Still open

- [ ] An old account logs in with its old password. Tested with a made-up account; needs a real person.
- [ ] Files open from the APK on a real phone.
- [ ] `MODERATOR_EMAILS` in `.env`, so that someone hears about reports and new courses and semesters.
- [ ] Review the two recovery sheets. The 279 unconfirmed files (153 of them low confidence) and the course codes are live, so fix a wrong one by hand in the admin; re-running won't move or undo anything. Place the 25 rows with no course, then run `import_files` again.
