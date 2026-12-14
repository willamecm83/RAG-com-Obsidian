"""Controlador de estado e indexação em background da tela Banco Vetorial.

Desacoplado de Tkinter/CustomTkinter e de infraestrutura (ChromaDB/embeddings):
coordena verificação do Banco Vetorial, execução assíncrona da indexação e
emissão de estados imutáveis para a UI.
"""
from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass
from enum import Enum
from pathlib import Path
from typing import Optional, Protocol

_MISSING_VAULT_MSG = "Configure o caminho do Cofre antes de indexar."


class IndexingResult(Protocol):
    """Contrato mínimo de resultado retornado pela indexação do Cofre."""

    @property
    def indexed(self) -> int: ...


class _IndexingMode(Enum):
    CREATE = "criado"
    UPDATE = "atualizado"


@dataclass(frozen=True)
class VectorDbViewState:
    """Snapshot imutável do estado visual da tela Banco Vetorial."""

    show_create_button: bool
    show_update_button: bool
    show_update_warning: bool
    is_indexing: bool
    progress: float = 0.0
    status_text: str = ""
    is_error: bool = False

    @property
    def show_progress(self) -> bool:
        """Indica se a barra de progresso deve estar visível."""
        return self.is_indexing or self.progress > 0.0


@dataclass(frozen=True)
class VectorDbDependencies:
    """Colaboradores de infraestrutura injetados no VectorDbController."""

    check_db_exists: Callable[[], bool]
    get_vault_path: Callable[[], Optional[str]]
    index_vault: Callable[[Path, Callable[[int, int], None]], IndexingResult]


class VectorDbController:
    """Coordena estado condicional e indexação em thread separada do Banco Vetorial."""

    def __init__(
        self,
        deps: VectorDbDependencies,
        on_state_change: Callable[[VectorDbViewState], None],
    ) -> None:
        self._deps = deps
        self._on_state_change = on_state_change
        self._is_indexing = False

    def refresh_state(self) -> Optional[VectorDbViewState]:
        """Verifica o Banco Vetorial e emite o estado inicial dos botões."""
        if self._is_indexing:
            return None
        state = self._build_idle_state()
        self._on_state_change(state)
        return state

    def create_database(self) -> Optional[threading.Thread]:
        """Inicia a criação do Banco Vetorial em thread de background."""
        return self._start_indexing(_IndexingMode.CREATE)

    def update_database(self) -> Optional[threading.Thread]:
        """Inicia a atualização incremental do Banco Vetorial em thread de background."""
        return self._start_indexing(_IndexingMode.UPDATE)

    def _start_indexing(self, mode: _IndexingMode) -> Optional[threading.Thread]:
        if self._is_indexing:
            return None

        vault_path = self._resolve_vault_path()
        if vault_path is None:
            return None

        self._is_indexing = True
        self._emit_indexing_state(mode, 0.0, "Iniciando indexação...")
        thread = threading.Thread(
            target=self._run_indexing_worker,
            args=(vault_path, mode),
            daemon=True,
        )
        thread.start()
        return thread

    def _resolve_vault_path(self) -> Optional[Path]:
        raw_path = self._deps.get_vault_path()
        if not raw_path or not Path(raw_path).is_dir():
            self._on_state_change(
                self._build_idle_state(status_text=_MISSING_VAULT_MSG, is_error=True)
            )
            return None
        return Path(raw_path)

    def _run_indexing_worker(self, vault_path: Path, mode: _IndexingMode) -> None:
        try:
            summary = self._deps.index_vault(
                vault_path,
                lambda processed, total: self._emit_progress(mode, processed, total),
            )
            final_state = self._build_idle_state(
                progress=1.0,
                status_text=f"Banco {mode.value} com sucesso! {summary.indexed} notas indexadas.",
            )
        except Exception as exc:
            final_state = self._build_idle_state(
                status_text=f"Erro ao indexar: {exc}",
                is_error=True,
            )
        finally:
            self._is_indexing = False

        self._on_state_change(final_state)

    def _emit_progress(self, mode: _IndexingMode, processed: int, total: int) -> None:
        progress = processed / total if total > 0 else 1.0
        self._emit_indexing_state(mode, progress, f"Indexando {processed}/{total} arquivos...")

    def _emit_indexing_state(
        self,
        mode: _IndexingMode,
        progress: float,
        status_text: str,
    ) -> None:
        is_update = mode is _IndexingMode.UPDATE
        self._on_state_change(
            VectorDbViewState(
                show_create_button=not is_update,
                show_update_button=is_update,
                show_update_warning=is_update,
                is_indexing=True,
                progress=progress,
                status_text=status_text,
            )
        )

    def _build_idle_state(
        self,
        progress: float = 0.0,
        status_text: str = "",
        is_error: bool = False,
    ) -> VectorDbViewState:
        exists = self._deps.check_db_exists()
        return VectorDbViewState(
            show_create_button=not exists,
            show_update_button=exists,
            show_update_warning=exists,
            is_indexing=False,
            progress=progress,
            status_text=status_text,
            is_error=is_error,
        )
