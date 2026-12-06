"""Project-wide constants and input/output path resolution.

Path precedence: command-line flag > environment variable (or .env file) > data/raw default.
Raw exports can live anywhere on disk; they must never be committed.
"""
import os
from dataclasses import dataclass
from datetime import timedelta, timezone
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
WAT = timezone(timedelta(hours=1))  # West Africa Time, UTC+1, no DST

SCHEMA_SQL = REPO_ROOT / "sql" / "schema" / "01_create_star_schema.sql"
TRANSFORM_SQL_DIR = REPO_ROOT / "sql" / "transformations"
MARTS_SQL_DIR = REPO_ROOT / "sql" / "marts"

ENV_SPOTIFY = "MDNA_SPOTIFY_DIR"
ENV_YOUTUBE = "MDNA_YOUTUBE_DIR"
ENV_OUTPUT = "MDNA_OUTPUT_DIR"

# watch-history.json event classes. Every row receives exactly one.
CLASS_YTM_STREAM = "1_YTM_Stream"
CLASS_YTM_UNAVAILABLE = "2_YTM_Unavailable_Track"
CLASS_AD = "3_Google_Ad_Impression"
CLASS_POST = "4_Community_Post_View"
CLASS_OTHER = "5_Other_Activity_No_Video"
CLASS_DELETED = "6_Deleted_Or_Private_Video"
CLASS_STD_MUSIC = "7_Standard_Music_Video"
CLASS_STD_OTHER = "8_Standard_Non_Music_Video"
ALL_YT_CLASSES = (CLASS_YTM_STREAM, CLASS_YTM_UNAVAILABLE, CLASS_AD, CLASS_POST,
                  CLASS_OTHER, CLASS_DELETED, CLASS_STD_MUSIC, CLASS_STD_OTHER)

QUALIFIED_PLAY_MS = 30_000  # Spotify royalty threshold: a play counts at >= 30 s

# Fields stripped at read time and asserted absent from every output table.
PII_FIELDS = frozenset({
    "ip_addr", "ip_addr_decrypted", "username", "user_agent_decrypted", "conn_country",
})


@dataclass(frozen=True)
class Paths:
    spotify_dir: Path
    youtube_dir: Path
    output_dir: Path

    @property
    def processed_dir(self) -> Path:
        return self.output_dir / "data" / "processed"

    @property
    def public_dir(self) -> Path:
        return self.output_dir / "data" / "public"

    @property
    def db_path(self) -> Path:
        return self.processed_dir / "musical_dna.db"


def _load_dotenv():
    env_file = REPO_ROOT / ".env"
    if not env_file.exists():
        return
    try:
        from dotenv import load_dotenv
        load_dotenv(env_file, override=False)
    except ImportError:  # minimal fallback parser: KEY=VALUE lines
        for line in env_file.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#") and "=" in line:
                k, v = line.split("=", 1)
                os.environ.setdefault(k.strip(), v.strip().strip('"').strip("'"))


def resolve_paths(spotify_dir=None, youtube_dir=None, output_dir=None) -> Paths:
    _load_dotenv()
    return Paths(
        spotify_dir=Path(spotify_dir or os.environ.get(ENV_SPOTIFY) or REPO_ROOT / "data" / "raw" / "spotify"),
        youtube_dir=Path(youtube_dir or os.environ.get(ENV_YOUTUBE) or REPO_ROOT / "data" / "raw" / "youtube"),
        output_dir=Path(output_dir or os.environ.get(ENV_OUTPUT) or REPO_ROOT).resolve(),
    )
