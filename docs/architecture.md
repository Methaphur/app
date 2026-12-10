# Architecture

How the NISER App is put together: what runs where, how the parts talk to each other, and why it's built this way. For setting it up, see the [README](../README.md). For the plan and its decisions, see [docs/agents](agents/README.md).

The diagrams are [Mermaid](https://mermaid.js.org/). GitHub draws them. In VS Code, install the *Markdown Preview Mermaid Support* extension to see them in the preview.

**Contents**

1. [The big picture](#1-the-big-picture)
2. [Deployment](#2-deployment)
3. [Backend](#3-backend)
4. [Data model](#4-data-model)
5. [Logging in](#5-logging-in)
6. [Notifications and alerts](#6-notifications-and-alerts)
7. [Files and photos](#7-files-and-photos)
8. [Frontend](#8-frontend)
9. [The Android app](#9-the-android-app)
10. [Development, testing and CI](#10-development-testing-and-ci)
11. [Security](#11-security)
12. [Known limits](#12-known-limits)
13. [Where things are](#13-where-things-are)

---

## 1. The big picture

One app combines four older NISER projects (the question paper archive `arc`, `lnf`, `listings` and `messmenu`) and adds Careers, Events and Notifications. It's a **React single-page app** talking to a **Django REST API**. The same React build runs in the browser and, wrapped by **Capacitor**, as an **Android APK**.

```mermaid
flowchart LR
    subgraph devices["Students' devices"]
        browser["Browser<br/>web app"]
        apk["Android APK<br/>Capacitor"]
    end

    subgraph lan["NISER LAN server · Docker Compose"]
        nginx["web<br/>nginx"]
        django["backend<br/>Django + gunicorn"]
        db[("db<br/>Postgres 17")]
        media[("media<br/>uploaded files")]
    end

    sheet["Google Sheet<br/>mess menu CSV"]
    smtp["Mail server<br/>SMTP"]

    browser -- "HTTP" --> nginx
    apk -- "HTTP · campus Wi-Fi only" --> nginx
    browser -- "HTTPS · direct" --> sheet
    apk -- "HTTPS · direct" --> sheet
    nginx -- "/api/ · /admin/" --> django
    nginx -. "reads" .-> media
    django --> db
    django -- "writes" --> media
    django -- "sign-up codes · moderator emails" --> smtp
```

The main decisions:

| Decision | Why |
|---|---|
| Web app plus an Android APK, no iOS app | iPhones use the web app |
| Hosted on the NISER LAN, on a plain IP over HTTP | Where the archive already lives. It's also behind several of the [known limits](#12-known-limits) |
| One React build for both the web and the APK | One codebase. The APK carries its own copy, so it opens without the server |
| The mess menu is read straight from Google Sheets | It works on mobile data, off campus, without our server |
| Tokens (`django-rest-knox`), not cookies | The APK runs on a different origin. One login flow serves both |
| No background workers, cron or message queue | Deferred work runs [when requests arrive](#deferred-work-without-a-background-worker) instead, so there's less to run and look after |

---

## 2. Deployment

[`compose.yml`](../compose.yml) runs three containers, built from one multi-stage [`docker/Dockerfile`](../docker/Dockerfile).

```mermaid
flowchart TB
    port(["Host port APP_PORT · default 8080"])

    subgraph compose["docker compose"]
        web["<b>web</b><br/>nginx:stable-alpine<br/>React build + Django static files"]
        backend["<b>backend</b><br/>python:3.14-slim<br/>gunicorn · 3 workers · :8000"]
        db["<b>db</b><br/>postgres:17-alpine"]
    end

    vdb[("volume: db")]
    vmedia[("volume: media")]

    port --> web
    web -- "proxy /api/ and /admin/" --> backend
    backend -- "DATABASE_URL" --> db
    db --- vdb
    backend -- "read-write /srv/media" --- vmedia
    web -- "read-only /srv/media" --- vmedia
```

### The Dockerfile's stages

```mermaid
flowchart LR
    fe["<b>frontend</b><br/>node:24-alpine<br/>npm ci · npm run build"] -- "dist/" --> web
    py["<b>backend</b><br/>python:3.14-slim<br/>pip install · collectstatic"] -- "staticfiles/" --> web["<b>web</b><br/>nginx"]
    py --> run["backend image runs:<br/>migrate → createcachetable → gunicorn"]
```

- **Start order** follows health checks: `db` must answer `pg_isready`, then `backend` must answer `/api/health/`, then `web` starts.
- The backend **runs migrations every time it starts**, and runs as an unprivileged `niser` user.
- **Data** is in two named volumes, `db` and `media`. `docker compose down -v` deletes them.
- **Settings** come from `.env` (see [`.env.example`](../.env.example)): secrets, allowed hosts, the port, SMTP and moderators' emails.

### How nginx routes requests

[`docker/nginx.conf`](../docker/nginx.conf):

| Path | Goes to | Notes |
|---|---|---|
| `/` | `/srv/app` (the React build) | Unknown paths get `index.html`, for client-side routing. `no-cache` |
| `/assets/` | `/srv/app/assets` | File names contain a content hash, so they're cached for a year |
| `/static/` | Django's collected static files | For the admin site |
| `/media/` | The `media` volume | Only PDFs and images open in the browser. Everything else is sent as a download |
| `/protected/` | The `media` volume | `internal`: only reachable through Django's `X-Accel-Redirect` ([§7](#7-files-and-photos)) |
| `/api/`, `/admin/` | `backend:8000` | `X-Forwarded-For` is overwritten, so clients can't fake their IP for rate limits |

Every response gets `X-Content-Type-Options: nosniff`. App pages also get `X-Frame-Options: DENY`. Uploads are limited to 55 MB, a little over the app's own 50 MB limit, so that people see the app's message rather than nginx's.

---

## 3. Backend

Django 5.2 with Django REST Framework, in [`backend/`](../backend). Every app's API is mounted under `/api/` in [`app/urls.py`](../backend/app/urls.py).

| Django app | API prefix | What it holds |
|---|---|---|
| [`app`](../backend/app) | `/api/auth/`, `/api/health/` | The project itself: settings, the `User` model, `Profile`, `School`, `Batch`, `Course`, the shared `Post` base, auth, photo cleaning, throttles |
| [`archive`](../backend/archive) | `/api/archive/` | Courses' semesters (`Itr`), files, comments, reports. The importer for the old archive |
| [`lnf`](../backend/lnf) | `/api/lnf/` | Lost & Found items |
| [`listings`](../backend/listings) | `/api/listings/` | Listings, offers, auctions and bids |
| [`careers`](../backend/careers) | `/api/careers/` | Opportunities, saved opportunities, deadline reminders |
| [`clubs`](../backend/clubs) | `/api/events/` | Clubs, venues, periods (exams, holidays), events, series, interest, clashes, `.ics` calendars |
| [`notifications`](../backend/notifications) | `/api/notifications/` | Notifications, preferences, following listings, phone alerts |

The Django admin at `/admin/` is the moderation tool. It's where courses and semesters are fixed or hidden (people add them, and they appear at once), and where clubs, venues, periods and staff are managed.

### How the apps depend on each other

```mermaid
flowchart TB
    subgraph features["Feature apps"]
        direction LR
        archive["<b>archive</b>"]
        lnf["<b>lnf</b>"]
        listings["<b>listings</b>"]
        careers["<b>careers</b>"]
        clubs["<b>clubs</b>"]
    end
    notifications["<b>notifications</b><br/>models · events.py"]
    app["<b>app</b><br/>User · Profile · School · Course<br/>Post base · auth · photos · throttles"]

    lnf & listings & careers & clubs -- "events.*()" --> notifications
    features -- "all build on" --> app
    notifications --> app
```

Every feature app builds on `app`. All but `archive` call [`notifications/events.py`](../backend/notifications/events.py), for example `events.new_item()`, `events.bid_made()` or `events.event_soon()`. `notifications` in turn has foreign keys to `Listing`, `lnf.Item`, `Opportunity` and `Event`, which give each notification its link.

The feature apps call `events.*()` **inside the same transaction** as the change. People are only told about things that were really saved.

### What the post boards share

Lost & Found, Listings and Careers are all "posts". They share code from [`app/posts.py`](../backend/app/posts.py) and the abstract `Post` model:

```mermaid
classDiagram
    class Post {
        <<abstract>>
        op, a Profile
        phone
        other_contact
        hidden
        created
    }
    class LnfItem["lnf.Item"] {
        kind, lost or found
        category, location, date
        photo, claimed
    }
    class Listing {
        title, category, price
        location, condition
        photo, sold, buyer
    }
    class Opportunity {
        category, title, organisation
        deadline, link, photo, closed
    }
    Post <|-- LnfItem
    Post <|-- Listing
    Post <|-- Opportunity
```

The views and serializers are shared too: `PostView`, `PostList` and `PostSerializer`.

- **Anyone can read** posts without logging in. **Only the owner** can change or delete one (`IsOwnerOrReadOnly`), and hidden posts are shown only to their owner.
- **Writes are limited** to 60 an hour for each person (`PostThrottle`).
- **Contact details** (name, email, phone) are only in the detail view, never in lists, so nobody can collect them all at once.
- **Photos** are replaced and deleted safely. The old file is deleted once the transaction commits.

### Permissions and rate limits

- Default: `IsAuthenticatedOrReadOnly`. Browsing and downloads are open, and posting needs a login, as in the old archive.
- Events use `ManagesOrReadOnly`: only a club's managers edit its events.
- `ContributionThrottle` limits writes for each user. Reads aren't limited.
- Auth has its own limits: for each IP, for each login, and for each email address hourly and daily. That stops the app being used to spam someone with codes.
- With Postgres, rate limits are counted in a **database cache table**, which all 3 gunicorn workers share. Development uses the in-memory cache.

### Deferred work without a background worker

There's no Celery, cron or scheduler. Work that falls due over time runs when a request comes in that could show its result:

```mermaid
flowchart LR
    subgraph triggers["Requests that trigger it"]
        l["GET /api/listings/…"]
        n["GET /api/notifications/<br/>GET …/unread/ (every 60 s per logged-in tab)"]
        a["GET /api/notifications/alerts/<br/>(each phone, every ≥15 min)"]
    end
    settle["auctions.settle()<br/>close auctions that have ended,<br/>warn when one is about to end"]
    catch["catch_up()"]
    dl["careers.reminders.send_due()<br/>deadlines 7 days and 1 day ahead, from 9 am"]
    ev["clubs.reminders.send_due()<br/>2 h before, or 8 pm the evening<br/>before for early events"]

    l --> settle
    n --> catch
    a --> catch
    catch --> settle & dl & ev
```

Each job is **safe to run from several requests at once**. Each claims its row with a conditional `UPDATE`, and only the request that changes it sends anything. Because logged-in browsers ask for their unread count every minute, in practice these run often.

---

## 4. Data model

Simplified, with the main relations only. The `app` and `archive` tables keep the old `arc` schema's names (`op`, `appr`, `Itr`, `fl`) so that its data can be imported.

### People and the archive

```mermaid
erDiagram
    User ||--|| Profile : has
    Profile }o--o| School : in
    Profile }o--o| Batch : joined
    School ||--o{ Course : offers
    Profile |o--o{ Course : suggested
    Course ||--o{ Itr : "semesters taught"
    Itr ||--o{ ArchiveItem : files
    ArchiveItem ||--o{ SolItem : "solutions"
    Itr ||--o{ Comment : has
    User ||--o{ Comment : wrote
    ArchiveItem ||--o{ ItemReport : reported
    Comment ||--o{ CommentReport : reported

    User {
        string email UK
        string name
        bool is_staff
    }
    Course {
        string code
        string name
        bool appr "hidden when unticked"
    }
    Itr {
        string sem "semester"
        string year
        string inst "instructor"
        bool appr "hidden when unticked"
    }
    ArchiveItem {
        file fl "the file"
        string name
        text desc
    }
```

### Posts and trading

```mermaid
erDiagram
    Profile ||--o{ LnfItem : posts
    Profile ||--o{ Listing : sells
    Profile ||--o{ Opportunity : shares
    Listing }o--|| ListingType : "category"
    Listing }o--|| Condition : "condition"
    Listing }o--|| Location : "location"
    Listing ||--o{ Offer : receives
    Listing ||--o| Auction : "may be sold by"
    Auction ||--o{ Bid : receives
    Profile ||--o{ Offer : makes
    Profile ||--o{ Bid : makes
    Opportunity ||--o{ Saved : "saved by users"
```

A listing is sold either through offers, which the seller accepts, or through an auction, with an optional buy-out price. `Saved` links a `User` to each opportunity they want deadline reminders for.

### Events

```mermaid
erDiagram
    Club }o--o{ User : "managed by"
    Club ||--o{ Subscription : "followed through"
    User ||--o{ Subscription : has
    Club ||--o{ Event : holds
    Event }o--o| Venue : "held at"
    Event }o--o| Series : "repeats as"
    Event ||--o{ Interest : "has"
    User ||--o{ Interest : shows
    Period {
        string name
        string kind "exams, holiday or other"
        date first_day
        date last_day
    }
```

`Period` stands alone and is drawn on the calendar. While a club plans an event, `/api/events/clashes/` lists whatever else is on at the same time (those at the same venue first), any exams or holidays then, and everything else that day. Clubs are only warned: they can still hold events at the same time.

### Notifications

```mermaid
erDiagram
    User ||--o| Preferences : has
    User ||--o{ Notification : receives
    User ||--o{ Follow : "follows or mutes"
    Listing ||--o{ Follow : has
    Notification }o--o| Listing : "about"
    Notification }o--o| LnfItem : "about"
    Notification }o--o| Opportunity : "about"
    Notification }o--o| Event : "about"
    KnoxToken ||--o| Device : "phone for"
    User ||--o{ KnoxToken : "logged in as"
```

A `Notification` points to at most one of `Listing`, `lnf.Item`, `Opportunity` or `Event`, which gives its link. Notifications are deleted after 30 days.

---

## 5. Logging in

Only `@niser.ac.in` addresses can sign up. The address is proved with a **6-digit emailed code**, not a link, because a code works the same in the APK and the browser.

```mermaid
sequenceDiagram
    autonumber
    actor S as Student
    participant A as App (web or APK)
    participant D as Django
    participant M as Mail server

    S->>A: Enters @niser.ac.in email
    A->>D: POST /api/auth/signup/
    D->>D: Rate limits per IP and per email
    D->>D: EmailCode.issue(): store HMAC of code
    D->>M: "123456 is your sign-up code"
    D-->>A: 204
    M-->>S: Email
    S->>A: Code, name, password
    A->>D: POST /api/auth/signup/confirm/
    D->>D: EmailCode.redeem(): ≤5 tries, 15 min, once only
    D->>D: Create User, issue knox token
    D-->>A: { token, user }
    A->>A: Keep session in localStorage (zustand)
    A->>D: Later requests: Authorization: Token …
```

- **Signing up with an existing address** sends an email saying so, instead of a code. The response is the same either way, so the form doesn't reveal who has an account.
- **Codes** are stored only as salted HMACs, with one live code per address and purpose.
- **Tokens** last 90 days and renew while the app is in use (at most once a day). Logging out deletes the token. **Resetting the password** deletes every token, which logs the account out everywhere.
- On a **401**, the frontend drops the session, unless someone has logged in again in the meantime.

---

## 6. Notifications and alerts

### How a notification is made

```mermaid
flowchart LR
    change["A change is saved<br/>e.g. a new bid"] --> ev["events.bid_made()"]
    ev --> who["Who should hear?<br/>seller · other bidders ·<br/>followers − muted"]
    who --> pref{"Each person's level<br/>for this kind"}
    pref -- "off" --> drop["Nothing"]
    pref -- "app" --> inapp["Notification<br/>alert = false"]
    pref -- "phone" --> phone["Notification<br/>alert = true"]
    inapp & phone --> page["Notifications page<br/>and unread badge"]
    phone --> poll["Picked up by the<br/>Android app's poll"]
```

There are 15 kinds, in four groups. Each has a default level that people can change in **You → Notifications → Settings**:

| Group | Kinds | Default |
|---|---|---|
| New posts | `new_listing`, `new_lnf`, `new_opportunity`, `new_event` | Off. Can be filtered by category, price and keywords |
| Clubs and events | `club_event`, `event_changed`, `event_soon` | Phone |
| Careers | `deadline` | Phone |
| Selling | `offer`, `bid`, `auction_over` | Phone |
| Buying | `rival_bid`, `auction_news`, `offer_news`, `ending_soon` | Phone (`ending_soon`: app) |

People can also set **quiet hours**, during which phones get no alerts.

### Phone alerts without push

The server is only on the LAN, so Firebase push isn't an option. Instead, the APK **polls** the server in the background with Android's WorkManager:

```mermaid
sequenceDiagram
    autonumber
    participant UI as React (AlertManager)
    participant P as AlertsPlugin.java
    participant W as WorkManager (AlertWorker)
    participant D as Django
    participant N as Android notifications

    UI->>D: POST /api/notifications/device/ (with login token)
    D-->>UI: Device token, good only for alerts
    UI->>P: start(account, server, deviceToken)
    UI->>P: schedule(minutes ≥ 15)
    P->>W: Periodic work, unmetered network only

    loop Every N minutes, on Wi-Fi, even with the app closed
        W->>D: GET /api/notifications/alerts/?after=lastId<br/>Authorization: Device …
        D->>D: catch_up() · skip during quiet hours
        D-->>W: New alerts, oldest first
        W->>N: Show each on its channel<br/>(listings, lnf, careers, events, selling, buying)
    end

    N->>UI: Tap → "open" { path, id }
    UI->>UI: Check the path is allowed, navigate
    UI->>D: Mark read
```

- The **device token** is separate from the login token on purpose. It travels unencrypted over whatever Wi-Fi the phone is on, so it can do nothing except read alerts. It's deleted with its login.
- The server holds back notifications for 5 seconds before handing them to phones. Rows saved at the same moment can commit out of order, and phones only ask for IDs above the last one they saw.
- Browsers and iPhones don't get alerts. They see the notifications page and an unread badge, which is checked every minute.

---

## 7. Files and photos

There are two kinds of upload, handled differently.

**Archive files** (PDFs, images, office documents, notebooks… up to 50 MB) are checked against a list of allowed extensions, and their first bytes are checked against each type's signature. Downloads go through Django, which decides who may have the file, and nginx, which sends it:

```mermaid
sequenceDiagram
    participant C as Client
    participant N as nginx
    participant D as Django
    participant V as media volume

    C->>N: GET /api/archive/files/42/MTH101-2024-FA.pdf
    N->>D: proxy
    D->>D: Is the file, its semester and its course approved?
    D-->>N: 200 + X-Accel-Redirect: /protected/<stored name><br/>Content-Disposition: inline or attachment
    N->>V: read (internal location)
    N-->>C: The file, under a readable name
```

In development (`DEBUG`), Django sends the file itself.

**Photos** on posts, events and clubs go through [`app/photos.py`](../backend/app/photos.py). Each one is decoded with Pillow, checked for size and for "decompression bombs", rotated the right way up, shrunk to at most 1280 px, and **saved again as a new JPEG** under a random name. That proves it's an image and removes its metadata, such as where the photo was taken.

---

## 8. Frontend

React 18 + TypeScript, built with Vite, using MUI (Material UI) components. In [`frontend/src/`](../frontend/src).

```mermaid
flowchart TB
    main["main.tsx<br/>Theme · React Query · Router"] --> App["App.tsx<br/>routes"]
    App --> NavTracker & AlertManager["AlertManager<br/>(Android only)"] & BackButton["BackButton<br/>(Android only)"]
    App --> Shell["AppShell<br/>bottom bar on phones · side rail on desktop"]
    Shell --> pages

    subgraph pages["pages/"]
        mess["MessPage"]
        arch["archive/*"]
        lnfp["lnf/*"]
        lst["listings/*"]
        car["careers/*"]
        evp["events/*"]
        notp["notifications/*"]
        acct["Login · Signup · Reset · More"]
    end

    pages --> comps["components/<br/>forms · posts/* shared by the boards"]
    pages --> hooks["React Query hooks"]
    hooks --> api["api/*.ts<br/>one module per backend app"]
    api --> client["api/client.ts<br/>fetch · token · timeouts · errors"]
    client --> server[("/api/ on the server")]
    mess --> sheet[("Google Sheet CSV<br/>+ localStorage copy")]

    stores["datastore/ (zustand, persisted)<br/>authStore · alertStore"] -.-> client & AlertManager
```

| Concern | How |
|---|---|
| **Routing** | `react-router-dom`. Public pages to read. Pages to post, edit and see notifications are wrapped in `RequireLogin` |
| **Server state** | TanStack React Query. `networkMode: 'always'`, because being on the LAN and being online aren't the same thing. 60 s stale time, one retry |
| **Client state** | zustand, kept in `localStorage`: the session (`niser-session`) and alert settings (`niser-alerts`) |
| **API calls** | [`api/client.ts`](../frontend/src/api/client.ts): adds `Authorization: Token …`, times out after 20 s (10 min for uploads), and turns DRF errors into `ApiError` with errors for each field. A non-JSON answer, such as a Wi-Fi login page, counts as "can't reach the server" |
| **Server address** | Empty on the web (same origin). Built into the APK from `VITE_SERVER_URL` |
| **Mess menu** | Fetched straight from a published Google Sheet, parsed with PapaParse, with the last copy kept in `localStorage` for when it's offline |
| **Shared post UI** | `components/posts/`: filters, results, detail view, owner actions, photo and contact fields, used by Lost & Found, Listings and Careers |
| **Layout** | A bottom navigation bar under 900 px, a 232 px side rail above. Safe-area padding for phones with notches |
| **Light and dark** | [`theme.ts`](../frontend/src/theme.ts) has both, chosen by a class on `<html>`. The You page offers System, Light and Dark ([`ThemeChoice.tsx`](../frontend/src/components/ThemeChoice.tsx)). MUI keeps the choice in `localStorage` (`mui-mode`). A script in `index.html` sets the class before the app starts, so the other theme never flashes. `ThemeColor` colours the browser's bar to match |

---

## 9. The Android app

[`frontend/android/`](../frontend/android) is a Capacitor 9 project (`in.ac.niser.sdg.app`). It loads the **same React build, bundled inside the APK**, so it opens, and shows the mess menu, without the server.

```mermaid
flowchart LR
    subgraph apk["APK"]
        web["WebView<br/>React build from dist/"]
        bridge["Capacitor bridge"]
        plugin["AlertsPlugin.java"]
        alerts["Alerts.java<br/>HTTP poll · channels · notifications"]
        worker["AlertWorker.java<br/>WorkManager"]
        backbtn["@capacitor/app<br/>back button"]
    end
    web <--> bridge
    bridge <--> plugin --> alerts
    worker --> alerts
    bridge <--> backbtn
    alerts -- "HTTP, cleartext" --> server[("NISER server")]
```

- **Cleartext HTTP** is allowed (`androidScheme: 'http'`), because the server has no HTTPS, and an `https://` page may not call an `http://` server.
- **CORS** allows only `http://localhost` (the APK's origin) on `/api/`. The website shares the server's origin and needs no CORS.
- **The back button** follows [`navigation/back.ts`](../frontend/src/navigation/back.ts): close a dialog, then close an open panel, then go back, then go to the mess menu, then leave the app.
- **Tapped alerts** may only open paths that match a short allow-list, because other apps on the phone can send ours an intent too.

---

## 10. Development, testing and CI

```mermaid
flowchart LR
    subgraph dev["Development"]
        vite["Vite :5173"] -- "proxy /api /admin /media /static" --> rs["runserver :8000"]
        rs --> sqlite[("SQLite")]
        rs -. "emails printed" .-> console["terminal"]
    end
    subgraph prod["Production"]
        ng["nginx :80"] --> gu["gunicorn :8000"] --> pg[("Postgres")]
    end
```

| | Development | Production (Docker) |
|---|---|---|
| Frontend | Vite dev server | Static build served by nginx |
| Backend | `manage.py runserver`, `DEBUG` on | gunicorn, `DEBUG` off |
| Database | SQLite | Postgres 17 |
| Emails | Printed to the terminal | SMTP, or the log if `EMAIL_HOST` is empty |
| File downloads | Django sends them | nginx, through `X-Accel-Redirect` |
| Rate limit counts | In memory | Database cache table |

**Tests:** Django's test runner for the backend (`manage.py test`, test files in each app) and Vitest for the frontend's logic (`*.test.ts`).

**GitHub Actions:**

| Workflow | Runs on | Does |
|---|---|---|
| [`ci.yml`](../.github/workflows/ci.yml) | Pushes to `main`, PRs | Backend: checks for missing migrations, then runs the tests against Postgres. Frontend: lint, tests, build. Docker: builds the `web` image |
| [`apk.yml`](../.github/workflows/apk.yml) | Pushes to `main`, PRs, manual | Builds the frontend with `SERVER_URL`, then `cap sync` and `gradlew assembleDebug`. Uploads the debug APK as a download |

---

## 11. Security

| Threat | What the app does |
|---|---|
| Uploaded files running as part of the app | Archive files are checked by extension and signature. Anything but PDFs and images is sent as a download. `nosniff` everywhere. Photos are re-encoded |
| Location and other data in photos | Removed by re-encoding |
| Collecting everyone's contact details | Contact details are only on detail pages, never in lists |
| Guessing codes or passwords | HMAC-stored codes, 5 tries, 15 minutes. Rate limits per IP, per login and per email |
| Faked IPs to dodge rate limits | nginx overwrites `X-Forwarded-For`. DRF trusts exactly one proxy |
| A stolen device token | Can only read alerts. It's deleted with its login |
| Other apps opening pages in ours | Alert paths are checked against an allow-list |
| Wrong or unwanted archive content | New courses and semesters appear at once, and moderators are emailed. Unticking Appr hides one, with its files, from the API and from downloads |
| Secrets | Only in `.env` (mode 600), never in the image. Django refuses to start without `DJANGO_SECRET_KEY` unless `DEBUG` is on |

---

## 12. Known limits

- **Plain HTTP.** Passwords cross the LAN unencrypted. Browsers turn off service workers, install prompts and web push on HTTP sites.
- **Alerts need the APK and campus Wi-Fi.** They are polled, at most every 15 minutes, and whoever runs the Wi-Fi could read or fake them.
- **The server address is built into the APK.** A new IP means a new APK, and test builds are signed with a new key each time, so they must be uninstalled first.
- **Deferred work needs traffic.** Auctions close and reminders go out on the next request that triggers them, which is usually within a minute.
- **Licensing:** `arc` is AGPL-3.0 and its models are reused here. Which licence this repo adopts is still to be decided.

---

## 13. Where things are

```
.
├── compose.yml               three services: db, backend, web
├── docker/
│   ├── Dockerfile            stages: frontend → backend → web
│   └── nginx.conf            routing, caching, file headers
├── backend/                  Django project
│   ├── app/                  settings, urls, User/Profile/Course, auth, Post base, photos, throttles
│   ├── archive/              question papers; importer.py + import_arc command for the old archive
│   ├── lnf/                  Lost & Found
│   ├── listings/             listings, offers, auctions.py
│   ├── careers/              opportunities, reminders.py
│   ├── clubs/                clubs, events, clashes, ics.py, reminders.py   (API: /api/events/)
│   └── notifications/        events.py (who hears what), preferences, phone alerts
├── frontend/
│   ├── src/
│   │   ├── api/              one module per backend app, plus client.ts
│   │   ├── components/       AppShell, forms, posts/* shared by the boards
│   │   ├── datastore/        zustand stores (session, alert settings)
│   │   ├── native/           the bridge to AlertsPlugin
│   │   ├── navigation/       history tracking, Android back button
│   │   └── pages/            one folder per section
│   ├── android/              Capacitor project; AlertsPlugin, Alerts, AlertWorker
│   └── capacitor.config.ts
├── .github/workflows/        ci.yml, apk.yml
└── docs/
    ├── architecture.md       this file
    └── agents/               the plan, phase by phase
```
