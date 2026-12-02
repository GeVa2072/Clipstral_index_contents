import subprocess
import tempfile
from pathlib import Path


def _duration(path: Path):
    out = subprocess.run(
        [
            "ffprobe", "-v", "error",
            "-show_entries", "format=duration",
            "-of", "default=noprint_wrappers=1:nokey=1",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=True,
    )
    return float(out.stdout.strip())


def extract_keyframes(video_path: Path, count: int):
    duration = _duration(video_path)
    out_dir = Path(tempfile.mkdtemp(prefix="kf_"))
    fps = count / duration if duration > 0 else 1.0
    subprocess.run(
        [
            "ffmpeg", "-y", "-i", str(video_path),
            "-vf", f"fps={fps},scale=512:-1",
            "-frames:v", str(count),
            "-q:v", "3",
            str(out_dir / "frame_%03d.jpg"),
        ],
        capture_output=True,
        check=True,
    )
    return sorted(out_dir.glob("frame_*.jpg"))
