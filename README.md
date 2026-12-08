# NISER App

This is a basic utility app designed for students at the National Institute of Science Education and Research (NISER). The app provides various features to make campus life more organized and accessible, including:

- **Lost and Found**: Report and search for lost items.
- **Archive**: Store notes and question papers of courses.
- **Listings**: Create and browse buy/sell ads.
- **Mess Menu**: See what the mess is serving.

The plan and progress are in [docs/agents](docs/agents/README.md).

---

## Run it for development

You need Python 3.12+, Node 24+ and Git.

```bash
git clone https://github.com/sdgniser/app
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

## Run it on a server

You need Docker.

```bash
cp .env.example .env      # then fill it in
docker compose up --build -d
docker compose exec backend python manage.py createsuperuser
```

The app is on port 8080. Run the second command again to update it after a `git pull`.

Uploads and the database are in Docker volumes. **`docker compose down -v` deletes them permanently.**

---

## Contributing
Contributions are welcome! To contribute:
1. Fork the repository.
2. Create a new branch for your feature or bug fix.
3. Submit a pull request detailing the changes.

---

### Contact
For any queries or feedback, please reach out to the team via discord: https://discord.gg/w2bSsQkBTe
