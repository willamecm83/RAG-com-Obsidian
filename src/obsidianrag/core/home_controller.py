"""Controlador de estado, busca semântica e injeção de wikilinks da tela Home.

Desacoplado de Tkinter/CustomTkinter e de infraestrutura (ChromaDB/embeddings).
"""
from __future__ import annotations

import threading
from collections.abc import Callable
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Optional

from obsidianrag.core.vector_store import RelevantResult

_QUERY_MAX_CHARS = 5000
_NO_RESULTS_WARNING = "Aviso: notas com similaridade < 85% foram omitidas"


@dataclass(frozen=True)
class SearchResultItem:
    """Item de resultado exibido como checkbox na tela Home."""

    document_id: str
    note_name: str
    similarity_percent: int
    selected: bool = False

    @property
    def label(self) -> str:
        """Texto formatado do checkbox: ``[[Nome da Nota]] (XX%)``."""
        return f"[[{self.note_name}]] ({self.similarity_percent}%)"


@dataclass(frozen=True)
class HomeViewState:
    """Snapshot imutável do estado visual da tela Home."""

    vault_path: str = ""
    results: tuple[SearchResultItem, ...] = ()
    is_searching: bool = False
    error_message: str = ""
    vault_error: str = ""
    note_error: str = ""
    warning_message: str = ""
    success_message: str = ""

    @property
    def can_inject(self) -> bool:
        """Habilita o botão de injeção apenas quando há ao menos uma seleção."""
        return not self.is_searching and any(item.selected for item in self.results)


@dataclass(frozen=True)
class HomeDependencies:
    """Colaboradores de infraestrutura injetados no HomeController."""

    get_vault_path: Callable[[], Optional[str]]
    save_vault_path: Callable[[str], None]
    check_db_exists: Callable[[], bool]
    search_notes: Callable[[str, Path], list[RelevantResult]]


