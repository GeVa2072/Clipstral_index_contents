import subprocess
import tempfile
from pathlib import Path

import httpx


def _duration(file_path: Path):
    out = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(file_path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(out.stdout.strip())


def _transcribe_chunk(settings, chunk_path: Path):
    headers = {}
    if settings.wyoming_api_key:
        headers["Authorization"] = f"Bearer {settings.wyoming_api_key}"
    with open(chunk_path, "rb") as f:
        resp = httpx.post(
            f"{settings.wyoming_openai_url}/v1/audio/transcriptions",
            headers=headers,
            files={"file": (chunk_path.name, f, "application/octet-stream")},
            data={"model": settings.whisper_model, "response_format": "text"},
            timeout=settings.request_timeout * 4,
        )
    resp.raise_for_status()
    return resp.text.strip()


def _split_audio(file_path: Path, chunk_seconds: int, overlap: int):
    duration = _duration(file_path)
    out_dir = Path(tempfile.mkdtemp(prefix="audio_chunks_"))
    chunks = []
    start = 0.0
    i = 0
    while start < duration:
        end = min(start + chunk_seconds, duration)
        chunk = out_dir / f"chunk_{i:04d}.wav"
        subprocess.run(
            [
                "ffmpeg", "-y",
                "-ss", str(start), "-to", str(end),
                "-i", str(file_path),
                "-vn", "-ac", "1", "-ar", "16000",
                str(chunk),
            ],
            capture_output=True,
            check=True,
        )
        chunks.append(chunk)
        if end >= duration:
            break
        start = end - overlap
        i += 1
    return chunks


def transcribe(settings, file_path: Path):
    if settings.audio_chunk_seconds > 0 and _duration(file_path) > settings.audio_chunk_seconds:
        overlap = min(settings.audio_chunk_overlap, settings.audio_chunk_seconds // 2)
        chunks = _split_audio(file_path, settings.audio_chunk_seconds, overlap)
        parts = [_transcribe_chunk(settings, c) for c in chunks]
        return " ".join(p for p in parts if p)
    return _transcribe_chunk(settings, file_path)
