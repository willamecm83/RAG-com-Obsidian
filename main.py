"""Ponto de entrada da aplicação ObsidianRAG."""
from obsidianrag.app import App
from obsidianrag.config import Config


def main() -> None:
    config = Config()
    app = App(config=config)
    app.mainloop()


if __name__ == "__main__":
    main()
