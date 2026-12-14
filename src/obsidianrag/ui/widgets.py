"""Componentes auxiliares compartilhados entre telas CustomTkinter."""
from __future__ import annotations

import customtkinter as ctk


def create_error_label(
    parent: ctk.CTkFrame,
    row: int,
    column: int,
    columnspan: int = 1,
) -> ctk.CTkLabel:
    """Cria e oculta um CTkLabel vermelho para mensagens de erro inline."""
    label = ctk.CTkLabel(parent, text="", text_color="red")
    label.grid(
        row=row,
        column=column,
        columnspan=columnspan,
        padx=(0, 20),
        pady=(0, 4),
        sticky="w",
    )
    label.grid_remove()
    return label


def toggle_error_label(label: ctk.CTkLabel, message: str) -> None:
    """Exibe mensagem em vermelho no label ou o oculta quando vazia."""
    if message:
        label.configure(text=message)
        label.grid()
    else:
        label.configure(text="")
        label.grid_remove()
