"""Tela 🗄️⚙️ Memory Search — entrada e persistência de Memórias Contextuais."""
from __future__ import annotations

import customtkinter as ctk

from obsidianrag.core.memory_search_controller import (
    MemorySearchController,
    MemorySearchDependencies,
    MemorySearchViewState,
)

_INPUT_HINT = "[[nome da nota]] contexto descritivo sobre o assunto"


class MemorySearchFrame(ctk.CTkFrame):
    """Tela para registrar Memórias Contextuais associadas a notas do Cofre."""

    def __init__(
        self,
        parent: ctk.CTkFrame,
        deps: MemorySearchDependencies,
    ) -> None:
        super().__init__(parent)
        self._controller = MemorySearchController(deps=deps)
        self._has_error = False
        self._build_ui()

    # ------------------------------------------------------------------
    # Construção da UI
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(2, weight=1)

        self._build_header()
        self._build_input_area()
        self._build_footer()

    def _build_header(self) -> None:
        ctk.CTkLabel(
            self,
            text="🗄️⚙️ Memory Search",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, padx=20, pady=(20, 6), sticky="w")

        ctk.CTkLabel(
            self,
            text=f"Formato: {_INPUT_HINT}",
            text_color="gray",
        ).grid(row=1, column=0, padx=20, pady=(0, 8), sticky="w")

    def _build_input_area(self) -> None:
        self._textbox = ctk.CTkTextbox(self, wrap="word")
        self._textbox.grid(row=2, column=0, padx=20, pady=8, sticky="nsew")
        self._textbox.bind("<KeyRelease>", self._on_textbox_key_release)
        self._textbox.bind("<<Paste>>", self._on_textbox_key_release)

    def _build_footer(self) -> None:
        self._feedback_label = ctk.CTkLabel(self, text="")
        self._feedback_label.grid(row=3, column=0, padx=20, pady=(4, 4), sticky="w")

        self._save_button = ctk.CTkButton(
            self,
            text="Salvar Memória",
            command=self._on_save,
        )
        self._save_button.grid(row=4, column=0, padx=20, pady=(4, 20), sticky="w")

    # ------------------------------------------------------------------
    # Eventos e atualização da UI
    # ------------------------------------------------------------------

    def _on_textbox_key_release(self, _event: object) -> None:
        if self._has_error:
            self._apply_state(self._controller.clear_feedback())

    def _on_save(self) -> None:
        raw_text = self._textbox.get("1.0", "end-1c")
        state = self._controller.save_memories(raw_text)
        self._apply_state(state)

    def _apply_state(self, state: MemorySearchViewState) -> None:
        self._has_error = bool(state.error_message)
        if state.should_clear_input:
            self._textbox.delete("1.0", "end")
        self._update_feedback(state)

    def _update_feedback(self, state: MemorySearchViewState) -> None:
        if state.error_message:
            self._feedback_label.configure(text=state.error_message, text_color="red")
        elif state.success_message:
            self._feedback_label.configure(
                text=state.success_message, text_color="green"
            )
        else:
            self._feedback_label.configure(text="")
