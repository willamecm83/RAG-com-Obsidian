"""Testes do controlador da tela Configurações."""
from __future__ import annotations

from obsidianrag.core.configuracoes_controller import (
    ConfiguracoesController,
    ConfiguracoesDependencies,
)


def _make_deps(
    saved: list[tuple[str, str]] | None = None,
    should_fail: bool = False,
) -> ConfiguracoesDependencies:
    def _save(api_key: str, model: str) -> None:
        if should_fail:
            raise OSError("disco somente leitura")
        if saved is not None:
            saved.append((api_key, model))

    return ConfiguracoesDependencies(
        get_api_key=lambda: None,
        get_model=lambda: None,
        save_env=_save,
    )


class TestConfiguracoesControllerValidation:
    def test_erro_inline_quando_api_key_vazia_e_limpa_ao_digitar(self):
        saved: list[tuple[str, str]] = []
        controller = ConfiguracoesController(deps=_make_deps(saved=saved))

        state = controller.save(api_key="   ", model="gpt-4o-mini")

        assert state.api_key_error != ""
        assert state.model_error == ""
        assert saved == []

        cleared = controller.clear_api_key_error(state)
        assert cleared.api_key_error == ""

    def test_erro_inline_quando_modelo_vazio_e_limpa_ao_digitar(self):
        saved: list[tuple[str, str]] = []
        controller = ConfiguracoesController(deps=_make_deps(saved=saved))

        state = controller.save(api_key="sk-123", model="")

        assert state.model_error != ""
        assert state.api_key_error == ""
        assert saved == []

        cleared = controller.clear_model_error(state)
        assert cleared.model_error == ""

    def test_salva_quando_campos_validos_e_trata_erro_de_io(self):
        saved: list[tuple[str, str]] = []
        controller = ConfiguracoesController(deps=_make_deps(saved=saved))

        ok_state = controller.save(api_key=" sk-123 ", model=" gpt-4o ")
        assert ok_state.success_message != ""
        assert ok_state.api_key_error == ""
        assert ok_state.model_error == ""
        assert saved == [("sk-123", "gpt-4o")]

        failing_controller = ConfiguracoesController(deps=_make_deps(should_fail=True))
        err_state = failing_controller.save(api_key="sk-123", model="gpt-4o")
        assert "disco somente leitura" in err_state.error_message
