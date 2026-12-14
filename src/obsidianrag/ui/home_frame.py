"""Tela 🏠 Home — busca semântica e Injeção de Wikilinks na Nota Atual."""
from __future__ import annotations

import queue
from tkinter import filedialog

import customtkinter as ctk

from obsidianrag.core.home_controller import (
    HomeController,
    HomeDependencies,
    HomeViewState,
    SearchResultItem,
)
from obsidianrag.ui.widgets import create_error_label, toggle_error_label

_POLL_INTERVAL_MS = 50


class HomeFrame(ctk.CTkFrame):
    """Tela principal: configura Cofre, busca notas e injeta wikilinks."""

    def __init__(self, parent: ctk.CTkFrame, deps: HomeDependencies) -> None:
        super().__init__(parent)
        self._state_queue: queue.Queue[HomeViewState] = queue.Queue()
        self._controller = HomeController(
            deps=deps,
            on_state_change=self._state_queue.put,
        )
        self._result_checkboxes: list[tuple[ctk.CTkCheckBox, ctk.BooleanVar]] = []
        self._rendered_doc_ids: tuple[str, ...] = ()

        self._build_ui()
        self._poll_state_queue()

    # ------------------------------------------------------------------
    # Construção da UI
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(6, weight=1)

        ctk.CTkLabel(
            self,
            text="🏠 Home",
            font=ctk.CTkFont(size=18, weight="bold"),
        ).grid(row=0, column=0, columnspan=3, pady=(20, 15), padx=20, sticky="w")

        self._build_vault_row()
        self._build_current_note_row()
        self._build_search_row()
        self._build_results_area()
        self._build_footer_controls()

    def _build_vault_row(self) -> None:
        ctk.CTkLabel(self, text="Cofre:").grid(
            row=1, column=0, padx=(20, 8), pady=(8, 2), sticky="w"
        )
        self._vault_var = ctk.StringVar(value=self._controller.initial_vault_path)
        self._vault_var.trace_add("write", self._on_vault_var_changed)
        self._vault_entry = ctk.CTkEntry(
            self, textvariable=self._vault_var, placeholder_text="/caminho/para/o/cofre"
        )
        self._vault_entry.grid(row=1, column=1, padx=(0, 8), pady=(8, 2), sticky="ew")

        self._select_vault_button = ctk.CTkButton(
            self, text="Selecionar Pasta", width=140, command=self._on_select_vault
        )
        self._select_vault_button.grid(row=1, column=2, padx=(0, 20), pady=(8, 2))

        self._vault_error_label = create_error_label(
            self, row=2, column=1, columnspan=2
        )

    def _build_current_note_row(self) -> None:
        ctk.CTkLabel(self, text="Nota Atual:").grid(
            row=3, column=0, padx=(20, 8), pady=(8, 2), sticky="w"
        )
        self._note_var = ctk.StringVar()
        self._note_var.trace_add("write", self._on_note_var_changed)
        self._note_entry = ctk.CTkEntry(
            self,
            textvariable=self._note_var,
            placeholder_text="/caminho/para/nota_atual.md",
        )
        self._note_entry.grid(
            row=3, column=1, columnspan=2, padx=(0, 20), pady=(8, 2), sticky="ew"
        )

        self._note_error_label = create_error_label(
            self, row=4, column=1, columnspan=2
        )

    def _build_search_row(self) -> None:
        self._search_button = ctk.CTkButton(
            self,
            text="Buscar Notas Relacionadas",
            command=self._on_search,
        )
        self._search_button.grid(
            row=5, column=0, columnspan=3, padx=20, pady=(12, 8), sticky="w"
        )

    def _build_results_area(self) -> None:
        self._results_frame = ctk.CTkScrollableFrame(self, label_text="Resultados Relevantes")
        self._results_frame.grid(
            row=6, column=0, columnspan=3, padx=20, pady=8, sticky="nsew"
        )
        self._results_frame.grid_columnconfigure(0, weight=1)

    def _build_footer_controls(self) -> None:
        self._feedback_label = ctk.CTkLabel(self, text="")
        self._feedback_label.grid(
            row=7, column=0, columnspan=3, padx=20, pady=(4, 4), sticky="w"
        )

        self._inject_button = ctk.CTkButton(
            self,
            text="Injetar Notas Selecionadas",
            state="disabled",
            command=self._controller.inject_wikilinks,
        )
        self._inject_button.grid(
            row=8, column=0, columnspan=3, padx=20, pady=(4, 20), sticky="w"
        )

    # ------------------------------------------------------------------
    # Eventos da UI
    # ------------------------------------------------------------------

    def _on_vault_var_changed(self, *_args: object) -> None:
        self._controller.set_vault_path(self._vault_var.get())

    def _on_note_var_changed(self, *_args: object) -> None:
        self._controller.clear_note_error()

    def _on_select_vault(self) -> None:
        selected = filedialog.askdirectory(title="Selecionar Cofre")
        if selected:
            self._vault_var.set(selected)

    def _on_search(self) -> None:
        self._controller.search_related_notes(
            vault_path=self._vault_var.get(),
            current_note_path=self._note_entry.get(),
        )

    # ------------------------------------------------------------------
    # Atualização thread-safe da UI
    # ------------------------------------------------------------------

    def _poll_state_queue(self) -> None:
        latest_state: HomeViewState | None = None
        while True:
            try:
                latest_state = self._state_queue.get_nowait()
            except queue.Empty:
                break

        if latest_state is not None:
            self._apply_state(latest_state)

        self.after(_POLL_INTERVAL_MS, self._poll_state_queue)

    def _apply_state(self, state: HomeViewState) -> None:
        self._search_button.configure(
            state="disabled" if state.is_searching else "normal"
        )
        self._inject_button.configure(
            state="normal" if state.can_inject else "disabled"
        )
        self._update_feedback(state)
        doc_ids = tuple(item.document_id for item in state.results)
        if doc_ids != self._rendered_doc_ids:
            self._render_results(state.results)
        else:
            self._sync_checkbox_values(state.results)

    def _update_feedback(self, state: HomeViewState) -> None:
        toggle_error_label(self._vault_error_label, state.vault_error)
        toggle_error_label(self._note_error_label, state.note_error)

        general_error = (
            state.error_message
            if not state.vault_error and not state.note_error
            else ""
        )
        if general_error:
            self._feedback_label.configure(text=general_error, text_color="red")
        elif state.warning_message:
            self._feedback_label.configure(text=state.warning_message, text_color="orange")
        elif state.success_message:
            self._feedback_label.configure(text=state.success_message, text_color="green")
        else:
            self._feedback_label.configure(text="")

    def _render_results(self, results: tuple[SearchResultItem, ...]) -> None:
        for checkbox, _var in self._result_checkboxes:
            checkbox.destroy()
        self._result_checkboxes.clear()

        for row_idx, item in enumerate(results):
            var = ctk.BooleanVar(value=item.selected)
            checkbox = ctk.CTkCheckBox(
                self._results_frame,
                text=item.label,
                variable=var,
                command=lambda doc_id=item.document_id, v=var: self._controller.toggle_selection(
                    doc_id, v.get()
                ),
            )
            checkbox.grid(row=row_idx, column=0, padx=8, pady=4, sticky="w")
            self._result_checkboxes.append((checkbox, var))

        self._rendered_doc_ids = tuple(item.document_id for item in results)

    def _sync_checkbox_values(self, results: tuple[SearchResultItem, ...]) -> None:
        for (_checkbox, var), item in zip(self._result_checkboxes, results):
            if var.get() != item.selected:
                var.set(item.selected)
