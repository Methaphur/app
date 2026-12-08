# Phase 4: Launch

**Goal:** students use this app instead of the old archive, and nothing is lost on the way.

Every step here touches a live service. Confirm each one with the user.

## Tasks

- [ ] Deploy on port 8080 beside the live archive. Pilot with a small group.
- [ ] Nightly backups of the database and media, kept on another machine. **Test a restore.** The steps are in the [main README](../../README.md#8-back-it-up-every-night), and worked on a throwaway stack.
- [ ] Create admin accounts and agree who moderates.
- [ ] Sign the APK and offer it for download from the site. The signing key must be backed up and never committed: without it, installed apps can't be updated.
- [ ] **Switch over:** make the old archive read-only, take a fresh dump, run the final import ([how](phase-2-archive.md)), redirect `/arc/` URLs to this app.
- [ ] Keep the old archive intact for a semester as the rollback.

## Needed from the user

- Server access, and whether Docker is allowed there.
- If it is the archive's own machine, Apache already holds port 80 and would proxy to this app.
- Ideally, a hostname and certificate from the computer centre. It fixes the plain HTTP limits in the [README](README.md).

## Done when

- `manage.py check --deploy` shows only HTTPS-related warnings.
- A backup has been restored successfully.
- Old `/arc/` links land on the right page.
