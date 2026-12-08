# Phase 2: Archive and migration

**Check with the user before starting.**

**Goal:** the archive works in this app with all of the live archive's data.

## Tasks

- [ ] **API and pages:** School → Course → Semester (`Itr`) → Files, with search, upload, comments and reports.
- [ ] **Approval:** new courses and semesters need an admin. Uploaded files appear at once and can be reported, as in `arc`.
- [ ] **Upload safety:** allow only document and image types, with a size limit. Login tokens are readable by scripts on this origin, so an uploaded HTML or SVG file must never render in the app. nginx sends everything but PDFs and images as a download.
- [ ] `Course`, `Itr` and `Report` email the admins inside `save()`, on every save while unapproved. Move that out, so that an SMTP failure can't break a request.
- [ ] **`manage.py import_arc`** (below).

## The live archive (`sdgniser/arc`)

Live at `http://10.26.152.71/arc/` (the `10.0.2.35` in its code is out of date). Django 2.2, Postgres, Apache on Debian. The user can log in to the server. Tables are `main_*` and `authtools_user`. Its URLs are `/arc/s/<school>/`, `/arc/c/<code>/`, `/arc/c/<code>/<year>/<season>/` and `/arc/f/<source>/<file>`.

| In `arc` | Here |
|---|---|
| `authtools_user` | `app.User`; emails lowercased, so report any collisions |
| `Profile.batch`, a number | `Batch` foreign key |
| `Profile.prog`, free text up to 128 characters | fixed choices; unmatched becomes `Others` |
| `Course.op` → `User` | → `Profile` |
| `Item.fl` = `Name.pdf` | `arc/files/Name.pdf` |
| `Count`, recommendations, reports | not imported |

## Import rules

- Read a **restored copy** of the database, never the live one.
- Keep primary keys, then reset the Postgres sequences.
- Copy password hashes unchanged. Django 5.2 still verifies 2.2's hashes, so old logins keep working.
- Use `bulk_create`: `save()` would email the admins for every unapproved row.
- Create a `Profile` for every user. `User.save()` normally does, but `bulk_create` skips it.
- Decide about inactive users. In `arc` they are mostly people who never confirmed their email, and here an inactive address can't sign up again.
- Safe to re-run, with `--dry-run`. Report row counts, missing files, email collisions, and every staff account for manual review.
- Expect duplicate `Itr` rows: `arc` only prevents them in a view.

## Needed from the user

An `arc` database dump and media folder. They hold personal data: never commit them. Build against synthetic data until they arrive.

## Done when

- A real dump imports with matching counts; a second run changes nothing; no emails are sent.
- An old account logs in with its old password, and 20 spot-checked files open.
