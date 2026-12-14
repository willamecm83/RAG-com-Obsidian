"""Tela de boas-vindas (onboarding) exibida quando o Cofre ainda não está configurado."""
from __future__ import annotations

import customtkinter as ctk

from obsidianrag.core.app_controller import (
    ONBOARDING_STEPS,
    WELCOME_INTRO,
    WELCOME_TITLE,
)


class WelcomeFrame(ctk.CTkFrame):
    """Exibe título, apresentação e os 5 passos numerados de onboarding."""

    def __init__(self, parent: ctk.CTkFrame, **kwargs) -> None:
        super().__init__(parent, **kwargs)
        self._build_ui()

    def _build_ui(self) -> None:
        self.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            self,
            text=WELCOME_TITLE,
            font=ctk.CTkFont(size=22, weight="bold"),
        ).grid(row=0, column=0, padx=32, pady=(36, 12), sticky="w")

        ctk.CTkLabel(
            self,
            text=WELCOME_INTRO,
            wraplength=640,
            justify="left",
        ).grid(row=1, column=0, padx=32, pady=(0, 24), sticky="w")

        for idx, step_text in enumerate(ONBOARDING_STEPS, start=2):
            ctk.CTkLabel(
                self,
                text=step_text,
                font=ctk.CTkFont(size=14),
                justify="left",
            ).grid(row=idx, column=0, padx=36, pady=6, sticky="w")
