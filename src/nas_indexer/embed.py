import base64
import io
from pathlib import Path

import httpx
from PIL import Image


class EmbeddingClient:
    def __init__(self, settings):
        self.settings = settings
        headers = {}
        if settings.litellm_api_key:
            headers["Authorization"] = f"Bearer {settings.litellm_api_key}"
        self.client = httpx.Client(
            base_url=settings.litellm_api_base,
            headers=headers,
            timeout=settings.request_timeout,
        )

    def embed_texts(self, texts):
        if not texts:
            return []
        resp = self.client.post(
            "/v1/embeddings",
            json={"model": self.settings.embedding_model, "input": texts},
        )
        resp.raise_for_status()
        data = sorted(resp.json()["data"], key=lambda d: d["index"])
        return [d["embedding"] for d in data]

    def embed_image_file(self, path: Path):
        img = Image.open(path)
        img.thumbnail((self.settings.image_max_size, self.settings.image_max_size))
        buf = io.BytesIO()
        img.convert("RGB").save(buf, format="JPEG", quality=85)
        data_uri = "data:image/jpeg;base64," + base64.b64encode(buf.getvalue()).decode()
        resp = self.client.post(
            "/v1/embeddings",
            json={
                "model": self.settings.embedding_model,
                "input": [{"type": "image_url", "image_url": {"url": data_uri}}],
            },
        )
        resp.raise_for_status()
        return resp.json()["data"][0]["embedding"]