class HomeController:
    """Coordena configuração do Cofre, busca semântica e Injeção de Wikilinks."""

    def __init__(
        self,
        deps: HomeDependencies,
        on_state_change: Callable[[HomeViewState], None],
    ) -> None:
        self._deps = deps
        self._on_state_change = on_state_change
        self._vault_path = deps.get_vault_path() or ""
        self._current_note_path: Optional[Path] = None
        self._results: tuple[SearchResultItem, ...] = ()
        self._is_searching = False

    @property
    def initial_vault_path(self) -> str:
        """Caminho inicial do Cofre lido da Configuração."""
        return self._vault_path

    def set_vault_path(self, vault_path: str) -> None:
        """Atualiza e persiste imediatamente o caminho do Cofre."""
        cleaned = vault_path.strip()
        self._vault_path = cleaned
        self._deps.save_vault_path(cleaned)
        self._on_state_change(
            HomeViewState(vault_path=self._vault_path, results=self._results)
        )

    def search_related_notes(
        self,
        vault_path: str,
        current_note_path: str,
    ) -> Optional[threading.Thread]:
        """Valida entradas e inicia busca semântica de notas relacionadas."""
        if self._is_searching:
            return None

        cleaned_vault = vault_path.strip()
        validation_error = self._validate_search_inputs(cleaned_vault, current_note_path)
        if validation_error is not None:
            field, message = validation_error
            self._emit_search_error(cleaned_vault, message, field=field)
            return None

        note_path = Path(current_note_path.strip()).resolve()
        return self._start_search_thread(cleaned_vault, note_path)

    def clear_note_error(self) -> None:
        """Limpa o erro inline da Nota Atual ao usuário editar o campo."""
        self._on_state_change(
            HomeViewState(vault_path=self._vault_path, results=self._results)
        )

    def _emit_search_error(
        self, vault_path: str, error: str, field: Optional[str] = None
    ) -> None:
        self._results = ()
        self._on_state_change(
            HomeViewState(
                vault_path=vault_path,
                error_message=error,
                vault_error=error if field == "vault" else "",
                note_error=error if field == "note" else "",
            )
        )

    def _start_search_thread(
        self,
        vault_path: str,
        note_path: Path,
    ) -> threading.Thread:
        self._current_note_path = note_path
        self._results = ()
        self._is_searching = True
        self._on_state_change(HomeViewState(vault_path=vault_path, is_searching=True))
        thread = threading.Thread(
            target=self._run_search_worker,
            args=(vault_path, note_path),
            daemon=True,
        )
        thread.start()
        return thread

    def toggle_selection(self, document_id: str, selected: bool) -> None:
        """Atualiza o estado de seleção de um resultado e notifica a UI."""
        self._results = tuple(
            replace(item, selected=selected) if item.document_id == document_id else item
            for item in self._results
        )
        self._on_state_change(
            HomeViewState(vault_path=self._vault_path, results=self._results)
        )

    def inject_wikilinks(self) -> None:
        """Escreve ``\\n[[Nome da Nota]]`` no EOF da Nota Atual para cada item selecionado."""
        selected_items = [item for item in self._results if item.selected]
        if not selected_items or self._current_note_path is None:
            return
        if not self._current_note_path.is_file():
            self._on_state_change(
                HomeViewState(
                    vault_path=self._vault_path,
                    results=self._results,
                    error_message="Nota Atual não encontrada.",
                )
            )
            return

        _inject_wikilinks_at_eof(self._current_note_path, selected_items)
        self._clear_selections()
        self._on_state_change(
            HomeViewState(
                vault_path=self._vault_path,
                results=self._results,
                success_message=f"✅ {len(selected_items)} wikilink(s) injetado(s) com sucesso!",
            )
        )

    def _clear_selections(self) -> None:
        self._results = tuple(replace(item, selected=False) for item in self._results)

    def _run_search_worker(self, vault_path: str, note_path: Path) -> None:
        try:
            query = _build_search_query(note_path)
            raw_results = self._deps.search_notes(query, note_path)
            items = tuple(_to_search_result_item(r) for r in raw_results)
            self._results = items
            warning = _NO_RESULTS_WARNING if not items else ""
            state = HomeViewState(
                vault_path=vault_path,
                results=items,
                warning_message=warning,
            )
        except Exception as exc:
            self._results = ()
            state = HomeViewState(
                vault_path=vault_path,
                error_message=f"Erro ao buscar notas: {exc}",
            )
        finally:
            self._is_searching = False

        self._on_state_change(state)

    def _validate_search_inputs(
        self,
        vault_path: str,
        current_note_path: str,
    ) -> Optional[tuple[Optional[str], str]]:
        vault = vault_path.strip()
        if not vault or not Path(vault).is_dir():
            return ("vault", "Caminho do Cofre inválido ou inexistente.")
        note = current_note_path.strip()
        if not note or not Path(note).is_file():
            return ("note", "Nota Atual não encontrada.")
        if not self._deps.check_db_exists():
            return (None, "Banco Vetorial não inicializado. Crie o banco antes de buscar.")
        return None


def _inject_wikilinks_at_eof(
    note_path: Path,
    selected_items: list[SearchResultItem],
) -> None:
    payload = "".join(f"\n[[{item.note_name}]]" for item in selected_items)
    with note_path.open("a", encoding="utf-8") as handle:
        handle.write(payload)


def _build_search_query(note_path: Path) -> str:
    content = note_path.read_text(encoding="utf-8")
    return f"{note_path.stem}\n{content[:_QUERY_MAX_CHARS]}"


def _to_search_result_item(result: RelevantResult) -> SearchResultItem:
    note_name = Path(result.document_id).stem
    similarity_percent = round(result.similarity * 100)
    return SearchResultItem(
        document_id=result.document_id,
        note_name=note_name,
        similarity_percent=similarity_percent,
    )
