"""Photo upload and automatic date-based organizer."""
import re
from datetime import datetime
from pathlib import Path
from typing import List

from fastapi import APIRouter, File, HTTPException, UploadFile
from fastapi.responses import FileResponse

from app.database import get_db

ROOT_DIR = Path(__file__).resolve().parents[3]
PHOTOS_DIR = ROOT_DIR / "data" / "photos"

router = APIRouter(prefix="/api/photos", tags=["photos"])


def init_photos_table() -> None:
    PHOTOS_DIR.mkdir(parents=True, exist_ok=True)
    with get_db() as db:
        db.execute(
            """
            CREATE TABLE IF NOT EXISTS photos (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                filename TEXT NOT NULL,
                photo_date TEXT NOT NULL,
                stored_path TEXT NOT NULL,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
            """
        )


def _extract_date_from_name(filename: str) -> str:
    match = re.search(r"(20\d{2})[-_]?(\d{2})[-_]?(\d{2})", filename)
    if match:
        return f"{match.group(1)}-{match.group(2)}-{match.group(3)}"
    return datetime.now().strftime("%Y-%m-%d")


@router.post("/upload")
async def upload_photos(files: List[UploadFile] = File(...)):
    saved = []
    for f in files:
        safe_name = Path(f.filename or "photo.jpg").name
        photo_date = _extract_date_from_name(safe_name)
        day_dir = PHOTOS_DIR / photo_date
        day_dir.mkdir(parents=True, exist_ok=True)

        target = day_dir / safe_name
        content = await f.read()
        target.write_bytes(content)

        rel_path = str(target.relative_to(ROOT_DIR))
        with get_db() as db:
            cur = db.execute(
                "INSERT INTO photos (filename, photo_date, stored_path) VALUES (?, ?, ?)",
                (safe_name, photo_date, rel_path),
            )
            saved.append({"id": cur.lastrowid, "filename": safe_name, "photo_date": photo_date})
    return {"uploaded": saved}


@router.get("")
def list_photos():
    with get_db() as db:
        rows = db.execute("SELECT id, filename, photo_date FROM photos ORDER BY photo_date DESC, id DESC").fetchall()
    grouped: dict = {}
    for r in rows:
        d = r["photo_date"]
        grouped.setdefault(d, []).append(dict(r))
    return {"groups": grouped}


@router.get("/file/{photo_id}")
def get_photo_file(photo_id: int):
    with get_db() as db:
        row = db.execute("SELECT stored_path FROM photos WHERE id = ?", (photo_id,)).fetchone()
    if not row:
        raise HTTPException(status_code=404, detail="Photo not found")
    target = (ROOT_DIR / row["stored_path"]).resolve()
    if not str(target).startswith(str(PHOTOS_DIR.resolve())) or not target.exists():
        raise HTTPException(status_code=404, detail="File not found")
    return FileResponse(target)
