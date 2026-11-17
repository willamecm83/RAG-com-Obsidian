"""Módulo de Configuração do ObsidianRAG.

Responsável por persistir e recuperar:
- vault_path  → config.json (raiz do projeto)
- API_KEY     → .env (via python-dotenv)
- MODEL       → .env (via python-dotenv)
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Optional

from dotenv import dotenv_values, set_key


_DEFAULT_CONFIG = Path("config.json")
_DEFAULT_ENV = Path(".env")


class Config:
    """Fachada de Configuração: encapsula leitura/escrita de config.json e .env.

    Parâmetros
    ----------
    config_path:
        Caminho para o arquivo config.json. Por padrão usa ``config.json``
        na raiz do projeto.
    env_path:
        Caminho para o arquivo .env. Por padrão usa ``.env`` na raiz.
    """

    def __init__(
        self,
        config_path: Path = _DEFAULT_CONFIG,
        env_path: Path = _DEFAULT_ENV,
    ) -> None:
        self._config_path = Path(config_path)
        self._env_path = Path(env_path)

        self._config_data: dict = self._read_config()
        self._env_data: dict = self._read_env()

    # ------------------------------------------------------------------
    # Leitura
    # ------------------------------------------------------------------

    @property
    def vault_path(self) -> Optional[str]:
        """Caminho do Cofre lido de config.json, ou None se ausente."""
        return self._config_data.get("vault_path")

    @property
    def api_key(self) -> Optional[str]:
        """API_KEY lida do .env, ou None se ausente."""
        return self._env_data.get("API_KEY") or None

    @property
    def model(self) -> Optional[str]:
        """MODEL lido do .env, ou None se ausente."""
        return self._env_data.get("MODEL") or None

    # ------------------------------------------------------------------
    # Escrita
    # ------------------------------------------------------------------

    def save_vault_path(self, vault_path: str) -> None:
        """Persiste *vault_path* em config.json, preservando outras chaves."""
        self._config_data["vault_path"] = vault_path
        self._config_path.write_text(
            json.dumps(self._config_data, ensure_ascii=False, indent=2),
            encoding="utf-8",
        )

    def save_env(self, api_key: str, model: str) -> None:
        """Persiste API_KEY e MODEL no arquivo .env via python-dotenv."""
        # Garante que o arquivo existe antes de set_key operar nele
        if not self._env_path.exists():
            self._env_path.touch()

        set_key(str(self._env_path), "API_KEY", api_key)
        set_key(str(self._env_path), "MODEL", model)

        # Atualiza cache interno
        self._env_data["API_KEY"] = api_key
        self._env_data["MODEL"] = model

    # ------------------------------------------------------------------
    # Helpers privados
    # ------------------------------------------------------------------

    def _read_config(self) -> dict:
        if not self._config_path.exists():
            return {}
        try:
            return json.loads(self._config_path.read_text(encoding="utf-8"))
        except (json.JSONDecodeError, OSError):
            return {}

    def _read_env(self) -> dict:
        if not self._env_path.exists():
            return {}
        return dict(dotenv_values(str(self._env_path)))
