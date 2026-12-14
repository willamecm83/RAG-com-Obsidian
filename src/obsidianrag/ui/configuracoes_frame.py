"""Tela de Configurações — API Key (mascarada) e Model, persistidos em .env."""
from __future__ import annotations

import customtkinter as ctk

from obsidianrag.config import Config
from obsidianrag.core.configuracoes_controller import (
    ConfiguracoesController,
    ConfiguracoesDependencies,
    ConfiguracoesViewState,
)
from obsidianrag.ui.widgets import create_error_label, toggle_error_label


class ConfiguracoesFrame(ctk.CTkFrame):
    """Tela ⚙️ Configurações: salva API_KEY e MODEL em .env.

    Campos:
    - API Key  → entrada mascarada (show="•")
    - Modelo   → entrada de texto livre
    """

    def __init__(self, parent: ctk.CTkFrame, config: Config, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        deps = ConfiguracoesDependencies(
            get_api_key=lambda: config.api_key,
            get_model=lambda: config.model,
            save_env=config.save_env,
        )
        self._controller = ConfiguracoesController(deps=deps)
        self._state = ConfiguracoesViewState()

        self._build_ui()
        self._preload_values()

    # ------------------------------------------------------------------
    # Construção da UI
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            self, text="⚙️ Configurações", font=ctk.CTkFont(size=18, weight="bold")
        ).grid(row=0, column=0, columnspan=2, pady=(20, 15), padx=20, sticky="w")

        self._build_api_key_row()
        self._build_model_row()
        self._build_footer()

    def _build_api_key_row(self) -> None:
        ctk.CTkLabel(self, text="API Key:").grid(
            row=1, column=0, padx=(20, 8), pady=(8, 2), sticky="w"
        )
        self._api_key_var = ctk.StringVar(value=self._controller.initial_api_key)
        self._api_key_var.trace_add("write", self._on_api_key_input)
        self._api_key_entry = ctk.CTkEntry(
            self, textvariable=self._api_key_var, show="•", width=350
        )
        self._api_key_entry.grid(row=1, column=1, padx=(0, 20), pady=(8, 2), sticky="ew")

        self._api_key_error_label = create_error_label(self, row=2, column=1)

    def _build_model_row(self) -> None:
        ctk.CTkLabel(self, text="Modelo:").grid(
            row=3, column=0, padx=(20, 8), pady=(8, 2), sticky="w"
        )
        self._model_var = ctk.StringVar(value=self._controller.initial_model)
        self._model_var.trace_add("write", self._on_model_input)
        self._model_entry = ctk.CTkEntry(
            self, textvariable=self._model_var, width=350
        )
        self._model_entry.grid(row=3, column=1, padx=(0, 20), pady=(8, 2), sticky="ew")

        self._model_error_label = create_error_label(self, row=4, column=1)

    def _build_footer(self) -> None:
        self._save_button = ctk.CTkButton(self, text="Salvar", command=self._on_save)
        self._save_button.grid(row=5, column=0, columnspan=2, pady=(12, 4))

        self._feedback_label = ctk.CTkLabel(self, text="")
        self._feedback_label.grid(row=6, column=0, columnspan=2, pady=(0, 12))
        self._feedback_label.grid_remove()

    # ------------------------------------------------------------------
    # Lógica
    # ------------------------------------------------------------------

    def _preload_values(self) -> None:
        """Valores iniciais já são carregados via StringVar no construtor."""
        pass

    def _on_api_key_input(self, *_args: object) -> None:
        if self._state.api_key_error or self._state.error_message:
            self._apply_state(self._controller.clear_api_key_error(self._state))

    def _on_model_input(self, *_args: object) -> None:
        if self._state.model_error or self._state.error_message:
            self._apply_state(self._controller.clear_model_error(self._state))

    def _on_save(self) -> None:
        state = self._controller.save(
            api_key=self._api_key_entry.get(),
            model=self._model_entry.get(),
        )
        self._apply_state(state)
        if state.success_message:
            self.after(3000, self._feedback_label.grid_remove)

    def _apply_state(self, state: ConfiguracoesViewState) -> None:
        self._state = state
        toggle_error_label(self._api_key_error_label, state.api_key_error)
        toggle_error_label(self._model_error_label, state.model_error)

        if state.error_message:
            self._feedback_label.configure(text=state.error_message, text_color="red")
            self._feedback_label.grid()
        elif state.success_message:
            self._feedback_label.configure(text=state.success_message, text_color="green")
            self._feedback_label.grid()
        else:
            self._feedback_label.configure(text="")
            self._feedback_label.grid_remove()
