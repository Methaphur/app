<img src="frontend/public/logo.svg" alt="" width="96">

# NISER App

An app for students at the National Institute of Science Education and Research (NISER), for the browser and Android:

- **Archive**: question papers and notes for each course.
- **Lost and Found**: report and search for lost items.
- **Listings**: buy and sell, with offers and auctions.
- **Careers**: share internships, PhDs, conferences and more, and be reminded of their deadlines.
- **Events**: a calendar of what clubs are holding, with warnings about clashes. Subscribe to clubs, and add events to your calendar.
- **Mess Menu**: see what the mess is serving.
- **Notifications**: choose what to be told about.

**Where to start:**

- To run the app for students, see [Set it up on a server](#set-it-up-on-a-server).
- To change the code, see [Run it for development](#run-it-for-development).

How it fits together is in [docs/architecture.md](docs/architecture.md). The plan and progress are in [docs/agents](docs/agents/README.md).

---

## Set it up on a server

By the end, students can open the app at an address like `http://10.0.0.5:8080`. Steps 1 to 5 get it running. Do the rest before you invite people.

You need:

- **A Linux machine** that stays on, with internet access and an account that can use `sudo`.
- **An IP address that doesn't change.** Ask the computer centre for one. The Android app has the address built in, so a new address means everyone must reinstall it.
- **An email account** for the app to send signup codes from.

> [!WARNING]
> Keep the server on the campus network. The app uses plain HTTP, so passwords are not encrypted on the way to it. Docker also opens the app's port past most firewalls, including `ufw`.

### 1. Install Docker

Follow [Docker's instructions](https://docs.docker.com/engine/install/) for your Linux distribution, then let your account use it:

```bash
sudo usermod -aG docker $USER
```

Log out and back in, then check that both of these print a version:

```bash
docker version
docker compose version
```

### 2. Download the app

```bash
cd ~
git clone https://github.com/Methaphur/app
cd app
```

Run all the commands below from this folder. Don't rename it later: Docker names the stored data after it, so the app would start again with no data.

### 3. Fill in the settings

```bash
cp .env.example .env
chmod 600 .env
openssl rand -hex 32      # for DJANGO_SECRET_KEY
openssl rand -hex 32      # for POSTGRES_PASSWORD
hostname -I               # the server's IP address is usually the first one
nano .env
```

| Setting | What to put |
|---|---|
| `DJANGO_SECRET_KEY` | The first random value |
| `POSTGRES_PASSWORD` | The second random value. It can't be changed here after step 4. |
| `APP_HOSTS` | The server's IP address, and its domain name if it has one, separated by commas. Leave out `http://` and the port. Example: `10.0.0.5,app.niser.ac.in` |
| `APP_PORT` | The port for the app. If it's `80`, people don't have to type a port. |
| `EMAIL_HOST` | Your mail provider's SMTP server, such as `smtp.gmail.com` |
| `EMAIL_PORT` | `465` or `587`, whichever your provider uses |
| `EMAIL_HOST_USER` | The email account's address |
| `EMAIL_HOST_PASSWORD` | Its password. For a Google account, make an [app password](https://support.google.com/accounts/answer/185833) and type it without spaces. Put single quotes around a password that has symbols in it. |
| `EMAIL_FROM` | Leave empty, unless emails should come from a different address |
| `MODERATOR_EMAILS` | Who to email about reports and new courses and semesters, separated by commas |

To try the app before you have an email account, leave the email settings empty. Signup codes then appear in `docker compose logs backend`.

### 4. Start it

```bash
docker compose up --build -d --wait
```

The first time takes several minutes. Then open `http://<server IP>:8080` on **another** device on the campus network, with your own port if you changed it. The app starts again by itself when the server reboots.

### 5. Create your admin account

```bash
docker compose exec backend python manage.py createsuperuser
```

Use your own NISER email address. You can then log in to the app itself, and to the admin site at `http://<server IP>:8080/admin/`.

### 6. Check that email works

```bash
docker compose exec backend python manage.py sendtestemail you@niser.ac.in
```

If nothing arrives, look in the spam folder. If the command shows an error, correct the settings in `.env`, run `docker compose up -d --wait`, and try again.

### 7. Fill in the basics

In the admin site:

1. **Add the schools**, under **Schools**. Each needs a name and an abbreviation of up to 5 letters, such as `SPS`. Without a school, nobody can add courses to the archive.
2. **Add the courses**, under **Courses**. Tick **Appr**, or they stay hidden. Students can also add courses and semesters, which appear at once. To hide one, untick **Appr** under **Courses** or **Itrs**.
3. **Check the choices for listings**, under **Listing types**, **Conditions** and **Locations**. They're already filled in.
4. **Add the clubs and venues**, under **Clubs** and **Venues**. Students must sign up before you can make them a club's managers, who post its events. Add exam weeks and holidays under **Periods**, so that they show on the calendar.
5. **Choose moderators.** Once they've signed up in the app, find them under **Users**, tick **Staff status**, and add them to a group that holds the permissions they need, such as **Moderators**. Don't give moderators permission to change users: the user form includes **Superuser status**, so they could make themselves full admins.

To bring in everything from the old archive instead, see [The import](docs/agents/phase-2-archive.md#the-import).

### 8. Back it up every night

Create the file `~/niser-backup.sh`:

```bash
#!/bin/bash
set -e
umask 077
cd ~/app
mkdir -p ~/niser-backups
today=$(date +%F)
docker compose exec -T db pg_dump -U niser -Fc niser > ~/niser-backups/db-$today.dump
docker compose exec -T backend tar -C /srv/media -cf - . > ~/niser-backups/media-$today.tar
cp .env ~/niser-backups/env-$today
find ~/niser-backups -type f -mtime +14 -delete
```

Run it once to check that it works:

```bash
chmod +x ~/niser-backup.sh
~/niser-backup.sh
ls -lh ~/niser-backups
```

Then run `crontab -e` and add this line, for 3 am every day:

```
0 3 * * * $HOME/niser-backup.sh
```

It keeps two weeks of backups. **Copy them to another machine regularly**, or you'll lose them along with the server. They hold students' details and the app's passwords, so keep them private.

### 9. Make the Android app

GitHub builds it, so you don't need Android Studio. Do this once, in the GitHub repository that builds it:

1. Open the **Actions** tab and turn workflows on.
2. Go to **Settings → Secrets and variables → Actions → Variables**. Add a repository variable called `SERVER_URL`, with the app's full address, such as `http://10.0.0.5:8080`. It's built into the app, so choose it with care: see [Moving the server](docs/agents/phase-4-launch.md#moving-the-server).
3. Make a signing key, once, on any machine with Docker:

   ```bash
   mkdir -m 700 ~/niser-app-signing && cd ~/niser-app-signing
   openssl rand -hex 24 > password.txt
   docker run --rm --user "$(id -u)" -v "$PWD":/k eclipse-temurin:21 keytool -genkeypair \
     -keystore /k/niser-app.p12 -storetype PKCS12 -alias niser-app -keyalg RSA -keysize 4096 \
     -validity 10000 -storepass "$(cat password.txt)" -dname "CN=NISER App"
   base64 -w0 niser-app.p12 > keystore.base64
   ```

4. Under **Secrets**, add `ANDROID_KEYSTORE_BASE64` with the contents of `keystore.base64`, and `ANDROID_KEYSTORE_PASSWORD` with the contents of `password.txt`.

> [!IMPORTANT]
> **Back up the signing key folder** somewhere private, and never commit it. Every update must be signed with the same key. Without it, nobody can update the app they have, and everyone must uninstall it and install it again.

To release a version:

1. Go to **Actions → Release APK → Run workflow**, on `main`. It publishes a GitHub release, **Android app** with a number, holding `niser-app.apk`. The number is its version.
2. On the server, from the app's folder, with that number:

   ```bash
   n=1
   curl -fL -o downloads/niser-app.apk https://github.com/sdgniser/app/releases/download/apk-$n/niser-app.apk
   grep -q '^APK_VERSION=' .env || printf '\nAPK_VERSION=0\n' >> .env
   sed -i "s/^APK_VERSION=.*/APK_VERSION=$n/" .env
   docker compose up -d --wait
   ```

The **You** page of the website then offers it, and installed apps show that an update is out. iPhones use the website.

#### A test build

To try a change on a phone before releasing it, run **Actions → Test APK**, open the run, and download **niser-app-test** from the bottom of the page. The zip holds `app-debug.apk`. Each test build is signed with a new key, so uninstall the app before installing one.

## Look after the server

Run these from the app's folder.

| To | Run |
|---|---|
| Update the app, after a backup | `git pull`, then `docker compose up --build -d --wait` |
| Offer a new Android app | Step 9, "To release a version" |
| Move the server to a new address | [Moving the server](docs/agents/phase-4-launch.md#moving-the-server) |
| Apply a change to `.env` | `docker compose up -d --wait` |
| See whether it's running | `docker compose ps` |
| See errors | `docker compose logs --tail 100 backend` |
| Stop it, keeping the data | `docker compose stop` |
| Start it again | `docker compose up -d --wait` |

> [!CAUTION]
> `docker compose down -v` permanently deletes every account, post and uploaded file.

### See how many people use it

In the admin site, under **App → Usage counts**. Only superusers can see it, and nobody can change it.

Each row is how many phones and browsers opened the app, or one of its sections, in a day, a week or a month. It also shows whether they used the website or the Android app, and which build of the app. Each phone or browser counts itself once a period, so the counts are numbers of people, near enough. Clearing a browser's data, or using two browsers, counts someone twice.

Nothing else is kept: not who they are, their address, their device, or what they opened. The report doesn't carry the login. The mess menu is counted too, though it doesn't come from the server.

### Restore a backup

On a new server, do steps 1 to 3 first, and copy the backups into `~/niser-backups`. On an existing one, **this replaces everything in the database**.

Use the date of the backup you want:

```bash
day=2026-12-31
docker compose stop web backend
docker compose up -d --wait db
docker compose exec db dropdb -U niser --force niser
docker compose exec db createdb -U niser niser
docker compose exec -T db pg_restore -U niser -d niser --no-owner < ~/niser-backups/db-$day.dump
docker compose up --build -d --wait
docker compose exec -T backend tar -C /srv/media -xf - < ~/niser-backups/media-$day.tar
```

Try this on a spare machine before you need it.

### If something goes wrong

| Problem | What to do |
|---|---|
| `permission denied` from Docker | Log out and back in after step 1. |
| `port is already allocated` or `address already in use` | Something else uses that port. Change `APP_PORT` in `.env`. |
| The site opens on the server, but not on other devices | Check that they're on the campus network and that nothing blocks the port. Ask the computer centre if needed. |
| The site opens but nothing loads, or the admin site says **Bad Request (400)** | Add the address you typed to `APP_HOSTS`, without `http://` or the port. |
| The app says it couldn't send the email | Repeat step 6. |
| `password authentication failed` in the logs | `POSTGRES_PASSWORD` was changed after the first start. Put the old one back. |
| The Android app only shows the mess menu | Check that the phone is on campus Wi-Fi. Then check `SERVER_URL` in step 9, build the app again and reinstall it. |

After changing `.env`, run `docker compose up -d --wait`.

---

## Run it for development

You need Python 3.12+, Node 24+ and Git.

```bash
git clone https://github.com/Methaphur/app
cd app
```

**Backend**, in one terminal:

```bash
cd backend
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py runserver
```

**Frontend**, in another:

```bash
cd frontend
npm ci
npm run dev
```

Open <http://localhost:5173>. Emails, such as signup codes, are printed in the backend terminal. For the admin site at <http://localhost:5173/admin/>, create an account with `python manage.py createsuperuser`.

**Before you push:**

```bash
cd backend && python manage.py makemigrations --check && python manage.py test
cd ../frontend && npm run lint && npm test && npm run build
```

If you change a model, run `python manage.py makemigrations` and commit the new migration.

## Contributing
Contributions are welcome! To contribute:
1. Fork the repository.
2. Create a new branch for your feature or bug fix.
3. Submit a pull request detailing the changes.

Maintainers push straight to `main`. The server runs `main`, but only takes it when someone updates it there ([Look after the server](#look-after-the-server)).

---

### Contact
For any queries or feedback, please reach out to the team via discord: https://discord.gg/w2bSsQkBTe
