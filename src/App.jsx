import { useEffect, useMemo, useState } from "react";
import { invoke } from "@tauri-apps/api/core";
import {
  BookOpen,
  Check,
  ChevronLeft,
  ChevronRight,
  Flame,
  Pencil,
  Play,
  Plus,
  Search,
  Sparkles,
  Trophy,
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

export default function App() {
  const [state, setState] = useState(emptyState);
  const [page, setPage] = useState("perfil");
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
    const payload = await invoke("load_state");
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
      await invoke("update_question", {
        questionId: editingId,
        question,
        answer,
      });
      toast("Carta atualizada.");
    } else {
      await invoke("add_question", { question, answer });
      toast("+10 XP - carta criada.");
    }

    setQuestion("");
    setAnswer("");
    setEditingId(null);
    await refresh();
  }

  async function deleteCard(questionId) {
    await invoke("delete_question", { questionId });
    toast("Carta excluida.");
    await refresh();
  }

  function editCard(card) {
    setEditingId(card.id);
    setQuestion(card.question);
    setAnswer(card.answer);
    setPage("cartas");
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
    setPage("estudo");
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
    if (!card || !session.answerVisible) return;

    if (kind === "correct") {
      const streak = session.streak + 1;
      await invoke("record_correct_answer", {
        questionId: card.id,
        streak,
      });
      setSession((current) => ({
        ...current,
        correct: current.correct + 1,
        streak,
        index: (current.index + 1) % current.cards.length,
        answerVisible: false,
      }));
      toast(`+15 XP - sequencia ${streak}.`);
    } else {
      await invoke("record_review_answer", { questionId: card.id });
      setSession((current) => ({
        ...current,
        review: current.review + 1,
        streak: 0,
        index: (current.index + 1) % current.cards.length,
        answerVisible: false,
      }));
      toast("+5 XP - revisar depois.");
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

  const masteredCount = state.questions.filter((card) => card.mastered).length;
  const xpNeeded = state.progress.xp_needed || state.progress.level * 100;
  const xpPercent = Math.min(100, Math.round((state.progress.xp / xpNeeded) * 100));
  const currentCard = session.cards[session.index];

  return (
    <main className="app-shell">
      <Topbar page={page} setPage={setPage} search={search} setSearch={setSearch} />

      <section className="page">
        <ProfileHero
          progress={state.progress}
          cardsCount={state.questions.length}
          masteredCount={masteredCount}
          xpPercent={xpPercent}
          onStart={startSession}
          onCards={() => setPage("cartas")}
        />

        {page === "perfil" && (
          <Dashboard
            questions={state.questions}
            masteredCount={masteredCount}
            startSession={startSession}
            goCards={() => setPage("cartas")}
          />
        )}

        {page === "cartas" && (
          <CardsPage
            answer={answer}
            deleteCard={deleteCard}
            editCard={editCard}
            editingId={editingId}
            filteredQuestions={filteredQuestions}
            question={question}
            saveCard={saveCard}
            setAnswer={setAnswer}
            setEditingId={setEditingId}
            setQuestion={setQuestion}
          />
        )}

        {page === "estudo" && (
          <StudyPage
            currentCard={currentCard}
            mark={mark}
            moveCard={moveCard}
            session={session}
            setSession={setSession}
            startSession={startSession}
          />
        )}
      </section>

      <div className={`toast ${notice ? "show" : ""}`}>{notice}</div>
    </main>
  );
}

function Topbar({ page, setPage, search, setSearch }) {
  const nav = [
    ["perfil", "Inicio"],
    ["cartas", "Cartas"],
    ["estudo", "Estudo"],
    ["roadmap", "Roadmaps"],
    ["ranking", "Ranking"],
  ];

  return (
    <header className="topbar">
      <div className="brand-mark">FT</div>
      <div className="brand-name">
        Flash<span>Tudy</span>
      </div>
      <nav className="nav-links">
        {nav.map(([key, label]) => (
          <button
            className={page === key ? "active" : ""}
            key={key}
            onClick={() => key === "roadmap" || key === "ranking" ? null : setPage(key)}
          >
            {label}
          </button>
        ))}
      </nav>
      <label className="search-box">
        <Search size={16} />
        <input
          value={search}
          onChange={(event) => setSearch(event.target.value)}
          placeholder="Buscar carta..."
        />
      </label>
      <button className="mini-pill">
        <Flame size={15} fill="currentColor" />
        0
      </button>
      <button className="profile-pill">PH</button>
    </header>
  );
}

function ProfileHero({ progress, cardsCount, masteredCount, xpPercent, onStart, onCards }) {
  const metrics = [
    ["streak", progress.best_streak, "dias de streak"],
    ["xp", progress.xp, "XP atual"],
    ["rank", `#${Math.max(225 - masteredCount * 3, 1)}`, "no ranking local"],
    ["cards", cardsCount, "cartas criadas"],
    ["done", masteredCount, "cartas dominadas"],
  ];

  return (
    <section className="profile-card">
      <div className="blue-cover" />
      <div className="profile-main">
        <div className="avatar">PH</div>
        <div className="profile-copy">
          <div className="profile-row">
            <h1>Pedro Henrique</h1>
            <span>Nivel {progress.level}</span>
          </div>
          <p>@flashtudy</p>
          <div className="xp-track">
            <div style={{ width: `${xpPercent}%` }} />
          </div>
        </div>
        <div className="hero-actions">
          <button className="secondary" onClick={onCards}>
            <Plus size={16} />
            Nova carta
          </button>
          <button className="primary" onClick={onStart}>
            <Play size={16} fill="currentColor" />
            Estudar
          </button>
        </div>
      </div>
      <div className="metric-strip">
        {metrics.map(([key, value, label]) => (
          <div className="metric-cell" key={key}>
            <strong>{value}</strong>
            <small>{label}</small>
          </div>
        ))}
      </div>
    </section>
  );
}

function Dashboard({ questions, masteredCount, startSession, goCards }) {
  const recent = questions.slice(-3).reverse();

  return (
    <div className="dashboard-grid">
      <aside className="left-column">
        <Panel title="Sobre">
          <p className="muted">Seu painel de revisao DP-900, com cartas curtas e pratica rapida.</p>
        </Panel>
        <Panel title="Informacoes">
          <InfoLine label="USUARIO" value="@flashtudy" />
          <InfoLine label="MEMBRO DESDE" value="Julho de 2026" />
          <InfoLine label="OBJETIVO" value="DP-900" />
          <InfoLine label="CARTAS DOMINADAS" value={`${masteredCount}`} />
        </Panel>
      </aside>

      <section className="right-column">
        <Panel title="Conquistas">
          <div className="achievement-card">
            <div className="achievement-icon">
              <Trophy size={24} />
            </div>
            <strong>Primeiros passos</strong>
            <span>Conclua sua primeira sessao</span>
          </div>
        </Panel>

        <Panel title="Atividade recente">
          <div className="activity-list">
            {recent.length ? (
              recent.map((card) => (
                <div className="activity-item" key={card.id}>
                  <span className={card.mastered ? "status good" : "status blue"}>
                    {card.mastered ? <Check size={17} /> : <BookOpen size={17} />}
                  </span>
                  <div>
                    <strong>{card.mastered ? "Dominou" : "Criou"} uma carta</strong>
                    <p>{card.question.split("\n")[0]}</p>
                  </div>
                </div>
              ))
            ) : (
              <p className="muted">Crie sua primeira carta para aparecer atividade aqui.</p>
            )}
          </div>
        </Panel>

        <div className="quick-actions">
          <button className="primary" onClick={startSession}>
            <Play size={16} fill="currentColor" />
            Comecar sessao
          </button>
          <button className="secondary" onClick={goCards}>
            <Plus size={16} />
            Adicionar cartas
          </button>
        </div>
      </section>
    </div>
  );
}

function CardsPage({
  answer,
  deleteCard,
  editCard,
  editingId,
  filteredQuestions,
  question,
  saveCard,
  setAnswer,
  setEditingId,
  setQuestion,
}) {
  return (
    <div className="cards-layout">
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
              {editingId ? "Salvar" : "Criar carta"}
            </button>
            <button
              className="secondary"
              type="button"
              onClick={() => {
                setEditingId(null);
                setQuestion("");
                setAnswer("");
              }}
            >
              Limpar
            </button>
          </div>
        </form>
      </Panel>

      <div className="card-list">
        {filteredQuestions.map((card) => (
          <article className="study-card" key={card.id}>
            <div className="study-card-top">
              <span className={card.mastered ? "badge good" : "badge"}>{card.mastered ? "Dominada" : "Em estudo"}</span>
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
        ))}
      </div>
    </div>
  );
}

function StudyPage({ currentCard, mark, moveCard, session, setSession, startSession }) {
  const body = currentCard
    ? session.answerVisible
      ? currentCard.answer
      : currentCard.question
    : "Clique em iniciar para abrir uma sessao de estudos.";

  return (
    <section className="study-layout">
      <Panel title="Sessao">
        <div className="session-bar">
          <span>
            {session.cards.length ? `Carta ${session.index + 1} de ${session.cards.length}` : "Nenhuma sessao ativa"}
          </span>
          <strong>{session.correct} acertos</strong>
          <strong>{session.review} revisar</strong>
          <strong>{session.streak} streak</strong>
        </div>
      </Panel>

      <article className={`focus-card ${session.answerVisible ? "answer" : ""}`}>
        <span>{session.answerVisible ? "Resposta" : "Pergunta"}</span>
        <p>{body}</p>
      </article>

      <div className="study-actions">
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
          Proxima
          <ChevronRight size={16} />
        </button>
        <button className="success" onClick={() => mark("correct")}>
          Acertei
        </button>
        <button className="warning" onClick={() => mark("review")}>
          Revisar
        </button>
      </div>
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

function InfoLine({ label, value }) {
  return (
    <div className="info-line">
      <small>{label}</small>
      <span>{value}</span>
    </div>
  );
}
