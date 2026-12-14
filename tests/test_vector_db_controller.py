"""Testes do controlador da tela Banco Vetorial (estado condicional e indexação assíncrona)."""
from __future__ import annotations

import threading
from pathlib import Path

from obsidianrag.core.vector_db_controller import (
    VectorDbController,
    VectorDbDependencies,
    VectorDbViewState,
)
from obsidianrag.core.vector_store import (
    IndexSummary,
    VectorStore,
    VectorStoreConfig,
    has_existing_database,
)


def _noop_index(_path: Path, _cb) -> IndexSummary:
    return IndexSummary(indexed=0, skipped=0)


class TestVectorDbControllerInitialState:
    def test_exibe_criar_banco_quando_banco_nao_existe(self):
        states: list[VectorDbViewState] = []
        deps = VectorDbDependencies(
            check_db_exists=lambda: False,
            get_vault_path=lambda: None,
            index_vault=_noop_index,
        )
        controller = VectorDbController(deps=deps, on_state_change=states.append)

        state = controller.refresh_state()

        assert state is not None
        assert state.show_create_button is True
        assert state.show_update_button is False
        assert state.show_update_warning is False
        assert state.is_indexing is False
        assert states == [state]

    def test_exibe_atualizar_banco_e_aviso_quando_banco_existe(self):
        states: list[VectorDbViewState] = []
        deps = VectorDbDependencies(
            check_db_exists=lambda: True,
            get_vault_path=lambda: None,
            index_vault=_noop_index,
        )
        controller = VectorDbController(deps=deps, on_state_change=states.append)

        state = controller.refresh_state()

        assert state is not None
        assert state.show_create_button is False
        assert state.show_update_button is True
        assert state.show_update_warning is True
        assert state.is_indexing is False
        assert states == [state]


class TestVectorDbControllerIndexing:
    def test_cria_banco_em_thread_separada_com_progresso_e_rerenderiza_botoes(
        self, tmp_path: Path
    ):
        db_exists = False
        worker_thread_ids: list[int] = []
        states: list[VectorDbViewState] = []

        def fake_index_vault(vault_path: Path, on_progress) -> IndexSummary:
            nonlocal db_exists
            worker_thread_ids.append(threading.get_ident())
            assert vault_path == tmp_path
            on_progress(1, 2)
            on_progress(2, 2)
            db_exists = True
            return IndexSummary(indexed=2, skipped=0)

        deps = VectorDbDependencies(
            check_db_exists=lambda: db_exists,
            get_vault_path=lambda: str(tmp_path),
            index_vault=fake_index_vault,
        )
        controller = VectorDbController(deps=deps, on_state_change=states.append)

        thread = controller.create_database()
        assert thread is not None
        thread.join(timeout=5)
        assert not thread.is_alive()

        assert worker_thread_ids == [thread.ident]
        assert worker_thread_ids[0] != threading.get_ident()

        progress_states = [s for s in states if s.status_text.startswith("Indexando ")]
        assert [(s.progress, s.status_text) for s in progress_states] == [
            (0.5, "Indexando 1/2 arquivos..."),
            (1.0, "Indexando 2/2 arquivos..."),
        ]

        final_state = states[-1]
        assert final_state.is_indexing is False
        assert final_state.progress == 1.0
        assert final_state.status_text == "Banco criado com sucesso! 2 notas indexadas."
        assert final_state.show_create_button is False
        assert final_state.show_update_button is True
        assert final_state.show_update_warning is True

    def test_atualiza_banco_contando_apenas_notas_modificadas_ou_novas(
        self, tmp_path: Path
    ):
        states: list[VectorDbViewState] = []

        def fake_index_vault(_vault_path: Path, on_progress) -> IndexSummary:
            on_progress(1, 3)
            on_progress(2, 3)
            on_progress(3, 3)
            return IndexSummary(indexed=1, skipped=2)

        deps = VectorDbDependencies(
            check_db_exists=lambda: True,
            get_vault_path=lambda: str(tmp_path),
            index_vault=fake_index_vault,
        )
        controller = VectorDbController(deps=deps, on_state_change=states.append)

        thread = controller.update_database()
        assert thread is not None
        thread.join(timeout=5)

        final_state = states[-1]
        assert final_state.status_text == "Banco atualizado com sucesso! 1 notas indexadas."
        assert final_state.show_update_button is True
        assert final_state.show_update_warning is True
        assert final_state.show_create_button is False

    def test_nao_inicia_indexacao_quando_cofre_nao_configurado(self):
        states: list[VectorDbViewState] = []
        called = False

        def fake_index_vault(_vault_path: Path, _on_progress) -> IndexSummary:
            nonlocal called
            called = True
            return IndexSummary(indexed=0, skipped=0)

        deps = VectorDbDependencies(
            check_db_exists=lambda: False,
            get_vault_path=lambda: None,
            index_vault=fake_index_vault,
        )
        controller = VectorDbController(deps=deps, on_state_change=states.append)

        thread = controller.create_database()

        assert thread is None
        assert called is False
        assert states[-1].status_text == "Configure o caminho do Cofre antes de indexar."
        assert states[-1].is_indexing is False

    def test_recupera_estado_quando_indexacao_falha(self, tmp_path: Path):
        states: list[VectorDbViewState] = []

        def failing_index_vault(_vault_path: Path, _on_progress) -> IndexSummary:
            raise RuntimeError("falha de disco")

        deps = VectorDbDependencies(
            check_db_exists=lambda: False,
            get_vault_path=lambda: str(tmp_path),
            index_vault=failing_index_vault,
        )
        controller = VectorDbController(deps=deps, on_state_change=states.append)

        thread = controller.create_database()
        assert thread is not None
        thread.join(timeout=5)

        final_state = states[-1]
        assert final_state.is_indexing is False
        assert "falha de disco" in final_state.status_text
        assert final_state.show_create_button is True

    def test_nao_consulta_banco_a_cada_evento_de_progresso(self, tmp_path: Path):
        check_calls = 0

        def counting_check() -> bool:
            nonlocal check_calls
            check_calls += 1
            return False

        def fake_index_vault(_vault_path: Path, on_progress) -> IndexSummary:
            for i in range(1, 6):
                on_progress(i, 5)
            return IndexSummary(indexed=5, skipped=0)

        deps = VectorDbDependencies(
            check_db_exists=counting_check,
            get_vault_path=lambda: str(tmp_path),
            index_vault=fake_index_vault,
        )
        controller = VectorDbController(deps=deps, on_state_change=lambda _state: None)

        thread = controller.create_database()
        assert thread is not None
        thread.join(timeout=5)

        assert check_calls == 1

    def test_refresh_state_ignora_enquanto_indexacao_esta_ativa(self, tmp_path: Path):
        started = threading.Event()
        release = threading.Event()
        states: list[VectorDbViewState] = []

        def blocking_index_vault(_vault_path: Path, _on_progress) -> IndexSummary:
            started.set()
            release.wait(timeout=5)
            return IndexSummary(indexed=1, skipped=0)

        deps = VectorDbDependencies(
            check_db_exists=lambda: False,
            get_vault_path=lambda: str(tmp_path),
            index_vault=blocking_index_vault,
        )
        controller = VectorDbController(deps=deps, on_state_change=states.append)

        thread = controller.create_database()
        assert thread is not None
        assert started.wait(timeout=5)

        count_before_refresh = len(states)
        refreshed = controller.refresh_state()

        release.set()
        thread.join(timeout=5)

        assert refreshed is None
        assert len(states) == count_before_refresh + 1


