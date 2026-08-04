#!/usr/bin/env python3
"""
Script to migrate existing JSON storage (questions.json, progress.json) into a SQLite database.
Place this file in backend/ and run: python migrate_json_to_sqlite.py

It will create (by default) data/flashstudy.db next to the project root data folder.
"""
from __future__ import annotations
import argparse
import json
import shutil
import sqlite3
from datetime import datetime
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
QUESTIONS_FILE = DATA_DIR / "questions.json"
PROGRESS_FILE = DATA_DIR / "progress.json"
DEFAULT_DB = DATA_DIR / "flashstudy.db"

SCHEMA_SQL = (Path(__file__).parent / "schema.sql").read_text(encoding="utf-8")


def _read_json(path: Path):
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as f:
        return json.load(f)


def backup_file(path: Path) -> None:
    if not path.exists():
        return
    ts = datetime.now().strftime("%Y%m%d%H%M%S")
    backup = path.with_suffix(path.suffix + f".bak-{ts}")
    shutil.copy2(path, backup)
    print(f"Backed up {path} -> {backup}")


def create_db(db_path: Path) -> sqlite3.Connection:
    db_path.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(db_path))
    conn.executescript(SCHEMA_SQL)
    conn.commit()
    return conn


def migrate(questions_json, progress_json, db_path: Path):
    if db_path.exists():
        backup_file(db_path)

    conn = create_db(db_path)
    cur = conn.cursor()

    # Migrate questions
    questions = questions_json or []
    inserted = 0
    max_id = 0
    for q in questions:
        qid = int(q.get("id")) if q.get("id") is not None else None
        question = q.get("question", "").strip()
        answer = q.get("answer", "").strip()
        mastered = 1 if q.get("mastered") else 0
        now = q.get("created_at") or datetime.utcnow().isoformat()
        updated = q.get("updated_at") or now
        if qid is None:
            cur.execute(
                "INSERT INTO questions (question, answer, mastered, created_at, updated_at) VALUES (?, ?, ?, ?, ?)",
                (question, answer, mastered, now, updated),
            )
            rowid = cur.lastrowid
            max_id = max(max_id, rowid)
        else:
            cur.execute(
                "INSERT INTO questions (id, question, answer, mastered, created_at, updated_at) VALUES (?, ?, ?, ?, ?, ?)",
                (qid, question, answer, mastered, now, updated),
            )
            max_id = max(max_id, qid)
        inserted += 1

    # If table uses AUTOINCREMENT, update sqlite_sequence
    try:
        cur.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='sqlite_sequence'")
        if cur.fetchone():
            cur.execute("UPDATE sqlite_sequence SET seq = ? WHERE name = 'questions'", (max_id,))
    except Exception:
        # sqlite_sequence may not exist on some setups
        pass

    # Migrate progress (single row id=1)
    if progress_json:
        prog = progress_json
        cur.execute(
            "INSERT OR REPLACE INTO progress (id, xp, level, best_streak, total_correct, total_review, questions_added, updated_at) VALUES (1, ?, ?, ?, ?, ?, ?, ?)",
            (
                int(prog.get("xp", 0)),
                int(prog.get("level", 1)),
                int(prog.get("best_streak", 0)),
                int(prog.get("total_correct", 0)),
                int(prog.get("total_review", 0)),
                int(prog.get("questions_added", 0)),
                prog.get("updated_at") or datetime.utcnow().isoformat(),
            ),
        )
    else:
        # ensure a default row exists
        cur.execute("INSERT OR IGNORE INTO progress (id, xp, level, best_streak, total_correct, total_review, questions_added, updated_at) VALUES (1,0,1,0,0,0,0,?)", (datetime.utcnow().isoformat(),))

    conn.commit()
    conn.close()
    print(f"Migrated {inserted} question(s) to {db_path}")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", type=Path, default=DEFAULT_DB, help="Path to SQLite database to create")
    parser.add_argument("--questions", type=Path, help="Override path to questions.json")
    parser.add_argument("--progress", type=Path, help="Override path to progress.json")
    parser.add_argument("--no-backup", action="store_true", help="Don't backup the existing JSON files")
    args = parser.parse_args()

    questions_path = args.questions or QUESTIONS_FILE
    progress_path = args.progress or PROGRESS_FILE

    if not args.no_backup:
        backup_file(questions_path)
        backup_file(progress_path)

    qdata = _read_json(questions_path) or []
    pdata = _read_json(progress_path) or {}

    migrate(qdata, pdata, args.db)


if __name__ == "__main__":
    main()
