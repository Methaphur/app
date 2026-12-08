# NISER App: plan and status

Read this first, then the file for the current phase. Tick tasks off as they are finished and verified, and keep the status table current.

| Phase | Delivers | Status |
|---|---|---|
| [0](phase-0-foundations.md) | Safe settings, migrations, user model, Docker, CI | Done; CI not yet run on GitHub |
| [1](phase-1-login-mess-apk.md) | Login, app shell, mess menu, first APK | Built; needs SMTP and a phone test |
| [2](phase-2-archive.md) | Archive and migration of the live one | Needs the user's go-ahead |
| [3](phase-3-lnf-listings.md) | Lost & Found, Listings | Not started |
| [4](phase-4-launch.md) | Deployment and switch-over | Not started |

Work happens on the `foundations` branch, cut from `main`. Do not merge or branch from `origin/dev`: it has conflict markers committed in it.

## What this is

One app for NISER students that combines four separate projects: the question paper archive (`sdgniser/arc`, the main one, live on the LAN), `sdgniser/lnf`, `sdgniser/listings` and `sdgniser/messmenu`.

## Decided by the user

- **Form:** web app plus an Android APK. iPhones use the web app.
- **Archive:** migrate the live archive into this app.
- **Hosting:** NISER LAN only, on a plain IP over HTTP.
- **Login:** email and password.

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

## Known limits

- Plain HTTP: passwords cross the LAN unencrypted, and browsers disable service workers, install prompts and push.
- The server address is built into the APK, so a new IP means a new APK.
- `arc` is AGPL-3.0 and its models are reused here, so this repo should adopt AGPL-3.0. The user has not decided yet.
- Not in v1: push notifications, iOS app, archive recommendations, old reports, Discord posts, timetable.
