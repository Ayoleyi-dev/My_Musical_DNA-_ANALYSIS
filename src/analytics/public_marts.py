"""Public-safe outputs for data/public/.

Each sql/marts/<name>.sql file becomes a view in the database (Power BI can use it
directly) and a CSV in data/public/. Only aggregates and a small de-identified,
music-only sample leave the machine; the row-level facts stay in data/processed/.
"""
import csv
import random

from src.config import MARTS_SQL_DIR

SAMPLE_SEED = 42
SAMPLE_SPOTIFY_ROWS = 150
SAMPLE_YOUTUBE_ROWS = 50
REDACTED_COLUMNS = {
    "FactSpotifyStreams": ("ts_utc", "ts_wat"),
    "FactYouTubeEvents": ("ts_utc", "ts_wat", "playlist_context"),
}


def mart_names():
    return [p.stem for p in sorted(MARTS_SQL_DIR.glob("mart_*.sql"))]


def create_views(conn):
    for path in sorted(MARTS_SQL_DIR.glob("mart_*.sql")):
        body = path.read_text(encoding="utf-8").strip().rstrip(";")
        conn.execute('DROP VIEW IF EXISTS "%s"' % path.stem)
        conn.execute('CREATE VIEW "%s" AS\n%s' % (path.stem, body))


def _write(path, cols, rows):
    with open(path, "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(rows)


def _export_query(conn, sql, path):
    cur = conn.execute(sql)
    _write(path, [d[0] for d in cur.description], cur.fetchall())


def _sample(conn, table, id_col, where, n, rng):
    ids = [r[0] for r in conn.execute('SELECT %s FROM "%s" WHERE %s ORDER BY %s' % (id_col, table, where, id_col))]
    chosen = sorted(rng.sample(ids, min(n, len(ids))))
    cur = conn.execute('SELECT * FROM "%s" WHERE %s IN (%s) ORDER BY %s'
                       % (table, id_col, ",".join(map(str, chosen)), id_col))
    cols = [d[0] for d in cur.description]
    redact = {cols.index(c) for c in REDACTED_COLUMNS[table]}
    rows = [["" if i in redact else v for i, v in enumerate(r)] for r in cur.fetchall()]
    return cols, rows


def export(conn, public_dir):
    """Write every mart, the audit metrics and the de-identified sample. Returns file names."""
    public_dir.mkdir(parents=True, exist_ok=True)
    written = []
    for name in mart_names():
        _export_query(conn, 'SELECT * FROM "%s"' % name, public_dir / (name + ".csv"))
        written.append(name + ".csv")
    _export_query(conn, "SELECT * FROM AuditMetrics ORDER BY metric", public_dir / "audit_metrics.csv")
    written.append("audit_metrics.csv")

    rng = random.Random(SAMPLE_SEED)
    cols, rows = _sample(conn, "FactSpotifyStreams", "stream_id",
                         "is_podcast = 0 AND is_timestamp_anomaly = 0 AND incognito_flag = 0",
                         SAMPLE_SPOTIFY_ROWS, rng)
    _write(public_dir / "sample_spotify_streams.csv", cols, rows)
    cols, rows = _sample(conn, "FactYouTubeEvents", "event_id", "is_music_event = 1", SAMPLE_YOUTUBE_ROWS, rng)
    _write(public_dir / "sample_youtube_music_events.csv", cols, rows)
    written += ["sample_spotify_streams.csv", "sample_youtube_music_events.csv"]
    return written
