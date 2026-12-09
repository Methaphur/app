# Phase 7: Back button and Events

**Goal:** back goes somewhere sensible on every page, and clubs share one calendar of events that students can follow.

Built before phase 4, the launch.

## Tasks

- [ ] **Back:** in-page "Back" buttons go back instead of adding a page, and saving, deleting or logging in leaves no page twice in the history.
- [ ] **Android back:** the back button and gesture close a dialog or menu first, then go back, then to Mess, and on Mess put the app in the background.
- [ ] **Clubs:** moderators add clubs and name their managers. Students subscribe to clubs.
- [ ] **Events:** managers post events for their clubs, once or repeating weekly or fortnightly. A calendar of the month, and a list.
- [ ] **Clashes:** the form warns about events at the same time, the same venue at the same time, and exam weeks or holidays, but never stops anyone posting.
- [ ] **Calendars:** "Add to Google Calendar" on each event, and a feed of each club's events for phone calendar apps.
- [ ] **Notifications:** subscribers are told of new events, and of changes. "Interested" people get a reminder before an event.

## Decided by the user

- **Moderators add clubs** in the admin site and name each club's managers. Only managers post for a club.
- **Events live in this app.** The old event-management site, built on clubs' Google Calendars, is moot.
- **Clashes only warn.** Clubs can still book the same slot.
- **Whole-club calendars are a `.ics` feed.** The server is on the LAN, so Google can't subscribe to it. A phone app such as ICSx⁵ can, on campus Wi-Fi, or the file can be imported once.
- **In v1:** venues and venue clashes, "Interested" with reminders, exam weeks and holidays on the calendar, and repeating events.

## Still open

- [ ] On a real phone, with a new APK: back on every kind of page, with a dialog or a menu open, and on Mess. Also the predictive back animation on Android 16.
- [ ] On a real phone: get an alert about an event and tap it. "Add to Google Calendar" opens the Calendar app. Subscribe to a club's feed in ICSx⁵.
