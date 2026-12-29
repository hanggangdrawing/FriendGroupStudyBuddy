from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from backend.config import CORS_ORIGINS
from backend.routes.auth import router as auth_router
from backend.routes.chat import router as chat_router
from backend.routes.decks import router as decks_router
from backend.routes.notes import router as notes_router
from backend.routes.polls import router as polls_router
from backend.routes.posts import router as posts_router
from backend.routes.study import router as study_router
from backend.routes.tasks import router as tasks_router

app = FastAPI(
    title="Hanggangdrawing API",
    description="Backend for the friend group study app",
    version="0.1.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth_router, prefix="/auth", tags=["auth"])
app.include_router(study_router, prefix="/study", tags=["study"])
app.include_router(polls_router, prefix="/polls", tags=["polls"])
app.include_router(posts_router, prefix="/posts", tags=["posts"])
app.include_router(chat_router, prefix="/chat", tags=["chat"])
app.include_router(notes_router, prefix="/notes", tags=["notes"])
app.include_router(tasks_router, prefix="/tasks", tags=["tasks"])
app.include_router(decks_router, prefix="/decks", tags=["decks"])

@app.get("/", tags=["health"])
def root():
    return {"status": "ok"}
