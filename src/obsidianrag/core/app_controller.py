"""Controlador de navegação principal e conteúdo da tela de boas-vindas."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Optional

WELCOME_TITLE = "Bem-vindo ao ObsidianRAG"
WELCOME_INTRO = (
    "Conecte seu Cofre do Obsidian para indexar notas localmente, "
    "descobrir conexões semânticas e registrar Memórias Contextuais."
)
ONBOARDING_STEPS: tuple[str, ...] = (
    "1. Configure o caminho do seu Cofre em 🏠 Home.",
    "2. Crie o Banco Vetorial das suas notas em 🗄️ Banco Vetorial.",
    "3. Busque notas relacionadas e injete wikilinks em 🏠 Home.",
    "4. Salve Memórias Contextuais em 🗄️⚙️ Memory Search.",
    "5. Configure sua chave e modelo de API em ⚙️ Configurações.",
)


@dataclass(frozen=True)
class AppViewState:
    """Snapshot imutável do estado de navegação da janela principal."""

    active_screen: Optional[str]
    show_welcome: bool


class AppController:
    """Coordena tela inicial (Welcome ou Home) e destaque da sidebar."""

    def __init__(self, get_vault_path: Callable[[], Optional[str]]) -> None:
        vault = get_vault_path()
        has_vault = bool(vault and vault.strip())
        self._state = AppViewState(
            active_screen="Home" if has_vault else None,
            show_welcome=not has_vault,
        )

    @property
    def state(self) -> AppViewState:
        """Retorna o estado atual de navegação."""
        return self._state

    def select_screen(self, name: str) -> AppViewState:
        """Atualiza a tela ativa e desativa a tela de boas-vindas."""
        self._state = AppViewState(active_screen=name, show_welcome=False)
        return self._state
