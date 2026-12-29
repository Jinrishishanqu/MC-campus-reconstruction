"""Private, single-project evidence store. IDs in the API never name files."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import sqlite3
import tempfile
from datetime import datetime, timezone
from contextlib import contextmanager

ROOT = Path(__file__).resolve().parents[1]
DEFAULT_HOME = ROOT / "local/photo-agent"
CAMPUS = {"YL": "岳麓山", "LN": "麓南", "XX": "潇湘", "LINK": "跨校区"}


def now():
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def dump(data):
    return json.dumps(data, ensure_ascii=False, sort_keys=True, allow_nan=False, separators=(",", ":"))


def digest(data):
    return hashlib.sha256(dump(data).encode()).hexdigest()


def sha(path):
    with path.open("rb") as f:
        return hashlib.file_digest(f, "sha256").hexdigest()


def write(path, data):
    """No partly written object is visible even after an interrupted run."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as f:
        temp = Path(f.name)
        try:
            f.write(data)
            f.flush()
            os.fsync(f.fileno())
        except BaseException:
            f.close()
            temp.unlink(missing_ok=True)
            raise
    try:
        os.replace(temp, path)
    finally:
        temp.unlink(missing_ok=True)


def json_file(path, data):
    write(path, (json.dumps(data, ensure_ascii=False, indent=2, allow_nan=False) + "\n").encode())


SCHEMA = """
CREATE TABLE IF NOT EXISTS settings(key TEXT PRIMARY KEY,value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS targets(
    id TEXT PRIMARY KEY, kind TEXT NOT NULL, campus TEXT NOT NULL, name TEXT NOT NULL,
    shape BLOB NOT NULL, details TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS scope ON targets(kind,campus);
CREATE TABLE IF NOT EXISTS levels(
    owner TEXT REFERENCES targets(id), floor TEXT, info TEXT NOT NULL, PRIMARY KEY(owner,floor));
CREATE TABLE IF NOT EXISTS batches(
    id TEXT PRIMARY KEY, created TEXT NOT NULL, label TEXT NOT NULL, report TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS photos(
    hash TEXT PRIMARY KEY, created TEXT NOT NULL, batch TEXT REFERENCES batches(id),
    target TEXT REFERENCES targets(id), area TEXT NOT NULL, section TEXT NOT NULL, series TEXT NOT NULL,
    state TEXT NOT NULL, source TEXT NOT NULL, meta TEXT NOT NULL, quality TEXT NOT NULL,
    hints TEXT NOT NULL, consent INTEGER NOT NULL, signature TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS grouping ON photos(target,area,section,series,state);
CREATE TABLE IF NOT EXISTS sightings(
    batch TEXT REFERENCES batches(id), file TEXT, hash TEXT NOT NULL, info TEXT NOT NULL,
    PRIMARY KEY(batch,file));
CREATE INDEX IF NOT EXISTS prior_sightings ON sightings(hash,file);
CREATE TABLE IF NOT EXISTS events(
    n INTEGER PRIMARY KEY, time TEXT NOT NULL, kind TEXT NOT NULL, subject TEXT, info TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS event_subject ON events(kind,subject);
"""


class Store:
    def __init__(self, home=DEFAULT_HOME, init=False):
        self.home = Path(home).resolve()
        path = self.home / "catalog.sqlite3"
        if not path.exists() and not init:
            raise ValueError("请先用 init 初始化本机照片库")
        self.home.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(path, timeout=30)
        self.db.row_factory = sqlite3.Row
        self.db.execute("PRAGMA foreign_keys=ON")
        self.db.execute("PRAGMA journal_mode=WAL")
        self.db.executescript(SCHEMA)
        if not init and not self.get("base"):
            self.db.close()
            raise ValueError("初始化未完成，请重试 init")

    def __enter__(self):
        return self

    def __exit__(self, *exc):
        self.db.close()

    def get(self, key, default=None):
        row = self.db.execute("SELECT value FROM settings WHERE key=?", (key,)).fetchone()
        return json.loads(row[0]) if row else default

    def set(self, key, value):
        self.db.execute("INSERT OR REPLACE INTO settings VALUES(?,?)", (key, dump(value)))

    def log(self, kind, subject, info):
        self.db.execute("INSERT INTO events(time,kind,subject,info) VALUES(?,?,?,?)",
                        (now(), kind, subject, dump(info)))

    @contextmanager
    def transaction(self):
        with self.db:
            self.db.execute("BEGIN IMMEDIATE")
            yield

    def target(self, key):
        row = self.db.execute("SELECT * FROM targets WHERE id=?", (key,)).fetchone()
        if not row:
            raise ValueError(f"未登记对象 {key}")
        return row

    def object(self, key):
        if len(key) != 64 or any(c not in "0123456789abcdef" for c in key):
            raise ValueError("无效照片编号")
        return self.home / "objects" / key[:2] / (key + ".jpg")

    def photo(self, prefix):
        if len(prefix) < 8 or any(c not in "0123456789abcdef" for c in prefix):
            raise ValueError("需至少 8 个小写十六进制字符定位照片")
        if len(prefix) == 64:
            rows = self.db.execute("SELECT * FROM photos WHERE hash=?", (prefix,)).fetchall()
        else:
            rows = self.db.execute("SELECT * FROM photos WHERE hash GLOB ? LIMIT 2", (prefix + "*",)).fetchall()
        if len(rows) != 1:
            raise ValueError("照片不存在或编号不唯一")
        return rows[0]
