# Phase 6: Careers

**Goal:** students can share internships, PhD openings, conferences and the like, and don't miss the deadlines.

Built before phase 4, the launch.

## Tasks

- [x] **Posts:** category, title, where, deadline, website, description and an optional photo. Built on the same code as [Lost & Found and Listings](phase-3-lnf-listings.md), and passes the same tests.
- [x] **Saving:** anyone logged in can save a post. "Saved" in the list shows theirs.
- [x] **Notifications:** reminders about saved posts, and new posts for those who ask.

## Decided by the user

- **Any student can post**, without approval. Moderators can hide posts.
- **Reminders are for saved posts only**, 7 days and 1 day before the deadline. People are also told if it changes.
- **It has its own tab.** "Lost & Found" is shortened to "Lost" on phones narrower than 375 pixels, as six tabs don't fit otherwise.

## How it works

- It's called "Careers" because "Opportunities" doesn't fit in the bar. In the code, a post is an `Opportunity`, in `backend/careers/`.
- **A post has one date**, so for several deadlines the poster edits in the next one. For a talk it's the day of the talk.
- The soonest deadline comes first. A post leaves the list after its deadline or when marked as closed, or after 90 days if it has no deadline. People still find it under "Saved" and "Yours".
- **Reminders are sent by `send_due()`** in `backend/careers/reminders.py`, when anyone asks for notifications, since nothing runs in the background. It waits until 9 am, or phones would buzz at midnight.
- `Opportunity.remind_on` is when the next reminder is due. Whatever changes a deadline must set it again, as `schedule()` in `views.py` does. That's why the admin site can't change deadlines.
- The categories are in both `backend/careers/models.py` and `frontend/src/api/posts.ts`. Posts store their names, so renaming one needs a migration.

## Still open

- [ ] On a real phone, with a new APK: get a reminder and tap it. Older APKs don't show alerts from Careers.
