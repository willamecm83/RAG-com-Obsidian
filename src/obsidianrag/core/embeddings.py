"""Wrapper de embeddings sobre sentence-transformers (all-MiniLM-L6-v2).

Este módulo é o único ponto do sistema responsável por gerar vetores de
embeddings a partir de texto. Não contém lógica de UI ou persistência.
"""
from __future__ import annotations

from typing import Optional

from sentence_transformers import SentenceTransformer

_MODEL_NAME = "all-MiniLM-L6-v2"


class EmbeddingService:
    """Gera vetores de embeddings determinísticos usando ``all-MiniLM-L6-v2``.

    O carregamento do modelo é adiado até a primeira chamada a :meth:`embed`.
    """

    def __init__(self) -> None:
        self._model: Optional[SentenceTransformer] = None

    def embed(self, text: str) -> list[float]:
        """Converte *text* em um vetor de embeddings (384 dimensões)."""
        model = self._get_model()
        vector = model.encode(text, convert_to_numpy=True)
        return [float(x) for x in vector.tolist()]

    def _get_model(self) -> SentenceTransformer:
        if self._model is None:
            self._model = SentenceTransformer(_MODEL_NAME)
        return self._model
