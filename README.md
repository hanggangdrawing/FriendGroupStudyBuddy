# Hanggangdrawing Study Buddy

A private study app for a friend group: CSE mock exams, an AI study buddy, and a
set of shared study tools (chat, polls, notes, album, tasks, flashcards) wrapped in a
mobile-first React UI that also ships as an Android demo APK.

## Tech stack

| Layer | What this repo actually uses |
|---|---|
| **Frontend** | React 19, Vite 8, React Router 7, Tailwind CSS 3 + CSS tokens/inline styles, Capacitor 7 (Android) |
| **Backend** | Python 3.12, FastAPI 0.115, SQLAlchemy 2, Alembic, Pydantic 2 |
| **Auth** | JWT bearer tokens (`python-jose`) + bcrypt password hashing (`passlib`) |
| **Database** | PostgreSQL on **Neon** in production (project `snowy-paper-69686101`); local dev falls back to SQLite at `backend/dev.db` |
| **AI (optional)** | Any OpenAI-compatible chat API, called with stdlib `urllib`. Defaults to Gemini's free tier via `render.yaml`; without `AI_API_KEY` the Study buddy uses a local notes-only fallback |
| **API hosting** | Render (`render.yaml`) — free web service, migrations + question seed on every deploy |
| **APK / CI** | GitHub Actions builds `app-debug.apk` with Capacitor and publishes it to GitHub Releases on `main` |
| **Tests** | Python `unittest` for the backend; frontend is checked with `vite build` / `eslint` (no JS test runner) |

## What works vs. what's still mock

**Backend-backed (real):**

- **Auth** — `POST /auth/register`, `POST /auth/login`, `GET /auth/me`. The login screen also has **Continue offline (demo)** which stores a seed user locally and skips the API.
- **CSE mock exam** — 50-question bank (10 per category: numerical, analytical, verbal, clerical, general). `GET /study/questions` returns a random sample; each pick is graded on the server by `POST /study/answer`, which returns the correct choice and explanation for instant feedback. Signed-in users' answers are saved as they go (only the first answer to each question counts — retakes are graded but don't change progress), and the Study dashboard's category counts + mastery bars come from `GET /study/progress`.
- **Study buddy AI** — `POST /study/ai/cards` turns pasted notes into fill-in-the-blank flashcards; `POST /study/ai/ask` answers questions from that note context. Works without a key via local extraction; falls back to local on provider errors.
- **Polls** — `GET/POST /polls` and `POST /polls/{id}/vote` store polls, options, and one vote per user (changing a vote moves it). Home previews and votes on the newest poll; Polls screen creates and votes. Offline demo still uses seed polls locally.
- **Home timeline** — `GET/POST /posts` and `POST /posts/{id}/react` store posts and per-user emoji reactions (tapping again removes your reaction). Home loads the timeline, creates posts from **New post**, and persists reactions. Offline demo still uses seed posts locally.
- **Group chat** — `GET/POST /chat/messages` store and list group messages oldest-first with author details. Chat screen polls every 3 seconds for new messages. Offline demo still uses seed messages and local auto-replies.
- **Notes** — `GET/POST /notes` and `PATCH /notes/{id}` store Markdown notes with pinned ordering and author-only editing. Notes screen lists, opens, creates, and edits notes; the Study tools count comes from the API. Offline demo still uses seed notes locally.
- **Tasks / project board (Kanban)** — `GET/POST /tasks` and `PATCH /tasks/{id}` store tasks (`todo`/`doing`/`done`) with author and assignee (defaults to the creator; `null` unassigns). The Kanban screen loads tasks, `+` adds one, card moves persist, and the Mine filter uses the real assignee. Offline demo still uses `SEED_TASKS` locally.
- **Flashcard decks** — `GET/POST /decks`, `GET /decks/{id}`, `POST /decks/{id}/cards`, and `PUT /decks/{id}/cards/{card_id}/progress` store shared decks, cards, and per-user known/unknown progress. The Study dashboard creates decks, the deck screen adds cards, `Got it` / `Again` persist progress, and **Start over** on the last card clears your marks (`DELETE /decks/{id}/progress`). Offline demo still uses the seed decks locally.

**Still mock / local-only (`frontend/src/data/seed.js`):**

- Shared album, profile settings.
- **Battle Arena** — every button is a "coming soon" alert; bots/rooms/daily/weekly challenges are not built.
- **Study material uploads** — not built. The AI study buddy only works on notes you paste (no PDF/file ingestion).
- **Quiz grading is server-side** — `GET /study/questions` no longer sends the answer key; the server decides correct/incorrect. Only a user's **first answer to each question** counts toward progress (enforced by a unique `(user_id, question_id)` constraint), so retaking a quiz can't inflate mastery. Trade-off: mastery reflects first tries only, and retakes are practice.

## Project structure

```
backend/
  main.py              FastAPI app, CORS, routers
  config.py            env loading (.env.local → .env → defaults)
  database.py          SQLAlchemy engine/session
  security.py          JWT bearer dependency
  routes/              auth.py, study.py, polls.py, posts.py, chat.py, notes.py, tasks.py, decks.py
  models/              user.py, question.py, attempt.py (quiz_answers, one per user+question), poll.py (polls, options, votes), post.py (posts, post_reactions), chat.py (chat_messages), note.py (notes), task.py (tasks), deck.py (decks, cards, card_progress)
  schemas/             Pydantic request/response models
  services/ai.py       OpenAI-compatible cards/ask + local fallback
  scripts/             questions.json (50-question bank) + idempotent seed
  alembic/             migrations
  tests/               unittest suite
frontend/
  src/App.jsx          HashRouter routes, auth guards
  src/screens/         home, chat, study, battle, pomodoro (/timer), profile, polls, notes, album, kanban, flashcards, ai, auth
  src/components/      UI primitives + character widgets
  src/lib/api.js       fetch wrapper + API calls
  src/lib/useUser.js   local session/token storage
  src/data/seed.js     mock data still used by non-wired screens
  capacitor.config.json / android/ (generated, git-ignored)
neon.ts, package.json  Neon CLI config (used by `neon init`, not by the app)
render.yaml            Render Blueprint for the API
.github/workflows/     Android APK + release workflow
```

