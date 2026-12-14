"""Tela 🗄️ Banco Vetorial — criação e atualização do Banco Vetorial com progresso."""
from __future__ import annotations

import queue

import customtkinter as ctk

from obsidianrag.core.vector_db_controller import (
    VectorDbController,
    VectorDbDependencies,
    VectorDbViewState,
)

_UPDATE_WARNING_TEXT = "Só clique se você criou ou modificou alguma nota no cofre"
_POLL_INTERVAL_MS = 50


class BancoVetorialFrame(ctk.CTkFrame):
    """Tela 🗄️ Banco Vetorial: cria ou atualiza o Banco Vetorial em background."""

    def __init__(self, parent: ctk.CTkFrame, deps: VectorDbDependencies) -> None:
        super().__init__(parent)
        self._state_queue: queue.Queue[VectorDbViewState] = queue.Queue()
        self._controller = VectorDbController(
            deps=deps,
            on_state_change=self._state_queue.put,
        )

        self._build_ui()
        self._controller.refresh_state()
        self._poll_state_queue()

    def on_show(self) -> None:
        """Atualiza visibilidade condicional dos botões ao abrir a tela."""
        self._controller.refresh_state()

    # ------------------------------------------------------------------
    # Construção da UI
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            self,
            text="🗄️ Banco Vetorial",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, pady=(20, 15), padx=20, sticky="w")

        self._build_create_controls()
        self._build_update_controls()
        self._build_progress_controls()

    def _build_create_controls(self) -> None:
        self._create_button = ctk.CTkButton(
            self,
            text="Criar Banco",
            command=self._controller.create_database,
        )
        self._create_button.grid(row=1, column=0, padx=20, pady=(8, 4), sticky="w")

    def _build_update_controls(self) -> None:
        self._update_button = ctk.CTkButton(
            self,
            text="Atualizar Banco",
            command=self._controller.update_database,
        )
        self._update_button.grid(row=1, column=0, padx=20, pady=(8, 4), sticky="w")

        self._warning_label = ctk.CTkLabel(
            self,
            text=_UPDATE_WARNING_TEXT,
            text_color="gray",
        )
        self._warning_label.grid(row=2, column=0, padx=20, pady=(0, 12), sticky="w")

    def _build_progress_controls(self) -> None:
        self._progress_bar = ctk.CTkProgressBar(self, width=400)
        self._progress_bar.set(0.0)
        self._progress_bar.grid(row=3, column=0, padx=20, pady=(12, 6), sticky="ew")
        self._progress_bar.grid_remove()

        self._status_label = ctk.CTkLabel(self, text="")
        self._status_label.grid(row=4, column=0, padx=20, pady=(0, 12), sticky="w")

    # ------------------------------------------------------------------
    # Atualização thread-safe da UI (apenas na thread principal do Tk)
    # ------------------------------------------------------------------

    def _poll_state_queue(self) -> None:
        latest_state: VectorDbViewState | None = None
        while True:
            try:
                latest_state = self._state_queue.get_nowait()
            except queue.Empty:
                break

        if latest_state is not None:
            self._apply_state(latest_state)

        self.after(_POLL_INTERVAL_MS, self._poll_state_queue)

    def _apply_state(self, state: VectorDbViewState) -> None:
        self._update_buttons_visibility(state)
        self._update_progress_widgets(state)

    def _update_buttons_visibility(self, state: VectorDbViewState) -> None:
        self._create_button.grid() if state.show_create_button else self._create_button.grid_remove()
        self._update_button.grid() if state.show_update_button else self._update_button.grid_remove()
        self._warning_label.grid() if state.show_update_warning else self._warning_label.grid_remove()

        button_state = "disabled" if state.is_indexing else "normal"
        self._create_button.configure(state=button_state)
        self._update_button.configure(state=button_state)

    def _update_progress_widgets(self, state: VectorDbViewState) -> None:
        self._progress_bar.grid() if state.show_progress else self._progress_bar.grid_remove()
        self._progress_bar.set(state.progress)
        text_color: str | tuple[str, str] = "red" if state.is_error else ("gray10", "gray90")
        self._status_label.configure(text=state.status_text, text_color=text_color)
