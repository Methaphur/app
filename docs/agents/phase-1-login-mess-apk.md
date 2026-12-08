# Phase 1: Login, app shell, mess menu, first APK

**Goal:** a student can sign up, log in and see today's menu, in a browser and in the APK.

## Tasks

- [ ] **Auth API:** signup (`@niser.ac.in` only), verify, resend, login, logout, password reset, `me`. Create a `Profile` with each user, because `lnf` and `listings` posts belong to a `Profile`. Codes are stored hashed, expire, and allow few attempts; endpoints are rate-limited; replies don't reveal whether an email is registered.
- [ ] **Frontend base:** Vite `base: '/'`, TanStack Query, one API client in `src/api/client.ts`. Replace the login in `src/datastore/authStore.ts`, which never worked: it sends no CSRF token and swallows errors.
- [ ] **Shell:** bottom navigation on phones, side rail on desktop, light and dark. Keep MUI, Zustand and React Router. NISER orange is `#F7941D`.
- [ ] **Mess menu page** (below).
- [ ] **APK:** Capacitor with `androidScheme: 'http'` and cleartext allowed, built in GitHub Actions. This machine has no Java or Android SDK.

## Mess menu data

A Google Form fills a Google Sheet, which is published as CSV. Leave that workflow alone. The browser fetches the CSV directly (CORS is `*`, confirmed 2026-12-07); there is no backend part.

- URL: the `csvUrl` constant in `script.js` of `sdgniser/messmenu` (MIT, so keep the copyright notice with ported code).
- Columns: `Timestamp, Day, Breakfast, Lunch, Snacks, Dinner`. `Day` is a full English weekday. `Snacks` was empty on every row.
- Meals are comma-separated dishes, sometimes ending in a full stop.
- `Timestamp` is `M/D/YYYY H:mm:ss`, and is when the form was filled, not the day served. The original takes the week from the first row's timestamp.
- The sheet is cleared weekly, so handle an empty sheet, missing days and last week's data.
- Cache the last good copy and show it when offline.

## Needed from the user

SMTP details for sending codes. Until then, emails print to the console.

## Done when

- Backend tests cover non-NISER emails, wrong, expired and reused codes, repeated guesses and logout.
- The whole flow works by hand against `docker compose up`, at phone and desktop widths.
- On a real phone, the APK logs in on campus Wi-Fi and shows the menu on mobile data.
