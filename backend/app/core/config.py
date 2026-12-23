from dataclasses import dataclass
from pathlib import Path
import os

ROOT = Path(__file__).resolve().parents[3]

@dataclass(frozen=True)
class Settings:
    data_dir: Path
    database_url: str
    cookie_secure: bool
    origin: str
    max_upload: int
    session_hours: int = 24
    @classmethod
    def load(cls):
        data = Path(os.getenv("RESUMEIQ_DATA_DIR") or ROOT / "data").resolve()
        url = os.getenv("RESUMEIQ_DATABASE_URL", "").strip()
        return cls(data, url, os.getenv("RESUMEIQ_COOKIE_SECURE", "false").lower()=="true",
                   os.getenv("RESUMEIQ_PUBLIC_ORIGIN", "http://localhost:8000").rstrip("/"),
                   min(max(int(os.getenv("RESUMEIQ_MAX_UPLOAD_MB", "12")),1),50)*1024*1024)
