"""Módulo de parser e persistência de Memórias Contextuais do ObsidianRAG."""
from __future__ import annotations

import json
import re
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

_WIKILINK_PATTERN = re.compile(
    r"\[\[([^\[\]]+)\]\][^\S\r\n]+(?!\[\[)(\S.*?)(?=\s*\[\[|\r?\n|$)"
)
_MEMORY_DIR_NAME = ".memorySearch"


@dataclass(frozen=True)
class ContextualMemory:
    """Representa uma Memória Contextual extraída de texto bruto."""

    note_name: str
    context: str


class MemoryStore:
    """Parser e persistência de Memórias Contextuais em Arquivos de Memória.

    Parâmetros
    ----------
    vault_path:
        Caminho raiz do Cofre onde a pasta ``.memorySearch/`` será gerenciada.
    """

    def __init__(self, vault_path: Path | str) -> None:
        self._memory_dir = Path(vault_path) / _MEMORY_DIR_NAME

    @staticmethod
    def parse(text: str) -> list[ContextualMemory]:
        """Extrai todas as Memórias Contextuais presentes em *text*."""
        return [
            ContextualMemory(note_name=match.group(1), context=match.group(2).strip())
            for match in _WIKILINK_PATTERN.finditer(text)
        ]

    def save(self, text: str) -> list[Path]:
        """Faz parse de *text* e persiste cada Memória Contextual no Cofre."""
        memories = self.parse(text)
        if not memories:
            return []

        self._memory_dir.mkdir(parents=True, exist_ok=True)
        return [self._append_memory(memory) for memory in memories]

    def _append_memory(self, memory: ContextualMemory) -> Path:
        memory_file = self._resolve_memory_file(memory.note_name)
        entries = self._load_entries(memory_file)
        entries.append(self._build_entry(memory.context))
        self._write_entries(memory_file, entries)
        return memory_file

    def _resolve_memory_file(self, note_name: str) -> Path:
        return self._memory_dir / f"{note_name}.json"

    @staticmethod
    def _load_entries(memory_file: Path) -> list[dict[str, str]]:
        if not memory_file.exists():
            return []
        data = json.loads(memory_file.read_text(encoding="utf-8"))
        return list(data.get("memories", []))

    @staticmethod
    def _build_entry(context: str) -> dict[str, str]:
        timestamp = datetime.now(timezone.utc).isoformat()
        return {"timestamp": timestamp, "context": context}

    @staticmethod
    def _write_entries(memory_file: Path, entries: list[dict[str, str]]) -> None:
        payload = {"memories": entries}
        memory_file.write_text(
            json.dumps(payload, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )
