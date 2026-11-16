"""Testes do módulo Config (leitura/escrita de config.json e .env)."""
import json
from pathlib import Path

import pytest

from obsidianrag.config import Config


# ---------------------------------------------------------------------------
# Seam 1: Config.load() lê vault_path de config.json
# ---------------------------------------------------------------------------

class TestLoadConfigJson:
    def test_retorna_vault_path_salvo(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text(json.dumps({"vault_path": "/meu/cofre"}))

        cfg = Config(config_path=config_file, env_path=tmp_path / ".env")

        assert cfg.vault_path == "/meu/cofre"

    def test_retorna_none_quando_arquivo_nao_existe(self, tmp_path):
        cfg = Config(
            config_path=tmp_path / "config.json",
            env_path=tmp_path / ".env",
        )

        assert cfg.vault_path is None

    def test_retorna_none_quando_vault_path_ausente_no_json(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text(json.dumps({}))

        cfg = Config(config_path=config_file, env_path=tmp_path / ".env")

        assert cfg.vault_path is None


# ---------------------------------------------------------------------------
# Seam 2: Config.save_vault_path() persiste vault_path em config.json
# ---------------------------------------------------------------------------

class TestSaveConfigJson:
    def test_cria_arquivo_e_persiste_vault_path(self, tmp_path):
        config_file = tmp_path / "config.json"
        cfg = Config(config_path=config_file, env_path=tmp_path / ".env")

        cfg.save_vault_path("/novo/cofre")

        data = json.loads(config_file.read_text())
        assert data["vault_path"] == "/novo/cofre"

    def test_sobrescreve_vault_path_existente(self, tmp_path):
        config_file = tmp_path / "config.json"
        config_file.write_text(json.dumps({"vault_path": "/antigo"}))

        cfg = Config(config_path=config_file, env_path=tmp_path / ".env")
        cfg.save_vault_path("/novo/cofre")

        data = json.loads(config_file.read_text())
        assert data["vault_path"] == "/novo/cofre"

    def test_vault_path_acessivel_apos_salvar(self, tmp_path):
        config_file = tmp_path / "config.json"
        cfg = Config(config_path=config_file, env_path=tmp_path / ".env")

        cfg.save_vault_path("/cofre/teste")

        cfg2 = Config(config_path=config_file, env_path=tmp_path / ".env")
        assert cfg2.vault_path == "/cofre/teste"


# ---------------------------------------------------------------------------
# Seam 3: Config.load_env() lê API_KEY e MODEL de .env
# ---------------------------------------------------------------------------

class TestLoadEnv:
    def test_retorna_api_key_e_model_do_arquivo_env(self, tmp_path):
        env_file = tmp_path / ".env"
        env_file.write_text("API_KEY=minha-chave\nMODEL=gpt-4o\n")

        cfg = Config(config_path=tmp_path / "config.json", env_path=env_file)

        assert cfg.api_key == "minha-chave"
        assert cfg.model == "gpt-4o"

    def test_retorna_none_quando_env_nao_existe(self, tmp_path):
        cfg = Config(
            config_path=tmp_path / "config.json",
            env_path=tmp_path / ".env",
        )

        assert cfg.api_key is None
        assert cfg.model is None

    def test_retorna_none_para_chave_ausente(self, tmp_path):
        env_file = tmp_path / ".env"
        env_file.write_text("MODEL=gpt-4o\n")

        cfg = Config(config_path=tmp_path / "config.json", env_path=env_file)

        assert cfg.api_key is None
        assert cfg.model == "gpt-4o"


# ---------------------------------------------------------------------------
# Seam 4: Config.save_env() escreve API_KEY e MODEL em .env
# ---------------------------------------------------------------------------

class TestSaveEnv:
    def test_cria_env_com_api_key_e_model(self, tmp_path):
        env_file = tmp_path / ".env"
        cfg = Config(config_path=tmp_path / "config.json", env_path=env_file)

        cfg.save_env(api_key="sk-abc", model="gpt-4o-mini")

        cfg2 = Config(config_path=tmp_path / "config.json", env_path=env_file)
        assert cfg2.api_key == "sk-abc"
        assert cfg2.model == "gpt-4o-mini"

    def test_sobrescreve_valores_existentes(self, tmp_path):
        env_file = tmp_path / ".env"
        env_file.write_text("API_KEY=velha-chave\nMODEL=gpt-3.5-turbo\n")

        cfg = Config(config_path=tmp_path / "config.json", env_path=env_file)
        cfg.save_env(api_key="nova-chave", model="gpt-4o")

        cfg2 = Config(config_path=tmp_path / "config.json", env_path=env_file)
        assert cfg2.api_key == "nova-chave"
        assert cfg2.model == "gpt-4o"

    def test_salva_apenas_api_key_sem_alterar_model(self, tmp_path):
        env_file = tmp_path / ".env"
        env_file.write_text("API_KEY=velha\nMODEL=gpt-4o\n")

        cfg = Config(config_path=tmp_path / "config.json", env_path=env_file)
        cfg.save_env(api_key="nova", model="gpt-4o")

        cfg2 = Config(config_path=tmp_path / "config.json", env_path=env_file)
        assert cfg2.model == "gpt-4o"
