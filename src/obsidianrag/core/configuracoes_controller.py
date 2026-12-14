"""Controlador de validação e persistência da tela Configurações."""
from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass, replace
from typing import Optional


@dataclass(frozen=True)
class ConfiguracoesViewState:
    """Snapshot imutável do estado visual da tela Configurações."""

    api_key_error: str = ""
    model_error: str = ""
    error_message: str = ""
    success_message: str = ""


@dataclass(frozen=True)
class ConfiguracoesDependencies:
    """Colaboradores injetados no ConfiguracoesController."""

    get_api_key: Callable[[], Optional[str]]
    get_model: Callable[[], Optional[str]]
    save_env: Callable[[str, str], None]


class ConfiguracoesController:
    """Valida API Key e Modelo e persiste configurações no .env."""

    def __init__(self, deps: ConfiguracoesDependencies) -> None:
        self._deps = deps

    @property
    def initial_api_key(self) -> str:
        """Valor inicial de API Key lido da Configuração."""
        return self._deps.get_api_key() or ""

    @property
    def initial_model(self) -> str:
        """Valor inicial de Modelo lido da Configuração."""
        return self._deps.get_model() or ""

    def save(self, api_key: str, model: str) -> ConfiguracoesViewState:
        """Valida campos, persiste no .env e retorna o novo estado."""
        cleaned_key = api_key.strip()
        cleaned_model = model.strip()
        api_key_error = "" if cleaned_key else "Informe a API Key."
        model_error = "" if cleaned_model else "Informe o Modelo."

        if api_key_error or model_error:
            return ConfiguracoesViewState(
                api_key_error=api_key_error,
                model_error=model_error,
            )

        try:
            self._deps.save_env(cleaned_key, cleaned_model)
        except OSError as exc:
            return ConfiguracoesViewState(
                error_message=f"Erro ao salvar configurações: {exc}",
            )

        return ConfiguracoesViewState(success_message="✅ Configurações salvas!")

    def clear_api_key_error(self, state: ConfiguracoesViewState) -> ConfiguracoesViewState:
        """Limpa o erro inline do campo API Key ao usuário digitar."""
        return replace(state, api_key_error="", error_message="")

    def clear_model_error(self, state: ConfiguracoesViewState) -> ConfiguracoesViewState:
        """Limpa o erro inline do campo Modelo ao usuário digitar."""
        return replace(state, model_error="", error_message="")
