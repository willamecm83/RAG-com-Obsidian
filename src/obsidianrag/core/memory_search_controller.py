"""Controlador de estado e persistência da tela Memory Search.

Desacoplado de Tkinter/CustomTkinter para facilitar testes unitários.
"""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Optional


@dataclass(frozen=True)
class MemorySearchViewState:
    """Snapshot imutável do feedback visual da tela Memory Search."""

    success_message: str = ""
    error_message: str = ""
    should_clear_input: bool = False


@dataclass(frozen=True)
class MemorySearchDependencies:
    """Colaboradores injetados no MemorySearchController."""

    get_vault_path: Callable[[], Optional[str]]
    save_memories: Callable[[Path, str], list[Path]]


class MemorySearchController:
    """Valida entrada e persiste Memórias Contextuais no Cofre configurado."""

    def __init__(self, deps: MemorySearchDependencies) -> None:
        self._deps = deps

    def clear_feedback(self) -> MemorySearchViewState:
        """Retorna estado limpo ao usuário interagir com o campo de entrada."""
        return MemorySearchViewState()

    def save_memories(self, text: str) -> MemorySearchViewState:
        """Valida Cofre e texto, persiste memórias e retorna o novo estado."""
        vault = self._resolve_valid_vault()
        if vault is None:
            return MemorySearchViewState(
                error_message="Cofre não configurado ou inválido. Configure o Cofre na tela Home.",
            )
        return self._persist_memories(vault, text)

    def _persist_memories(self, vault: Path, text: str) -> MemorySearchViewState:
        try:
            saved_entries = self._deps.save_memories(vault, text)
        except (OSError, ValueError) as exc:
            return MemorySearchViewState(
                error_message=f"Erro ao salvar memórias: {exc}",
            )
        if not saved_entries:
            return MemorySearchViewState(
                error_message=(
                    "Nenhum wikilink bem-formado encontrado. "
                    "Use o formato: [[nome da nota]] contexto"
                ),
            )
        return MemorySearchViewState(
            success_message=f"{len(saved_entries)} memória(s) salva(s)",
            should_clear_input=True,
        )

    def _resolve_valid_vault(self) -> Optional[Path]:
        raw = self._deps.get_vault_path()
        if not raw or not raw.strip():
            return None
        path = Path(raw.strip())
        return path if path.is_dir() else None
