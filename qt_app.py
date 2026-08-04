import os
import sys
from pathlib import Path

from PySide6.QtCore import Property, QObject, Signal, Slot
from PySide6.QtGui import QGuiApplication
from PySide6.QtQml import QQmlApplicationEngine

import storage


class FlashTudyBridge(QObject):
    changed = Signal()
    toastRequested = Signal(str, str)

    def __init__(self) -> None:
        super().__init__()
        self._session_cards: list[dict] = []
        self._session_index = 0
        self._answer_visible = False
        self._session_correct = 0
        self._session_review = 0
        self._session_streak = 0

    @Property("QVariantList", notify=changed)
    def questions(self) -> list[dict]:
        return storage.load_questions()

    @Property("QVariantMap", notify=changed)
    def progress(self) -> dict:
        progress = storage.load_progress()
        questions = storage.load_questions()
        xp_needed = storage.xp_for_next_level(progress["level"])
        mastered = sum(1 for question in questions if question.get("mastered"))
        return {
            **progress,
            "xp_needed": xp_needed,
            "xp_ratio": 0 if xp_needed == 0 else progress["xp"] / xp_needed,
            "cards_count": len(questions),
            "mastered_count": mastered,
        }

    @Property("QVariantMap", notify=changed)
    def session(self) -> dict:
        total = len(self._session_cards)
        current = self._session_cards[self._session_index] if total else None
        body = ""
        label = "Pergunta"
        if current:
            body = current["answer"] if self._answer_visible else current["question"]
            label = "Resposta" if self._answer_visible else "Pergunta"

        return {
            "active": total > 0,
            "answer_visible": self._answer_visible,
            "index": self._session_index,
            "total": total,
            "position": self._session_index + 1 if total else 0,
            "ratio": 0 if total == 0 else (self._session_index + 1) / total,
            "body": body,
            "label": label,
            "correct": self._session_correct,
            "review": self._session_review,
            "streak": self._session_streak,
        }

    @Slot(str, str)
    def addQuestion(self, question: str, answer: str) -> None:
        question = question.strip()
        answer = answer.strip()
        if not question or not answer:
            self.toastRequested.emit("Preencha pergunta e resposta.", "warning")
            return
        storage.add_question(question, answer)
        self.toastRequested.emit("+10 XP - Carta criada", "success")
        self.changed.emit()

    @Slot(int, str, str)
    def updateQuestion(self, question_id: int, question: str, answer: str) -> None:
        question = question.strip()
        answer = answer.strip()
        if not question or not answer:
            self.toastRequested.emit("Preencha pergunta e resposta.", "warning")
            return
        if storage.update_question(question_id, question, answer):
            self.toastRequested.emit("Carta atualizada", "neutral")
            self.changed.emit()

    @Slot(int)
    def deleteQuestion(self, question_id: int) -> None:
        if storage.delete_question(question_id):
            self.toastRequested.emit("Carta excluida", "neutral")
            self.changed.emit()

    @Slot()
    def startSession(self) -> None:
        questions = storage.load_questions()
        if not questions:
            self.toastRequested.emit("Crie cartas antes de estudar.", "warning")
            return
        self._session_cards = questions
        self._session_index = 0
        self._answer_visible = False
        self._session_correct = 0
        self._session_review = 0
        self._session_streak = 0
        self.toastRequested.emit("Sessao iniciada", "neutral")
        self.changed.emit()

    @Slot()
    def toggleAnswer(self) -> None:
        if not self._session_cards:
            return
        self._answer_visible = not self._answer_visible
        self.changed.emit()

    @Slot(int)
    def moveCard(self, direction: int) -> None:
        if not self._session_cards:
            return
        self._session_index = (self._session_index + direction) % len(self._session_cards)
        self._answer_visible = False
        self.changed.emit()

    @Slot()
    def markCorrect(self) -> None:
        if not self._session_cards or not self._answer_visible:
            return
        current = self._session_cards[self._session_index]
        self._session_streak += 1
        self._session_correct += 1
        storage.mark_mastered(current["id"], True)
        storage.record_correct(self._session_streak)
        self.toastRequested.emit(f"+15 XP - Streak {self._session_streak}", "success")
        self.moveCard(1)

    @Slot()
    def markReview(self) -> None:
        if not self._session_cards or not self._answer_visible:
            return
        current = self._session_cards[self._session_index]
        self._session_streak = 0
        self._session_review += 1
        storage.mark_mastered(current["id"], False)
        storage.record_review()
        self.toastRequested.emit("+5 XP - Revisar depois", "warning")
        self.moveCard(1)


def main() -> int:
    smoke_test = "--smoke-test" in sys.argv
    if smoke_test:
        os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")
        sys.argv.remove("--smoke-test")

    app = QGuiApplication(sys.argv)
    app.setApplicationName("FlashTudy")
    app.setOrganizationName("FlashTudy")

    engine = QQmlApplicationEngine()
    bridge = FlashTudyBridge()
    engine.rootContext().setContextProperty("backend", bridge)
    engine.load(Path(__file__).parent / "ui" / "Main.qml")

    if not engine.rootObjects():
        return 1
    if smoke_test:
        app.processEvents()
        return 0
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
