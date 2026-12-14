"""Testes do controlador de navegação principal e tela de boas-vindas."""
from __future__ import annotations

from obsidianrag.core.app_controller import (
    ONBOARDING_STEPS,
    WELCOME_TITLE,
    AppController,
)


class TestAppControllerInitialScreen:
    def test_exibe_welcome_quando_vault_path_ausente(self):
        controller = AppController(get_vault_path=lambda: None)

        state = controller.state

        assert state.show_welcome is True
        assert state.active_screen is None
        assert WELCOME_TITLE == "Bem-vindo ao ObsidianRAG"
        assert len(ONBOARDING_STEPS) == 5

    def test_exibe_welcome_quando_vault_path_vazio(self):
        controller = AppController(get_vault_path=lambda: "   ")

        state = controller.state

        assert state.show_welcome is True
        assert state.active_screen is None

    def test_abre_home_diretamente_quando_vault_path_configurado(self):
        controller = AppController(get_vault_path=lambda: "/meu/cofre")

        state = controller.state

        assert state.show_welcome is False
        assert state.active_screen == "Home"


class TestAppControllerNavigation:
    def test_move_destaque_ao_navegar_entre_telas(self):
        controller = AppController(get_vault_path=lambda: None)

        state = controller.select_screen("Banco Vetorial")
        assert state.show_welcome is False
        assert state.active_screen == "Banco Vetorial"

        state = controller.select_screen("Configurações")
        assert state.active_screen == "Configurações"
