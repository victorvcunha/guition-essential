"""Arquivos que a integração cuida: o blueprint, o arquivo do dispositivo e o ref: do pacote base.

Sem nada do Home Assistant, para poder ser testado fora dele. Tudo aqui é bloqueante (roda no executor).
"""
from __future__ import annotations

import base64
import os
import re
import secrets

REPO = "https://github.com/victorvcunha/guition-essential"
PASTA = os.path.dirname(os.path.abspath(__file__))
# O blueprint em português e em inglês (mesmos campos e valores; só os textos mudam)
BLUEPRINTS = {"pt": os.path.join(PASTA, "blueprints", "guition_essential.yaml"),
              "en": os.path.join(PASTA, "blueprints", "guition_essential_en.yaml")}
# Onde o blueprint fica no HA, dentro de blueprints/automation: o mesmo padrão do NSPanel Essential (pasta do autor,
# como no import pelo GitHub). ANTIGO é o caminho até a 2026.12.7, que migrar_blueprint troca nas automações.
CAMINHO_BLUEPRINT = "victorvcunha/guition_essential_blueprint.yaml"
CAMINHO_ANTIGO = "guition_essential/guition_essential.yaml"
# Comentário na linha do ref: dos arquivos de dispositivo que a integração mantém na versão dela
MARCA_REF = "# versão do Guition Essential (a integração atualiza)"
NOME_RE = re.compile(r"^[a-z0-9](?:[a-z0-9-]{0,30}[a-z0-9])?$")


def idioma_blueprint(idioma_ha: str | None) -> str:
    """O idioma do blueprint para o idioma do HA: português se o HA estiver em português; senão, inglês."""
    return "pt" if (idioma_ha or "").lower().startswith("pt") else "en"


def instalar_blueprint(destino: str, idioma_ha: str | None = None) -> bool:
    """Copia o blueprint da integração, no idioma do HA, para blueprints/automation/victorvcunha (sempre com o
    mesmo nome, para as automações continuarem apontando para ele). Devolve True se mudou."""
    with open(BLUEPRINTS[idioma_blueprint(idioma_ha)], encoding="utf-8") as f:
        novo = f.read()
    if os.path.exists(destino):
        with open(destino, encoding="utf-8") as f:
            if f.read() == novo:
                return False
    os.makedirs(os.path.dirname(destino), exist_ok=True)
    with open(destino, "w", encoding="utf-8", newline="\n") as f:
        f.write(novo)
    return True


def migrar_blueprint(pasta_config: str) -> bool:
    """Passa as automações do caminho antigo do blueprint para o novo (no automations.yaml, onde o editor do HA as
    grava) e apaga o arquivo antigo quando nada mais aponta para ele. Devolve True se o automations.yaml mudou."""
    automacoes = os.path.join(pasta_config, "automations.yaml")
    padrao = re.compile(r"(^[ \t]*path:[ \t]*[\"']?)" + re.escape(CAMINHO_ANTIGO) + r"([\"']?[ \t]*$)", re.M)
    mudou = False
    texto = ""
    if os.path.isfile(automacoes):
        with open(automacoes, encoding="utf-8") as f:
            texto = f.read()
        novo = padrao.sub(lambda m: m.group(1) + CAMINHO_BLUEPRINT + m.group(2), texto)
        if novo != texto:
            with open(automacoes, "w", encoding="utf-8", newline="\n") as f:
                f.write(novo)
            texto, mudou = novo, True
    antigo = os.path.join(pasta_config, "blueprints", "automation", *CAMINHO_ANTIGO.split("/"))
    if os.path.isfile(antigo) and CAMINHO_ANTIGO not in texto:
        os.remove(antigo)
        try:
            os.rmdir(os.path.dirname(antigo))   # só se a pasta ficou vazia
        except OSError:
            pass
    return mudou


def texto_dispositivo(nome: str, amigavel: str, versao: str, ha_url: str | None) -> str:
    """O arquivo do dispositivo no Device Builder: substituições e os dois pacotes."""
    chave = base64.b64encode(secrets.token_bytes(32)).decode()
    amigavel = (amigavel or nome).replace('"', "'")
    url = f'"{ha_url.rstrip("/")}"' if ha_url else "!secret ha_url"
    return f"""# Criado pela integração Guition Essential. O pacote base vem do GitHub, na versão de ref:, que a integração
# atualiza junto com ela. A interface (páginas e entidades) é gerada pelo blueprint em guition-essential/{nome}.yaml.
substitutions:
  name: {nome}
  friendly_name: "{amigavel}"
  api_key: "{chave}"   # chave da API e da OTA deste painel
  wifi_ssid: !secret wifi_ssid
  wifi_password: !secret wifi_password
  ha_url: {url}   # endereço do Home Assistant, para as capas dos álbuns

packages:
  base:
    url: {REPO}
    ref: v{versao}  {MARCA_REF}
    refresh: 1d
    files:
      - esphome/guition_essential.yaml
  interface: !include guition-essential/{nome}.yaml

# Personalizações: o que for escrito aqui se junta aos pacotes (e vale mais que eles)
"""


def criar_dispositivo(pasta_esphome: str, nome: str, amigavel: str, versao: str, ha_url: str | None) -> str:
    """Cria /config/esphome/<nome>.yaml se ainda não existe. Devolve "criado", "existe" ou "sem_interface" (o arquivo
    existe, mas não inclui a interface: é um painel de antes, que precisa do modelo de exemplos/dispositivo.yaml)."""
    caminho = os.path.join(pasta_esphome, f"{nome}.yaml")
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as f:
            return "existe" if f"guition-essential/{nome}.yaml" in f.read() else "sem_interface"
    os.makedirs(pasta_esphome, exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(texto_dispositivo(nome, amigavel, versao, ha_url))
    return "criado"


def atualizar_refs(pasta_esphome: str, versao: str) -> list[str]:
    """Troca o ref: do pacote base para a versão da integração nos arquivos de dispositivo marcados com MARCA_REF.
    Devolve os arquivos que mudaram."""
    if not os.path.isdir(pasta_esphome):
        return []
    padrao = re.compile(r"(^[ \t]*ref:[ \t]*)\S+([ \t]*" + re.escape(MARCA_REF) + r")", re.M)
    mudaram = []
    for nome in sorted(os.listdir(pasta_esphome)):
        caminho = os.path.join(pasta_esphome, nome)
        if not nome.endswith((".yaml", ".yml")) or not os.path.isfile(caminho):
            continue
        with open(caminho, encoding="utf-8") as f:
            texto = f.read()
        if REPO not in texto or MARCA_REF not in texto:
            continue
        novo = padrao.sub(lambda m: f"{m.group(1)}v{versao}{m.group(2)}", texto)
        if novo != texto:
            with open(caminho, "w", encoding="utf-8", newline="\n") as f:
                f.write(novo)
            mudaram.append(nome)
    return mudaram
