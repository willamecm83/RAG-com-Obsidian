"""Janela principal do ObsidianRAG.

Layout:
  ┌────────────┬──────────────────────────────┐
  │  Sidebar   │       Painel de Conteúdo      │
  │  🏠        │                              │
  │  🗄️        │   <frame da tela ativa>      │
  │  🗄️⚙️      │                              │
  │  ⚙️        │                              │
  └────────────┴──────────────────────────────┘

A sidebar exibe botões emoji; clicar em cada um troca o frame ativo.
"""
from __future__ import annotations

from collections.abc import Callable
from pathlib import Path

import customtkinter as ctk

from obsidianrag.config import Config
from obsidianrag.core.embeddings import EmbeddingService
from obsidianrag.core.vector_db_controller import VectorDbDependencies
from obsidianrag.core.vector_store import (
    IndexSummary,
    VectorStore,
    VectorStoreConfig,
    has_existing_database,
)
from obsidianrag.ui.banco_vetorial_frame import BancoVetorialFrame
from obsidianrag.ui.configuracoes_frame import ConfiguracoesFrame
from obsidianrag.ui.placeholder_frame import PlaceholderFrame


class App(ctk.CTk):
    """Janela raiz da aplicação."""

    _SCREENS: list[tuple[str, str]] = [
        ("🏠", "Home"),
        ("🗄️", "Banco Vetorial"),
        ("🗄️⚙️", "Banco Vetorial Config"),
        ("⚙️", "Configurações"),
    ]

    def __init__(self, config: Config) -> None:
        super().__init__()
        self._config = config

        self.title("ObsidianRAG")
        self.geometry("900x600")

        self._build_layout()
        self._build_sidebar()
        self._build_content_frames()

        # Exibe a tela inicial (Home)
        self._show_screen("Home")

    # ------------------------------------------------------------------
    # Layout
    # ------------------------------------------------------------------

    def _build_layout(self) -> None:
        self.grid_columnconfigure(1, weight=1)
        self.grid_rowconfigure(0, weight=1)

        self._sidebar = ctk.CTkFrame(self, width=120, corner_radius=0)
        self._sidebar.grid(row=0, column=0, sticky="nsew")
        self._sidebar.grid_rowconfigure(len(self._SCREENS), weight=1)

        self._content = ctk.CTkFrame(self, corner_radius=0)
        self._content.grid(row=0, column=1, sticky="nsew")
        self._content.grid_rowconfigure(0, weight=1)
        self._content.grid_columnconfigure(0, weight=1)

    def _build_sidebar(self) -> None:
        self._nav_buttons: dict[str, ctk.CTkButton] = {}

        for idx, (emoji, name) in enumerate(self._SCREENS):
            btn = ctk.CTkButton(
                self._sidebar,
                text=emoji,
                font=ctk.CTkFont(size=20),
                width=80,
                height=60,
                corner_radius=8,
                command=lambda n=name: self._show_screen(n),
            )
            btn.grid(row=idx, column=0, padx=10, pady=(10, 0))
            self._nav_buttons[name] = btn

    def _build_content_frames(self) -> None:
        self._frames: dict[str, ctk.CTkFrame] = {}

        for _, name in self._SCREENS:
            if name == "Banco Vetorial":
                frame = BancoVetorialFrame(
                    self._content,
                    deps=self._build_vector_db_dependencies(),
                )
            elif name == "Configurações":
                frame = ConfiguracoesFrame(self._content, config=self._config)
            else:
                frame = PlaceholderFrame(self._content, label=name)

            frame.grid(row=0, column=0, sticky="nsew")
            self._frames[name] = frame

    def _build_vector_db_dependencies(self) -> VectorDbDependencies:
        store_config = VectorStoreConfig()
        embedding_service = EmbeddingService()

        def _index_vault(
            vault_path: Path,
            on_progress: Callable[[int, int], None],
        ) -> IndexSummary:
            store = VectorStore(
                embedding_service=embedding_service,
                config=store_config,
            )
            return store.index_vault(vault_path, on_progress=on_progress)

        return VectorDbDependencies(
            check_db_exists=lambda: has_existing_database(
                db_path=store_config.db_path,
                collection_name=store_config.collection_name,
            ),
            get_vault_path=lambda: self._config.vault_path,
            index_vault=_index_vault,
        )

    # ------------------------------------------------------------------
    # Navegação
    # ------------------------------------------------------------------

    def _show_screen(self, name: str) -> None:
        frame = self._frames[name]
        if hasattr(frame, "on_show"):
            frame.on_show()
        frame.tkraise()
