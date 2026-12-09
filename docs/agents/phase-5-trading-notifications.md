# Phase 5: Offers, auctions and notifications

**Goal:** people can haggle and hold auctions in Listings, and choose what they are told about.

Built before phase 4, the launch.

## Tasks

- [x] **Lost & Found:** people type what an item is, rather than choosing from a list.
- [x] **Offers:** anyone logged in can offer any price for a listing. The seller sees them all and can accept one.
- [x] **Auctions:** starting price, minimum raise, optional buy-out price and a timer. The seller can close one early, and re-open it.
- [x] **Notifications:** a page of them, and settings for which ones to get.
- [x] **Alerts in the APK** while it is closed.

## Decided by the user

- **The Android app checks the server for alerts.** No Google push service. So alerts can be 15 minutes late or more, and only come on campus Wi-Fi.
- **Everyone sees the amounts bid in an auction, but only the seller sees who bid.** Offers are seen only by the seller and whoever made them. Notifications must not give either away.
- **When re-opening an auction, the seller chooses** whether to keep the bids, remove those of the highest bidder, or remove them all.
- Closed auctions stay in the list for two days.

## How it works

- **Nothing runs in the background on the server.** `settle()` in `backend/listings/auctions.py` closes auctions whose time is up. Requests for listings or notifications call it first. Anything new that shows auctions must too. `catch_up()` in `backend/notifications/views.py` also sends the reminders for Careers and Events.
- Changes to a listing lock its row first (`Locked` in `backend/listings/views.py`), so that two bids can't both win.
- A listing is a sale or an auction from the start. An auction's `Listing.price` is its starting price.
- `backend/notifications/events.py` says who is told about what. Views call it in the same transaction as the change.
- Adding a kind of notification (and if it leads to a new section, `Notification` and `send()`, `isAlertPath`, and the channels in `Alerts.java`): `DEFAULT_LEVELS` and `CHANNELS` in `backend/notifications/models.py`, a function in `events.py`, `Kind` in `frontend/src/api/notifications.ts`, and a row in `SettingsPage.tsx`.
- **A phone has a token of its own** (`Device`), good only for fetching alerts, because it is sent unencrypted on any Wi-Fi the phone joins. It dies with the login.
- The Java is in `Alerts.java`, `AlertWorker.java` and `AlertsPlugin.java`. The other half of the plugin is `frontend/src/native/alerts.ts`.

## Testing the APK here

This machine has no Java, but the image `ghcr.io/cirruslabs/android-sdk:36` can build it. Build the frontend with `VITE_SERVER_URL`, run `npx cap sync android`, then run `./gradlew assembleDebug` in a container, on a copy of `frontend/android` beside `node_modules/@capacitor/android`.

## Still open

- [ ] On a real phone, on campus Wi-Fi: turn alerts on in the app, close it, and have someone bid. Tap the alert.