class _StubEmbeddingService:
    def embed(self, text: str) -> list[float]:
        return [float(len(text)), 1.0, 0.0]


class TestVectorDbControllerWithVectorStore:
    def test_fluxo_completo_criar_e_atualizar_ignorando_nao_md_e_inalterados(
        self, tmp_path: Path
    ):
        vault = tmp_path / "vault"
        vault.mkdir()
        db_path = tmp_path / "chroma_db"
        nota_1 = vault / "nota_1.md"
        nota_2 = vault / "nota_2.md"
        nota_1.write_text("# Nota 1\nTexto original", encoding="utf-8")
        nota_2.write_text("# Nota 2\nTexto original", encoding="utf-8")
        (vault / "foto.png").write_bytes(b"\x89PNG")
        (vault / "manual.pdf").write_bytes(b"%PDF")

        states: list[VectorDbViewState] = []

        def run_indexing(v_path: Path, on_progress) -> IndexSummary:
            store = VectorStore(
                embedding_service=_StubEmbeddingService(),
                config=VectorStoreConfig(db_path=db_path),
            )
            return store.index_vault(v_path, on_progress=on_progress)

        deps = VectorDbDependencies(
            check_db_exists=lambda: has_existing_database(db_path),
            get_vault_path=lambda: str(vault),
            index_vault=run_indexing,
        )
        controller = VectorDbController(deps=deps, on_state_change=states.append)

        initial = controller.refresh_state()
        assert initial is not None
        assert initial.show_create_button is True
        assert initial.show_update_button is False
        assert not db_path.exists()

        # 1) Criar Banco
        t1 = controller.create_database()
        assert t1 is not None
        t1.join(timeout=30)
        assert not t1.is_alive()

        after_create = states[-1]
        assert after_create.status_text == "Banco criado com sucesso! 2 notas indexadas."
        assert after_create.show_create_button is False
        assert after_create.show_update_button is True
        assert after_create.show_update_warning is True

        # 2) Atualizar Banco modificando apenas 1 nota
        nota_2.write_text("# Nota 2\nTexto modificado", encoding="utf-8")
        t2 = controller.update_database()
        assert t2 is not None
        t2.join(timeout=30)
        assert not t2.is_alive()

        after_update = states[-1]
        assert after_update.status_text == "Banco atualizado com sucesso! 1 notas indexadas."
        assert after_update.show_update_button is True
        assert after_update.show_update_warning is True


class TestVectorDbControllerInlineErrors:
    def test_erro_cofre_ausente_marca_is_error_e_limpa_no_refresh(self):
        states: list[VectorDbViewState] = []
        deps = VectorDbDependencies(
            check_db_exists=lambda: False,
            get_vault_path=lambda: None,
            index_vault=_noop_index,
        )
        controller = VectorDbController(deps=deps, on_state_change=states.append)

        controller.create_database()
        assert states[-1].is_error is True
        assert states[-1].status_text != ""

        refreshed = controller.refresh_state()
        assert refreshed is not None
        assert refreshed.is_error is False
        assert refreshed.status_text == ""
