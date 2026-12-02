from pathlib import Path

import httpx


def transcribe(settings, file_path: Path):
    headers = {}
    if settings.wyoming_api_key:
        headers["Authorization"] = f"Bearer {settings.wyoming_api_key}"
    with open(file_path, "rb") as f:
        resp = httpx.post(
            f"{settings.wyoming_openai_url}/v1/audio/transcriptions",
            headers=headers,
            files={"file": (file_path.name, f, "application/octet-stream")},
            data={"model": settings.whisper_model, "response_format": "text"},
            timeout=settings.request_timeout * 4,
        )
    resp.raise_for_status()
    return resp.text.strip()
