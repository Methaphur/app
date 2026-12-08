# Phase 3: Lost & Found, then Listings

**Goal:** students can post and find lost items and things for sale.

Build Lost & Found first, then repeat the pattern for Listings. Models exist in `backend/lnf/` and `backend/listings/`. Both start empty.

## Tasks

- [ ] **Both:** list, filter, search, post with photo, edit and delete own posts. Contact details only for logged-in users.
- [ ] **Lost & Found:** lost or found, mark as claimed. Photo optional.
- [ ] **Listings:** price, condition, location, mark as sold. Photo required. `ListingType`, `Condition` and `Location` are tables, so seed them in a migration.
- [ ] **Photos:** check they are real images, limit their size, resize them, and strip metadata (phone photos carry GPS coordinates).
- [ ] **Moderation:** admins can hide or delete posts.

## Reference

Lost & Found categories, from `sdgniser/lnf`: Badminton Racket, Bag, Book, Charger, Debit/Credit Card, Earphones, Keys, Money, Notebook, Phone, Spectacles, Umbrella, Wallet, Water Bottle, Other.

The old apps took a name and email typed into the form. Here a post belongs to the logged-in user's `Profile`.

## Done when

- Tests prove one user can't edit or delete another's post, and that logged-out visitors never receive contact details.
- Posting from the APK with a camera photo works on a real phone.
