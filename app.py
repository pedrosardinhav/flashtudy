import random
import tkinter as tk
from tkinter import messagebox

import storage
from animations import (
    AnimationRunner,
    ease_in_out_cubic,
    ease_out_back,
    ease_out_cubic,
    lerp,
    lerp_color,
    readable_text_color,
)
from theme import COLORS, FONTS


class GameButton(tk.Button):
    def __init__(self, master, *, color: str, hover: str, **kwargs) -> None:
        self._base_padx = kwargs.pop("padx", 16)
        self._base_pady = kwargs.pop("pady", 8)
        kwargs.setdefault("font", FONTS["body_bold"])
        kwargs.setdefault("fg", readable_text_color(color))
        kwargs.setdefault("activeforeground", readable_text_color(hover))
        kwargs.setdefault("relief", tk.FLAT)
        kwargs.setdefault("cursor", "hand2")
        kwargs.setdefault("padx", self._base_padx)
        kwargs.setdefault("pady", self._base_pady)
        kwargs.setdefault("bd", 0)
        super().__init__(master, bg=color, activebackground=hover, **kwargs)
        self._color = color
        self._hover = hover
        self._runner = AnimationRunner(self)
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)

    def _on_enter(self, _event: tk.Event) -> None:
        self.configure(bg=self._hover)

    def _on_leave(self, _event: tk.Event) -> None:
        self.configure(bg=self._color)

    def _on_press(self, _event: tk.Event) -> None:
        self._runner.run(
            90,
            ease_out_cubic,
            lambda t: self.configure(
                padx=int(lerp(self._base_padx, self._base_padx - 2, t)),
                pady=int(lerp(self._base_pady, self._base_pady - 1, t)),
            ),
            key="press",
        )

    def _on_release(self, _event: tk.Event) -> None:
        self._runner.run(
            140,
            ease_out_back,
            lambda t: self.configure(
                padx=int(lerp(self._base_padx - 2, self._base_padx, t)),
                pady=int(lerp(self._base_pady - 1, self._base_pady, t)),
            ),
            key="press",
        )


