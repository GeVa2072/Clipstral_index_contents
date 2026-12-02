from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import numpy as np

from .config import Settings
from .db import Database
from .embed import EmbeddingClient
from .extract import audio, video
from .scanner import iter_media_files


def _mean_vector(vectors):
    arr = np.mean(np.array(vectors, dtype=np.float32), axis=0)
    norm = np.linalg.norm(arr)
    if norm > 0:
        arr = arr / norm
    return arr.tolist()


def process_file(settings, db, embedder, path, kind):
    stat = path.stat()
    mtime = datetime.fromtimestamp(stat.st_mtime, tz=timezone.utc)
    if db.is_indexed(kind, path, stat.st_size, mtime):
        return "skipped"

    metadata = {"name": path.name, "ext": path.suffix.lower()}

    if kind == "photos":
        vec = embedder.embed_image_file(path)
    elif kind == "videos":
        frames = video.extract_keyframes(path, settings.keyframes_per_video)
        vecs = [embedder.embed_image_file(f) for f in frames]
        metadata["transcript"] = audio.transcribe(settings, path)
        metadata["keyframes"] = len(frames)
        vec = _mean_vector(vecs) if vecs else embedder.embed_texts([path.stem])[0]
    elif kind == "music":
        transcript = audio.transcribe(settings, path)
        metadata["transcript"] = transcript
        vec = embedder.embed_texts([f"{path.stem} {transcript}"])[0]
    else:
        return "skipped"

    db.upsert(kind, path, stat.st_size, mtime, metadata, vec)
    return "indexed"


def run_scan(settings=None):
    settings = settings or Settings()
    db = Database(settings)
    embedder = EmbeddingClient(settings)
    counts = {"indexed": 0, "skipped": 0, "error": 0}
    files = list(iter_media_files(settings.data_dir))
    with ThreadPoolExecutor(max_workers=settings.scan_workers) as pool:
        futures = {pool.submit(process_file, settings, db, embedder, p, k): p for p, k in files}
        for fut in futures:
            try:
                counts[fut.result()] += 1
            except Exception:
                counts["error"] += 1
    return counts
