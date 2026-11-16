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

import customtkinter as ctk

from obsidianrag.config import Config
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
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")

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
            if name == "Configurações":
                frame = ConfiguracoesFrame(self._content, config=self._config)
            else:
                frame = PlaceholderFrame(self._content, label=name)

            frame.grid(row=0, column=0, sticky="nsew")
            self._frames[name] = frame

    # ------------------------------------------------------------------
    # Navegação
    # ------------------------------------------------------------------

    def _show_screen(self, name: str) -> None:
        self._frames[name].tkraise()
