# Phase 4: Launch

**Goal:** students use this app instead of the old archive, and nothing is lost on the way.

Every step here touches a live service. Confirm each one with the user.

## Tasks

- [x] **Before the pilot APK:** an update check, and apps that follow the server to a new address ([below](#moving-the-server)). APKs installed without them can never do either. Built: `GET /api/app/`, [server.ts](../../frontend/src/native/server.ts) and [AppUpdates.tsx](../../frontend/src/components/AppUpdates.tsx). **Needs a phone test:** the update banner, and a move, by setting `APP_URL` on a test server.
- [x] Deploy on port 8080 beside the live archive. Done on 2026-12-10, on the archive Pi (`ssh archive`, `~/app`), with the laptop's data restored. The counts and downloads were checked.
- [ ] Pilot with a small group.
- [ ] Nightly backups of the database and media, kept on another machine. **Test a restore.** The steps are in the [main README](../../README.md#8-back-it-up-every-night), and worked on a throwaway stack.
- [ ] Create admin accounts and agree who moderates.
  - [x] A **Moderators** group is on the Pi, made on 2026-12-10, with 43 permissions. They can approve, edit and add courses and semesters; hide, edit or delete files, comments, reports, posts and events; and set up clubs, venues and periods. They can only view users, because the user form includes **Superuser**. They can't delete courses or semesters, which would delete their files, and they can't see offers, bids or notifications. This was checked with a pretend moderator. A backup restore brings the group back. To make it again, see `moderators.py` in `~/niser-backups` on the Pi.
  - [x] On 2026-12-10, the people in `MODERATOR_EMAILS` were given roles: 2 full admins (superusers) and 1 moderator, in **Moderators**. Names stay out of this public repo; the admin site lists them under **Users**, filtered by staff status.
  - [ ] Add more moderators as they're chosen: tick **Staff status** and add them to **Moderators**.
- [ ] Sign the APK and offer it for download from the site. The signing key must be backed up and never committed: without it, installed apps can't be updated.
  - [x] The **Release APK** workflow builds a signed APK numbered by its run, and publishes it as a GitHub release. Release builds were checked locally, signed with the real key.
  - [x] The server serves `downloads/niser-app.apk`, and offers it when `APK_VERSION` is set: the website on **You**, and apps as an update.
  - [x] The key was made on 2026-12-10, in `~/niser-app-signing` on the user's laptop, with a README. Its certificate SHA-256 is `a643fd4c…f2f15e10`.
  - [x] `SERVER_URL` (`http://10.26.152.71:8080`) and the key secrets are in `sdgniser/app`, as repository secrets. **The user should back up the key folder.**
  - [x] Release `apk-1` (version code 1) was built on 2026-12-10, checked to be signed with the key, and put on the Pi with `APK_VERSION=1`. The **You** page offers it.
  - [x] Release `apk-2` (version code 2, from `f20539a`) was built on 2026-12-10 and checked: it's signed with the key, and points at `http://10.26.152.71:8080`. It brings the archive and theme changes made outside the phases. Its SHA-256 is `603d3bc1…153b2107`.
  - [ ] Put `apk-2` on the Pi with `APK_VERSION=2`, after pulling `main` and rebuilding there.
  - [ ] Install it on a phone and test it, including alerts. Test the update banner by opening APK 1 once `APK_VERSION=2` is set.
- [ ] **Switch over:** make the old archive read-only, take a fresh dump, run the final import ([how](phase-2-archive.md)), redirect `/arc/` URLs to this app. Then run `recode_courses` and `import_files` again with the reviewed sheets ([how](phase-2-archive.md#recovered-files-and-new-course-codes)). Both add only what's missing. Old `/arc/c/<code>/` links can point at `/archive/<code>`, which still opens a course under its old code. If the leaderboard should start at zero on launch day, finish with `manage.py start_round "<name>"`; the round started when phase 8's migration ran stays viewable.
- [ ] Keep the old archive intact for a semester as the rollback.

## Moving the server

The APK has the server's address built in, so a new address would otherwise mean a new APK for everyone. Updating no longer needs an uninstall once the APK is signed with a fixed key, but people must still find out and install it.

- **A hostname is the real fix.** If the computer centre gives one, build the APK with it, and a move is a DNS change. Do this if at all possible.
- **Otherwise, apps follow the move.** Build it anyway, as the fallback, and because the update check shares it.

### How it works

- **Server:** `GET /api/app/` answers `{"server": ..., "latest_apk": ..., "apk_url": ...}`. `server` is the server's own address, or the new one when an env setting says it has moved. The answer comes from settings, with no database query.
- **App:** the address is the saved one, else the one built in, instead of the constant in `src/api/client.ts`. When the app opens, it asks `/api/app/`, in the background, at most every few hours, and ignores failures (mobile data, offline).
- **Switching:** if `server` names another address, the app asks that server the same question, and switches only if it answers and names itself. Then it saves the address, reloads, and restarts the alert checker, which gets its address in `src/components/AlertManager.tsx`. A typo in the setting can't strand every phone.
- **Only the current server can move the app.** No address box for people to edit: anyone could talk students into typing in a fake server that collects passwords.
- **Update check:** if `latest_apk` is above the app's version code, show a banner that links to `apk_url`.
- Logins carry over, since the tokens are in the database, which moves with the server.

### A move, step by step

1. Restore the database and media on the new server, and check it works.
2. Replace the app on the old machine with a bare nginx that answers `/api/app/` with the new address and redirects everything else, so browsers follow too. The old machine then holds no data, so the two can't drift apart.
3. Keep it up for a semester. Apps opened in that time move over without anyone doing anything.
4. Then switch it off. Apps not opened in that time can't connect, and need the new APK.

The "moved" answer comes over plain HTTP, so whoever runs the Wi-Fi could fake it. They can already fake any answer, so this adds no new risk.

## The archive Pi

A Raspberry Pi 4 (8 GB) on Debian 13 arm64, at 10.26.152.71. The old archive runs on it under Apache, on port 80, with its own Postgres on localhost. This app runs beside it in Docker, on port 8080.

- **It runs on an SD card,** a 32 GB card from 2023, with about 14 GB free after the move. SD cards wear out and corrupt without warning, so backups off the machine come before the pilot. A USB 3 SSD would fix both wear and space.
- **Don't use the README's backup script unchanged here.** It keeps 14 full copies of the uploads (over 10 GB), which would fill the card. Keep only the database dumps on the Pi, and copy the uploads to another machine with `rsync`, which sends only new files.
- **The first build takes about 10 minutes** on the Pi. Afterwards, `docker builder prune -f` frees about 0.7 GB.
- **Sudo needs a password,** so the user runs anything that needs it.

## Needed from the user

- Server access, and whether Docker is allowed there.
- If it is the archive's own machine, Apache already holds port 80 and would proxy to this app.
- Ideally, a hostname and certificate from the computer centre. It fixes the plain HTTP limits in the [README](README.md).

## Done when

- `manage.py check --deploy` shows only HTTPS-related warnings.
- A backup has been restored successfully.
- Old `/arc/` links land on the right page.
