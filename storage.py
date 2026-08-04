import json
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data"
QUESTIONS_FILE = DATA_DIR / "questions.json"
PROGRESS_FILE = DATA_DIR / "progress.json"

DEFAULT_PROGRESS = {
    "xp": 0,
    "level": 1,
    "best_streak": 0,
    "total_correct": 0,
    "total_review": 0,
    "questions_added": 0,
}

XP_PER_CORRECT = 15
XP_PER_REVIEW = 5
XP_PER_QUESTION_ADDED = 10
XP_PER_LEVEL = 100


def _ensure_data_dir() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)


def load_questions() -> list[dict]:
    _ensure_data_dir()
    if not QUESTIONS_FILE.exists():
        QUESTIONS_FILE.write_text("[]", encoding="utf-8")
    with QUESTIONS_FILE.open(encoding="utf-8") as f:
        return json.load(f)


def save_questions(questions: list[dict]) -> None:
    _ensure_data_dir()
    with QUESTIONS_FILE.open("w", encoding="utf-8") as f:
        json.dump(questions, f, ensure_ascii=False, indent=2)


def load_progress() -> dict:
    _ensure_data_dir()
    if not PROGRESS_FILE.exists():
        save_progress(DEFAULT_PROGRESS.copy())
        return DEFAULT_PROGRESS.copy()
    with PROGRESS_FILE.open(encoding="utf-8") as f:
        data = json.load(f)
    merged = DEFAULT_PROGRESS.copy()
    merged.update(data)
    return merged


def save_progress(progress: dict) -> None:
    _ensure_data_dir()
    with PROGRESS_FILE.open("w", encoding="utf-8") as f:
        json.dump(progress, f, ensure_ascii=False, indent=2)


def add_question(question: str, answer: str) -> dict:
    questions = load_questions()
    entry = {
        "id": _next_id(questions),
        "question": question.strip(),
        "answer": answer.strip(),
        "mastered": False,
    }
    questions.append(entry)
    save_questions(questions)
    award_xp(XP_PER_QUESTION_ADDED, questions_added=1)
    return entry


def update_question(question_id: int, question: str, answer: str) -> bool:
    questions = load_questions()
    for item in questions:
        if item["id"] == question_id:
            item["question"] = question.strip()
            item["answer"] = answer.strip()
            save_questions(questions)
            return True
    return False


def delete_question(question_id: int) -> bool:
    questions = load_questions()
    updated = [q for q in questions if q["id"] != question_id]
    if len(updated) == len(questions):
        return False
    save_questions(updated)
    return True


def mark_mastered(question_id: int, mastered: bool = True) -> None:
    questions = load_questions()
    for item in questions:
        if item["id"] == question_id:
            item["mastered"] = mastered
            break
    save_questions(questions)


def award_xp(amount: int, *, correct: int = 0, review: int = 0, questions_added: int = 0) -> dict:
    progress = load_progress()
    progress["xp"] += amount
    progress["total_correct"] += correct
    progress["total_review"] += review
    progress["questions_added"] += questions_added

    while progress["xp"] >= progress["level"] * XP_PER_LEVEL:
        progress["xp"] -= progress["level"] * XP_PER_LEVEL
        progress["level"] += 1

    save_progress(progress)
    return progress


def record_correct(streak: int) -> dict:
    progress = award_xp(XP_PER_CORRECT, correct=1)
    if streak > progress["best_streak"]:
        progress["best_streak"] = streak
        save_progress(progress)
    return progress


def record_review() -> dict:
    return award_xp(XP_PER_REVIEW, review=1)


def xp_for_next_level(level: int) -> int:
    return level * XP_PER_LEVEL


def _next_id(questions: list[dict]) -> int:
    if not questions:
        return 1
    return max(q["id"] for q in questions) + 1
