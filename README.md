Great idea for a learning project! Here's a solid tech stack recommendation that keeps **Python at the core** and is beginner-to-intermediate friendly for a friend group.

---

## 🛠️ Recommended Tech Stack

### **Backend — Python (FastAPI)**
**FastAPI** is the best choice for you because:
- Pure Python, modern, and fast
- Auto-generates API docs (Swagger UI) — great for learning
- Easy to understand for beginners vs Django
- Built-in support for async (needed for real-time chat)

```
pip install fastapi uvicorn sqlalchemy alembic python-jose passlib
```

### **Database**
- **PostgreSQL** — production-grade, free, widely used
- **SQLAlchemy** — Python ORM (no raw SQL needed)
- **Alembic** — database migrations

For local dev, you can start with **SQLite** (zero setup), then switch to PostgreSQL before deploying.

### **Real-Time Chat**
- **WebSockets** — built into FastAPI natively ✅
- No extra service needed for a small friend group

### **Frontend**
Since your goal is Python + GitHub skills, keep the frontend **simple**:
- **HTML + Tailwind CSS + Alpine.js** (lightweight, no build tools)
- OR **React** (if any of you want to learn JS too)

> Tip: Start with plain HTML/Tailwind — you can always upgrade later.

### **File/Image Storage (Shared Albums)**
- **Cloudinary** (free tier) — upload photos from Python easily
- OR store locally during dev, move to **AWS S3** later

### **Authentication**
- **JWT tokens** via `python-jose` + `passlib` for hashed passwords

---

## 📁 Suggested Project Structure

```
studygroupbuddy/
├── backend/
│   ├── main.py            # FastAPI app entry
│   ├── models/            # SQLAlchemy models
│   ├── routes/            # posts, chat, polls, flashcards...
│   ├── schemas/           # Pydantic request/response models
│   └── database.py
├── frontend/
│   ├── index.html
│   ├── static/
│   └── pages/
├── requirements.txt
├── .env
└── README.md
```

---

## 🚀 Deployment (Free Options)

| Service | What it hosts | Free tier |
|---|---|---|
| **Railway** | Backend (FastAPI) + PostgreSQL | ✅ Yes |
| **Render** | Backend + DB | ✅ Yes |
| **Vercel** | Frontend (if React) | ✅ Yes |
| **Supabase** | PostgreSQL + Auth | ✅ Yes |

**Recommended combo:** Railway (backend + DB) + Vercel (frontend)
> Railway is the easiest for Python beginners — push to GitHub and it auto-deploys. 🎉

---

## 🗺️ Feature → Python Module Mapping

| Feature | Python Tools |
|---|---|
| Posts & Timeline | FastAPI routes + SQLAlchemy |
| Shared Albums | Cloudinary Python SDK |
| Polls | FastAPI + simple DB model |
| Group Chat | FastAPI WebSockets |
| Flashcards/Quizzes | FastAPI + JSON storage |
| Pomodoro Timer | Pure frontend (JS) |
| Shared Notes | FastAPI + Markdown storage |

---

## 📌 GitHub Workflow Tips (for your org)

Since learning GitHub is also a goal:
- Use **branches** per feature (`feature/chat`, `feature/polls`)
- Use **Pull Requests** — review each other's code before merging
- Use **GitHub Projects** (kanban board) to track tasks
- Write a proper `README.md` with setup instructions
- Use **GitHub Actions** for auto-deploy to Railway on push to `main`

---

## 🧭 Suggested Build Order

1. **Auth** (register/login) — foundation for everything
2. **Posts feed** — basic CRUD, gets you comfortable with FastAPI
3. **Group Chat** — WebSockets, the fun part
4. **Polls** — simple and satisfying
5. **Flashcards/Quizzes** — study features
6. **Shared Albums** — file uploads
7. **Memories/Timeline** — pulls it all together

---

## 🚀 Run It Locally

### Backend (FastAPI + SQLite or Neon)

The app is linked to Neon project `snowy-paper-69686101`; `neon init` wrote the
credentials to `.env.local` (git-ignored) and `backend/config.py` loads them first, so
the API talks to Neon out of the box. Delete `.env.local` to fall back to the local
SQLite file at `backend/dev.db`.

```bash
cd backend
python -m venv .venv
```

Activate the virtual environment:
- Windows: `.venv\Scripts\activate`
- macOS / Linux: `source .venv/bin/activate`

```bash
pip install -r requirements.txt
copy .env.example .env      # macOS / Linux: cp .env.example .env
alembic upgrade head        # applies migrations to Neon (or creates dev.db)
```

