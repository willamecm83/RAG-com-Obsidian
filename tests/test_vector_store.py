"""Testes do módulo core.vector_store (ChromaDB + detecção de mudanças SHA-256)."""
from __future__ import annotations

import hashlib
import math
from pathlib import Path
from uuid import uuid4

import chromadb
import pytest

from obsidianrag.core.vector_store import (
    IndexSummary,
    RelevantResult,
    VectorStore,
    VectorStoreConfig,
    has_existing_database,
)


class FakeEmbeddingService:
    """Serviço de embeddings determinístico em memória para testes de VectorStore."""

    def __init__(self, vectors_by_text: dict[str, list[float]] | None = None) -> None:
        self._vectors = vectors_by_text or {}
        self.calls: list[str] = []

    def embed(self, text: str) -> list[float]:
        self.calls.append(text)
        if text in self._vectors:
            return self._vectors[text]
        return [1.0, 0.0, 0.0]


@pytest.fixture
def memory_client() -> chromadb.ClientAPI:
    """Instância ChromaDB em memória (sem I/O de disco)."""
    return chromadb.EphemeralClient()


@pytest.fixture
def make_store(memory_client: chromadb.ClientAPI):
    """Fábrica de VectorStore isolado em memória para os testes."""

    def _factory(
        vectors_by_text: dict[str, list[float]] | None = None,
    ) -> tuple[VectorStore, FakeEmbeddingService]:
        embedder = FakeEmbeddingService(vectors_by_text)
        store = VectorStore(
            embedding_service=embedder,
            client=memory_client,
            config=VectorStoreConfig(collection_name=f"test_{uuid4().hex}"),
        )
        return store, embedder

    return _factory


# ---------------------------------------------------------------------------
# Seam 1: Inicialização do VectorStore e métrica da coleção
# ---------------------------------------------------------------------------


class TestVectorStoreInit:
    def test_colecao_criada_com_metrica_cosine(self, make_store):
        store, _ = make_store()

        assert store.collection.metadata is not None
        assert store.collection.metadata.get("hnsw:space") == "cosine"


# ---------------------------------------------------------------------------
# Seam 2: VectorStore.index_vault() — indexação e detecção de mudanças SHA-256
# ---------------------------------------------------------------------------


class TestVectorStoreIndexing:
    def test_indexa_arquivos_md_com_content_hash(self, tmp_path: Path, make_store):
        nota_a = tmp_path / "nota_a.md"
        nota_b = tmp_path / "sub" / "nota_b.md"
        nota_b.parent.mkdir()
        nota_a.write_text("# Nota A\nConteúdo A", encoding="utf-8")
        nota_b.write_text("# Nota B\nConteúdo B", encoding="utf-8")
        (tmp_path / "ignorar.txt").write_text("não é markdown", encoding="utf-8")

        store, _ = make_store()
        summary = store.index_vault(tmp_path)

        assert summary == IndexSummary(indexed=2, skipped=0)
        stored = store.collection.get(include=["documents", "metadatas"])
        assert set(stored["ids"]) == {str(nota_a.resolve()), str(nota_b.resolve())}

        for doc_id, metadata in zip(stored["ids"], stored["metadatas"]):
            expected_hash = hashlib.sha256(
                Path(doc_id).read_text(encoding="utf-8").encode("utf-8")
            ).hexdigest()
            assert metadata["content_hash"] == expected_hash

    def test_segunda_indexacao_sem_mudancas_ignora_sem_gerar_embedding(
        self, tmp_path: Path, make_store
    ):
        nota = tmp_path / "estavel.md"
        nota.write_text("# Estável\nMesmo texto", encoding="utf-8")
        store, embedder = make_store()

        first = store.index_vault(tmp_path)
        calls_after_first = len(embedder.calls)

        second = store.index_vault(tmp_path)

        assert first == IndexSummary(indexed=1, skipped=0)
        assert second == IndexSummary(indexed=0, skipped=1)
        assert len(embedder.calls) == calls_after_first

    def test_segunda_indexacao_de_arquivo_modificado_deleta_e_atualiza_hash(
        self, tmp_path: Path, make_store, monkeypatch: pytest.MonkeyPatch
    ):
        nota = tmp_path / "mutavel.md"
        nota.write_text("Versão 1", encoding="utf-8")
        store, _ = make_store(
            {
                "Versão 1": [1.0, 0.0, 0.0],
                "Versão 2": [0.0, 1.0, 0.0],
            }
        )

        deleted_ids: list[list[str]] = []
        original_delete = store.collection.delete

        def spy_delete(*args, **kwargs):
            deleted_ids.append(kwargs.get("ids") or (list(args[0]) if args else []))
            return original_delete(*args, **kwargs)

        monkeypatch.setattr(store.collection, "delete", spy_delete)

        store.index_vault(tmp_path)
        nota.write_text("Versão 2", encoding="utf-8")
        summary = store.index_vault(tmp_path)

        resolved_id = str(nota.resolve())
        assert summary == IndexSummary(indexed=1, skipped=0)
        assert deleted_ids == [[resolved_id]]
        stored = store.collection.get(ids=[resolved_id], include=["documents", "metadatas"])
        assert stored["documents"] == ["Versão 2"]
        expected_hash = hashlib.sha256(b"Vers\xc3\xa3o 2").hexdigest()
        assert stored["metadatas"][0]["content_hash"] == expected_hash

    def test_index_vault_reporta_progresso_apenas_para_arquivos_md(
        self, tmp_path: Path, make_store
    ):
        (tmp_path / "nota_1.md").write_text("# Nota 1", encoding="utf-8")
        sub = tmp_path / "sub"
        sub.mkdir()
        (sub / "nota_2.md").write_text("# Nota 2", encoding="utf-8")
        (tmp_path / "imagem.png").write_bytes(b"\x89PNG")
        (tmp_path / "documento.pdf").write_bytes(b"%PDF-1.4")

        store, _ = make_store()
        progress_events: list[tuple[int, int]] = []

        summary = store.index_vault(
            tmp_path,
            on_progress=lambda processed, total: progress_events.append((processed, total)),
        )

        assert summary == IndexSummary(indexed=2, skipped=0)
        assert progress_events == [(1, 2), (2, 2)]


