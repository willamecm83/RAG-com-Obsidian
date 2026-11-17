"""Ponto de entrada da aplicação ObsidianRAG."""
import sys
from pathlib import Path

# Garante que o diretório src/ esteja acessível no PYTHONPATH
sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

import customtkinter as ctk

from obsidianrag.app import App
from obsidianrag.config import Config


def main() -> None:
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("blue")
    config = Config()
    app = App(config=config)
    app.mainloop()


if __name__ == "__main__":
    main()
