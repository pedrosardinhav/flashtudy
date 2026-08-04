import { useEffect, useMemo, useState } from "react";
import {
  ChevronLeft,
  ChevronRight,
  Pencil,
  Play,
  Plus,
  Search,
  Sparkles,
  Trash2,
} from "lucide-react";

const emptyState = {
  questions: [],
  progress: {
    xp: 0,
    level: 1,
    best_streak: 0,
    total_correct: 0,
    total_review: 0,
    questions_added: 0,
    xp_needed: 100,
  },
};

function normalizeState(payload) {
  return payload || emptyState;
}

const BACKEND_URL = import.meta.env.VITE_BACKEND_URL ?? "http://127.0.0.1:8000";

async function request(path, options = {}) {
  const response = await fetch(`${BACKEND_URL}${path}`, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {}),
    },
    ...options,
  });

  if (!response.ok) {
    const text = await response.text();
    throw new Error(text || `Backend error ${response.status}`);
  }

  if (response.status === 204) {
    return null;
  }

  return response.json();
}

async function loadState() {
  const [questions, progress] = await Promise.all([
    request("/questions"),
    request("/progress"),
  ]);

  return {
    questions,
    progress: {
      ...progress,
      xp_needed: progress.level * 100,
    },
  };
}

export default function App() {
  const [state, setState] = useState(emptyState);
  const [search, setSearch] = useState("");
  const [question, setQuestion] = useState("");
  const [answer, setAnswer] = useState("");
  const [editingId, setEditingId] = useState(null);
  const [session, setSession] = useState({
    cards: [],
    index: 0,
    answerVisible: false,
    correct: 0,
    review: 0,
    streak: 0,
  });
  const [notice, setNotice] = useState("");

  useEffect(() => {
    refresh();
  }, []);

  async function refresh() {
    const payload = await loadState();
    setState(normalizeState(payload));
  }

  function toast(message) {
    setNotice(message);
    window.clearTimeout(window.__flashtudyToast);
    window.__flashtudyToast = window.setTimeout(() => setNotice(""), 1800);
  }

  async function saveCard(event) {
    event.preventDefault();
    if (!question.trim() || !answer.trim()) {
      toast("Preencha a pergunta e a resposta.");
      return;
    }

    if (editingId) {
      await request(`/questions/${editingId}`, {
        method: "PUT",
        body: JSON.stringify({ question, answer }),
      });
      toast("Carta atualizada.");
    } else {
      await request("/questions", {
        method: "POST",
        body: JSON.stringify({ question, answer }),
      });
      toast("Carta criada.");
    }

    setQuestion("");
    setAnswer("");
    setEditingId(null);
    await refresh();
  }

  async function deleteCard(questionId) {
    await request(`/questions/${questionId}`, { method: "DELETE" });
    toast("Carta excluída.");
    await refresh();
  }

  function editCard(card) {
    setEditingId(card.id);
    setQuestion(card.question);
    setAnswer(card.answer);
  }

  function startSession() {
    if (!state.questions.length) {
      toast("Crie cartas antes de estudar.");
      return;
    }
    setSession({
      cards: [...state.questions].sort(() => Math.random() - 0.5),
      index: 0,
      answerVisible: false,
      correct: 0,
      review: 0,
      streak: 0,
    });
  }

  function moveCard(direction) {
    if (!session.cards.length) return;
    setSession((current) => ({
      ...current,
      index: (current.index + direction + current.cards.length) % current.cards.length,
      answerVisible: false,
    }));
  }

  async function mark(kind) {
    const card = session.cards[session.index];
    if (!card) {
      toast("Inicie uma sessão para responder cartas.");
      return;
    }

    if (!session.answerVisible) {
      toast("Vire a carta antes de marcar.");
      return;
    }

    if (kind === "correct") {
      const streak = session.streak + 1;
      await request(`/questions/${card.id}/mastered`, {
        method: "POST",
        body: JSON.stringify({ mastered: true }),
      });
      await request("/progress/record_correct", {
        method: "POST",
        body: JSON.stringify({ streak }),
      });
      setSession((current) => ({
        ...current,
        correct: current.correct + 1,
        streak,
        index: (current.index + 1) % current.cards.length,
        answerVisible: false,
      }));
      toast("Acertou!");
    } else {
      await request(`/questions/${card.id}/mastered`, {
        method: "POST",
        body: JSON.stringify({ mastered: false }),
      });
      await request("/progress/record_review", {
        method: "POST",
      });
      setSession((current) => ({
        ...current,
        review: current.review + 1,
        streak: 0,
        index: (current.index + 1) % current.cards.length,
        answerVisible: false,
      }));
      toast("Revisar!");
    }
    await refresh();
  }

  const filteredQuestions = useMemo(() => {
    const term = search.trim().toLowerCase();
    if (!term) return state.questions;
    return state.questions.filter((card) =>
      `${card.question} ${card.answer}`.toLowerCase().includes(term),
    );
  }, [search, state.questions]);

  const xpNeeded = state.progress.xp_needed || state.progress.level * 100;
  const xpPercent = Math.min(100, Math.round((state.progress.xp / xpNeeded) * 100));
  const currentCard = session.cards[session.index];

  return (
    <main className="app-shell">
      <Header onStart={startSession} onRefresh={refresh} cardsCount={state.questions.length} />

      <section className="page">
        <div className="app-grid">
          <StudyPanel
            currentCard={currentCard}
            session={session}
            startSession={startSession}
            moveCard={moveCard}
            mark={mark}
            setSession={setSession}
          />

          <CardManager
            answer={answer}
            deleteCard={deleteCard}
            editCard={editCard}
            editingId={editingId}
            filteredQuestions={filteredQuestions}
            question={question}
            saveCard={saveCard}
            search={search}
            setAnswer={setAnswer}
            setQuestion={setQuestion}
            setSearch={setSearch}
          />
        </div>
      </section>

      <div className={`toast ${notice ? "show" : ""}`}>{notice}</div>
    </main>
  );
}

