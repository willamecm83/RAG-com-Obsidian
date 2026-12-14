"""Testes do controlador da tela Home (busca semântica e injeção de wikilinks)."""
from __future__ import annotations

from pathlib import Path

from obsidianrag.core.home_controller import (
    HomeController,
    HomeDependencies,
    HomeViewState,
)
from obsidianrag.core.vector_store import RelevantResult


def _make_deps(
    vault_path: str | None = None,
    saved_paths: list[str] | None = None,
    db_exists: bool = True,
    search_fn=None,
) -> HomeDependencies:
    return HomeDependencies(
        get_vault_path=lambda: vault_path,
        save_vault_path=(saved_paths.append if saved_paths is not None else lambda _: None),
        check_db_exists=lambda: db_exists,
        search_notes=search_fn or (lambda _q, _p: []),
    )


class TestHomeControllerVaultConfig:
    def test_preenche_cofre_com_valor_inicial_e_salva_ao_alterar(self):
        saved: list[str] = []
        states: list[HomeViewState] = []
        deps = _make_deps(vault_path="/cofre/inicial", saved_paths=saved)
        controller = HomeController(deps=deps, on_state_change=states.append)

        assert controller.initial_vault_path == "/cofre/inicial"

        controller.set_vault_path("/cofre/novo")

        assert saved == ["/cofre/novo"]
        assert states[-1].vault_path == "/cofre/novo"


class TestHomeControllerSearchValidation:
    def test_erro_inline_quando_cofre_invalido(self, tmp_path: Path):
        note = tmp_path / "nota.md"
        note.write_text("conteudo", encoding="utf-8")
        states: list[HomeViewState] = []
        controller = HomeController(
            deps=_make_deps(db_exists=True),
            on_state_change=states.append,
        )

        controller.search_related_notes(
            vault_path=str(tmp_path / "inexistente"),
            current_note_path=str(note),
        )

        assert states[-1].error_message != ""
        assert "Cofre" in states[-1].error_message
        assert states[-1].results == ()

    def test_erro_inline_quando_nota_atual_nao_encontrada(self, tmp_path: Path):
        states: list[HomeViewState] = []
        controller = HomeController(
            deps=_make_deps(db_exists=True),
            on_state_change=states.append,
        )

        controller.search_related_notes(
            vault_path=str(tmp_path),
            current_note_path=str(tmp_path / "nao_existe.md"),
        )

        assert states[-1].error_message != ""
        assert "Nota Atual" in states[-1].error_message

    def test_erro_inline_quando_banco_vetorial_nao_inicializado(self, tmp_path: Path):
        note = tmp_path / "nota.md"
        note.write_text("conteudo", encoding="utf-8")
        states: list[HomeViewState] = []
        controller = HomeController(
            deps=_make_deps(db_exists=False),
            on_state_change=states.append,
        )

        controller.search_related_notes(
            vault_path=str(tmp_path),
            current_note_path=str(note),
        )

        assert states[-1].error_message != ""
        assert "Banco Vetorial" in states[-1].error_message


class TestHomeControllerSearchExecution:
    def test_busca_gera_query_com_titulo_e_5000_chars_e_formata_resultados(
        self, tmp_path: Path
    ):
        long_body = "a" * 6000
        note = tmp_path / "Minha Nota.md"
        note.write_text(long_body, encoding="utf-8")

        captured_queries: list[tuple[str, Path]] = []

        def fake_search(query: str, current_note_path: Path) -> list[RelevantResult]:
            captured_queries.append((query, current_note_path))
            return [
                RelevantResult(
                    document_id=str(tmp_path / "Nota Relacionada.md"),
                    content="texto",
                    similarity=0.914,
                    metadata={},
                )
            ]

        states: list[HomeViewState] = []
        controller = HomeController(
            deps=_make_deps(db_exists=True, search_fn=fake_search),
            on_state_change=states.append,
        )

        thread = controller.search_related_notes(
            vault_path=str(tmp_path),
            current_note_path=str(note),
        )
        assert thread is not None
        thread.join(timeout=2)

        assert captured_queries == [(f"Minha Nota\n{'a' * 5000}", note.resolve())]
        final_state = states[-1]
        assert final_state.is_searching is False
        assert final_state.error_message == ""
        assert final_state.warning_message == ""
        assert len(final_state.results) == 1
        assert final_state.results[0].label == "[[Nota Relacionada]] (91%)"
        assert final_state.can_inject is False

    def test_exibe_aviso_quando_zero_resultados_passam_no_filtro(self, tmp_path: Path):
        note = tmp_path / "Nota.md"
        note.write_text("conteudo", encoding="utf-8")
        states: list[HomeViewState] = []
        controller = HomeController(
            deps=_make_deps(db_exists=True, search_fn=lambda _q, _p: []),
            on_state_change=states.append,
        )

        thread = controller.search_related_notes(
            vault_path=str(tmp_path),
            current_note_path=str(note),
        )
        assert thread is not None
        thread.join(timeout=2)

        final_state = states[-1]
        assert final_state.results == ()
        assert "similaridade < 85% foram omitidas" in final_state.warning_message


