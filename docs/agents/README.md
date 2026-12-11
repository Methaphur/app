# NISER App: plan and status

Read this first, then the file for the current phase. Tick tasks off as they are finished and verified, and keep the status table current.

| Phase | Delivers | Status |
|---|---|---|
| [0](phase-0-foundations.md) | Safe settings, migrations, user model, Docker, CI | Done |
| [1](phase-1-login-mess-apk.md) | Login, app shell, mess menu, first APK | Built; needs a phone test |
| [2](phase-2-archive.md) | Archive and migration of the live one | Built, and rehearsed on real data; the final import is in phase 4 |
| [3](phase-3-lnf-listings.md) | Lost & Found, Listings | Built; needs a phone test |
| [5](phase-5-trading-notifications.md) | Offers, auctions, notifications | Built, before phase 4; needs a phone test |
| [6](phase-6-careers.md) | Careers: internships, PhDs, conferences and their deadlines | Built, before phase 4; needs a phone test |
| [7](phase-7-events.md) | Back button; Events: clubs, a shared calendar, clashes, reminders | Built, before phase 4; needs a phone test |
| [8](phase-8-archive-features.md) | Archive: search by instructor, uploaders, leaderboard, popular with your batch | Built, before phase 4; needs a phone test |
| [4](phase-4-launch.md) | Deployment and switch-over | In progress: running on the archive Pi; pilot, backups and switch-over to do |

The finished phases are on `main`. Do not merge or branch from `origin/dev`: it has conflict markers committed in it.

## What this is

One app for NISER students that combines four separate projects: the question paper archive (`sdgniser/arc`, the main one, live on the LAN), `sdgniser/lnf`, `sdgniser/listings` and `sdgniser/messmenu`.

## Decided by the user

- **Form:** web app plus an Android APK. iPhones use the web app.
- **Archive:** migrate the live archive into this app.
- **Hosting:** NISER LAN only, on a plain IP over HTTP.
- **Login:** email and password.
- **Course codes:** the archive uses NISER's 2024 codes (P303 is PHY303). Each course keeps its old code, so it can still be found by it. See [phase 2](phase-2-archive.md#recovered-files-and-new-course-codes).

## Architecture

```
Browser ────────────┐
                    ├─ http://<LAN IP> ─ nginx ─┬─ /        React build
APK (Capacitor) ────┘                           ├─ /api/    Django + DRF ─ Postgres
     │                                          ├─ /admin/  moderation
     └─ mess menu: Google Sheet CSV, direct     └─ /media/  uploaded files
```

| Choice | Why |
|---|---|
| `django-rest-knox` tokens, not cookies | One login flow for the web and the APK, which runs on a different origin |
| Frontend bundled inside the APK | Still opens, and shows the mess menu, on mobile data |
| Emailed 6-digit codes, not links | Work the same in the APK and the browser |
| Browsing and downloads open; posting needs login | How the archive works today |
| Own `app.User` instead of `django-authtools` | That package is what stranded `arc` on Django 2.2 |
| SQLite in development, Postgres in Docker | Contributors can start without Docker |

## Working on this machine