function Header({ onStart, onRefresh, cardsCount }) {
  return (
    <header className="topbar">
      <div className="brand-mark">FT</div>
      <div className="brand-name">
        Flash<span>Tudy</span>
      </div>
      <div className="header-actions">
        <button className="secondary" onClick={onRefresh}>
          Atualizar
        </button>
        <button className="primary" onClick={onStart}>
          <Play size={16} fill="currentColor" />
          Estudar
        </button>
      </div>
      <div className="header-stats">
        <span className="stat-pill">Cartas: {cardsCount}</span>
      </div>
    </header>
  );
}

function StudyPanel({ currentCard, session, startSession, moveCard, mark, setSession }) {
  const body = currentCard
    ? session.answerVisible
      ? currentCard.answer
      : currentCard.question
    : "Clique em iniciar para abrir uma sessão de estudo.";

  return (
    <section className="study-panel">
      <Panel title="Estudo rápido">
        <div className="session-bar">
          <span>{session.cards.length ? `Carta ${session.index + 1} de ${session.cards.length}` : "Nenhuma sessão ativa"}</span>
          <strong>{session.correct} acertos</strong>
          <strong>{session.review} revisões</strong>
          <strong>{session.streak} streak</strong>
        </div>

        <article className={`focus-card ${session.answerVisible ? "answer" : ""}`}>
          <span>{session.answerVisible ? "Resposta" : "Pergunta"}</span>
          <p>{body}</p>
        </article>

        <div className="study-actions">
          <div className="study-actions-row">
            <button className="secondary" onClick={() => moveCard(-1)}>
              <ChevronLeft size={16} />
              Anterior
            </button>
            <button
              className="primary"
              onClick={() =>
                currentCard
                  ? setSession((current) => ({ ...current, answerVisible: !current.answerVisible }))
                  : startSession()
              }
            >
              {currentCard ? "Virar carta" : "Iniciar"}
            </button>
            <button className="secondary" onClick={() => moveCard(1)}>
              Próxima
              <ChevronRight size={16} />
            </button>
          </div>
          <div className="study-actions-row bottom-actions">
            <button className="success" onClick={() => mark("correct")}> 
              Acertou
            </button>
            <button className="warning" onClick={() => mark("review")}> 
              Revisar
            </button>
          </div>
        </div>
      </Panel>
    </section>
  );
}

function CardManager({
  answer,
  deleteCard,
  editCard,
  editingId,
  filteredQuestions,
  question,
  saveCard,
  search,
  setAnswer,
  setQuestion,
  setSearch,
}) {
  return (
    <section className="cards-manager">
      <Panel title={editingId ? "Editar carta" : "Nova carta"}>
        <form className="card-form" onSubmit={saveCard}>
          <textarea
            value={question}
            onChange={(event) => setQuestion(event.target.value)}
            placeholder="Pergunta"
          />
          <textarea
            value={answer}
            onChange={(event) => setAnswer(event.target.value)}
            placeholder="Resposta"
          />
          <div className="form-actions">
            <button className="primary" type="submit">
              <Sparkles size={16} />
              {editingId ? "Salvar" : "Adicionar carta"}
            </button>
            <button
              className="secondary"
              type="button"
              onClick={() => {
                setQuestion("");
                setAnswer("");
              }}
            >
              Limpar
            </button>
          </div>
        </form>
      </Panel>

      <Panel title="Minhas cartas">
        <label className="search-box">
          <Search size={16} />
          <input
            value={search}
            onChange={(event) => setSearch(event.target.value)}
            placeholder="Buscar carta..."
          />
        </label>
        <div className="card-list">
          {filteredQuestions.length ? (
            filteredQuestions.map((card) => (
              <article className="study-card" key={card.id}>
                <div className="study-card-top">
                  <span className={card.mastered ? "badge good" : "badge"}>
                    {card.mastered ? "Dominada" : "Em estudo"}
                  </span>
                  <div>
                    <button className="icon-button" onClick={() => editCard(card)} title="Editar">
                      <Pencil size={16} />
                    </button>
                    <button className="icon-button danger" onClick={() => deleteCard(card.id)} title="Excluir">
                      <Trash2 size={16} />
                    </button>
                  </div>
                </div>
                <h3>{card.question}</h3>
                <p>{card.answer}</p>
              </article>
            ))
          ) : (
            <p className="muted">Nenhuma carta encontrada. Crie uma nova carta ao lado.</p>
          )}
        </div>
      </Panel>
    </section>
  );
}

function Panel({ title, children }) {
  return (
    <section className="panel">
      <h2>{title}</h2>
      {children}
    </section>
  );
}