## Run it locally

**Prerequisites:** Python 3.12, Node 20+ (for the Android build you also need Java 21 + Android SDK, or just use the GitHub Releases APK).

### Backend (FastAPI + SQLite or Neon)

The app is linked to Neon project `snowy-paper-69686101`. `.env.local` is git-ignored,
so a fresh clone has no Neon credentials and the API uses the local SQLite file at
`backend/dev.db`. To use Neon, run `neon init` (it writes `.env.local` at the repo root,
which `backend/config.py` loads first). Delete `.env.local` to go back to SQLite.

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

`backend/.env` keys (all optional for local dev):

| Variable | Purpose |
|---|---|
| `DATABASE_URL` | Postgres/SQLite URL. Leave unset to use `backend/dev.db`. |
| `JWT_SECRET`, `JWT_ALGORITHM`, `JWT_EXPIRE_MINUTES` | Token signing and lifetime (default 7 days). |
| `CORS_ORIGINS` | Comma-separated allowed origins; defaults include the Vite dev server and Capacitor WebView. |
| `AI_API_KEY`, `AI_BASE_URL`, `AI_MODEL` | Optional Study buddy provider. Empty `AI_API_KEY` = local fallback. |

### Tests

From the repo root, with the backend venv active:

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

The API base URL defaults to `http://localhost:8000`; override it at build time:

```bash
VITE_API_URL=https://your-api.example.com npm run build
```

If the API is unreachable, the login screen offers **Continue offline (demo)**.

### API overview

| Method + path | Auth | What it does |
|---|---|---|
| `GET /` | — | Health check |
| `POST /auth/register` | — | Create a user (`username`, `email`, `password`) |
| `POST /auth/login` | — | Log in with `email` + `password` (not username); returns a bearer `access_token` |
| `GET /auth/me` | Bearer | Current user `{id, name, role, color}` |
| `GET /study/questions?category=&limit=` | — | Random questions for one category (limit 1–50), without the answer key |
| `POST /study/answer` | Optional | Grade `{question_id, choice_index}` → `{correct, answer_index, explanation, recorded, not_recorded_reason}`. Saved only on a user's first answer to that question; otherwise `not_recorded_reason` is `"offline"` (no token) or `"already_answered"` |
| `GET /study/progress` | Bearer | Per-category answered/correct/unlocked/mastery %, from first answers only |
| `POST /study/ai/cards` | Bearer | Generate flashcards from pasted notes (`text`, `count` 3–10, default 5) |
| `POST /study/ai/ask` | Bearer | Answer a question from pasted note context |
| `GET /polls` | Bearer | List polls newest-first with options and voters |
| `POST /polls` | Bearer | Create a poll (`question`, 2–10 unique `options`) |
| `POST /polls/{poll_id}/vote` | Bearer | Cast or change your vote (`option_id`) |
| `GET /posts` | Bearer | List timeline posts newest-first with reaction counts and your reactions |
| `POST /posts` | Bearer | Create a post (`title`, `body`) |
| `POST /posts/{post_id}/react` | Bearer | Toggle your emoji reaction (`emoji`) on a post |
| `GET /chat/messages` | Bearer | List group chat messages oldest-first |
| `POST /chat/messages` | Bearer | Send a message (`text`, 1–2000 chars) |
| `GET /notes` | Bearer | List notes pinned-first, then newest |
| `POST /notes` | Bearer | Create a note (`title`, `body`, optional `pinned`) |
| `PATCH /notes/{note_id}` | Bearer | Edit your note (`title`, `body`, `pinned`) |
| `GET /tasks` | Bearer | List tasks newest-first with author and assignee |
| `POST /tasks` | Bearer | Create a task (`title`; optional `status` `todo`/`doing`/`done`, optional `assignee` user id; defaults to you in `todo`) |
| `PATCH /tasks/{task_id}` | Bearer | Edit a task (`title`, `status`, `assignee`; `assignee: null` unassigns) |
| `GET /decks` | Bearer | List decks newest-first with cards and your known progress |
| `GET /decks/{deck_id}` | Bearer | Get one deck with cards and your known progress |
| `POST /decks` | Bearer | Create a deck (`title`; optional `subtitle`, `color`, `cards`) |
| `POST /decks/{deck_id}/cards` | Bearer | Add a card (`question`, `answer`) |
| `PUT /decks/{deck_id}/cards/{card_id}/progress` | Bearer | Mark a card known/unknown (`known`) |
| `DELETE /decks/{deck_id}/progress` | Bearer | Start a deck over: clear your known/unknown marks on it (others' progress is kept) |

## Android demo APK

The `Android APK` GitHub Actions workflow builds `app-debug.apk` with Capacitor.
It runs on pushes to `main` or `feature/android-apk` that change `frontend/` or the workflow file,
or on demand via **Actions → Android APK → Run workflow**. Backend-only pushes don't make a new APK.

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

## Deploy the API (Render, free)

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
   Render (comma-separated). `https://localhost` and `capacitor://localhost` are
   already there for the Capacitor APK.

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

## Contributing

- Branch per feature (`feature/...`, `fix/...`, `chore/...`) and open a PR into `main`.
- Run the backend tests and `npm run build` in `frontend/` before opening the PR.
- The Android `android/` folder and `dist/` are generated and git-ignored.