from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse
from fastapi.staticfiles import StaticFiles
from sqlalchemy.orm import Session

from .ai import router as ai_router
from .auth import hash_password, router as auth_router
from .board import router as board_router
from .database import create_tables, engine
from .models import User

STATIC_DIR = Path(__file__).parent / "static" / "frontend"


@asynccontextmanager
async def lifespan(app: FastAPI):
    create_tables()
    with Session(engine) as db:
        if not db.query(User).filter_by(username="user").first():
            db.add(User(username="user", password=hash_password("password")))
            db.commit()
    yield


app = FastAPI(title="PM MVP Backend", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000", "http://127.0.0.1:8000", "http://localhost:3000"],
    allow_methods=["*"],
    allow_headers=["*"],
    allow_credentials=True,
)

app.include_router(ai_router)
app.include_router(auth_router)
app.include_router(board_router)

if (STATIC_DIR / "_next").exists():
    app.mount("/_next", StaticFiles(directory=STATIC_DIR / "_next"), name="next-assets")


@app.get("/api/health")
async def health_check() -> dict:
    return {"status": "ok"}


@app.get("/{full_path:path}", response_model=None)
async def serve_frontend(full_path: str) -> FileResponse | HTMLResponse:
    if STATIC_DIR.exists():
        file_path = STATIC_DIR / full_path
        if file_path.is_file():
            return FileResponse(file_path)
        # Next.js static export puts each page at <route>/index.html
        dir_index = file_path / "index.html"
        if dir_index.is_file():
            return FileResponse(dir_index)
        index = STATIC_DIR / "index.html"
        if index.exists():
            return FileResponse(index)
    return HTMLResponse("<h1>Frontend not built</h1>")