class TestHomeControllerWikilinkInjection:
    def test_toggle_selection_habilita_e_desabilita_injecao(self, tmp_path: Path):
        note = tmp_path / "Atual.md"
        note.write_text("conteudo", encoding="utf-8")
        doc_a = str(tmp_path / "Nota A.md")

        def fake_search(_q: str, _p: Path) -> list[RelevantResult]:
            return [
                RelevantResult(document_id=doc_a, content="a", similarity=0.9, metadata={}),
            ]

        states: list[HomeViewState] = []
        controller = HomeController(
            deps=_make_deps(db_exists=True, search_fn=fake_search),
            on_state_change=states.append,
        )
        thread = controller.search_related_notes(str(tmp_path), str(note))
        assert thread is not None
        thread.join(timeout=2)

        assert states[-1].can_inject is False

        controller.toggle_selection(doc_a, True)
        assert states[-1].can_inject is True

        controller.toggle_selection(doc_a, False)
        assert states[-1].can_inject is False

    def test_injetar_wikilinks_escreve_no_eof_e_exibe_sucesso(self, tmp_path: Path):
        note = tmp_path / "Atual.md"
        note.write_text("Texto original.", encoding="utf-8")
        doc_a = str(tmp_path / "Nota A.md")
        doc_b = str(tmp_path / "Nota B.md")
        doc_c = str(tmp_path / "Nota C.md")

        def fake_search(_q: str, _p: Path) -> list[RelevantResult]:
            return [
                RelevantResult(document_id=doc_a, content="a", similarity=0.95, metadata={}),
                RelevantResult(document_id=doc_b, content="b", similarity=0.90, metadata={}),
                RelevantResult(document_id=doc_c, content="c", similarity=0.88, metadata={}),
            ]

        states: list[HomeViewState] = []
        controller = HomeController(
            deps=_make_deps(db_exists=True, search_fn=fake_search),
            on_state_change=states.append,
        )
        thread = controller.search_related_notes(str(tmp_path), str(note))
        assert thread is not None
        thread.join(timeout=2)

        controller.toggle_selection(doc_a, True)
        controller.toggle_selection(doc_c, True)
        controller.inject_wikilinks()

        assert note.read_text(encoding="utf-8") == "Texto original.\n[[Nota A]]\n[[Nota C]]"
        assert states[-1].success_message != ""
        assert states[-1].error_message == ""


class TestHomeControllerInlineErrors:
    def test_erro_cofre_preenche_vault_error_e_limpa_ao_editar_cofre(self, tmp_path: Path):
        note = tmp_path / "nota.md"
        note.write_text("conteudo", encoding="utf-8")
        states: list[HomeViewState] = []
        controller = HomeController(
            deps=_make_deps(db_exists=True),
            on_state_change=states.append,
        )

        controller.search_related_notes(
            vault_path=str(tmp_path / "inexistente"),
            current_note_path=str(note),
        )
        assert states[-1].vault_error != ""
        assert states[-1].note_error == ""

        controller.set_vault_path(str(tmp_path))
        assert states[-1].vault_error == ""
        assert states[-1].error_message == ""

    def test_erro_nota_preenche_note_error_e_limpa_ao_editar_nota(self, tmp_path: Path):
        states: list[HomeViewState] = []
        controller = HomeController(
            deps=_make_deps(db_exists=True),
            on_state_change=states.append,
        )

        controller.search_related_notes(
            vault_path=str(tmp_path),
            current_note_path=str(tmp_path / "nao_existe.md"),
        )
        assert states[-1].note_error != ""
        assert states[-1].vault_error == ""

        controller.clear_note_error()
        assert states[-1].note_error == ""
        assert states[-1].error_message == ""
