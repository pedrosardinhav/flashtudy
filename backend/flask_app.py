"""
Lightweight Flask backend for development/testing.
Provides endpoints similar to the FastAPI implementation so the frontend can call them.
Run with: python backend\flask_app.py
"""
from __future__ import annotations
from pathlib import Path
import sqlite3
from flask import Flask, jsonify, request, abort
from flask_cors import CORS
from dataclasses import asdict, dataclass
import os

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
DB_PATH = Path(os.getenv("FLASHSTUDY_DB", DATA_DIR / "flashstudy.db"))

app = Flask(__name__)
CORS(app, origins=["http://localhost:5173", "http://localhost:3000", "http://127.0.0.1:5173", "*"])


def _get_conn():
    conn = sqlite3.connect(str(DB_PATH), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    return conn


def _ensure_schema():
    # simple check: create tables if missing
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS questions (
          id INTEGER PRIMARY KEY AUTOINCREMENT,
          question TEXT NOT NULL,
          answer TEXT NOT NULL,
          mastered INTEGER NOT NULL DEFAULT 0,
          created_at TEXT NOT NULL DEFAULT (datetime('now')),
          updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS progress (
          id INTEGER PRIMARY KEY CHECK (id = 1),
          xp INTEGER NOT NULL DEFAULT 0,
          level INTEGER NOT NULL DEFAULT 1,
          best_streak INTEGER NOT NULL DEFAULT 0,
          total_correct INTEGER NOT NULL DEFAULT 0,
          total_review INTEGER NOT NULL DEFAULT 0,
          questions_added INTEGER NOT NULL DEFAULT 0,
          updated_at TEXT NOT NULL DEFAULT (datetime('now'))
        );
        """
    )
    conn.commit()
    conn.close()


# Ensure schema on import/startup
_ensure_schema()


@app.route("/health")
def health():
    return jsonify({"status": "ok"})


@app.route("/questions", methods=["GET"])
def list_questions():
    conn = _get_conn()
    rows = conn.execute("SELECT * FROM questions ORDER BY id ASC").fetchall()
    conn.close()
    out = []
    for r in rows:
        out.append({
            "id": r["id"],
            "question": r["question"],
            "answer": r["answer"],
            "mastered": bool(r["mastered"]),
            "created_at": r["created_at"],
            "updated_at": r["updated_at"],
        })
    return jsonify(out)


@app.route("/questions", methods=["POST"])
def add_question():
    data = request.get_json() or {}
    q = (data.get("question") or "").strip()
    a = (data.get("answer") or "").strip()
    if not q or not a:
        abort(400, "question and answer required")
    conn = _get_conn()
    cur = conn.execute("INSERT INTO questions (question, answer, mastered) VALUES (?, ?, 0)", (q, a))
    conn.commit()
    qid = cur.lastrowid
    row = conn.execute("SELECT * FROM questions WHERE id = ?", (qid,)).fetchone()
    conn.close()
    return jsonify({"id": row["id"], "question": row["question"], "answer": row["answer"], "mastered": bool(row["mastered"]), "created_at": row["created_at"], "updated_at": row["updated_at"]}), 201


@app.route("/questions/<int:question_id>", methods=["PUT"])
def update_question(question_id: int):
    data = request.get_json() or {}
    q = (data.get("question") or "").strip()
    a = (data.get("answer") or "").strip()
    if not q or not a:
        abort(400, "question and answer required")
    conn = _get_conn()
    cur = conn.execute("UPDATE questions SET question = ?, answer = ?, updated_at = datetime('now') WHERE id = ?", (q, a, question_id))
    conn.commit()
    row = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
    conn.close()
    if not row:
        abort(404)
    return jsonify({"id": row["id"], "question": row["question"], "answer": row["answer"], "mastered": bool(row["mastered"]), "created_at": row["created_at"], "updated_at": row["updated_at"]})


@app.route("/questions/<int:question_id>", methods=["DELETE"])
def delete_question(question_id: int):
    conn = _get_conn()
    cur = conn.execute("DELETE FROM questions WHERE id = ?", (question_id,))
    conn.commit()
    affected = cur.rowcount
    conn.close()
    if affected == 0:
        abort(404)
    return jsonify({"deleted": question_id})


@app.route("/questions/<int:question_id>/mastered", methods=["POST"])
def mark_mastered(question_id: int):
    data = request.get_json() or {}
    mastered = bool(data.get("mastered", True))
    m = 1 if mastered else 0
    conn = _get_conn()
    cur = conn.execute("UPDATE questions SET mastered = ?, updated_at = datetime('now') WHERE id = ?", (m, question_id))
    conn.commit()
    affected = cur.rowcount
    row = conn.execute("SELECT * FROM questions WHERE id = ?", (question_id,)).fetchone()
    conn.close()
    if affected == 0:
        abort(404)
    return jsonify({"id": question_id, "mastered": bool(m)})


@app.route("/progress", methods=["GET"])
def get_progress():
    conn = _get_conn()
    row = conn.execute("SELECT * FROM progress WHERE id = 1").fetchone()
    if not row:
        conn.execute("INSERT OR IGNORE INTO progress (id, xp, level, best_streak, total_correct, total_review, questions_added, updated_at) VALUES (1,0,1,0,0,0,0,datetime('now'))")
        conn.commit()
        row = conn.execute("SELECT * FROM progress WHERE id = 1").fetchone()
    out = {
        "xp": int(row["xp"]),
        "level": int(row["level"]),
        "best_streak": int(row["best_streak"]),
        "total_correct": int(row["total_correct"]),
        "total_review": int(row["total_review"]),
        "questions_added": int(row["questions_added"]),
    }
    conn.close()
    return jsonify(out)


@app.route("/progress/record_correct", methods=["POST"])
def record_correct():
    data = request.get_json() or {}
    streak = int(data.get("streak", 0))
    XP_PER_CORRECT = 15
    XP_PER_LEVEL = 100
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM progress WHERE id = 1")
    row = cur.fetchone()
    if not row:
        cur.execute("INSERT INTO progress (id, xp, level, best_streak, total_correct, total_review, questions_added, updated_at) VALUES (1,0,1,0,0,0,0,datetime('now'))")
        conn.commit()
        cur.execute("SELECT * FROM progress WHERE id = 1")
        row = cur.fetchone()
    xp = int(row["xp"]) + XP_PER_CORRECT
    level = int(row["level"])
    total_correct = int(row["total_correct"]) + 1
    best_streak = int(row["best_streak"]) if row["best_streak"] is not None else 0
    if streak > best_streak:
        best_streak = streak
    while xp >= level * XP_PER_LEVEL:
        xp -= level * XP_PER_LEVEL
        level += 1
    cur.execute("UPDATE progress SET xp = ?, level = ?, best_streak = ?, total_correct = ?, updated_at = datetime('now') WHERE id = 1", (xp, level, best_streak, total_correct))
    conn.commit()
    row = cur.execute("SELECT * FROM progress WHERE id = 1").fetchone()
    conn.close()
    return jsonify({"xp": row["xp"], "level": row["level"], "best_streak": row["best_streak"], "total_correct": row["total_correct"], "total_review": row["total_review"], "questions_added": row["questions_added"]})


@app.route("/progress/record_review", methods=["POST"])
def record_review():
    XP_PER_REVIEW = 5
    XP_PER_LEVEL = 100
    conn = _get_conn()
    cur = conn.cursor()
    cur.execute("SELECT * FROM progress WHERE id = 1")
    row = cur.fetchone()
    if not row:
        cur.execute("INSERT INTO progress (id, xp, level, best_streak, total_correct, total_review, questions_added, updated_at) VALUES (1,0,1,0,0,0,0,datetime('now'))")
        conn.commit()
        cur.execute("SELECT * FROM progress WHERE id = 1")
        row = cur.fetchone()
    xp = int(row["xp"]) + XP_PER_REVIEW
    level = int(row["level"])
    total_review = int(row["total_review"]) + 1
    while xp >= level * XP_PER_LEVEL:
        xp -= level * XP_PER_LEVEL
        level += 1
    cur.execute("UPDATE progress SET xp = ?, level = ?, total_review = ?, updated_at = datetime('now') WHERE id = 1", (xp, level, total_review))
    conn.commit()
    row = cur.execute("SELECT * FROM progress WHERE id = 1").fetchone()
    conn.close()
    return jsonify({"xp": row["xp"], "level": row["level"], "best_streak": row["best_streak"], "total_correct": row["total_correct"], "total_review": row["total_review"], "questions_added": row["questions_added"]})


if __name__ == "__main__":
    print("Starting Flask backend on http://127.0.0.1:8000")
    app.run(host="127.0.0.1", port=8000)
