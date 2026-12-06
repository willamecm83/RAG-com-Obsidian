"""Encapsulamento do Banco Vetorial (ChromaDB) com detecção de mudanças via SHA-256.

Nenhuma lógica de UI deve residir neste módulo.
"""
from __future__ import annotations

import hashlib
from collections.abc import Callable
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Optional, Protocol

import chromadb
from chromadb.api import ClientAPI
from chromadb.api.models.Collection import Collection

_MIN_SIMILARITY = 0.85
_MAX_SIMILARITY = 0.99
_QUERY_CANDIDATES = 10
_MAX_RESULTS = 5


class EmbeddingProvider(Protocol):
    """Protocolo mínimo para geração de vetores de embeddings."""

    def embed(self, text: str) -> list[float]:
        """Converte texto em vetor numérico."""
        ...


@dataclass(frozen=True)
class VectorStoreConfig:
    """Configuração de conexão e coleção do Banco Vetorial."""

    collection_name: str = "obsidian_notes"
    db_path: str | Path = "chroma_db"


@dataclass(frozen=True)
class RelevantResult:
    """Resultado Relevante retornado pela busca semântica no Banco Vetorial."""

    document_id: str
    content: str
    similarity: float
    metadata: dict[str, Any]


@dataclass(frozen=True)
class IndexSummary:
    """Resumo da operação de indexação do Cofre."""

    indexed: int
    skipped: int


class VectorStore:
    """Gerencia a coleção ChromaDB de Documentos com métrica de cosseno."""

    def __init__(
        self,
        embedding_service: EmbeddingProvider,
        client: Optional[ClientAPI] = None,
        config: Optional[VectorStoreConfig] = None,
    ) -> None:
        cfg = config or VectorStoreConfig()
        self._embedding_service = embedding_service
        self._client: ClientAPI = (
            client if client is not None else chromadb.PersistentClient(path=str(cfg.db_path))
        )
        self.collection: Collection = self._client.get_or_create_collection(
            name=cfg.collection_name,
            metadata={"hnsw:space": "cosine"},
        )

    def index_vault(
        self,
        vault_path: str | Path,
        on_progress: Optional[Callable[[int, int], None]] = None,
    ) -> IndexSummary:
        """Indexa todas as notas `.md` do Cofre com detecção de mudanças via SHA-256."""
        md_files = sorted(
            p for p in Path(vault_path).resolve().rglob("*.md") if p.is_file()
        )
        total = len(md_files)
        indexed = 0
        skipped = 0

        for processed, md_path in enumerate(md_files, start=1):
            if self._index_note(md_path):
                indexed += 1
            else:
                skipped += 1
            if on_progress is not None:
                on_progress(processed, total)

        return IndexSummary(indexed=indexed, skipped=skipped)

    def search(
        self,
        query: str,
        current_note_path: Optional[str | Path] = None,
    ) -> list[RelevantResult]:
        """Busca Documentos com Similaridade em [0.85, 0.99), excluindo a Nota Atual."""
        total_docs = self.collection.count()
        if total_docs == 0:
            return []

        raw = self.collection.query(
            query_embeddings=[self._embedding_service.embed(query)],
            n_results=min(_QUERY_CANDIDATES, total_docs),
            include=["documents", "metadatas", "distances"],
        )
        excluded_id = (
            str(Path(current_note_path).resolve()) if current_note_path is not None else None
        )
        results = self._filter_relevant_results(raw, excluded_id)
        results.sort(key=lambda r: r.similarity, reverse=True)
        return results[:_MAX_RESULTS]

    def _index_note(self, note_path: Path) -> bool:
        doc_id = str(note_path.resolve())
        content = note_path.read_text(encoding="utf-8")
        content_hash = _sha256_hex(content)

        exists, stored_hash = self._get_existing_doc_hash(doc_id)
        if exists and stored_hash == content_hash:
            return False
        if exists:
            self.collection.delete(ids=[doc_id])

        self._upsert_document(doc_id, content, content_hash)
        return True

    def _get_existing_doc_hash(self, doc_id: str) -> tuple[bool, Optional[str]]:
        existing = self.collection.get(ids=[doc_id], include=["metadatas"])
        if not (existing.get("ids") or []):
            return False, None
        metadatas = existing.get("metadatas") or []
        return True, (metadatas[0] or {}).get("content_hash")

    def _upsert_document(self, doc_id: str, content: str, content_hash: str) -> None:
        embedding = self._embedding_service.embed(content)
        self.collection.upsert(
            ids=[doc_id],
            documents=[content],
            embeddings=[embedding],
            metadatas=[{"content_hash": content_hash}],
        )

    def _filter_relevant_results(
        self,
        raw_query_result: dict[str, Any],
        excluded_id: Optional[str],
    ) -> list[RelevantResult]:
        ids = (raw_query_result.get("ids") or [[]])[0]
        documents = (raw_query_result.get("documents") or [[]])[0]
        metadatas = (raw_query_result.get("metadatas") or [[]])[0]
        distances = (raw_query_result.get("distances") or [[]])[0]

        results: list[RelevantResult] = []
        for hit in zip(ids, documents, metadatas, distances):
            result = _to_relevant_result(hit, excluded_id)
            if result is not None:
                results.append(result)
        return results


def _to_relevant_result(
    hit: tuple[str, str, dict[str, Any] | None, float],
    excluded_id: Optional[str],
) -> Optional[RelevantResult]:
    doc_id, content, metadata, distance = hit
    if excluded_id is not None and doc_id == excluded_id:
        return None
    similarity = 1.0 - float(distance)
    if not (_MIN_SIMILARITY <= similarity < _MAX_SIMILARITY):
        return None
    return RelevantResult(
        document_id=doc_id,
        content=content,
        similarity=similarity,
        metadata=dict(metadata or {}),
    )


def has_existing_database(
    db_path: str | Path = "chroma_db",
    collection_name: str = "obsidian_notes",
) -> bool:
    """Retorna True se o diretório do Banco Vetorial existir e possuir Documentos."""
    path = Path(db_path)
    if not path.is_dir() or not any(path.iterdir()):
        return False

    try:
        client = chromadb.PersistentClient(path=str(path))
        collection = client.get_collection(name=collection_name)
        return collection.count() > 0
    except Exception:
        return False


def _sha256_hex(content: str) -> str:
    return hashlib.sha256(content.encode("utf-8")).hexdigest()
