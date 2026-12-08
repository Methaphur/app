# Phase 3: Lost & Found, then Listings

**Goal:** students can post and find lost items and things for sale.

Both share `backend/app/posts.py`, `backend/app/photos.py` and `frontend/src/components/posts/`, and both must pass the tests in `backend/app/post_tests.py`.

## Tasks

- [x] **Both:** list, filter, search, post with photo, edit and delete own posts. Contact details only for logged-in users.
- [x] **Lost & Found:** lost or found, mark as claimed. Photo optional.
- [x] **Listings:** price, condition, location, mark as sold. Photo required. `ListingType`, `Condition` and `Location` are tables, so seed them in a migration.
- [x] **Photos:** check they are real images, limit their size, resize them, and strip metadata (phone photos carry GPS coordinates).
- [x] **Moderation:** admins can hide or delete posts.

## How it works

- Contact details are the owner's name and email. Only the page of a single post has them, never a list, so nobody can collect everyone's at once.
- Claimed and sold posts leave the list. Their owner finds them under "Yours".
- A hidden post is seen only by its owner, who is told a moderator hid it and can't undo it. Its photo still opens for anyone who kept the address; deleting the post deletes the photo.
- Deleting a user deletes their posts, since nobody could be contacted about them.
- Photos are saved again as JPEGs of at most 1280 pixels a side, under a random name. The admin site can't add posts or change photos, as that would skip this.
- In the APK, "Take a photo" needs `accept="image/*"` with `capture`, and the `<queries>` in `AndroidManifest.xml`. Without either it opens the file picker.

## Reference

The choices for Listings came from `sdgniser/listings`, plus "Other" and "Elsewhere". Admins can edit them, but not delete one that's in use.

Lost & Found categories, from `sdgniser/lnf`: Badminton Racket, Bag, Book, Charger, Debit/Credit Card, Earphones, Keys, Money, Notebook, Phone, Spectacles, Umbrella, Wallet, Water Bottle, Other.

The old apps took a name and email typed into the form. Here a post belongs to the logged-in user's `Profile`.

## Done when

- [x] Tests prove one user can't edit or delete another's post, and that logged-out visitors never receive contact details.
- [ ] Posting from the APK with a camera photo works on a real phone.

## Still open

- [ ] Are the hostel names in `0003_seed_choices.py` right? They're from the old app.
- [ ] People can't report a post, as they can in the archive, so moderators must find bad ones themselves.
