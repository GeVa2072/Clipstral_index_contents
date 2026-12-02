from pathlib import Path

IMAGE_EXTS = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff", ".heic"}
VIDEO_EXTS = {".mp4", ".mkv", ".avi", ".mov", ".m4v", ".webm", ".ts", ".wmv", ".mpg", ".mpeg"}
AUDIO_EXTS = {".mp3", ".flac", ".wav", ".ogg", ".m4a", ".aac", ".wma", ".opus"}


def classify(path: Path):
    ext = path.suffix.lower()
    if ext in IMAGE_EXTS:
        return "photos"
    if ext in VIDEO_EXTS:
        return "videos"
    if ext in AUDIO_EXTS:
        return "music"
    return None


def iter_media_files(data_dir: Path):
    for p in sorted(data_dir.rglob("*")):
        if p.is_file():
            kind = classify(p)
            if kind:
                yield p, kind
