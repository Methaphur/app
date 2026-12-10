# Phase 8: More for the archive

**Goal:** the archive finds courses by instructor, credits uploaders, ranks them on a leaderboard, and shows students what their batch is opening.

Built before phase 4, the launch.

## Tasks

- [x] **Search by instructor:** the archive's search also matches the instructors of a course's semesters.
- [x] **Uploaders:** each file says who uploaded it, unless they chose to upload anonymously.
- [x] **Leaderboard:** the top uploaders, in rounds. A new round starts everyone at zero, keeps every file, and leaves the past rounds viewable.
- [x] **Batch and school:** people can set them on the You page.
- [x] **Popular with your batch:** the archive suggests the courses that students in your batch and school are opening.
- [x] **Photos as one PDF:** photos always become a PDF, even a single one, as the user asked. People can pick several photos of a paper's pages, put them in order, and the browser makes them into one PDF before uploading: upright, at most 2000 px, as A4-sized pages ([photoPdf.ts](../../frontend/src/pages/archive/photoPdf.ts)). On phones, a "Take a photo" button opens the camera, as in Listings and Lost & Found, and each photo taken becomes the next page (added 2026-12-10, outside the phases). The user chose the browser over the server: photos shrink before they're sent, so a long paper fits the 50 MB limit and the Pi does no work. Checked with poppler and in Chromium; needs a phone test.

## Decided by the user

- **Recommendations are "Popular with your batch".** Only weekly counts per course, batch and school are kept, never who opened what. The old archive kept each person's history; that wasn't imported.
- **Uploaders are named, unless they choose otherwise.** An "Upload anonymously" box hides the name from everyone but moderators, and such files don't count on the leaderboard.
- **The leaderboard runs in rounds,** and the first round starts at zero. The old archive's all-time leaderboard would be topped by its bulk import of 852 files.
- **No PDF viewer in the app.** It would make the APK bigger. PDFs open in a new tab on the web, and in the phone's own viewer from the APK.

## How it works

- **Instructors** come with the course list, from each course's approved semesters, without "Unknown". Search matches them like the code and name, and the result says "Taught by …" when only an instructor matched.
- **Uploaders:** `Item.anonymous` hides the name in `describe_file`. The admin site still shows `op`. Files recovered from the old disk have no uploader, so they show none.
- **Leaderboard** (`archive/leaderboard.py`): a `LeaderboardRound` lasts from its `start` to the next round's. It counts visible files with an uploader, not anonymous, by `Item.time`. Equal counts share a rank, and the page shows ranks 1 to 10. Migration `0004` started "Round 1" when it ran, so nothing uploaded before counts. A new round is added in the admin site, or with `manage.py start_round "<name>"`. A round with a future start shows once it starts.
- **Batch and school** are `Profile.batch` and `Profile.school`, read and changed through `GET` and `PATCH /api/auth/me/`. Signup doesn't ask for them. Accounts imported from the old archive often already have them.
- **Popular** (`archive/popular.py`): opening a file from the app posts `/api/archive/files/<id>/opened/`, which adds 1 to `CourseOpens` for that course, week, batch and school. Downloads themselves aren't counted, as browsers fetch PDFs in pieces. `GET /api/archive/popular/` sums the last 8 weeks: first the user's batch and school, then their batch, then everyone, up to 6 courses. The label names the most specific group that gave any.

## Still open

- [ ] On a real phone, with a new APK: "Popular with …", the leaderboard, the You page's batch and school, and that opening a file still hands it to the phone. Also photos as one PDF: picking several photos, the "Take a photo" button opening the camera in the APK and in a phone's browser, several photos taken one after another becoming pages in order, a sideways photo coming out upright, and cropping and rotating a page with a finger.
- [ ] Decide whether to start a fresh round at the switch-over ([phase 4](phase-4-launch.md)).
