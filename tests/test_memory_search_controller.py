"""Testes do controlador da tela Memory Search."""
from __future__ import annotations

import json
from pathlib import Path

from obsidianrag.core.memory_search_controller import (
    MemorySearchController,
    MemorySearchDependencies,
    MemorySearchViewState,
)
from obsidianrag.core.memory_store import MemoryStore


def _make_deps(
    vault_path: str | None = None,
) -> MemorySearchDependencies:
    return MemorySearchDependencies(
        get_vault_path=lambda: vault_path,
        save_memories=lambda path, text: MemoryStore(vault_path=path).save(text),
    )


class TestMemorySearchControllerValidation:
    def test_erro_inline_quando_cofre_nao_configurado(self):
        controller = MemorySearchController(deps=_make_deps(vault_path=None))

        state = controller.save_memories("[[Minha Nota]] contexto")

        assert isinstance(state, MemorySearchViewState)
        assert state.error_message != ""
        assert "Cofre" in state.error_message
        assert state.success_message == ""
        assert state.should_clear_input is False

    def test_erro_inline_quando_cofre_inexistente(self, tmp_path: Path):
        controller = MemorySearchController(
            deps=_make_deps(vault_path=str(tmp_path / "inexistente"))
        )

        state = controller.save_memories("[[Minha Nota]] contexto")

        assert "Cofre" in state.error_message
        assert state.should_clear_input is False

    def test_erro_inline_quando_nenhum_wikilink_bem_formado(self, tmp_path: Path):
        controller = MemorySearchController(deps=_make_deps(vault_path=str(tmp_path)))

        state = controller.save_memories("[[Wikilink sem contexto]]")

        assert state.error_message != ""
        assert state.success_message == ""
        assert state.should_clear_input is False
        assert not (tmp_path / ".memorySearch").exists()


class TestMemorySearchControllerPersistence:
    def test_salva_multiplas_memorias_cria_json_limpa_input_e_exibe_total(
        self, tmp_path: Path
    ):
        controller = MemorySearchController(deps=_make_deps(vault_path=str(tmp_path)))
        texto = (
            "[[Nota A]] contexto A [[Nota B]] contexto B\n"
            "[[Nota A]] segundo contexto A"
        )

        state = controller.save_memories(texto)

        assert state.success_message == "3 memória(s) salva(s)"
        assert state.error_message == ""
        assert state.should_clear_input is True

        nota_a_data = json.loads(
            (tmp_path / ".memorySearch" / "Nota A.json").read_text(encoding="utf-8")
        )
        nota_b_data = json.loads(
            (tmp_path / ".memorySearch" / "Nota B.json").read_text(encoding="utf-8")
        )
        assert [m["context"] for m in nota_a_data["memories"]] == [
            "contexto A",
            "segundo contexto A",
        ]
        assert [m["context"] for m in nota_b_data["memories"]] == ["contexto B"]

    def test_erro_de_io_ao_salvar_retorna_erro_inline_sem_limpar_input(
        self, tmp_path: Path
    ):
        def failing_save(_path: Path, _text: str) -> list[Path]:
            raise OSError("permissão negada")

        deps = MemorySearchDependencies(
            get_vault_path=lambda: str(tmp_path),
            save_memories=failing_save,
        )
        controller = MemorySearchController(deps=deps)

        state = controller.save_memories("[[Nota A]] contexto")

        assert "permissão negada" in state.error_message
        assert state.success_message == ""
        assert state.should_clear_input is False

    def test_clear_feedback_limpa_mensagem_de_erro(self, tmp_path: Path):
        controller = MemorySearchController(deps=_make_deps(vault_path=str(tmp_path)))

        error_state = controller.save_memories("[[Sem contexto]]")
        assert error_state.error_message != ""

        cleared_state = controller.clear_feedback()
        assert cleared_state == MemorySearchViewState()
