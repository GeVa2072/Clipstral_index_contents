from fastapi import BackgroundTasks, FastAPI, HTTPException
from pydantic import BaseModel

from .config import Settings
from .db import TABLES, Database
from .dedup import run_dedup
from .embed import EmbeddingClient
from .indexer import run_scan

app = FastAPI(title="Clipstral NAS Indexer")


class SearchQuery(BaseModel):
    q: str
    limit: int = 20


def _check_table(table: str):
    if table not in TABLES:
        raise HTTPException(status_code=404, detail=f"unknown table: {table}")


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/scan")
def scan(background_tasks: BackgroundTasks):
    background_tasks.add_task(run_scan)
    return {"status": "scan_started"}


@app.post("/search/{table}")
def search(table: str, query: SearchQuery):
    _check_table(table)
    settings = Settings()
    embedder = EmbeddingClient(settings)
    db = Database(settings)
    vec = embedder.embed_texts([query.q])[0]
    rows = db.search(table, vec, query.limit)
    return [{"path": r[0], "metadata": r[1], "score": r[2]} for r in rows]


@app.post("/dedup/{table}")
def dedup(table: str):
    _check_table(table)
    return {"table": table, "duplicates": run_dedup(Settings(), table)}


@app.get("/stats/{table}")
def stats(table: str):
    _check_table(table)
    db = Database(Settings())
    total, dups = db.stats(table)
    return {"table": table, "total": total, "duplicates": dups}
