"""Create the SQLite database from the DDL file, load rows, export every table to CSV."""
import csv
import sqlite3

from src.config import SCHEMA_SQL, TRANSFORM_SQL_DIR


def create_database(db_path):
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if db_path.exists():
        db_path.unlink()
    conn = sqlite3.connect(db_path)
    conn.executescript(SCHEMA_SQL.read_text(encoding="utf-8"))
    return conn


def table_columns(conn, table):
    return [r[1] for r in conn.execute('PRAGMA table_info("%s")' % table)]


def insert_rows(conn, table, rows):
    """Insert dict rows. Their keys must equal the DDL columns exactly (no silent drift)."""
    cols = table_columns(conn, table)
    if not cols:
        raise ValueError("Table %s is not declared in %s" % (table, SCHEMA_SQL.name))
    for r in rows[:1]:
        if list(r.keys()) != cols:
            raise ValueError("Columns for %s differ from the DDL.\n  rows: %s\n  ddl:  %s"
                             % (table, list(r.keys()), cols))
    conn.executemany(
        'INSERT INTO "%s" VALUES (%s)' % (table, ", ".join("?" * len(cols))),
        [tuple(r[c] for c in cols) for r in rows],
    )


def run_transformations(conn):
    for sql_file in sorted(TRANSFORM_SQL_DIR.glob("*.sql")):
        conn.executescript(sql_file.read_text(encoding="utf-8"))


def export_csv(conn, table, out_dir):
    cur = conn.execute('SELECT * FROM "%s" ORDER BY rowid' % table)
    cols = [d[0] for d in cur.description]
    with open(out_dir / (table + ".csv"), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(cols)
        w.writerows(cur)


def all_tables(conn):
    return [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' AND name NOT LIKE 'sqlite_%' ORDER BY name")]
