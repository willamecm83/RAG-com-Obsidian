"""Tela de Configurações — API Key (mascarada) e Model, persistidos em .env."""
from __future__ import annotations

import customtkinter as ctk

from obsidianrag.config import Config


class ConfiguracoesFrame(ctk.CTkFrame):
    """Tela ⚙️ Configurações: salva API_KEY e MODEL em .env.

    Campos:
    - API Key  → entrada mascarada (show="•")
    - Modelo   → entrada de texto livre
    """

    def __init__(self, parent: ctk.CTkFrame, config: Config, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._config = config

        self._build_ui()
        self._preload_values()

    # ------------------------------------------------------------------
    # Construção da UI
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        self.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(self, text="⚙️ Configurações", font=ctk.CTkFont(size=18, weight="bold")).grid(
            row=0, column=0, columnspan=2, pady=(20, 15), padx=20, sticky="w"
        )

        # API Key
        ctk.CTkLabel(self, text="API Key:").grid(row=1, column=0, padx=(20, 8), pady=8, sticky="w")
        self._api_key_entry = ctk.CTkEntry(self, show="•", width=350)
        self._api_key_entry.grid(row=1, column=1, padx=(0, 20), pady=8, sticky="ew")

        # Modelo
        ctk.CTkLabel(self, text="Modelo:").grid(row=2, column=0, padx=(20, 8), pady=8, sticky="w")
        self._model_entry = ctk.CTkEntry(self, width=350)
        self._model_entry.grid(row=2, column=1, padx=(0, 20), pady=8, sticky="ew")

        # Botão Salvar
        self._save_button = ctk.CTkButton(self, text="Salvar", command=self._on_save)
        self._save_button.grid(row=3, column=0, columnspan=2, pady=(12, 4))

        # Mensagem de sucesso (inicialmente oculta)
        self._success_label = ctk.CTkLabel(self, text="✅ Configurações salvas!", text_color="green")
        self._success_label.grid(row=4, column=0, columnspan=2, pady=(0, 12))
        self._success_label.grid_remove()

    # ------------------------------------------------------------------
    # Lógica
    # ------------------------------------------------------------------

    def _preload_values(self) -> None:
        """Pré-preenche os campos com os valores atuais do .env."""
        if self._config.api_key:
            self._api_key_entry.insert(0, self._config.api_key)
        if self._config.model:
            self._model_entry.insert(0, self._config.model)

    def _on_save(self) -> None:
        api_key = self._api_key_entry.get().strip()
        model = self._model_entry.get().strip()
        self._config.save_env(api_key=api_key, model=model)
        self._success_label.grid()
        self.after(3000, self._success_label.grid_remove)