class FlashTudyApp(tk.Tk):
    def __init__(self) -> None:
        super().__init__()
        self.title("FlashTudy — DP-900 Quest")
        self.geometry("900x640")
        self.minsize(780, 580)
        self.configure(bg=COLORS["bg"])

        self.anim = AnimationRunner(self)
        self.current_view = ""
        self.flashcard_index = 0
        self.flashcard_order: list[dict] = []
        self.answer_visible = False
        self.session_streak = 0
        self.session_correct = 0
        self.session_review = 0
        self._card_animating = False
        self._view_animating = False
        self._xp_fill_target = 0.0
        self._session_fill_target = 0.0

        self._build_ui()
        self._show_view("bank", animate=False)
        self._refresh_stats(animate=False)
        self._refresh_question_list(animate=False)

    def _build_ui(self) -> None:
        self._build_header()
        self._build_nav()

        self.content = tk.Frame(self, bg=COLORS["bg"])
        self.content.pack(fill=tk.BOTH, expand=True, padx=20, pady=(0, 16))

        self.bank_view = tk.Frame(self.content, bg=COLORS["bg"])
        self.play_view = tk.Frame(self.content, bg=COLORS["bg"])
        self._build_bank_view()
        self._build_play_view()

    def _build_header(self) -> None:
        header = tk.Frame(self, bg=COLORS["surface"], pady=12, padx=20)
        header.pack(fill=tk.X)

        left = tk.Frame(header, bg=COLORS["surface"])
        left.pack(side=tk.LEFT)

        tk.Label(
            left,
            text=" ⚡ ",
            font=FONTS["heading"],
            fg="#ffffff",
            bg=COLORS["accent"],
            padx=4,
            pady=2,
        ).pack(side=tk.LEFT, padx=(0, 8))

        tk.Label(
            left,
            text="FlashTudy",
            font=FONTS["title"],
            fg=COLORS["text"],
            bg=COLORS["surface"],
        ).pack(side=tk.LEFT)

        tk.Label(
            left,
            text="  DP-900 Quest",
            font=FONTS["body"],
            fg=COLORS["text_muted"],
            bg=COLORS["surface"],
        ).pack(side=tk.LEFT, padx=(4, 0))

        stats = tk.Frame(header, bg=COLORS["surface"])
        stats.pack(side=tk.RIGHT)

        self.level_label = tk.Label(
            stats, text="Nível 1", font=FONTS["stat"], fg=COLORS["gold"], bg=COLORS["surface"]
        )
        self.level_label.pack(side=tk.LEFT, padx=(0, 16))

        xp_frame = tk.Frame(stats, bg=COLORS["surface"])
        xp_frame.pack(side=tk.LEFT, padx=(0, 16))
        tk.Label(xp_frame, text="XP", font=FONTS["small"], fg=COLORS["text_muted"], bg=COLORS["surface"]).pack(anchor="w")
        self.xp_bar = tk.Canvas(xp_frame, width=120, height=10, bg=COLORS["surface"], highlightthickness=0)
        self.xp_bar.pack()
        self.xp_bar._anim_fill_width = 0.0
        self.xp_label = tk.Label(
            xp_frame, text="0 / 100", font=FONTS["small"], fg=COLORS["text_muted"], bg=COLORS["surface"]
        )
        self.xp_label.pack(anchor="w")

        self.streak_label = tk.Label(
            stats, text="🔥 0", font=FONTS["emoji_stat"], fg=COLORS["streak"], bg=COLORS["surface"]
        )
        self.streak_label.pack(side=tk.LEFT, padx=(0, 16))

        self.cards_label = tk.Label(
            stats, text="📚 0", font=FONTS["emoji_stat"], fg=COLORS["purple"], bg=COLORS["surface"]
        )
        self.cards_label.pack(side=tk.LEFT)

        tk.Frame(self, bg=COLORS["border"], height=1).pack(fill=tk.X)

    def _build_nav(self) -> None:
        nav = tk.Frame(self, bg=COLORS["bg"], pady=12, padx=20)
        nav.pack(fill=tk.X)

        self.nav_bank_btn = GameButton(
            nav, text="📚  Banco de Cartas", color=COLORS["surface_alt"], hover=COLORS["border"],
            command=lambda: self._show_view("bank"),
        )
        self.nav_bank_btn.pack(side=tk.LEFT, padx=(0, 8))

        self.nav_play_btn = GameButton(
            nav, text="🎮  Modo Quest", color=COLORS["surface_alt"], hover=COLORS["border"],
            command=lambda: self._show_view("play"),
        )
        self.nav_play_btn.pack(side=tk.LEFT)

    def _set_nav_active(self, name: str) -> None:
        active = COLORS["accent"]
        inactive = COLORS["surface_alt"]
        hover_active = COLORS["accent_hover"]
        hover_inactive = COLORS["border"]

        if name == "bank":
            self.nav_bank_btn.configure(bg=active, activebackground=hover_active)
            self.nav_bank_btn._color = active
            self.nav_bank_btn._hover = hover_active
            self.nav_play_btn.configure(bg=inactive, activebackground=hover_inactive)
            self.nav_play_btn._color = inactive
            self.nav_play_btn._hover = hover_inactive
        else:
            self.nav_play_btn.configure(bg=active, activebackground=hover_active)
            self.nav_play_btn._color = active
            self.nav_play_btn._hover = hover_active
            self.nav_bank_btn.configure(bg=inactive, activebackground=hover_inactive)
            self.nav_bank_btn._color = inactive
            self.nav_bank_btn._hover = hover_inactive

    def _show_view(self, name: str, *, animate: bool = True) -> None:
        if name == self.current_view or self._view_animating:
            return

        self._set_nav_active(name)

        if not animate or not self.current_view:
            self.bank_view.pack_forget()
            self.play_view.pack_forget()
            incoming = self.bank_view if name == "bank" else self.play_view
            incoming.pack(fill=tk.BOTH, expand=True)
            self.current_view = name
            return

        outgoing = self.bank_view if self.current_view == "bank" else self.play_view
        incoming = self.play_view if name == "play" else self.bank_view
        self._view_animating = True

        outgoing.pack_forget()
        incoming.place(relx=0, rely=0, relwidth=1, relheight=1, y=20)

        def on_update(t: float) -> None:
            incoming.place_configure(y=int(lerp(20, 0, t)))

        def on_complete() -> None:
            incoming.place_forget()
            incoming.pack(fill=tk.BOTH, expand=True)
            self.current_view = name
            self._view_animating = False

        self.anim.run(340, ease_out_cubic, on_update, on_complete, key="view")

    def _build_bank_view(self) -> None:
        top = tk.Frame(self.bank_view, bg=COLORS["bg"])
        top.pack(fill=tk.X, pady=(0, 12))

        tk.Label(
            top, text="Criar nova carta", font=FONTS["heading"], fg=COLORS["text"], bg=COLORS["bg"]
        ).pack(anchor="w")

        tk.Label(
            top,
            text="+10 XP por carta criada",
            font=FONTS["small"],
            fg=COLORS["gold"],
            bg=COLORS["bg"],
        ).pack(anchor="w", pady=(2, 8))

        form = tk.Frame(top, bg=COLORS["surface"], padx=16, pady=16)
        form.pack(fill=tk.X)
        self._add_border(form)

        tk.Label(form, text="Pergunta", font=FONTS["body_bold"], fg=COLORS["text_muted"], bg=COLORS["surface"]).pack(anchor="w")
        self.question_input = tk.Text(
            form, height=2, wrap=tk.WORD, font=FONTS["body"],
            bg=COLORS["surface_alt"], fg=COLORS["text"], insertbackground=COLORS["accent"],
            relief=tk.FLAT, padx=10, pady=8,
        )
        self.question_input.pack(fill=tk.X, pady=(4, 10))

        tk.Label(form, text="Resposta", font=FONTS["body_bold"], fg=COLORS["text_muted"], bg=COLORS["surface"]).pack(anchor="w")
        self.answer_input = tk.Text(
            form, height=2, wrap=tk.WORD, font=FONTS["body"],
            bg=COLORS["surface_alt"], fg=COLORS["text"], insertbackground=COLORS["accent"],
            relief=tk.FLAT, padx=10, pady=8,
        )
        self.answer_input.pack(fill=tk.X, pady=(4, 12))

        btn_row = tk.Frame(form, bg=COLORS["surface"])
        btn_row.pack(fill=tk.X)
        GameButton(btn_row, text="✨ Criar carta (+10 XP)", color=COLORS["success"], hover=COLORS["success_hover"], command=self._save_question).pack(side=tk.LEFT)
        GameButton(btn_row, text="Limpar", color=COLORS["surface_alt"], hover=COLORS["border"], command=self._clear_form).pack(side=tk.LEFT, padx=(8, 0))

        list_header = tk.Frame(self.bank_view, bg=COLORS["bg"])
        list_header.pack(fill=tk.X, pady=(8, 8))
        tk.Label(list_header, text="Suas cartas", font=FONTS["heading"], fg=COLORS["text"], bg=COLORS["bg"]).pack(side=tk.LEFT)
        self.bank_count_label = tk.Label(list_header, text="0 cartas", font=FONTS["small"], fg=COLORS["text_muted"], bg=COLORS["bg"])
        self.bank_count_label.pack(side=tk.RIGHT)

        list_container = tk.Frame(self.bank_view, bg=COLORS["bg"])
        list_container.pack(fill=tk.BOTH, expand=True)

        self.list_canvas = tk.Canvas(list_container, bg=COLORS["bg"], highlightthickness=0)
        scrollbar = tk.Scrollbar(list_container, orient=tk.VERTICAL, command=self.list_canvas.yview)
        self.list_frame = tk.Frame(self.list_canvas, bg=COLORS["bg"])

        self.list_frame.bind("<Configure>", lambda _e: self.list_canvas.configure(scrollregion=self.list_canvas.bbox("all")))
        self.list_window = self.list_canvas.create_window((0, 0), window=self.list_frame, anchor="nw")
        self.list_canvas.configure(yscrollcommand=scrollbar.set)
        self.list_canvas.pack(side=tk.LEFT, fill=tk.BOTH, expand=True)
        scrollbar.pack(side=tk.RIGHT, fill=tk.Y)

        self.list_canvas.bind("<Configure>", self._resize_list_frame)
        self.list_canvas.bind_all("<MouseWheel>", self._on_mousewheel)

    def _build_play_view(self) -> None:
        session_bar = tk.Frame(self.play_view, bg=COLORS["surface"], padx=16, pady=12)
        session_bar.pack(fill=tk.X, pady=(0, 12))
        self._add_border(session_bar)

        left = tk.Frame(session_bar, bg=COLORS["surface"])
        left.pack(side=tk.LEFT)
        GameButton(
            left, text="🚀 Iniciar Quest", color=COLORS["accent"], hover=COLORS["accent_hover"],
            command=self._start_flashcards,
        ).pack(side=tk.LEFT)

        self.session_stats = tk.Label(
            left, text="Sessão: 0 acertos · 0 revisar", font=FONTS["small"],
            fg=COLORS["text_muted"], bg=COLORS["surface"],
        )
        self.session_stats.pack(side=tk.LEFT, padx=(16, 0))

        self.progress_label = tk.Label(
            session_bar, text="Pronto para jogar", font=FONTS["body_bold"],
            fg=COLORS["purple"], bg=COLORS["surface"],
        )
        self.progress_label.pack(side=tk.RIGHT)

        self.session_progress = tk.Canvas(session_bar, width=200, height=8, bg=COLORS["surface"], highlightthickness=0)
        self.session_progress.pack(side=tk.RIGHT, padx=(0, 12))
        self.session_progress._anim_fill_width = 0.0

        card_outer = tk.Frame(self.play_view, bg=COLORS["bg"])
        card_outer.pack(fill=tk.BOTH, expand=True)

        self.card_frame = tk.Frame(card_outer, bg=COLORS["card"], padx=28, pady=28)
        self.card_frame.pack(fill=tk.BOTH, expand=True, padx=40, pady=8)
        self._add_border(self.card_frame, color=COLORS["accent"])

        self.card_badge = tk.Label(
            self.card_frame, text="❓ PERGUNTA", font=FONTS["small"],
            fg=COLORS["accent"], bg=COLORS["card"],
        )
        self.card_badge.pack(anchor="w")

        self.card_text = tk.Label(
            self.card_frame,
            text='Clique em "Iniciar Quest" para começar sua sessão de estudo!',
            font=FONTS["card"],
            fg=COLORS["text"],
            bg=COLORS["card"],
            wraplength=620,
            justify=tk.LEFT,
            anchor="nw",
        )
        self.card_text.pack(fill=tk.BOTH, expand=True, pady=(12, 0))

        self.answer_section = tk.Frame(self.card_frame, bg=COLORS["card"])

        controls = tk.Frame(self.play_view, bg=COLORS["bg"], pady=12)
        controls.pack(fill=tk.X)

        nav_controls = tk.Frame(controls, bg=COLORS["bg"])
        nav_controls.pack()
        GameButton(nav_controls, text="◀ Anterior", color=COLORS["surface_alt"], hover=COLORS["border"], command=lambda: self._change_card(-1)).pack(side=tk.LEFT, padx=4)
        self.flip_btn = GameButton(
            nav_controls, text="🔄 Virar carta", color=COLORS["purple"], hover=COLORS["accent"],
            command=self._toggle_answer,
        )
        self.flip_btn.pack(side=tk.LEFT, padx=4)
        GameButton(nav_controls, text="Próxima ▶", color=COLORS["surface_alt"], hover=COLORS["border"], command=lambda: self._change_card(1)).pack(side=tk.LEFT, padx=4)

        self.feedback_controls = tk.Frame(controls, bg=COLORS["bg"])
        GameButton(
            self.feedback_controls, text="✅ Acertei! (+15 XP)", color=COLORS["success"],
            hover=COLORS["success_hover"], command=self._mark_correct,
        ).pack(side=tk.LEFT, padx=4)
        GameButton(
            self.feedback_controls, text="📖 Preciso revisar (+5 XP)", color=COLORS["warning"],
            hover=COLORS["warning_hover"], command=self._mark_review,
        ).pack(side=tk.LEFT, padx=4)

    def _add_border(self, widget: tk.Widget, color: str | None = None) -> None:
        widget.configure(highlightbackground=color or COLORS["border"], highlightthickness=1)

    def _resize_list_frame(self, event: tk.Event) -> None:
        self.list_canvas.itemconfigure(self.list_window, width=event.width)

    def _on_mousewheel(self, event: tk.Event) -> None:
        if self.current_view == "bank":
            self.list_canvas.yview_scroll(int(-event.delta / 120), "units")

    def _refresh_stats(self, *, animate: bool = True) -> None:
        progress = storage.load_progress()
        questions = storage.load_questions()
        xp_needed = storage.xp_for_next_level(progress["level"])
        fill_width = 0 if xp_needed == 0 else 120 * progress["xp"] / xp_needed

        self.level_label.configure(text=f"⭐ Nível {progress['level']}")
        self.xp_label.configure(text=f"{progress['xp']} / {xp_needed}")
        self.streak_label.configure(text=f"🔥 {progress['best_streak']}")
        self.cards_label.configure(text=f"📚 {len(questions)}")

        if animate:
            self.anim.animate_bar(
                self.xp_bar,
                fill_width,
                width=120,
                height=10,
                bg_color=COLORS["xp_bar_bg"],
                fill_color=COLORS["xp_bar_fill"],
                key="xp_bar",
            )
        else:
            self.xp_bar._anim_fill_width = fill_width
            self.xp_bar.delete("all")
            self.xp_bar.create_rectangle(0, 0, 120, 10, fill=COLORS["xp_bar_bg"], outline="")
            if fill_width > 0:
                self.xp_bar.create_rectangle(0, 0, fill_width, 10, fill=COLORS["xp_bar_fill"], outline="")

    def _refresh_question_list(self, *, animate: bool = True) -> None:
        for child in self.list_frame.winfo_children():
            child.destroy()

        questions = storage.load_questions()
        self.bank_count_label.configure(text=f"{len(questions)} carta{'s' if len(questions) != 1 else ''}")

        if not questions:
            tk.Label(
                self.list_frame,
                text="Nenhuma carta ainda. Crie a primeira e ganhe +10 XP!",
                font=FONTS["body"],
                fg=COLORS["text_muted"],
                bg=COLORS["surface"],
                pady=24,
                padx=16,
            ).pack(fill=tk.X)
            self._refresh_stats(animate=animate)
            return

        for index, entry in enumerate(questions):
            card = self._create_question_card(entry)
            if animate:
                self._animate_list_card(card, index)

        self._refresh_stats(animate=animate)

    def _animate_list_card(self, card: tk.Frame, index: int) -> None:
        card.update_idletasks()
        card.pack_configure(pady=(18, 6))

        delay = index * 50

        def start() -> None:
            def on_update(t: float) -> None:
                card.pack_configure(pady=(int(lerp(18, 6, t)), 6))

            self.anim.run(380, ease_out_cubic, on_update, key=f"list-{index}")

        self.after(delay, start)

    def _create_question_card(self, entry: dict) -> tk.Frame:
        card = tk.Frame(self.list_frame, bg=COLORS["surface"], padx=14, pady=12)
        card.pack(fill=tk.X, padx=12, pady=6)
        self._add_border(card)

        header = tk.Frame(card, bg=COLORS["surface"])
        header.pack(fill=tk.X)

        if entry.get("mastered"):
            badge_text, badge_fg, badge_bg = "🏆 Dominada", "#8a6a00", lerp_color(COLORS["surface"], COLORS["gold"], 0.18)
        else:
            badge_text, badge_fg, badge_bg = "🃏 Carta", COLORS["text_muted"], COLORS["surface_alt"]
        tk.Label(
            header, text=badge_text, font=FONTS["small"], fg=badge_fg, bg=badge_bg, padx=8, pady=2,
        ).pack(side=tk.LEFT)

        actions = tk.Frame(header, bg=COLORS["surface"])
        actions.pack(side=tk.RIGHT)
        GameButton(
            actions, text="Editar", color=COLORS["surface_alt"], hover=COLORS["border"],
            padx=10, pady=4, command=lambda qid=entry["id"]: self._edit_selected(qid),
        ).pack(side=tk.LEFT, padx=(0, 4))
        GameButton(
            actions, text="Excluir", color=COLORS["danger"], hover=COLORS["danger_hover"],
            padx=10, pady=4, command=lambda qid=entry["id"]: self._delete_selected(qid),
        ).pack(side=tk.LEFT)

        tk.Label(
            card, text=entry["question"], font=FONTS["body_bold"],
            fg=COLORS["text"], bg=COLORS["surface"], wraplength=700, justify=tk.LEFT, anchor="w",
        ).pack(fill=tk.X, pady=(8, 4))

        tk.Label(
            card, text=f"→ {entry['answer']}", font=FONTS["body"],
            fg=COLORS["text_muted"], bg=COLORS["surface"], wraplength=700, justify=tk.LEFT, anchor="w",
        ).pack(fill=tk.X)

        return card

    def _clear_form(self) -> None:
        self.question_input.delete("1.0", tk.END)
        self.answer_input.delete("1.0", tk.END)
        self.question_input.focus_set()

    def _save_question(self) -> None:
        question = self.question_input.get("1.0", tk.END).strip()
        answer = self.answer_input.get("1.0", tk.END).strip()

        if not question or not answer:
            messagebox.showwarning("Campos vazios", "Preencha a pergunta e a resposta.")
            return

        storage.add_question(question, answer)
        self._clear_form()
        self._refresh_question_list()
        self._show_xp_toast("+10 XP — Carta criada!", COLORS["success"])

    def _edit_selected(self, question_id: int) -> None:
        entry = next((q for q in storage.load_questions() if q["id"] == question_id), None)
        if entry is None:
            return

        dialog = tk.Toplevel(self)
        dialog.title("Editar carta")
        dialog.geometry("540x360")
        dialog.configure(bg=COLORS["bg"])
        dialog.transient(self)
        dialog.grab_set()
        dialog.attributes("-alpha", 0.0)

        tk.Label(dialog, text="Editar carta", font=FONTS["heading"], fg=COLORS["text"], bg=COLORS["bg"]).pack(anchor="w", padx=16, pady=(16, 8))

        form = tk.Frame(dialog, bg=COLORS["surface"], padx=16, pady=16)
        form.pack(fill=tk.BOTH, expand=True, padx=16)
        self._add_border(form)

        tk.Label(form, text="Pergunta", font=FONTS["body_bold"], fg=COLORS["text_muted"], bg=COLORS["surface"]).pack(anchor="w")
        question_box = tk.Text(form, height=4, wrap=tk.WORD, font=FONTS["body"], bg=COLORS["surface_alt"], fg=COLORS["text"], insertbackground=COLORS["accent"], relief=tk.FLAT, padx=8, pady=8)
        question_box.pack(fill=tk.BOTH, expand=True, pady=(4, 8))
        question_box.insert("1.0", entry["question"])

        tk.Label(form, text="Resposta", font=FONTS["body_bold"], fg=COLORS["text_muted"], bg=COLORS["surface"]).pack(anchor="w")
        answer_box = tk.Text(form, height=4, wrap=tk.WORD, font=FONTS["body"], bg=COLORS["surface_alt"], fg=COLORS["text"], insertbackground=COLORS["accent"], relief=tk.FLAT, padx=8, pady=8)
        answer_box.pack(fill=tk.BOTH, expand=True, pady=(4, 8))
        answer_box.insert("1.0", entry["answer"])

        def save_edit() -> None:
            new_question = question_box.get("1.0", tk.END).strip()
            new_answer = answer_box.get("1.0", tk.END).strip()
            if not new_question or not new_answer:
                messagebox.showwarning("Campos vazios", "Preencha a pergunta e a resposta.", parent=dialog)
                return
            storage.update_question(question_id, new_question, new_answer)
            self._refresh_question_list()
            dialog.destroy()

        GameButton(form, text="Salvar", color=COLORS["accent"], hover=COLORS["accent_hover"], command=save_edit).pack(pady=(4, 0))

        runner = AnimationRunner(dialog)

        def fade_in(t: float) -> None:
            dialog.attributes("-alpha", t)

        runner.run(260, ease_out_cubic, fade_in, key="dialog")

    def _delete_selected(self, question_id: int) -> None:
        if not messagebox.askyesno("Confirmar", "Deseja excluir esta carta?"):
            return
        storage.delete_question(question_id)
        self._refresh_question_list()

    def _start_flashcards(self) -> None:
        questions = storage.load_questions()
        if not questions:
            messagebox.showinfo("Sem cartas", "Crie cartas no Banco antes de jogar.")
            return

        self.flashcard_order = questions.copy()
        random.shuffle(self.flashcard_order)
        self.flashcard_index = 0
        self.answer_visible = False
        self.session_streak = 0
        self.session_correct = 0
        self.session_review = 0
        self.session_progress._anim_fill_width = 0.0
        self._update_session_stats()
        self._render_card(animate=False)
        self._pulse_card_frame()

    def _pulse_card_frame(self) -> None:
        base_padx = 40

        def on_update(t: float) -> None:
            pulse = lerp(0, 6, t) if t < 0.5 else lerp(6, 0, (t - 0.5) / 0.5)
            self.card_frame.master.pack_configure(padx=int(base_padx - pulse))

        self.anim.run(420, ease_in_out_cubic, on_update, key="pulse")

    def _update_session_stats(self) -> None:
        self.session_stats.configure(
            text=f"Sessão: {self.session_correct} acertos · {self.session_review} revisar · streak {self.session_streak}"
        )

    def _update_session_progress(self, *, animate: bool = True) -> None:
        if not self.flashcard_order:
            self.session_progress.delete("all")
            self.session_progress._anim_fill_width = 0.0
            return

        total = len(self.flashcard_order)
        current = self.flashcard_index + 1
        fill = 200 * current / total

        if animate:
            self.anim.animate_bar(
                self.session_progress,
                fill,
                width=200,
                height=8,
                bg_color=COLORS["xp_bar_bg"],
                fill_color=COLORS["purple"],
                key="session_bar",
            )
        else:
            self.session_progress._anim_fill_width = fill
            self.session_progress.delete("all")
            self.session_progress.create_rectangle(0, 0, 200, 8, fill=COLORS["xp_bar_bg"], outline="")
            self.session_progress.create_rectangle(0, 0, fill, 8, fill=COLORS["purple"], outline="")

    def _apply_card_state(self, entry: dict | None, show_answer: bool) -> None:
        self.feedback_controls.pack_forget()

        if entry is None:
            self.progress_label.configure(text="Pronto para jogar")
            self.card_badge.configure(text="🎮 QUEST", fg=COLORS["purple"], bg=COLORS["card"])
            self.card_frame.configure(bg=COLORS["card"])
            self.card_text.configure(
                bg=COLORS["card"],
                fg=COLORS["text"],
                text='Clique em "Iniciar Quest" para começar sua sessão de estudo!',
            )
            self._add_border(self.card_frame, color=COLORS["accent"])
            return

        total = len(self.flashcard_order)
        current = self.flashcard_index + 1
        self.progress_label.configure(text=f"Carta {current} / {total}")

        if show_answer:
            bg = COLORS["card_back"]
            self.card_badge.configure(text="💡 RESPOSTA", fg=COLORS["success"], bg=bg)
            self.card_frame.configure(bg=bg)
            self.card_text.configure(bg=bg, fg=COLORS["text"], text=entry["answer"])
            self._add_border(self.card_frame, color=COLORS["success"])
            self.flip_btn.configure(text="🔄 Ver pergunta")
            self.feedback_controls.pack(pady=(12, 0))
        else:
            bg = COLORS["card"]
            self.card_badge.configure(text="❓ PERGUNTA", fg=COLORS["accent"], bg=bg)
            self.card_frame.configure(bg=bg)
            self.card_text.configure(bg=bg, fg=COLORS["text"], text=entry["question"])
            self._add_border(self.card_frame, color=COLORS["accent"])
            self.flip_btn.configure(text="🔄 Virar carta")

    def _render_card(self, *, animate: bool = False) -> None:
        if not self.flashcard_order:
            self._apply_card_state(None, False)
            self._update_session_progress(animate=animate)
            return

        entry = self.flashcard_order[self.flashcard_index]
        self._apply_card_state(entry, self.answer_visible)
        self._update_session_progress(animate=animate)

    def _toggle_answer(self) -> None:
        if self._card_animating or not self.flashcard_order:
            return

        entry = self.flashcard_order[self.flashcard_index]
        target_answer = not self.answer_visible

        from_bg = COLORS["card"] if not self.answer_visible else COLORS["card_back"]
        to_bg = COLORS["card_back"] if not self.answer_visible else COLORS["card"]
        from_border = COLORS["accent"] if not self.answer_visible else COLORS["success"]
        to_border = COLORS["success"] if not self.answer_visible else COLORS["accent"]

        self._card_animating = True
        self.feedback_controls.pack_forget()
        swapped = {"done": False}

        def on_update(t: float) -> None:
            if t <= 0.5:
                phase = ease_in_out_cubic(t / 0.5)
                pad = int(lerp(28, 10, phase))
                self.card_frame.configure(padx=pad, pady=pad)
                bg = lerp_color(from_bg, to_bg, phase * 0.35)
                border = lerp_color(from_border, to_border, phase * 0.35)
                self.card_frame.configure(bg=bg)
                self.card_badge.configure(bg=bg)
                self.card_text.configure(bg=bg, fg=lerp_color(COLORS["text"], from_bg, phase))
                self._add_border(self.card_frame, color=border)
            else:
                if not swapped["done"]:
                    swapped["done"] = True
                    self.answer_visible = target_answer
                    self._apply_card_state(entry, target_answer)

                phase = ease_out_cubic((t - 0.5) / 0.5)
                pad = int(lerp(10, 28, phase))
                self.card_frame.configure(padx=pad, pady=pad)
                bg = lerp_color(from_bg, to_bg, lerp(0.35, 1.0, phase))
                border = lerp_color(from_border, to_border, lerp(0.35, 1.0, phase))
                self.card_frame.configure(bg=bg)
                self.card_badge.configure(bg=bg)
                self.card_text.configure(bg=bg, fg=lerp_color(to_bg, COLORS["text"], phase))
                self._add_border(self.card_frame, color=border)

        def on_complete() -> None:
            self._card_animating = False
            self._apply_card_state(entry, self.answer_visible)

        self.anim.run(360, ease_in_out_cubic, on_update, on_complete, key="card_flip")

    def _change_card(self, direction: int) -> None:
        if self._card_animating or not self.flashcard_order:
            return

        bg = COLORS["card_back"] if self.answer_visible else COLORS["card"]
        self._card_animating = True
        self.feedback_controls.pack_forget()
        slide = 18 * direction

        def on_update_out(t: float) -> None:
            offset = int(lerp(0, -slide, ease_in_out_cubic(t)))
            fade = lerp_color(COLORS["text"], bg, ease_in_out_cubic(t))
            self.card_text.pack_configure(pady=(12 + offset, 0))
            self.card_text.configure(fg=fade)

        def swap_and_in() -> None:
            self.flashcard_index = (self.flashcard_index + direction) % len(self.flashcard_order)
            self.answer_visible = False
            entry = self.flashcard_order[self.flashcard_index]
            self._apply_card_state(entry, False)
            self.card_text.pack_configure(pady=(12 + slide, 0))
            self.card_text.configure(fg=lerp_color(COLORS["text"], COLORS["card"], 1.0))

            def on_update_in(t: float) -> None:
                offset = int(lerp(-slide, 0, ease_out_cubic(t)))
                fade = lerp_color(COLORS["card"], COLORS["text"], ease_out_cubic(t))
                self.card_text.pack_configure(pady=(12 + offset, 0))
                self.card_text.configure(fg=fade)

            def on_complete() -> None:
                self.card_text.pack_configure(pady=(12, 0))
                self.card_text.configure(fg=COLORS["text"])
                self._card_animating = False
                self._update_session_progress()

            self.anim.run(260, ease_out_cubic, on_update_in, on_complete, key="card_slide_in")

        self.anim.run(220, ease_in_out_cubic, on_update_out, swap_and_in, key="card_slide_out")

    def _next_card(self) -> None:
        self._change_card(1)

    def _prev_card(self) -> None:
        self._change_card(-1)

    def _mark_correct(self) -> None:
        if not self.flashcard_order or not self.answer_visible or self._card_animating:
            return

        entry = self.flashcard_order[self.flashcard_index]
        self.session_streak += 1
        self.session_correct += 1
        storage.mark_mastered(entry["id"], True)
        storage.record_correct(self.session_streak)
        self._refresh_stats()
        self._update_session_stats()
        self._show_xp_toast(f"+15 XP — Streak {self.session_streak}!", COLORS["success"])
        self._next_card()

    def _mark_review(self) -> None:
        if not self.flashcard_order or not self.answer_visible or self._card_animating:
            return

        entry = self.flashcard_order[self.flashcard_index]
        self.session_streak = 0
        self.session_review += 1
        storage.mark_mastered(entry["id"], False)
        storage.record_review()
        self._refresh_stats()
        self._update_session_stats()
        self._show_xp_toast("+5 XP — Continue praticando!", COLORS["warning"])
        self._next_card()

    def _show_xp_toast(self, message: str, color: str) -> None:
        toast = tk.Toplevel(self)
        toast.overrideredirect(True)
        toast.attributes("-topmost", True)
        toast.attributes("-alpha", 0.0)

        width, height = 280, 44
        x = self.winfo_x() + self.winfo_width() // 2 - width // 2
        y = self.winfo_y() + 72
        toast.geometry(f"{width}x{height}+{x}+{y}")

        canvas = tk.Canvas(toast, width=width, height=height, bg=COLORS["bg"], highlightthickness=0, bd=0)
        canvas.pack(fill=tk.BOTH, expand=True)

        runner = AnimationRunner(toast)
        start_y = y - 16

        def draw(alpha: float, offset_y: float) -> None:
            toast.geometry(f"{width}x{height}+{x}+{int(offset_y)}")
            toast.attributes("-alpha", alpha)
            canvas.delete("all")
            fill = lerp_color(color, COLORS["bg"], 1 - alpha)
            canvas.create_rectangle(6, 4, width - 6, height - 4, fill=fill, outline="", width=0)
            canvas.create_text(width // 2, height // 2, text=message, fill=COLORS["text"], font=FONTS["body_bold"])

        def fade_in(t: float) -> None:
            draw(t, lerp(start_y, y, ease_out_cubic(t)))

        def hold_and_fade() -> None:
            toast.after(900, lambda: runner.run(280, ease_out_cubic, fade_out, lambda: toast.destroy(), key="toast-out"))

        def fade_out(t: float) -> None:
            draw(1 - t, lerp(y, y - 12, t))

        runner.run(320, ease_out_cubic, fade_in, hold_and_fade, key="toast-in")


if __name__ == "__main__":
    app = FlashTudyApp()
    app.mainloop()