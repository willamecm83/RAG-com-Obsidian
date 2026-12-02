"""Testes do módulo core.embeddings (wrapper sobre sentence-transformers)."""
import pytest

from obsidianrag.core.embeddings import EmbeddingService


@pytest.fixture(scope="module")
def embedding_service() -> EmbeddingService:
    """Instância compartilhada para evitar recarregar o modelo a cada teste."""
    return EmbeddingService()


# ---------------------------------------------------------------------------
# Seam 1: EmbeddingService.embed() gera vetor 384-D determinístico
# ---------------------------------------------------------------------------

class TestEmbeddingService:
    def test_retorna_vetor_de_dimensao_384(self, embedding_service: EmbeddingService):
        vetor = embedding_service.embed("ObsidianRAG busca semântica")

        assert isinstance(vetor, list)
        assert len(vetor) == 384
        assert all(isinstance(v, float) for v in vetor)

    def test_chamadas_repetidas_retornam_vetores_identicos(
        self, embedding_service: EmbeddingService
    ):
        texto = "Notas sobre arquitetura limpa e busca vetorial"

        vetor_1 = embedding_service.embed(texto)
        vetor_2 = embedding_service.embed(texto)

        assert vetor_1 == vetor_2

    def test_textos_diferentes_geram_vetores_diferentes(
        self, embedding_service: EmbeddingService
    ):
        vetor_a = embedding_service.embed("Receita de bolo de cenoura")
        vetor_b = embedding_service.embed("Algoritmos de busca semântica com embeddings")

        assert vetor_a != vetor_b
