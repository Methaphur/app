# Phase 7: Back button and Events

**Goal:** back goes somewhere sensible on every page, and clubs share one calendar of events that students can follow.

Built before phase 4, the launch.

## Tasks

- [x] **Back:** in-page "Back" buttons go back instead of adding a page, and saving, deleting or logging in leaves no page twice in the history.
- [x] **Android back:** the back button and gesture close a dialog or menu first, then go back, then to Mess, and on Mess put the app in the background.
- [x] **Clubs:** moderators add clubs and name their managers. Students subscribe to clubs.
- [x] **Events:** managers post events for their clubs, once or repeating weekly or fortnightly. A calendar of the month, and a list.
- [x] **Clashes:** the form warns about events at the same time, the same venue at the same time, and exam weeks or holidays, but never stops anyone posting.
- [x] **Calendars:** "Add to Google Calendar" on each event, and a feed of each club's events for phone calendar apps.
- [x] **Notifications:** subscribers are told of new events, and of changes. "Interested" people get a reminder before an event.

## Decided by the user

- **Moderators add clubs** in the admin site and name each club's managers. Only managers post for a club.
- **Events live in this app.** The old event-management site, built on clubs' Google Calendars, is moot.
- **Clashes only warn.** Clubs can still book the same slot.
- **Whole-club calendars are a `.ics` feed.** The server is on the LAN, so Google can't subscribe to it. A phone app such as ICSx⁵ can, on campus Wi-Fi, or the file can be imported once.
- **In v1:** venues and venue clashes, "Interested" with reminders, exam weeks and holidays on the calendar, and repeating events.

## How it works

### Back

- **The app keeps its own record of the history** (`frontend/src/navigation/`), because the browser won't say what going back would lead to. `useGoBack()` goes back if the page was opened from where it's going, so a list keeps its filters and scroll, and otherwise replaces the page. Use it, not `navigate()`, when a page is left for good, such as after saving or deleting.
- **Android's back button** is handled by `BackButton.tsx` with `@capacitor/app`. It closes the top MUI dialog or menu by sending it Escape, so new dialogs need nothing extra. Parts of a page that back should close, such as a form that opens in place, call `useBackHandler(open, close)`.
- On the web, back only moves between pages. A dialog closes with its page.

### Events

- The Django app is `clubs`, because `notifications.events` already has the name. The API is at `/api/events/`.
- **A club's managers** are chosen in the admin site. They post its events and change what it says about itself. A hidden club hides its events too.
- **Each time a series is on is an `Event`**, linked to a `Series`. So the calendar, clashes, reminders and calendar files treat them like any other. `?scope=upcoming` makes a change to the rest of the series, moved by as much as the one changed. Their posters share a file, which `drop_file()` only deletes once no event uses it.
- **Events aren't deleted, only cancelled**, so that calendar apps that subscribe take them off. Moderators can delete them in the admin site.
- **`Event.sequence`** goes up when the time, place or cancellation changes, so that calendar apps replace their copy.
- **Reminders are sent by `send_due()`** in `backend/clubs/reminders.py`, from `catch_up()`, like those for Careers. `Event.remind_at` is when, and whatever changes `start` must set it again. That's why the admin site can't change times.
- **Calendar files** are written by hand in `backend/clubs/ics.py`, so there's no new dependency. Google can't reach the LAN, so Google Calendar can only take one event at a time, through a link that fills in its form.
- The categories are in both `backend/clubs/models.py` and `frontend/src/api/events.ts`.
- The app shows times in the phone's time zone, which on campus is India's. Test in a browser set to `Asia/Kolkata`: Playwright's container is in UTC.

## Still open

- [ ] On a real phone, with a new APK: back on every kind of page, with a dialog or a menu open, and on Mess. Also the back gesture on Android 16, where predictive back is on.
- [ ] On a real phone: get an alert about an event and tap it. "Add to Google Calendar" opens the Calendar app. Subscribe to a club's feed in ICSx⁵.
