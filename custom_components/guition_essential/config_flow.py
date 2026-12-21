"""Configuração da integração: uma só, sem campos (os painéis são configurados no blueprint).

Sem formulário de confirmação: escolher a integração em "Adicionar integração" já a adiciona, e o HA mostra a tela de
sucesso. (Um formulário vazio não aparecia na tela.) Só uma por HA, pelo single_config_entry do manifest.json.
"""
from __future__ import annotations

from typing import Any

from homeassistant.config_entries import ConfigFlow, ConfigFlowResult

DOMAIN = "guition_essential"


class GuitionEssentialConfigFlow(ConfigFlow, domain=DOMAIN):
    VERSION = 1

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")
        return self.async_create_entry(title="Guition Essential", data={})