- **The real data is on the archive Pi now**, at `http://10.26.152.71:8080`: `ssh archive`, then `~/app`. It was moved there on 2026-12-10, from this laptop's stack. The Pi runs `main` and pulls from `sdgniser/app`, tracking only `main`. It's beside the old archive, which Apache still serves on port 80. Never run `docker compose down -v` there, and don't test there, except to look around without logging in.
- **The laptop's stack on port 8080 is a stale copy**, from 2026-12-10. Don't start it for students. Anything written to it would be lost.
- **Test in a throwaway stack instead.** Write an env file in the scratchpad with new secrets and `APP_PORT=8081`, then use `docker compose -p niser-verify --env-file <file> up --build -d --wait`. Remove it afterwards with the same options and `down -v`.
- **Test in a real browser too**, with `mcr.microsoft.com/playwright:v1.65.2-noble` (already downloaded), `--network host` and `npm i playwright@1.65.2` in a scratchpad folder. Check phone (390px), small phone (320px), desktop and dark mode. Without `EMAIL_HOST`, signup codes are in the backend's log.
- **Backend tests:** `backend/.venv/bin/python manage.py test`, from `backend/`.
- **Android builds:** there's no Java or Android SDK here. Use `ghcr.io/cirruslabs/android-sdk:36` with `--network host`, `-e JAVA_TOOL_OPTIONS=-Djava.net.preferIPv4Stack=true` (otherwise Gradle's download times out), a `niser-gradle-cache` volume for `/root/.gradle`, and `yes | sdkmanager --licenses` first. Then `chown` the build folders back, and delete any APK signed with the real key.
- **The signing key is in `~/niser-app-signing`.** Never print `password.txt`, and never copy the key into the repo or the scratchpad.
- **GitHub:** this clone, `~/Projects/sdgniser-app`, pushes straight to `sdgniser/app` `main` (`origin`), with no PRs: the user is the only one working on it. Since 2026-12-10, Claude pushes each change once it's committed and tested. The old clone, `~/Projects/app`, pushes to the fork `Methaphur/app`; don't use it. A push doesn't deploy: the Pi takes `main` only when someone pulls there. CI results are public through the GitHub API.
- Don't print students' emails or other personal details from the archive data.

## Known limits

- Plain HTTP: passwords cross the LAN unencrypted, and browsers disable service workers, install prompts and push. Alerts in the APK can also be read, or faked, by whoever runs the Wi-Fi.
- Alerts need the APK and campus Wi-Fi. iPhones and browsers only get the notifications page.
- The server address is built into the APK, so a new IP means a new APK, until apps can follow a move. That's planned in [phase 4](phase-4-launch.md#moving-the-server).
- `arc` is AGPL-3.0 and its models are reused here, so this repo should adopt AGPL-3.0. The user has not decided yet.
- Not in v1: iOS app, old reports, Discord posts, timetable.

## To do, outside the phases

- [x] **Archive additions without a moderator** (2026-12-10): new courses and semesters appear at once, and adding one goes straight to it. See [phase 2](phase-2-archive.md#tasks).
- [x] **Add buttons at the top** (2026-12-10): "Add a course" sits beside "Top uploaders", and "Add a semester" sits under the course's name. The semester form starts on the current semester.
- [x] **Camera in the archive** (2026-12-10): "Take a photo" on phones, with each photo becoming a page of the PDF. See [phase 8](phase-8-archive-features.md#tasks). Needs a phone test.
- [x] **Crop and rotate photos** (2026-12-10): a new photo, picked or taken, can be cropped and turned a quarter at a time before it's sent ([PhotoEditor.tsx](../../frontend/src/components/PhotoEditor.tsx), [photoEdit.ts](../../frontend/src/utils/photoEdit.ts)). It's "Crop or rotate" under the photo in Listings, Lost & Found, Careers, events and clubs, and a button on each page of an archive upload. Editing again starts from the original, so nothing is lost. Done in the browser, with no new package. PNGs stay PNGs; the rest become JPEGs, at most 3000 px. Photos already on the server can't be edited. Checked in Chromium at 390 px, 320 px and desktop, light and dark; needs a phone test, dragging with a finger.
- [x] **Light and dark toggle:** the You page offers System, Light and Dark, and remembers the choice ([ThemeChoice.tsx](../../frontend/src/components/ThemeChoice.tsx)). Checked in Chromium; needs a phone test.
- [x] **Usage counts** (2026-12-11): how many people used the app and each section in a day, week and month, by website or Android app and the app's build. Each phone or browser remembers which periods it's been counted in and says which are new ([usage.ts](../../frontend/src/utils/usage.ts)); the server adds one ([usage.py](../../backend/app/usage.py)) and keeps nothing about the person. The report is sent without the login. Only superusers see it, in the admin site, read-only. There's no notice or switch in the app, by the user's choice. Checked in Chromium; the Android part (platform and build) needs a phone test with a new APK.
