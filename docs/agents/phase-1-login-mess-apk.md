# Phase 1: Login, app shell, mess menu, first APK

**Goal:** a student can sign up, log in and see today's menu, in a browser and in the APK.

## Tasks

- [x] **Auth API:** signup (`@niser.ac.in` only), verify, resend, login, logout, password reset, `me`. Create a `Profile` with each user, because `lnf` and `listings` posts belong to a `Profile`. Codes are stored hashed, expire, and allow few attempts; endpoints are rate-limited; replies don't reveal whether an email is registered.
- [x] **Frontend base:** Vite `base: '/'`, TanStack Query, one API client in `src/api/client.ts`. Replace the login in `src/datastore/authStore.ts`, which never worked: it sends no CSRF token and swallows errors.
- [x] **Shell:** bottom navigation on phones, side rail on desktop, light and dark. Keep MUI, Zustand and React Router. NISER orange is `#F7941D`.
- [x] **Mess menu page** (below).
- [x] **APK:** Capacitor with `androidScheme: 'http'` and cleartext allowed, built in GitHub Actions. This machine has no Java or Android SDK.

## Mess menu data

A Google Form fills a Google Sheet, which is published as CSV. Leave that workflow alone. The browser fetches the CSV directly (CORS is `*`, confirmed 2026-12-07); there is no backend part.

- URL: the `csvUrl` constant in `script.js` of `sdgniser/messmenu` (MIT, so keep the copyright notice with ported code).
- Columns: `Timestamp, Day, Breakfast, Lunch, Snacks, Dinner`. `Day` is a full English weekday. `Snacks` was empty on every row.
- Meals are comma-separated dishes, sometimes ending in a full stop.
- `Timestamp` is `M/D/YYYY H:mm:ss`, and is when the form was filled, not the day served. The original takes the week from the first row's timestamp.
- The sheet is cleared weekly, so handle an empty sheet, missing days and last week's data.
- Cache the last good copy and show it when offline.

## Still open

Everything above is built, and tested in a browser against Docker. These need the user:

- [x] SMTP details in the user's `.env`. A real signup code has arrived. Without them, emails appear in `docker compose logs backend`.
- [x] Pushed to `main` on the user's fork, `Methaphur/app`. CI and the APK build pass. The user pushes, as this machine's shell has no GitHub login.
- [ ] A repository variable `SERVER_URL` on GitHub, such as `http://10.0.0.5:8080`, for the APK to connect to.
- [ ] On a real phone: log in on campus Wi-Fi, and see the menu on mobile data.

## Notes for later work

- **Keep the APK's `targetSdkVersion` at 36.** Set in `variables.gradle`, and used in `app/build.gradle`. From 37, Android 17 blocks the LAN until the user grants a permission.
- The APK's pages are on `http://localhost`, the only origin allowed in `CORS_ALLOWED_ORIGINS`.
- Signing up and resetting store nothing until the code is confirmed; `backend/app/auth.py` explains why.
- Rate limits live in the cache, which is in Postgres so that all gunicorn workers share it.
- New pages go in `frontend/src/pages/`. Requests go through `frontend/src/api/client.ts`.
- **The logo** is the Meditation Centre on its hill: `frontend/public/logo.svg`. Android has copies in `ic_launcher_foreground.xml` and the `splash.png` files, and an outline in `ic_launcher_monochrome.xml` and `ic_alert.xml`. `apple-touch-icon.png` must not have rounded corners, as iPhones round them.
