"""Frame placeholder genérico — exibido enquanto uma tela ainda não está implementada."""
from __future__ import annotations

import customtkinter as ctk


class PlaceholderFrame(ctk.CTkFrame):
    """Frame simples que mostra o nome da tela no centro."""

    def __init__(self, parent: ctk.CTkFrame, label: str, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        ctk.CTkLabel(self, text=label, font=ctk.CTkFont(size=20)).pack(
            expand=True
        )