# ---------------------------------------------------------------------------
# Seam 3: VectorStore.search() — filtro [0.85, 0.99), exclusão e limite 5
# ---------------------------------------------------------------------------


def _unit_vec_for_similarity(similarity: float) -> list[float]:
    """Gera vetor unitário 2D com similaridade de cosseno exata contra [1.0, 0.0]."""
    return [similarity, math.sqrt(max(0.0, 1.0 - similarity**2))]


class TestVectorStoreSearch:
    def test_retorna_resultados_no_intervalo_ordenados_decrescente(
        self, tmp_path: Path, make_store
    ):
        notas = {
            "exata_100": (1.00, "Nota idêntica"),
            "limite_sup_99": (0.99, "Nota 99%"),
            "alta_95": (0.95, "Nota 95%"),
            "media_90": (0.90, "Nota 90%"),
            "limite_inf_85": (0.85, "Nota 85%"),
            "baixa_80": (0.80, "Nota 80%"),
        }
        vectors: dict[str, list[float]] = {"query principal": [1.0, 0.0]}
        for nome, (sim, texto) in notas.items():
            (tmp_path / f"{nome}.md").write_text(texto, encoding="utf-8")
            vectors[texto] = _unit_vec_for_similarity(sim)

        store, _ = make_store(vectors)
        store.index_vault(tmp_path)

        resultados = store.search("query principal")

        ids_retornados = [Path(r.document_id).stem for r in resultados]
        assert ids_retornados == ["alta_95", "media_90", "limite_inf_85"]
        assert all(isinstance(r, RelevantResult) for r in resultados)
        assert all(0.85 <= r.similarity < 0.99 for r in resultados)
        assert resultados[0].similarity >= resultados[1].similarity >= resultados[2].similarity

    def test_exclui_nota_atual_dos_resultados(self, tmp_path: Path, make_store):
        nota_atual = tmp_path / "atual.md"
        outra_nota = tmp_path / "outra.md"
        nota_atual.write_text("Conteúdo atual", encoding="utf-8")
        outra_nota.write_text("Conteúdo outro", encoding="utf-8")

        store, _ = make_store(
            {
                "query": [1.0, 0.0],
                "Conteúdo atual": _unit_vec_for_similarity(0.92),
                "Conteúdo outro": _unit_vec_for_similarity(0.90),
            }
        )
        store.index_vault(tmp_path)

        resultados = store.search("query", current_note_path=nota_atual)

        assert [r.document_id for r in resultados] == [str(outra_nota.resolve())]

    def test_retorna_lista_vazia_quando_nenhum_resultado_no_intervalo(
        self, tmp_path: Path, make_store
    ):
        (tmp_path / "distante.md").write_text("Nada a ver", encoding="utf-8")
        store, _ = make_store(
            {
                "query": [1.0, 0.0],
                "Nada a ver": _unit_vec_for_similarity(0.50),
            }
        )
        store.index_vault(tmp_path)

        assert store.search("query") == []

    def test_retorna_no_maximo_5_resultados(self, tmp_path: Path, make_store):
        vectors: dict[str, list[float]] = {"query": [1.0, 0.0]}
        similarities = [0.97, 0.96, 0.95, 0.94, 0.93, 0.92, 0.91]
        for idx, sim in enumerate(similarities):
            texto = f"Nota {idx}"
            (tmp_path / f"nota_{idx}.md").write_text(texto, encoding="utf-8")
            vectors[texto] = _unit_vec_for_similarity(sim)

        store, _ = make_store(vectors)
        store.index_vault(tmp_path)

        resultados = store.search("query")

        assert len(resultados) == 5
        assert [Path(r.document_id).stem for r in resultados] == [
            "nota_0",
            "nota_1",
            "nota_2",
            "nota_3",
            "nota_4",
        ]

    def test_retorna_lista_vazia_em_colecao_vazia(self, make_store):
        store, _ = make_store({"query": [1.0, 0.0]})

        assert store.search("query") == []


# ---------------------------------------------------------------------------
# Seam 4: has_existing_database() — verifica se chroma_db existe e tem dados
# ---------------------------------------------------------------------------


class TestHasExistingDatabase:
    def test_retorna_falso_sem_criar_diretorio_quando_ausente(self, tmp_path: Path):
        db_dir = tmp_path / "chroma_db"

        assert has_existing_database(db_dir) is False
        assert not db_dir.exists()

    def test_retorna_falso_quando_diretorio_existe_mas_sem_documentos(self, tmp_path: Path):
        db_dir = tmp_path / "chroma_db"
        VectorStore(
            embedding_service=FakeEmbeddingService(),
            config=VectorStoreConfig(db_path=db_dir),
        )

        assert has_existing_database(db_dir) is False

    def test_retorna_verdadeiro_quando_banco_possui_documentos(self, tmp_path: Path):
        db_dir = tmp_path / "chroma_db"
        vault = tmp_path / "vault"
        vault.mkdir()
        (vault / "nota.md").write_text("# Nota", encoding="utf-8")

        store = VectorStore(
            embedding_service=FakeEmbeddingService(),
            config=VectorStoreConfig(db_path=db_dir),
        )
        store.index_vault(vault)

        assert has_existing_database(db_dir) is True
