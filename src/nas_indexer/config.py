import os
from pathlib import Path

import yaml


def _load_yaml(path):
    p = Path(path)
    if p.exists():
        with p.open() as f:
            return yaml.safe_load(f) or {}
    return {}


class Settings:
    def __init__(self):
        cfg = _load_yaml(os.environ.get("CONFIG_FILE", "config.yaml"))

        def get(key, default=None):
            return os.environ.get(key, cfg.get(key, default))

        self.data_dir = Path(get("DATA_DIR", "/data"))
        self.database_url = get("DATABASE_URL", "postgresql://postgres:postgres@localhost:5432/nas_index")
        self.litellm_api_base = str(get("LITELLM_API_BASE", "http://localhost:4000")).rstrip("/")
        self.litellm_api_key = get("LITELLM_API_KEY", "")
        self.embedding_model = get("EMBEDDING_MODEL", "clipstral")
        self.embedding_dim = int(get("EMBEDDING_DIM", "1024"))
        self.wyoming_openai_url = str(get("WYOMING_OPENAI_URL", "http://localhost:8000")).rstrip("/")
        self.wyoming_api_key = get("WYOMING_API_KEY", "")
        self.whisper_model = get("WHISPER_MODEL", "base")
        self.audio_chunk_seconds = int(get("AUDIO_CHUNK_SECONDS", "600"))
        self.audio_chunk_overlap = int(get("AUDIO_CHUNK_OVERLAP", "5"))
        self.dedup_threshold = float(get("DEDUP_THRESHOLD", "0.97"))
        self.keyframes_per_video = int(get("KEYFRAMES_PER_VIDEO", "5"))
        self.image_max_size = int(get("IMAGE_MAX_SIZE", "1024"))
        self.batch_size = int(get("BATCH_SIZE", "16"))
        self.scan_workers = int(get("SCAN_WORKERS", "4"))
        self.request_timeout = float(get("REQUEST_TIMEOUT", "300"))
