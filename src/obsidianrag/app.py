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
from obsidianrag.core.app_controller import AppController
from obsidianrag.core.embeddings import EmbeddingService
from obsidianrag.core.home_controller import HomeDependencies
from obsidianrag.core.memory_search_controller import MemorySearchDependencies
from obsidianrag.core.memory_store import MemoryStore
from obsidianrag.core.vector_db_controller import VectorDbDependencies
from obsidianrag.core.vector_store import (
    IndexSummary,
    RelevantResult,
    VectorStore,
    VectorStoreConfig,
    has_existing_database,
)
from obsidianrag.ui.banco_vetorial_frame import BancoVetorialFrame
from obsidianrag.ui.configuracoes_frame import ConfiguracoesFrame
from obsidianrag.ui.home_frame import HomeFrame
from obsidianrag.ui.memory_search_frame import MemorySearchFrame
from obsidianrag.ui.placeholder_frame import PlaceholderFrame
from obsidianrag.ui.welcome_frame import WelcomeFrame

_ACTIVE_NAV_COLOR = ("#3B8ED0", "#1F6AA5")
_INACTIVE_NAV_COLOR = "transparent"


class App(ctk.CTk):
    """Janela raiz da aplicação."""

    _SCREENS: list[tuple[str, str]] = [
        ("🏠", "Home"),
        ("🗄️", "Banco Vetorial"),
        ("🗄️⚙️", "Memory Search"),
        ("⚙️", "Configurações"),
    ]

    def __init__(self, config: Config) -> None:
        super().__init__()
        self._config = config
        self._app_controller = AppController(get_vault_path=lambda: self._config.vault_path)
        self._store_config = VectorStoreConfig()
        self._embedding_service = EmbeddingService()

        self.title("ObsidianRAG")
        self.geometry("900x600")

        self._build_layout()
        self._build_sidebar()
        self._build_content_frames()

        self._show_initial_screen()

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
                fg_color=_INACTIVE_NAV_COLOR,
                text_color=("gray10", "gray90"),
                command=lambda n=name: self._show_screen(n),
            )
            btn.grid(row=idx, column=0, padx=10, pady=(10, 0))
            self._nav_buttons[name] = btn

    def _build_content_frames(self) -> None:
        self._frames: dict[str, ctk.CTkFrame] = {}

        self._welcome_frame = WelcomeFrame(self._content)
        self._welcome_frame.grid(row=0, column=0, sticky="nsew")

        for _, name in self._SCREENS:
            frame = self._create_screen_frame(name)
            frame.grid(row=0, column=0, sticky="nsew")
            self._frames[name] = frame

    def _create_screen_frame(self, name: str) -> ctk.CTkFrame:
        if name == "Home":
            return HomeFrame(self._content, deps=self._build_home_dependencies())
        if name == "Banco Vetorial":
            return BancoVetorialFrame(
                self._content, deps=self._build_vector_db_dependencies()
            )
        if name == "Memory Search":
            return MemorySearchFrame(
                self._content, deps=self._build_memory_search_dependencies()
            )
        if name == "Configurações":
            return ConfiguracoesFrame(self._content, config=self._config)
        return PlaceholderFrame(self._content, label=name)

    def _create_vector_store(self) -> VectorStore:
        return VectorStore(
            embedding_service=self._embedding_service,
            config=self._store_config,
        )

    def _has_existing_db(self) -> bool:
        return has_existing_database(
            db_path=self._store_config.db_path,
            collection_name=self._store_config.collection_name,
        )

    def _build_vector_db_dependencies(self) -> VectorDbDependencies:
        def _index_vault(
            vault_path: Path,
            on_progress: Callable[[int, int], None],
        ) -> IndexSummary:
            return self._create_vector_store().index_vault(
                vault_path, on_progress=on_progress
            )

        return VectorDbDependencies(
            check_db_exists=self._has_existing_db,
            get_vault_path=lambda: self._config.vault_path,
            index_vault=_index_vault,
        )

    def _build_home_dependencies(self) -> HomeDependencies:
        def _search_notes(query: str, current_note_path: Path) -> list[RelevantResult]:
            return self._create_vector_store().search(
                query, current_note_path=current_note_path
            )

        return HomeDependencies(
            get_vault_path=lambda: self._config.vault_path,
            save_vault_path=self._config.save_vault_path,
            check_db_exists=self._has_existing_db,
            search_notes=_search_notes,
        )

    def _build_memory_search_dependencies(self) -> MemorySearchDependencies:
        def _save_memories(vault_path: Path, text: str) -> list[Path]:
            return MemoryStore(vault_path=vault_path).save(text)

        return MemorySearchDependencies(
            get_vault_path=lambda: self._config.vault_path,
            save_memories=_save_memories,
        )

    # ------------------------------------------------------------------
    # Navegação
    # ------------------------------------------------------------------

    def _show_initial_screen(self) -> None:
        state = self._app_controller.state
        if state.show_welcome:
            self._update_sidebar_highlight(None)
            self._welcome_frame.tkraise()
            return
        self._show_screen(state.active_screen or "Home")

    def _show_screen(self, name: str) -> None:
        state = self._app_controller.select_screen(name)
        self._update_sidebar_highlight(state.active_screen)
        frame = self._frames[name]
        if hasattr(frame, "on_show"):
            frame.on_show()
        frame.tkraise()

    def _update_sidebar_highlight(self, active_screen: str | None) -> None:
        for screen_name, btn in self._nav_buttons.items():
            fg_color = _ACTIVE_NAV_COLOR if screen_name == active_screen else _INACTIVE_NAV_COLOR
            btn.configure(fg_color=fg_color)