Back at the **repo root**, load the question bank and start the API (imports are `backend.*`):

```bash
cd ..
python -m backend.scripts.seed_questions   # 50-question CSE bank, idempotent
uvicorn backend.main:app --reload
```

- Health check: http://localhost:8000/
- Swagger docs: http://localhost:8000/docs

### Tests

From the repo root:

```bash
python -m unittest discover -s backend/tests -t .
```

### Frontend (React + Vite)

```bash
cd frontend
npm install
npm run dev
```

Open http://localhost:5173 — the backend already allows this origin via CORS.

Auth is wired to the API (`frontend/src/lib/api.js`). The base URL defaults to
`http://localhost:8000`; override it at build time:

```bash
VITE_API_URL=https://your-api.example.com npm run build
```

The screens themselves still render mock data from `frontend/src/data/seed.js`.
If the API is unreachable, the login screen offers **Continue offline (demo)**.

### Android demo APK

The `Android APK` GitHub Actions workflow builds `app-debug.apk` with Capacitor.
It runs on pushes to `main` or `feature/android-apk`, or on demand via **Actions → Android APK → Run workflow**.

**Releases are the download page:** every build on `main` publishes a GitHub Release
named `Study Buddy v<version> (build <n>)` with the APK attached.
Open **[Releases](https://github.com/hanggangdrawing/FriendGroupStudyBuddy/releases)**
and pick the newest one.

A permanent link to the newest APK (same URL forever, good for sharing):

```
https://github.com/hanggangdrawing/FriendGroupStudyBuddy/releases/latest/download/app-debug.apk
```

The version comes from `frontend/package.json`; bump it before a release-worthy merge.
Builds from feature branches only produce Actions artifacts, which expire after 90 days.

---

## ☁️ Deploy the API (Render, free)

`render.yaml` is a Render Blueprint: one free Python web service. The database lives
outside Render, because Render's free Postgres **expires 30 days after creation**.

This repo is already linked to Neon project
[`snowy-paper-69686101`](https://console.neon.tech/app/projects/snowy-paper-69686101/).
`neon init` stored its connection strings in `.env.local`; **never commit that file**.

1. In the [Render dashboard](https://dashboard.render.com) open the Blueprint and
   **Sync**. When it asks for `DATABASE_URL`, use the `DATABASE_URL` value from
   `.env.local` (or **Connect** in the Neon console). `DATABASE_URL_UNPOOLED` also
   works — migrations like a direct connection.
2. Open the service URL (e.g. `https://hanggangdrawing-api.onrender.com`) — it should
   return `{"status":"ok"}`. Migrations and the 50-question seed run on every deploy.
3. Point the app at it:
   - GitHub → **Settings → Secrets and variables → Actions → Variables** → add
     `VITE_API_URL` with that URL. The APK workflow feeds it to `npm run build`.
   - Local dev: `VITE_API_URL=https://... npm run dev`
     (PowerShell: `$env:VITE_API_URL="https://..."; npm run dev`).
4. If you host the frontend elsewhere, add its origin to the `CORS_ORIGINS` env var on
   Render (comma-separated). `https://localhost` is already there for the Capacitor APK.

Free-tier limits worth knowing:

- The web service **sleeps after 15 minutes** idle; the next request takes ~1 minute.
- `JWT_SECRET` is generated by Render; never reuse the development value in production.
- If you deliberately want Render's Postgres, it works too — but set a reminder to
  recreate the database every 30 days.

### Study buddy (AI is optional)

The **Study buddy** screen works with no key at all: it turns notes you paste into
fill-in-the-blank cards, and answers questions by quoting the closest lines from
those notes. That is the `mode: "local"` path.

To use a real model, set these on the backend (local `.env` or Render → Environment):

```bash
AI_API_KEY=your-key
AI_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai  # Gemini, free tier
AI_MODEL=gemini-3.5-flash-lite
```

**Free key:** [Google AI Studio](https://aistudio.google.com/apikey) — sign in with a
Google account, no credit card. The free tier has daily/minute limits, enough for a
friend group; over the limit the API falls back to local cards. Any OpenAI-compatible
provider works (OpenAI, Groq, OpenRouter, local Ollama) by changing the three values.

The API then returns `mode: "ai"`, and the screen stops showing the local-only hint.
If the provider fails, the request falls back to local cards instead of breaking the
screen, and the reason is logged as a warning ("AI … failed, falling back to local").

---

