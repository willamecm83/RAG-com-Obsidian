"""Testes do módulo core.memory_store (parser e persistência de Memórias Contextuais)."""
import json
from datetime import datetime
from pathlib import Path

from obsidianrag.core.memory_store import ContextualMemory, MemoryStore


# ---------------------------------------------------------------------------
# Seam 1: MemoryStore.parse() extrai Memórias Contextuais de texto bruto
# ---------------------------------------------------------------------------

class TestMemoryStoreParse:
    def test_extrai_wikilink_unico_com_contexto(self):
        resultado = MemoryStore.parse("[[Minha Nota]] contexto sobre a nota")

        assert resultado == [
            ContextualMemory(note_name="Minha Nota", context="contexto sobre a nota")
        ]

    def test_extrai_multiplos_wikilinks_no_mesmo_texto(self):
        texto = (
            "[[Nota A]] contexto da nota A\n"
            "linha ignorada sem wikilink\n"
            "[[Nota B]] contexto da nota B"
        )

        resultado = MemoryStore.parse(texto)

        assert resultado == [
            ContextualMemory(note_name="Nota A", context="contexto da nota A"),
            ContextualMemory(note_name="Nota B", context="contexto da nota B"),
        ]

    def test_extrai_multiplos_wikilinks_na_mesma_linha(self):
        texto = "[[Nota A]] contexto A [[Nota B]] contexto B"

        resultado = MemoryStore.parse(texto)

        assert resultado == [
            ContextualMemory(note_name="Nota A", context="contexto A"),
            ContextualMemory(note_name="Nota B", context="contexto B"),
        ]

    def test_ignora_wikilink_sem_contexto_mesmo_com_espacos_ou_outro_wikilink(self):
        assert MemoryStore.parse("[[Nota A]]   ") == []
        assert MemoryStore.parse("[[Nota A]]   [[Nota B]] contexto B") == [
            ContextualMemory(note_name="Nota B", context="contexto B")
        ]

    def test_texto_sem_wikilinks_retorna_lista_vazia(self):
        assert MemoryStore.parse("texto simples sem nenhum link") == []
        assert MemoryStore.parse("") == []

    def test_preserva_case_original_do_wikilink(self):
        texto = "[[minha nota]] minusculo\n[[Minha Nota]] capitalizado"

        resultado = MemoryStore.parse(texto)

        assert [m.note_name for m in resultado] == ["minha nota", "Minha Nota"]


# ---------------------------------------------------------------------------
# Seam 2: MemoryStore.save() persiste Memórias Contextuais em .memorySearch/
# ---------------------------------------------------------------------------

class TestMemoryStoreSave:
    def test_primeira_escrita_cria_pasta_e_arquivo_com_schema_e_iso8601(
        self, tmp_path: Path
    ):
        store = MemoryStore(vault_path=tmp_path)

        arquivos = store.save("[[Minha Nota]] contexto sobre a nota")

        memory_file = tmp_path / ".memorySearch" / "Minha Nota.json"
        assert arquivos == [memory_file]
        assert memory_file.exists()

        data = json.loads(memory_file.read_text(encoding="utf-8"))
        assert "memories" in data
        assert len(data["memories"]) == 1
        entry = data["memories"][0]
        assert entry["context"] == "contexto sobre a nota"
        assert isinstance(entry["timestamp"], str)
        datetime.fromisoformat(entry["timestamp"])

    def test_segunda_escrita_faz_append_sem_sobrescrever_primeira(
        self, tmp_path: Path
    ):
        store = MemoryStore(vault_path=tmp_path)

        store.save("[[Minha Nota]] primeiro contexto")
        store.save("[[Minha Nota]] segundo contexto")

        memory_file = tmp_path / ".memorySearch" / "Minha Nota.json"
        data = json.loads(memory_file.read_text(encoding="utf-8"))
        assert len(data["memories"]) == 2
        assert data["memories"][0]["context"] == "primeiro contexto"
        assert data["memories"][1]["context"] == "segundo contexto"
        for entry in data["memories"]:
            datetime.fromisoformat(entry["timestamp"])

    def test_nome_do_arquivo_preserva_case_original(self, tmp_path: Path):
        store = MemoryStore(vault_path=tmp_path)

        store.save("[[minha nota]] contexto minusculo\n[[Minha Nota]] contexto capitalizado")

        lower_file = tmp_path / ".memorySearch" / "minha nota.json"
        capitalized_file = tmp_path / ".memorySearch" / "Minha Nota.json"
        assert lower_file.exists()
        assert capitalized_file.exists()
        assert json.loads(lower_file.read_text(encoding="utf-8"))["memories"][0][
            "context"
        ] == "contexto minusculo"
        assert json.loads(capitalized_file.read_text(encoding="utf-8"))["memories"][0][
            "context"
        ] == "contexto capitalizado"

    def test_texto_sem_wikilinks_nao_cria_pasta_e_retorna_vazio(self, tmp_path: Path):
        store = MemoryStore(vault_path=tmp_path)

        arquivos = store.save("apenas um texto sem wikilinks")

        assert arquivos == []
        assert not (tmp_path / ".memorySearch").exists()
