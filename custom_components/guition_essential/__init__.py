"""Guition Essential: gera o painel ESPHome (Guition ESP32-4848S040C_I) a partir do blueprint.

- Instala e mantém atualizado o blueprint em blueprints/automation/victorvcunha/guition_essential_blueprint.yaml.
- Oferece a ação guition_essential.gerar, que o blueprint chama ao salvar a automação: roda o gerador e grava a
  interface em /config/esphome/guition-essential/<dispositivo>.yaml e, na primeira vez, o arquivo do dispositivo.
- Depois de uma atualização, troca o ref: do pacote base nos arquivos dos dispositivos e gera os painéis de novo.
"""
from __future__ import annotations

import asyncio
import base64
import json
import logging
import os
import sys

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall, ServiceResponse, SupportsResponse
from homeassistant.helpers import config_validation as cv
from homeassistant.helpers.network import NoURLAvailableError, get_url
from homeassistant.helpers.start import async_at_started
from homeassistant.helpers.storage import Store
from homeassistant.helpers.typing import ConfigType
from homeassistant.loader import async_get_integration

from . import arquivos

_LOGGER = logging.getLogger(__name__)

DOMAIN = "guition_essential"
GERADOR = os.path.join(arquivos.PASTA, "gerar_painel.py")
CONFIG_SCHEMA = cv.config_entry_only_config_schema(DOMAIN)

# Mensagens da integração, no idioma do HA (português se o HA estiver em português; senão, inglês)
MENSAGENS = {
    "pt": {
        "nome_invalido": "nome do dispositivo {nome!r} inválido: use letras minúsculas, números e hífens (até 32)",
        "demorou": "o gerador demorou mais de 2 minutos e foi interrompido",
        "instalado": "Guition Essential {versao} instalado. Crie uma automação a partir do blueprint \"Guition "
                     "Essential\" (Configurações > Automações e cenas > Blueprints), uma por painel.",
        "atualizado": "Guition Essential atualizado para {versao}. Os painéis foram gerados de novo: instale cada um no "
                      "ESPHome Device Builder (\"Install\" > \"Wirelessly\").",
    },
    "en": {
        "nome_invalido": "invalid device name {nome!r}: use lowercase letters, numbers and hyphens (up to 32)",
        "demorou": "the generator took more than 2 minutes and was stopped",
        "instalado": "Guition Essential {versao} installed. Create an automation from the \"Guition Essential\" "
                     "blueprint (Settings > Automations & scenes > Blueprints), one per panel.",
        "atualizado": "Guition Essential updated to {versao}. The panels were generated again: install each one in the "
                      "ESPHome Device Builder (\"Install\" > \"Wirelessly\").",
    },
}


def _msg(hass: HomeAssistant, chave: str, **valores) -> str:
    return MENSAGENS[arquivos.idioma_blueprint(hass.config.language)][chave].format(**valores)


SCHEMA_GERAR = vol.Schema(
    {
        vol.Required("config"): vol.Any(str, dict),
        vol.Required("dispositivo"): cv.string,
        vol.Optional("nome_amigavel", default=""): cv.string,
    }
)


async def _versao(hass: HomeAssistant) -> str:
    return str((await async_get_integration(hass, DOMAIN)).version)


def _ha_url(hass: HomeAssistant) -> str | None:
    try:
        return get_url(hass, allow_external=False, allow_cloud=False, prefer_external=False)
    except NoURLAvailableError:
        return None


async def async_setup(hass: HomeAssistant, config: ConfigType) -> bool:
    """Registra a ação guition_essential.gerar."""

    async def gerar(call: ServiceCall) -> ServiceResponse:
        nome = call.data["dispositivo"].strip().lower()
        resposta = {"returncode": 0, "stdout": "", "stderr": "", "dispositivo": ""}
        if not arquivos.NOME_RE.match(nome):
            resposta.update(returncode=2, stderr=_msg(hass, "nome_invalido", nome=nome))
            return resposta
        config_painel = call.data["config"]
        texto = config_painel if isinstance(config_painel, str) else json.dumps(config_painel, ensure_ascii=False)
        pasta_esphome = hass.config.path("esphome")
        saida = os.path.join(pasta_esphome, "guition-essential", f"{nome}.yaml")
        processo = await asyncio.create_subprocess_exec(
            sys.executable, GERADOR, "--config-b64", base64.b64encode(texto.encode()).decode(), "--saida", saida,
            "--idioma-ha", hass.config.language or "",
            stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE,
            env={**os.environ, "PYTHONIOENCODING": "utf-8"},
        )
        try:
            async with asyncio.timeout(120):
                saida_padrao, saida_erro = await processo.communicate()
        except TimeoutError:
            processo.kill()
            resposta.update(returncode=1, stderr=_msg(hass, "demorou"))
            return resposta
        resposta.update(returncode=processo.returncode,
                        stdout=saida_padrao.decode("utf-8", "replace").strip(),
                        stderr=saida_erro.decode("utf-8", "replace").strip())
        if processo.returncode == 0:
            resposta["dispositivo"] = await hass.async_add_executor_job(
                arquivos.criar_dispositivo, pasta_esphome, nome, call.data.get("nome_amigavel") or nome,
                await _versao(hass), _ha_url(hass))
        else:
            _LOGGER.warning("Panel %s was not generated: %s", nome, resposta["stderr"] or resposta["stdout"])
        return resposta

    hass.services.async_register(DOMAIN, "gerar", gerar, schema=SCHEMA_GERAR,
                                 supports_response=SupportsResponse.ONLY)
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Instala o blueprint e, depois que o HA terminar de iniciar, sincroniza a versão."""

    async def sincronizar(_hass: HomeAssistant) -> None:
        await _sincronizar(hass)

    entry.async_on_unload(async_at_started(hass, sincronizar))
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    return True


async def _sincronizar(hass: HomeAssistant) -> None:
    versao = await _versao(hass)
    destino = hass.config.path("blueprints", "automation", *arquivos.CAMINHO_BLUEPRINT.split("/"))
    mudou_blueprint = await hass.async_add_executor_job(arquivos.instalar_blueprint, destino,
                                                         hass.config.language)
    # Até a 2026.12.7 o blueprint ficava em guition_essential/: as automações passam para o caminho novo
    mudou_blueprint = await hass.async_add_executor_job(arquivos.migrar_blueprint, hass.config.path()) or mudou_blueprint
    refs = await hass.async_add_executor_job(arquivos.atualizar_refs, hass.config.path("esphome"), versao)

    loja = Store(hass, 1, DOMAIN)
    anterior = (await loja.async_load() or {}).get("versao")
    if anterior != versao:
        await loja.async_save({"versao": versao})

    if anterior is None:
        await _notificar(hass, _msg(hass, "instalado", versao=versao))
    elif anterior != versao or mudou_blueprint or refs:
        # O reload das automações faz o blueprint gerar os painéis de novo, com o gerador desta versão
        await hass.services.async_call("automation", "reload", blocking=True)
        if anterior != versao:
            await _notificar(hass, _msg(hass, "atualizado", versao=versao))


async def _notificar(hass: HomeAssistant, mensagem: str) -> None:
    await hass.services.async_call("persistent_notification", "create", {
        "notification_id": DOMAIN, "title": "Guition Essential", "message": mensagem})
