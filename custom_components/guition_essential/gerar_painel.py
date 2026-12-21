#!/usr/bin/env python3
"""Gera o YAML do painel do Quarto Principal (Guition 4848S040, 480x480) a partir da configuração do painel.

A configuração vem do blueprint do Home Assistant (blueprints/guition_essential.yaml) ou de um arquivo JSON no mesmo formato.

Uso:
  python3 gerar_painel.py                           lê config/quarto-principal.json e grava painel-quarto-principal.yaml
  python3 gerar_painel.py --config arquivo.json     lê outro arquivo
  python3 gerar_painel.py --config-b64 TEXTO        lê a configuração em base64 (é como o blueprint chama, pelo shell_command)
  python3 gerar_painel.py ... --saida arquivo.yaml  grava em outro lugar

Etapas 2 a 4 do plano (docs/plano-blueprint.md): 4 páginas de botões 4×3, o Resumo 3×3 com 9 cards livres e o
protetor de tela, com qualquer
domínio e qualquer ícone MDI (mdi_icones.json, ao lado deste arquivo). Limites que ainda existem: no máximo um
ar-condicionado e uma persiana, e pelo menos uma luz.
"""
import argparse
import base64
import json
import os
import re
import sys

PASTA = os.path.dirname(os.path.abspath(__file__))
# Raiz do repositório (o gerador fica em custom_components/guition_essential/): os padrões de --config, --saida e --base
REPO = os.path.normpath(os.path.join(PASTA, "..", ".."))
_args = argparse.ArgumentParser(description="Gera o YAML do Guition Essential")
_args.add_argument("--config", default=os.path.join(REPO, "config", "quarto-principal.json"))
_args.add_argument("--config-b64")
_args.add_argument("--saida", default=os.path.join(REPO, "painel-quarto-principal.yaml"),
                   help="arquivo da interface (a parte que depende das entidades)")
_args.add_argument("--base", help="grava também o pacote base (hardware, rede, fontes); padrão: no repositório, "
                                  "esphome/guition_essential.yaml, e no Home Assistant (--config-b64), nada")
ARGS = _args.parse_args()


def erro(msg):
    """Erro de configuração: mensagem clara, sem traceback (aparece na notificação do HA)."""
    print(f"Erro na configuração do painel: {msg}", file=sys.stderr)
    sys.exit(2)


if ARGS.config_b64:
    try:
        CONFIG = json.loads(base64.b64decode(ARGS.config_b64).decode("utf-8"))
    except ValueError as e:
        erro(f"base64 ou JSON inválido ({e})")
else:
    with open(ARGS.config, encoding="utf-8") as f:
        CONFIG = json.load(f)
if CONFIG.get("versao") != 1:
    erro(f"versão {CONFIG.get('versao')!r} da configuração; este gerador entende a versão 1")

with open(os.path.join(PASTA, "mdi_icones.json"), encoding="utf-8") as f:
    MDI = json.load(f)  # nome do ícone -> código (extraído da fonte materialdesignicons-webfont.ttf)
# Ícones que já têm nome no YAML (substituições ic_*), pelo código: evita repetir o glifo na fonte
ICONES_FIXOS = {"F0769": "ic_teto", "F0335": "ic_lampada", "F06B5": "ic_abajur", "F12BA": "ic_fita",
                "F0425": "ic_desligar", "F0156": "ic_fechar", "F0502": "ic_tv", "F04C3": "ic_caixa",
                "F0D38": "ic_grupo", "F001B": "ic_ar", "F111C": "ic_persiana", "F057E": "ic_vol",
                "F075D": "ic_vol_mais", "F075E": "ic_vol_menos", "F0415": "ic_mais", "F0374": "ic_menos",
                "F006A": "ic_auto", "F0717": "ic_frio", "F058E": "ic_seco", "F0210": "ic_vent", "F0238": "ic_quente",
                "F0143": "ic_subir", "F04DB": "ic_parar", "F0140": "ic_descer", "F1253": "ic_luzes",
                "F11DB": "ic_janela", "F0F90": "ic_armario", "F075A": "ic_midia", "F0493": "ic_config",
                "F051B": "ic_tempo", "F00DF": "ic_brilho"}
# Ícone padrão por domínio (e por device_class), quando o botão não escolhe um
ICONE_DOMINIO = {"light": "lightbulb", "switch": "toggle-switch-variant", "input_boolean": "toggle-switch-variant",
                 "fan": "fan", "cover": "window-shutter", "climate": "air-conditioner", "media_player": "speaker",
                 "scene": "palette", "script": "script-text", "automation": "robot", "button": "gesture-tap-button",
                 "input_button": "gesture-tap-button", "lock": "lock", "vacuum": "robot-vacuum",
                 "humidifier": "air-humidifier", "water_heater": "water-boiler", "alarm_control_panel": "shield-home",
                 "binary_sensor": "checkbox-blank-circle-outline", "sensor": "gauge", "siren": "alarm-light"}
ICONE_CLASSE = {("media_player", "tv"): "television", ("binary_sensor", "door"): "door",
                ("binary_sensor", "window"): "window-closed-variant", ("binary_sensor", "motion"): "motion-sensor",
                ("binary_sensor", "occupancy"): "motion-sensor", ("binary_sensor", "presence"): "motion-sensor",
                ("sensor", "temperature"): "thermometer", ("sensor", "humidity"): "water-percent",
                ("sensor", "power"): "flash", ("sensor", "energy"): "flash"}
ICONES_NOVOS = {}  # código -> substituição icm_*, para os ícones que o YAML ainda não tinha
# Modos do ar que o painel sabe mostrar, na ordem dos botões: modo, ícone, nome
AR_MODOS_CONHECIDOS = [("auto", "ic_auto", "Auto"), ("cool", "ic_frio", "Frio"), ("dry", "ic_seco", "Seco"),
                       ("fan_only", "ic_vent", "Ventilar"), ("heat", "ic_quente", "Quente")]
AR_FANS_CONHECIDOS = [("auto", "Auto"), ("min", "Mín"), ("low", "Baixo"), ("medium", "Médio"), ("high", "Alto"),
                      ("max", "Máx")]
AR_SWING_CONHECIDOS = [("off", "Parado"), ("vertical", "Vertical"), ("horizontal", "Horizontal"), ("both", "Ambos")]
# Recursos de media_player (supported_features)
MP_VOLUME_SET, MP_PREVIOUS, MP_NEXT, MP_VOLUME_STEP = 4, 16, 32, 1024
CORES_HA = {"hs", "xy", "rgb", "rgbw", "rgbww"}
# Ação do toque simples nos botões "simples" (nem luz, nem mídia, ar ou persiana); "" = só mostra o estado
ACAO_SIMPLES = {"switch": "homeassistant.toggle", "input_boolean": "homeassistant.toggle", "fan": "homeassistant.toggle",
                "automation": "homeassistant.toggle", "humidifier": "homeassistant.toggle",
                "siren": "homeassistant.toggle", "scene": "scene.turn_on", "script": "script.turn_on",
                "button": "button.press", "input_button": "input_button.press", "lock": "@lock", "vacuum": "@vacuum"}
# O que cada toque faz
NADA, ALTERNAR, DETALHES, PERSONALIZADA = 0, 1, 2, 3
TOQUE = (CONFIG.get("avancadas") or {}).get("toque") or "detalhes"
if TOQUE not in ("detalhes", "alternar"):
    erro(f"toque {TOQUE!r}: use \"detalhes\" ou \"alternar\"")


def icone(slot):
    """A substituição (ic_* ou icm_*) do ícone do botão."""
    nome = (slot.get("icone") or "").removeprefix("mdi:")
    if not nome:
        dc = slot["atributos"].get("device_class")
        nome = ICONE_CLASSE.get((slot["dominio"], dc)) or ICONE_DOMINIO.get(slot["dominio"], "help-circle-outline")
    if nome not in MDI:
        erro(f"{slot['entidade']}: o ícone mdi:{nome} não existe (confira em https://pictogrammers.com/library/mdi/)")
    cp = MDI[nome]
    if cp in ICONES_FIXOS:
        return ICONES_FIXOS[cp]
    return ICONES_NOVOS.setdefault(cp, f"icm_{cp.lower()}")


if len(CONFIG.get("paginas") or []) != 4 or any(len(p) != 12 for p in CONFIG["paginas"]):
    erro("são 4 páginas de 12 botões")
BOTOES = []  # todos os botões configurados, na ordem das páginas
for _pag, _slots in enumerate(CONFIG["paginas"]):
    for _pos, _slot in enumerate(_slots):
        if not _slot or not _slot.get("entidade"):
            continue
        b = dict(_slot)
        b["pagina"], b["pos"] = _pag, _pos
        b.setdefault("chave", f"p{_pag + 1}_{_pos + 1}")
        b["botao"] = f"p{_pag + 1}_b{_pos + 1}"  # nome do botão no blueprint e no evento da ação personalizada
        b["atributos"] = b.get("atributos") or {}
        if not re.fullmatch(r"[a-z][a-z0-9_]*", b["chave"]):
            erro(f"chave {b['chave']!r} inválida")
        if not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", b["entidade"]):
            erro(f"entidade {b['entidade']!r} inválida")
        b["dominio"] = b["entidade"].split(".")[0]
        b["nome"] = (b.get("nome") or b["entidade"].split(".")[1]).replace('"', "'")
        b["area"] = (b.get("area") or "").replace('"', "'")
        b["acao"] = bool(b.get("acao"))
        b["ic"] = icone(b)
        BOTOES.append(b)
if not BOTOES:
    erro("nenhum botão configurado")
for _d in ("climate", "cover"):
    if sum(b["dominio"] == _d for b in BOTOES) > 1:
        erro(f"por enquanto o painel aceita só um {_d}")


def modelo_luz(s):
    modos = set(s["atributos"].get("supported_color_modes") or ["onoff"])
    tem_ct = "color_temp" in modos
    return (s["chave"], s["entidade"], s["nome"], s["area"], s["ic"], modos != {"onoff"}, tem_ct,
            bool(modos & CORES_HA), int(s["atributos"].get("min_color_temp_kelvin") or 0) if tem_ct else 0,
            int(s["atributos"].get("max_color_temp_kelvin") or 0) if tem_ct else 0)


def modelo_media(s):
    sf = int(s["atributos"].get("supported_features") or 0)
    return (s["chave"], s["entidade"], s["nome"], s["area"], s["ic"],
            bool(sf & MP_VOLUME_SET), bool(sf & MP_VOLUME_STEP), bool(sf & (MP_PREVIOUS | MP_NEXT)))


_luzes = [b for b in BOTOES if b["dominio"] == "light"]
_mps = [b for b in BOTOES if b["dominio"] == "media_player"]
_ars = [b for b in BOTOES if b["dominio"] == "climate"]
_pes = [b for b in BOTOES if b["dominio"] == "cover"]
TEM_MEDIA, TEM_AR, TEM_PE = bool(_mps), bool(_ars), bool(_pes)

# chave, entity_id, nome, ambiente, ícone, brilho, temperatura, cor, kmin, kmax
LUZES = [modelo_luz(b) for b in _luzes]
# chave, entity_id, nome, ambiente, ícone, volume por barra (volume_set), volume por +/- , anterior/próxima
MEDIA = [modelo_media(b) for b in _mps]
# Sem ar ou sem persiana, os valores abaixo só preenchem o código que é removido no fim (marcas @@AR e @@PE)
_ar = _ars[0] if TEM_AR else {"chave": "ar", "entidade": "climate.ausente", "nome": "Ar", "area": "", "ic": "ic_ar",
                              "atributos": {}}
_ar_attr = _ar["atributos"]
AR = (_ar["chave"], _ar["entidade"], _ar["nome"], _ar["area"], _ar["ic"],
      int(float(_ar_attr.get("min_temp") or 16)), int(float(_ar_attr.get("max_temp") or 30)))
AR_MODOS = [m for m in AR_MODOS_CONHECIDOS if m[0] in (_ar_attr.get("hvac_modes") or [m[0] for m in AR_MODOS_CONHECIDOS])]
AR_FANS = [f for f in AR_FANS_CONHECIDOS if f[0] in (_ar_attr.get("fan_modes") or [])] or AR_FANS_CONHECIDOS[:1]
AR_SWING = [w for w in AR_SWING_CONHECIDOS if w[0] in (_ar_attr.get("swing_modes") or [])] or AR_SWING_CONHECIDOS[:1]
_pe = _pes[0] if TEM_PE else {"chave": "persiana", "entidade": "cover.ausente", "nome": "Persiana", "area": "",
                              "ic": "ic_persiana"}
PERSIANA = (_pe["chave"], _pe["entidade"], _pe["nome"], _pe["area"], _pe["ic"])
PE_PRESETS = [0, 25, 50, 75, 100]
# Botões que não são luz, mídia, ar ou persiana: mostram o estado e, quando o domínio permite, alternam
SIMPLES = [b for b in BOTOES if b["dominio"] not in ("light", "media_player", "climate", "cover")]

# Tipo, índice e o que cada toque faz, para cada botão
_dispositivos = _mps + _ars + _pes  # mesma ordem de D_KEYS
for b in BOTOES:
    if b["dominio"] == "light":
        b["tipo"], b["idx"] = "luz", _luzes.index(b)
        l = LUZES[b["idx"]]
        tem_det, pode_alternar = bool(l[5] or l[6] or l[7]), True
    elif b in _dispositivos:
        b["tipo"], b["idx"] = "disp", _dispositivos.index(b)
        tem_det, pode_alternar = True, True
    else:
        b["tipo"], b["idx"] = "simples", SIMPLES.index(b)
        tem_det, pode_alternar = False, bool(ACAO_SIMPLES.get(b["dominio"]))
    if b["acao"]:
        b["t1"], b["t2"] = PERSONALIZADA, (DETALHES if tem_det else NADA)
    elif tem_det and pode_alternar:
        b["t1"], b["t2"] = (DETALHES, ALTERNAR) if TOQUE == "detalhes" else (ALTERNAR, DETALHES)
    else:
        b["t1"], b["t2"] = (ALTERNAR if pode_alternar else NADA), NADA

# Páginas de botões com pelo menos um botão (as vazias ficam fora da navegação)
PAGS = sorted({b["pagina"] for b in BOTOES})

# Resumo (deslize de cima para baixo): 9 cards livres, em grade 3×3
INFO_TITULO = (CONFIG.get("titulo") or "Resumo").replace('"', "'")
_resumo = CONFIG.get("resumo") or []
if len(_resumo) != 9:
    erro("o Resumo tem 9 cards")
# Condições do tempo (entidade weather): ícone e texto
TEMPO_CONDICOES = [("clear-night", "weather-night", "Noite limpa"), ("cloudy", "weather-cloudy", "Nublado"),
                   ("exceptional", "alert-circle-outline", "Excepcional"), ("fog", "weather-fog", "Neblina"),
                   ("hail", "weather-hail", "Granizo"), ("lightning", "weather-lightning", "Raios"),
                   ("lightning-rainy", "weather-lightning-rainy", "Tempestade"),
                   ("partlycloudy", "weather-partly-cloudy", "Parc. nublado"), ("pouring", "weather-pouring", "Chuva forte"),
                   ("rainy", "weather-rainy", "Chuva"), ("snowy", "weather-snowy", "Neve"),
                   ("snowy-rainy", "weather-snowy-rainy", "Neve e chuva"), ("sunny", "weather-sunny", "Ensolarado"),
                   ("windy", "weather-windy", "Ventania"), ("windy-variant", "weather-windy-variant", "Vento e nuvens")]
# Atributo numérico que completa o estado no card do Resumo
RESUMO_NUMERO = {"weather": "temperature", "climate": "temperature", "cover": "current_position", "light": "brightness"}
ACAO_RESUMO = {**ACAO_SIMPLES, "light": "light.toggle", "cover": "cover.toggle", "climate": "climate.toggle",
               "media_player": "media_player.toggle"}
RESUMO = []
for _n, _card in enumerate(_resumo):
    if not _card or not _card.get("entidade"):
        continue
    c = dict(_card)
    c["n"], c["chave"], c["botao"] = _n, f"r{_n + 1}", f"r{_n + 1}"
    c["atributos"] = c.get("atributos") or {}
    if not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", c["entidade"]):
        erro(f"entidade {c['entidade']!r} inválida")
    c["dominio"] = c["entidade"].split(".")[0]
    c["nome"] = (c.get("nome") or c["entidade"].split(".")[1]).replace('"', "'")
    c["acao"] = bool(c.get("acao"))
    if c["dominio"] == "weather" and not c.get("icone"):
        c["icone"] = "mdi:weather-partly-cloudy"
    c["ic"] = icone(c)
    c["numero"] = RESUMO_NUMERO.get(c["dominio"])
    c["unidade"] = str(c["atributos"].get("temperature_unit") if c["dominio"] == "weather"
                       else c["atributos"].get("unit_of_measurement") or "")
    RESUMO.append(c)
TEM_TEMPO = any(c["dominio"] == "weather" for c in RESUMO)
if TEM_TEMPO:  # os ícones do tempo mudam com a condição: todos entram na fonte
    TEMPO_ICONES = [icone({"icone": ic, "entidade": "weather.x", "dominio": "weather", "atributos": {}})
                    for _, ic, _ in TEMPO_CONDICOES]

# Protetor de tela: relógio, data, temperatura (opcional) e até 4 linhas de sensores
_prot = CONFIG.get("protetor") or {}


def _cor(v, padrao):
    if isinstance(v, (list, tuple)) and len(v) == 3:
        return "%02X%02X%02X" % tuple(int(x) for x in v)
    v = str(v or "").strip().lstrip("#").upper()
    if not v:
        return padrao
    if not re.fullmatch(r"[0-9A-F]{6}", v):
        erro(f"cor {v!r} inválida (use #RRGGBB)")
    return v


def _entidade(e, onde):
    if not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", e or ""):
        erro(f"{onde}: entidade {e!r} inválida")
    return e


PT_COR_RELOGIO = _cor(_prot.get("cor_relogio"), "8E9BB3")
PT_COR_FUNDO = _cor(_prot.get("cor_fundo"), "000000")
_pt_temp = _prot.get("temperatura") or None
if isinstance(_pt_temp, dict):
    _pt_temp = _pt_temp.get("entidade") and _pt_temp
elif _pt_temp:
    _pt_temp = {"entidade": _pt_temp}
PT_TEMP = None
if _pt_temp:
    PT_TEMP = {"entidade": _entidade(_pt_temp["entidade"], "protetor de tela, temperatura"),
               "unidade": str((_pt_temp.get("atributos") or {}).get("unit_of_measurement") or "°C")
               .replace("%", "%%").replace('"', "")}
    PT_TEMP["ic"] = icone({"icone": "mdi:thermometer", "entidade": PT_TEMP["entidade"], "dominio": "sensor",
                           "atributos": {}})
_linhas = _prot.get("linhas") or []
if len(_linhas) > 4:
    erro("o protetor de tela tem até 4 linhas")
PT_LINHAS = []
for _n, _l in enumerate(_linhas):
    if not _l or not _l.get("entidade"):
        continue   # linha vazia: as de baixo sobem
    l = dict(_l)
    l["entidade"] = _entidade(l["entidade"], f"protetor de tela, linha {_n + 1}")
    l["atributos"] = l.get("atributos") or {}
    l["dominio"] = l["entidade"].split(".")[0]
    l["nome"] = (l.get("nome") or l["entidade"].split(".")[1]).replace('"', "'")
    l["numero"] = RESUMO_NUMERO.get(l["dominio"])
    l["unidade"] = str(l["atributos"].get("temperature_unit") if l["dominio"] == "weather"
                       else l["atributos"].get("unit_of_measurement") or "")
    l["chave"] = f"l{len(PT_LINHAS)}"
    PT_LINHAS.append(l)
# Sensores de acordar: ligados, acordam o painel e não o deixam esmaecer nem dormir
PT_ACORDAR = [_entidade(e, "sensores de acordar") for e in (_prot.get("acordar") or [])]
if isinstance(_prot.get("acordar"), str):
    PT_ACORDAR = [_entidade(_prot["acordar"], "sensores de acordar")]
ACORDADO = " || ".join(f"id(bs_acordar_{n}).state" for n in range(len(PT_ACORDAR))) or "false"

# Bloco do protetor: posições dos itens (y relativo) e altura total
PT_Y_DATA = 138
_y = PT_Y_DATA + 40
PT_Y_TEMP = _y if PT_TEMP else None
if PT_TEMP:
    _y += 52
PT_Y_LINHAS = []
for _ in PT_LINHAS:
    PT_Y_LINHAS.append(_y)
    _y += 42
PT_ALTURA = _y
# Anti-marca: 6 posições na vertical, descendo e voltando (uma por minuto)
_ymin, _ymax = 12, max(12, 480 - PT_ALTURA - 12)
_pos = [round(_ymin + (_ymax - _ymin) * k / 5) for k in range(6)]
PT_POSICOES = _pos + _pos[-2:0:-1]

# Endereço do Home Assistant (vem do secrets.yaml do ESPHome, chave ha_url)
HA_URL = "${ha_url}"
# Versão do firmware (entidade "Version - Firmware" no HA)
VERSAO = "2026.12.2"
# Nomes das páginas na entidade "Current Page" do HA (dormindo, publica "screensaver", como no NSPanel)
PAGINAS = {**{f"pagina_b{p + 1}": f"buttonpage{p + 1:02d}" for p in PAGS}, "pagina_info": "resumo",
           "pagina_detalhe": "luz", "pagina_media": "midia", "pagina_ar": "ar",
           "pagina_persiana": "persiana", "pagina_config": "configuracoes", "pagina_protetor": "screensaver"}
for _pid, _tem in (("pagina_media", TEM_MEDIA), ("pagina_ar", TEM_AR), ("pagina_persiana", TEM_PE)):
    if not _tem:
        del PAGINAS[_pid]
# Página principal: para onde o "Timeout Page" volta
PAGINA_PRINCIPAL = f"buttonpage{PAGS[0] + 1:02d}"
# Opções da entidade "Wake-up page" (página mostrada ao acordar); a 1ª é o padrão
PAGINAS_ACORDAR = [f"buttonpage{p + 1:02d}" for p in PAGS] + ["resumo"]
assert PAGINA_PRINCIPAL in PAGINAS_ACORDAR
# Opções do tempo para apagar a tela (segundos, texto); 0 = nunca
TEMPOS = [(15, "15 s"), (30, "30 s"), (60, "1 min"), (120, "2 min"), (300, "5 min"), (600, "10 min"), (1800, "30 min"), (0, "Nunca")]

COLUNAS = 4
LINHAS = 3
N = len(LUZES)
if N == 0:
    erro("por enquanto o painel precisa de pelo menos uma luz")
# Trechos marcados com @@X< ... @@X> saem do YAML quando o painel não tem X (veja o fim do arquivo)
MARCAS = {"MEDIA": TEM_MEDIA, "AR": TEM_AR, "PE": TEM_PE, "DISP": TEM_MEDIA or TEM_AR or TEM_PE}

# Atalhos de cor (modo Cor) e de temperatura (modo Branco): valor enviado, cor da bolinha
PRESET_COR = [(0xFF3B30,), (0xFF9500,), (0xFFD60A,), (0x34C759,), (0x0A84FF,), (0xBF5AF2,)]
PRESET_K = [(2200, 0xFF9A3C), (2700, 0xFFB46B), (3000, 0xFFC687), (4000, 0xFFE4C4), (5000, 0xFFF2E6), (6500, 0xDDE8FF)]


def b(v):
    return "true" if v else "false"


def carr(vals):
    return "{" + ", ".join(str(v) for v in vals) + "}"


def sarr(vals):
    return "{" + ", ".join('"' + v + '"' for v in vals) + "}"


def ind(text, n):
    pad = " " * n
    return "\n".join(pad + line if line.strip() else "" for line in text.splitlines())


K = [l[0] for l in LUZES]
ENT = sarr([l[1] for l in LUZES])


def ent_lambda(expr):
    return "!lambda 'static const char *const p_ent[] = " + ENT + "; return std::string(p_ent[" + expr + "]);'"


# Tabelas C++ usadas pelos lambdas
TABELAS = "\n".join([
    "static const char *const p_nome[] = " + sarr([l[2] for l in LUZES]) + ";",
    "static const char *const p_amb[] = " + sarr([l[3] for l in LUZES]) + ";",
    "static const bool p_tem_br[] = " + carr([b(l[5]) for l in LUZES]) + ";",
    "static const bool p_tem_ct[] = " + carr([b(l[6]) for l in LUZES]) + ";",
    "static const bool p_tem_cor[] = " + carr([b(l[7]) for l in LUZES]) + ";",
    "static const int p_kmin[] = " + carr([l[8] or 2000 for l in LUZES]) + ";",
    "static const int p_kmax[] = " + carr([l[9] or 6500 for l in LUZES]) + ";",
    "binary_sensor::BinarySensor *p_lig[] = " + carr([f"id(ha_{k})" for k in K]) + ";",
    "sensor::Sensor *p_br[] = " + carr([f"id(br_{l[0]})" if l[5] else "nullptr" for l in LUZES]) + ";",
    "sensor::Sensor *p_ks[] = " + carr([f"id(k_{l[0]})" if l[6] else "nullptr" for l in LUZES]) + ";",
    "text_sensor::TextSensor *p_rgb[] = " + carr([f"id(rgb_{l[0]})" if l[7] else "nullptr" for l in LUZES]) + ";",
    "text_sensor::TextSensor *p_modo[] = " + carr([f"id(modo_{l[0]})" if l[7] else "nullptr" for l in LUZES]) + ";",
    "if (idx < 0 || idx >= " + str(N) + ") return;",
])

ATUALIZAR_CARD = TABELAS + "\n" + "\n".join([
    "lv_obj_t *p_btn[] = " + carr([f"id(btn_{k})" for k in K]) + ";",
    "lv_obj_t *p_arc[] = " + carr([f"id(arc_{k})" for k in K]) + ";",
    "lv_obj_t *p_val[] = " + carr([f"id(val_{k})" for k in K]) + ";",
]) + """
bool ligada = p_lig[idx]->state;
int pct = ligada ? 100 : 0;
if (ligada && p_br[idx] != nullptr && !std::isnan(p_br[idx]->state)) {
  pct = (int) lroundf(p_br[idx]->state * 100.0f / 255.0f);
  if (pct < 1) pct = 1;
}
lv_arc_set_value(p_arc[idx], pct);
if (!ligada) lv_label_set_text(p_val[idx], "OFF");
else if (p_tem_br[idx]) lv_label_set_text_fmt(p_val[idx], "%d%%", pct);
else lv_label_set_text(p_val[idx], "ON");
lv_obj_set_state(p_btn[idx], LV_STATE_CHECKED, ligada);
if (id(luz_sel) == idx) id(sincronizar).execute(idx);"""

ABRIR = TABELAS + """
id(luz_sel) = idx;
static const char *const p_ent[] = """ + ENT + """;
id(entidade_detalhe).publish_state(p_ent[idx]);"""

PRESET_K_VAL = carr([str(k) for k, _ in PRESET_K])
PRESET_K_HEX = carr([f"0x{c:06X}" for _, c in PRESET_K])

SINC = TABELAS + """
bool ligada = p_lig[idx]->state;

// Cabeçalho: nome + ambiente · estado · brilho · temperatura
lv_label_set_text(id(det_titulo), p_nome[idx]);
int pct = -1;
if (ligada && p_br[idx] != nullptr && !std::isnan(p_br[idx]->state)) {
  pct = (int) lroundf(p_br[idx]->state * 100.0f / 255.0f);
  if (pct < 1) pct = 1;
}
int k = -1;
if (ligada && p_tem_ct[idx] && p_ks[idx] != nullptr && !std::isnan(p_ks[idx]->state)) {
  bool em_cor = false;
  if (p_modo[idx] != nullptr) {
    const std::string &m = p_modo[idx]->state;
    em_cor = (m == "xy" || m == "hs" || m == "rgb" || m == "rgbw" || m == "rgbww");
  }
  if (!em_cor) k = (int) p_ks[idx]->state;
}
char sub[64];
if (!ligada) snprintf(sub, sizeof(sub), "%s  ·  Desligada", p_amb[idx]);
else if (pct >= 0 && k > 0) snprintf(sub, sizeof(sub), "%s  ·  %d%%  ·  %d K", p_amb[idx], pct, k);
else if (pct >= 0) snprintf(sub, sizeof(sub), "%s  ·  Ligada  ·  %d%%", p_amb[idx], pct);
else snprintf(sub, sizeof(sub), "%s  ·  Ligada", p_amb[idx]);
lv_label_set_text(id(det_sub), sub);

// Botão liga/desliga (no cabeçalho)
lv_obj_set_state(id(det_power), LV_STATE_CHECKED, ligada);
lv_label_set_text(id(det_power_txt), ligada ? "Desligar" : "Ligar");

// Brilho (coluna da direita)
lv_obj_set_hidden(id(det_bloco_brilho), !p_tem_br[idx]);
if (pct >= 0) {
  lv_slider_set_value(id(det_brilho), pct, LV_ANIM_OFF);
  lv_label_set_text_fmt(id(det_brilho_txt), "%d%%", pct);
} else if (!ligada) {
  lv_label_set_text(id(det_brilho_txt), "--");
}

// Roda de cor só nas luzes com cor; nas outras o brilho fica centralizado
lv_obj_set_hidden(id(det_esquerda), !p_tem_cor[idx]);
lv_obj_set_x(id(det_bloco_brilho), p_tem_cor[idx] ? 340 : 176);

// Temperaturas predefinidas (bolinhas): destaca a mais próxima da atual
lv_obj_set_hidden(id(det_dots), !p_tem_ct[idx]);
static const int p_pre_k[] = """ + PRESET_K_VAL + """;
lv_obj_t *p_dot[] = """ + carr([f"id(dot_{n})" for n in range(6)]) + """;
int sel = -1, melhor = 1000000;
if (k > 0) {
  for (int n = 0; n < 6; n++) {
    int alvo = p_pre_k[n];
    if (alvo < p_kmin[idx]) alvo = p_kmin[idx];
    if (alvo > p_kmax[idx]) alvo = p_kmax[idx];
    int d = abs(k - alvo);
    if (d < melhor) { melhor = d; sel = n; }
  }
  if (melhor > 250) sel = -1;   // longe de todas: nenhuma destacada
}
for (int n = 0; n < 6; n++) lv_obj_set_state(p_dot[n], LV_STATE_CHECKED, n == sel);

// Cor atual na roda
if (p_tem_cor[idx] && p_rgb[idx] != nullptr) {
  int r, g, b;
  const char *s = p_rgb[idx]->state.c_str();
  while (*s && (*s == '(' || *s == '[' || *s == ' ')) s++;
  if (sscanf(s, "%d, %d, %d", &r, &g, &b) == 3) {
    id(sinc_ms) = millis();
    id(det_cor)->set_color(lv_color_make(r, g, b));
  }
}"""

PRESET = """static const int p_kmin[] = """ + carr([l[8] or 2000 for l in LUZES]) + """;
static const int p_kmax[] = """ + carr([l[9] or 6500 for l in LUZES]) + """;
static const int p_pre_k[] = """ + PRESET_K_VAL + """;
int i = id(luz_sel);
if (i < 0 || n < 0 || n > 5) return;
int k = p_pre_k[n];
if (k < p_kmin[i]) k = p_kmin[i];
if (k > p_kmax[i]) k = p_kmax[i];
id(k_preset) = k;
id(enviar_temp).execute();"""


# ------------------------------------------------------------------ segunda tela (dispositivos)
NM = len(MEDIA)
D_AR = NM if TEM_AR else -100                  # índice do ar (-100: não há)
D_PE = NM + int(TEM_AR) if TEM_PE else -100    # índice da persiana
ND = NM + int(TEM_AR) + int(TEM_PE)
D_KEYS = [m[0] for m in MEDIA] + ([AR[0]] if TEM_AR else []) + ([PERSIANA[0]] if TEM_PE else [])
D_ENT = [m[1] for m in MEDIA] + ([AR[1]] if TEM_AR else []) + ([PERSIANA[1]] if TEM_PE else [])
D_ENT_ARR = sarr(D_ENT)


def dent_lambda(expr):
    return "!lambda 'static const char *const p_dent[] = " + D_ENT_ARR + "; return std::string(p_dent[" + expr + "]);'"


M_ENT_ARR = sarr([m[1] for m in MEDIA])


def ment_lambda():
    return "!lambda 'static const char *const p_ment[] = " + M_ENT_ARR + "; int i = id(disp_sel); if (i < 0 || i >= " + str(NM) + ") i = 0; return std::string(p_ment[i]);'"


TAB_MEDIA = "\n".join(["@@MEDIA<",
    "static const char *const p_mnome[] = " + sarr([m[2] for m in MEDIA]) + ";",
    "static const char *const p_mamb[] = " + sarr([m[3] for m in MEDIA]) + ";",
    "static const bool p_mvol[] = " + carr([b(m[5]) for m in MEDIA]) + ";",
    "static const bool p_mpasso[] = " + carr([b(m[6]) for m in MEDIA]) + ";",
    "static const bool p_mprox[] = " + carr([b(m[7]) for m in MEDIA]) + ";",
    "text_sensor::TextSensor *p_mst[] = " + carr([f"id(ms_{m[0]})" for m in MEDIA]) + ";",
    "text_sensor::TextSensor *p_mtit[] = " + carr([f"id(mt_{m[0]})" for m in MEDIA]) + ";",
    "text_sensor::TextSensor *p_mart[] = " + carr([f"id(ma_{m[0]})" for m in MEDIA]) + ";",
    "sensor::Sensor *p_mv[] = " + carr([f"id(mv_{m[0]})" if m[5] else "nullptr" for m in MEDIA]) + ";",
    "text_sensor::TextSensor *p_mpic[] = " + carr([f"id(mp_{m[0]})" for m in MEDIA]) + ";",
    "sensor::Sensor *p_mf[] = " + carr([f"id(mf_{m[0]})" for m in MEDIA]) + ";",
    "@@MEDIA>",
])

FUNC_LIGADO = """auto p_ligado = [](const std::string &e) {
  return !(e.empty() || e == "off" || e == "unavailable" || e == "unknown" || e == "standby");
};"""

ATUALIZAR_DISP = TAB_MEDIA + "\n" + FUNC_LIGADO + "\n" + "\n".join([
    "lv_obj_t *p_dbtn[] = " + carr([f"id(btn_d_{k})" for k in D_KEYS]) + ";",
    "lv_obj_t *p_darc[] = " + carr([f"id(arc_d_{k})" for k in D_KEYS]) + ";",
    "lv_obj_t *p_dval[] = " + carr([f"id(val_d_{k})" for k in D_KEYS]) + ";",
    "if (d < 0 || d >= " + str(ND) + ") return;",
]) + """
bool lig = false;
int pct = 0;
char txt[24] = "OFF";
if (false) {
@@MEDIA<
} else if (d < """ + str(NM) + """) {
  const std::string &e = p_mst[d]->state;
  lig = p_ligado(e);
  if (lig) {
    pct = 100;
    if (p_mv[d] != nullptr && !std::isnan(p_mv[d]->state)) pct = (int) lroundf(p_mv[d]->state * 100.0f);
    snprintf(txt, sizeof(txt), "%s", e == "playing" ? "Tocando" : (e == "paused" ? "Pausado" : "Ligada"));
  }
@@MEDIA>
@@AR<
} else if (d == """ + str(D_AR) + """) {
  const std::string &e = id(cl_estado)->state;
  lig = p_ligado(e);
  float t = id(cl_temp)->state;
  if (lig && !std::isnan(t)) {
    pct = (int) lroundf((t - """ + str(AR[5]) + """) * 100.0f / """ + str(AR[6] - AR[5]) + """);
    snprintf(txt, sizeof(txt), "%d°", (int) lroundf(t));
  } else if (lig) {
    snprintf(txt, sizeof(txt), "ON");
  }
@@AR>
@@PE<
} else if (d == """ + str(D_PE) + """) {
  const std::string &e = id(cv_estado)->state;
  float p = id(cv_pos)->state;
  int pos = std::isnan(p) ? (e == "open" ? 100 : 0) : (int) lroundf(p);
  lig = pos > 0 || e == "opening";
  pct = pos;
  if (e == "opening") snprintf(txt, sizeof(txt), "Abrindo");
  else if (e == "closing") snprintf(txt, sizeof(txt), "Fechando");
  else if (pos <= 0) snprintf(txt, sizeof(txt), "Fechada");
  else if (pos >= 100) snprintf(txt, sizeof(txt), "Aberta");
  else snprintf(txt, sizeof(txt), "%d%%", pos);
@@PE>
}
if (pct < 0) pct = 0;
if (pct > 100) pct = 100;
lv_arc_set_value(p_darc[d], pct);
lv_label_set_text(p_dval[d], txt);
lv_obj_set_state(p_dbtn[d], LV_STATE_CHECKED, lig);
if (id(disp_sel) == d) id(sinc_disp).execute(d);"""

MODOS_TXT = carr(['"' + m[0] + '"' for m in AR_MODOS])
MODOS_NOME = carr(['"' + m[2] + '"' for m in AR_MODOS])
FANS_TXT = carr(['"' + f[0] + '"' for f in AR_FANS])

SINC_DISP = TAB_MEDIA + "\n" + FUNC_LIGADO + """
if (d < 0 || d >= """ + str(ND) + """) return;
if (false) {
@@MEDIA<
} else if (d < """ + str(NM) + """) {
  // ---- media player
  const std::string &e = p_mst[d]->state;
  bool lig = p_ligado(e);
  lv_label_set_text(id(m_titulo), p_mnome[d]);
  const char *est = !lig ? "Desligada" : (e == "playing" ? "Tocando" : (e == "paused" ? "Pausado" : "Ligada"));
  lv_label_set_text_fmt(id(m_sub), "%s  ·  %s", p_mamb[d], est);
  lv_obj_set_state(id(m_power), LV_STATE_CHECKED, lig);
  lv_label_set_text(id(m_power_txt), lig ? "Desligar" : "Ligar");
  const std::string &tit = p_mtit[d]->state;
  const std::string &art = p_mart[d]->state;
  bool tem_tit = lig && !tit.empty() && tit != "unknown" && tit != "None";
  lv_label_set_text(id(m_musica), tem_tit ? tit.c_str() : (lig ? "Nada tocando" : "Desligada"));
  bool tem_art = tem_tit && !art.empty() && art != "unknown" && art != "None";
  lv_label_set_text(id(m_artista), tem_art ? art.c_str() : "");
  lv_label_set_text(id(m_play_ic), e == "playing" ? "\\U000F03E4" : "\\U000F040A");
  // Anterior / próxima / parar: ficam apagados quando o aparelho não aceita no momento
  int f = std::isnan(p_mf[d]->state) ? 0 : (int) p_mf[d]->state;
  lv_obj_set_state(id(m_ant), LV_STATE_DISABLED, !(lig && (f & 16)));
  lv_obj_set_state(id(m_prox), LV_STATE_DISABLED, !(lig && (f & 32)));
  lv_obj_set_state(id(m_stop), LV_STATE_DISABLED, !(lig && (f & 4096)));
  lv_obj_set_hidden(id(m_bloco_vol), !p_mvol[d]);
  lv_obj_set_hidden(id(m_bloco_passo), !p_mpasso[d]);
  // Capa como plano de fundo
  const std::string &pic = p_mpic[d]->state;
  bool tem_pic = lig && !pic.empty() && pic != "None" && pic != "unknown";
  if (!tem_pic) {
    lv_obj_set_hidden(id(m_capa), true);
    id(capa_url) = "";
  } else {
    std::string url = (pic.rfind("http", 0) == 0) ? pic : std::string(""" + '"' + HA_URL + '"' + """) + pic;
    if (url != id(capa_url)) {
      id(capa_url) = url;
      lv_obj_set_hidden(id(m_capa), true);   // aparece quando terminar de baixar
      id(capa)->set_url(url);
      id(capa)->update();
    }
  }
  if (p_mvol[d] && p_mv[d] != nullptr && !std::isnan(p_mv[d]->state)) {
    int v = (int) lroundf(p_mv[d]->state * 100.0f);
    lv_slider_set_value(id(m_vol), v, LV_ANIM_OFF);
    lv_label_set_text_fmt(id(m_vol_txt), "%d%%", v);
  } else if (p_mvol[d]) {
    lv_label_set_text(id(m_vol_txt), "--");
  }
@@MEDIA>
@@AR<
} else if (d == """ + str(D_AR) + """) {
  // ---- ar-condicionado
  lv_label_set_text(id(ar_titulo), "Ar-condicionado");
  static const char *const p_modos[] = """ + MODOS_TXT + """;
  static const char *const p_mnomes[] = """ + MODOS_NOME + """;
  static const char *const p_fans[] = """ + FANS_TXT + """;
  lv_obj_t *p_bmodo[] = """ + carr([f"id(ar_modo_{n})" for n in range(len(AR_MODOS))]) + """;
  lv_obj_t *p_bfan[] = """ + carr([f"id(ar_fan_{n})" for n in range(len(AR_FANS))]) + """;
  const std::string &e = id(cl_estado)->state;
  bool lig = p_ligado(e);
  const char *nm = "Desligado";
  for (int n = 0; n < """ + str(len(AR_MODOS)) + """; n++) {
    bool sel = lig && e == p_modos[n];
    if (sel) nm = p_mnomes[n];
    lv_obj_set_state(p_bmodo[n], LV_STATE_CHECKED, sel);
  }
  if (lig && e == "heat_cool") nm = "Auto";
  lv_label_set_text_fmt(id(ar_sub), "%s  ·  %s", \"""" + AR[3] + """\", nm);
  lv_obj_set_state(id(ar_power), LV_STATE_CHECKED, lig);
  lv_label_set_text(id(ar_power_txt), lig ? "Desligar" : "Ligar");
  const std::string &f = id(cl_fan)->state;
  for (int n = 0; n < """ + str(len(AR_FANS)) + """; n++) lv_obj_set_state(p_bfan[n], LV_STATE_CHECKED, lig && f == p_fans[n]);
  static const char *const p_swings[] = """ + carr(['"' + x[0] + '"' for x in AR_SWING]) + """;
  lv_obj_t *p_bswing[] = """ + carr([f"id(ar_swing_{n})" for n in range(len(AR_SWING))]) + """;
  const std::string &sw = id(cl_swing)->state;
  for (int n = 0; n < """ + str(len(AR_SWING)) + """; n++) lv_obj_set_state(p_bswing[n], LV_STATE_CHECKED, lig && sw == p_swings[n]);
  float t = id(cl_temp)->state;
  if (!std::isnan(t) && millis() - id(ar_ms) > 3000) id(ar_alvo) = t;
  if (std::isnan(id(ar_alvo))) lv_label_set_text(id(ar_temp_txt), "--°");
  else lv_label_set_text_fmt(id(ar_temp_txt), "%d°", (int) lroundf(id(ar_alvo)));
@@AR>
@@PE<
} else if (d == """ + str(D_PE) + """) {
  // ---- persiana
  lv_label_set_text(id(pe_titulo), "Persiana");
  const std::string &e = id(cv_estado)->state;
  float p = id(cv_pos)->state;
  int pos = std::isnan(p) ? (e == "open" ? 100 : 0) : (int) lroundf(p);
  const char *est = e == "opening" ? "Abrindo" : (e == "closing" ? "Fechando" : (pos <= 0 ? "Fechada" : (pos >= 100 ? "Aberta" : "Parcial")));
  lv_label_set_text_fmt(id(pe_sub), "%s  ·  %s", \"""" + PERSIANA[3] + """\", est);
  lv_slider_set_value(id(pe_pos), pos, LV_ANIM_OFF);
  lv_label_set_text_fmt(id(pe_pos_txt), "%d%%", pos);
  static const int p_pe_pre[] = """ + carr([str(v) for v in PE_PRESETS]) + """;
  lv_obj_t *p_pe_btn[] = """ + carr([f"id(pe_pre_{n})" for n in range(len(PE_PRESETS))]) + """;
  bool movendo = (e == "opening" || e == "closing");
  for (int n = 0; n < """ + str(len(PE_PRESETS)) + """; n++) lv_obj_set_state(p_pe_btn[n], LV_STATE_CHECKED, !movendo && abs(pos - p_pe_pre[n]) <= 2);
@@PE>
}"""

# ------------------------------------------------------------------ texto do estado
def cpp_estado():
    """C++ que, a partir de e (estado), dom, dc, un (unidade) e num (atributo numérico ou NAN), calcula
    txt (texto), lig (ativo) e alerta (porta aberta, fechadura destrancada...)."""
    tempo = ""
    if TEM_TEMPO:
        tempo = """} else if (dom == "weather") {
  static const char *const p_cond[] = """ + sarr([c for c, _, _ in TEMPO_CONDICOES]) + """;
  static const char *const p_ctxt[] = """ + sarr([t for _, _, t in TEMPO_CONDICOES]) + """;
  txt = e;
  for (int n = 0; n < """ + str(len(TEMPO_CONDICOES)) + """; n++) if (e == p_cond[n]) { txt = p_ctxt[n]; cond = n; }
  if (!std::isnan(num)) { char t[16]; snprintf(t, sizeof(t), "  %d°", (int) lroundf(num)); txt += t; }
"""
    return """bool lig = false, alerta = false;
int cond = -1;
std::string txt;
if (e.empty() || e == "unknown") {
  txt = "--";
} else if (e == "unavailable") {
  txt = "Indisp.";
} else if (dom == "sensor" || dom == "input_number" || dom == "number") {
  char *fim = nullptr;
  float v = strtof(e.c_str(), &fim);
  if (fim != e.c_str() && *fim == '\\0') {
    char t[16];
    snprintf(t, sizeof(t), (fabsf(v) >= 100 || v == (float) (int) v) ? "%.0f" : "%.1f", v);
    txt = t;
  } else {
    txt = e;
  }
  if (un[0] != '\\0') txt += std::string(" ") + un;
} else if (dom == "binary_sensor") {
  lig = e == "on";
  if (dc == "door" || dc == "window" || dc == "opening" || dc == "garage_door") { txt = lig ? "Aberta" : "Fechada"; alerta = lig; }
  else if (dc == "motion" || dc == "occupancy" || dc == "presence") txt = lig ? "Detectado" : "Livre";
  else if (dc == "moisture" || dc == "smoke" || dc == "gas" || dc == "problem" || dc == "safety") { txt = lig ? "Alerta" : "OK"; alerta = lig; }
  else txt = lig ? "ON" : "OFF";
} else if (dom == "lock") {
  lig = alerta = e != "locked";
  if (e == "locked") txt = "Trancada";
  else if (e == "unlocked") txt = "Aberta";
  else if (e == "jammed") txt = "Travada";
  else if (e == "locking") txt = "Trancando";
  else if (e == "unlocking") txt = "Abrindo";
  else txt = e;
} else if (dom == "scene" || dom == "button" || dom == "input_button") {
  txt = "";   // o estado é a hora do último uso
} else if (dom == "script") {
  lig = e == "on";
  txt = lig ? "Rodando" : "";
} else if (dom == "light") {
  lig = e == "on";
  txt = lig ? "Acesa" : "Apagada";
  if (lig && !std::isnan(num)) { char t[16]; snprintf(t, sizeof(t), " %d%%", (int) lroundf(num * 100.0f / 255.0f)); txt += t; }
} else if (dom == "cover") {
  lig = e == "open" || e == "opening";
  if (e == "opening") txt = "Abrindo";
  else if (e == "closing") txt = "Fechando";
  else if (e == "closed") txt = "Fechada";
  else if (!std::isnan(num) && num < 99.5f) { char t[16]; snprintf(t, sizeof(t), "Aberta %d%%", (int) lroundf(num)); txt = t; }
  else txt = "Aberta";
} else if (dom == "climate") {
  lig = e != "off";
  static const char *const p_hm[] = {"off", "heat", "cool", "heat_cool", "auto", "dry", "fan_only"};
  static const char *const p_ht[] = {"Desligado", "Quente", "Frio", "Automático", "Auto", "Seco", "Ventilar"};
  txt = e;
  for (int n = 0; n < 7; n++) if (e == p_hm[n]) txt = p_ht[n];
  if (lig && !std::isnan(num)) { char t[16]; snprintf(t, sizeof(t), "  %d°", (int) lroundf(num)); txt += t; }
} else if (dom == "media_player") {
  lig = !(e == "off" || e == "standby" || e == "idle");
  if (e == "playing") txt = "Tocando";
  else if (e == "paused") txt = "Pausado";
  else txt = lig ? "Ligado" : "Desligado";
} else if (dom == "vacuum") {
  lig = e == "cleaning" || e == "returning";
  if (e == "cleaning") txt = "Limpando";
  else if (e == "docked") txt = "Na base";
  else if (e == "returning") txt = "Voltando";
  else if (e == "paused") txt = "Pausado";
  else if (e == "idle") txt = "Parado";
  else if (e == "error") { txt = "Erro"; alerta = true; }
  else txt = e;
} else if (dom == "alarm_control_panel") {
  lig = e != "disarmed";
  alerta = e == "triggered";
  if (e == "disarmed") txt = "Desarmado";
  else if (e == "triggered") txt = "Disparado";
  else if (e == "arming") txt = "Armando";
  else if (e == "pending") txt = "Pendente";
  else txt = "Armado";
""" + tempo + """} else {
  lig = e == "on";
  txt = lig ? "ON" : (e == "off" ? "OFF" : e);
}"""


PT_NL = len(PT_LINHAS)
ATUALIZAR_LINHA = "\n".join([
    "static const char *const p_ldom[] = " + sarr([l["dominio"] for l in PT_LINHAS]) + ";",
    "static const char *const p_ldc[] = " + sarr([str(l["atributos"].get("device_class") or "") for l in PT_LINHAS]) + ";",
    "static const char *const p_lun[] = " + sarr([l["unidade"] for l in PT_LINHAS]) + ";",
    "text_sensor::TextSensor *p_lst[] = " + carr([f"id(pt_{l['chave']})" for l in PT_LINHAS]) + ";",
    "sensor::Sensor *p_lnum[] = " + carr([f"id(ptn_{l['chave']})" if l["numero"] else "nullptr" for l in PT_LINHAS]) + ";",
    "lv_obj_t *p_lval[] = " + carr([f"id(pt_{l['chave']}_val)" for l in PT_LINHAS]) + ";",
    "if (c < 0 || c >= " + str(PT_NL) + ") return;",
    "const std::string &e = p_lst[c]->state;",
    "const std::string dom = p_ldom[c];",
    "const std::string dc = p_ldc[c];",
    "const char *un = p_lun[c];",
    "const float num = p_lnum[c] != nullptr ? p_lnum[c]->state : NAN;",
]) + "\n" + (cpp_estado() if PT_LINHAS else "") + """
(void) alerta; (void) lig; (void) cond;
lv_label_set_text(p_lval[c], txt.c_str());"""

NR = len(RESUMO)
ATUALIZAR_RESUMO = "\n".join([
    "static const char *const p_rdom[] = " + sarr([c["dominio"] for c in RESUMO]) + ";",
    "static const char *const p_rdc[] = " + sarr([str(c["atributos"].get("device_class") or "") for c in RESUMO]) + ";",
    "static const char *const p_run[] = " + sarr([c["unidade"] for c in RESUMO]) + ";",
    "text_sensor::TextSensor *p_rst[] = " + carr([f"id(rs_{c['chave']})" for c in RESUMO]) + ";",
    "sensor::Sensor *p_rnum[] = " + carr([f"id(rn_{c['chave']})" if c["numero"] else "nullptr" for c in RESUMO]) + ";",
    "lv_obj_t *p_rtile[] = " + carr([f"id(info_{c['chave']})" for c in RESUMO]) + ";",
    "lv_obj_t *p_rval[] = " + carr([f"id(info_{c['chave']}_val)" for c in RESUMO]) + ";",
    "lv_obj_t *p_ricon[] = " + carr([f"id(info_{c['chave']}_ic)" for c in RESUMO]) + ";",
    "if (c < 0 || c >= " + str(NR) + ") return;",
    "const std::string &e = p_rst[c]->state;",
    "const std::string dom = p_rdom[c];",
    "const std::string dc = p_rdc[c];",
    "const char *un = p_run[c];",
    "const float num = p_rnum[c] != nullptr ? p_rnum[c]->state : NAN;",
]) + "\n" + (cpp_estado() if RESUMO else "") + ("""
static const char *const p_cic[] = """ + carr(['"' + chr(92) + "U000" + MDI[ic] + '"' for _, ic, _ in TEMPO_CONDICOES]) + """;
if (cond >= 0) lv_label_set_text(p_ricon[c], p_cic[cond]);""" if TEM_TEMPO else "") + """
// 0 = normal, 1 = ativo (ciano), 2 = alerta (âmbar)
const int est = alerta ? 2 : (lig ? 1 : 0);
static const uint32_t borda[] = {0x2A3A5C, 0x3BC9F5, 0xFFB020};
static const uint32_t cor[] = {0xE6ECF5, 0xFFFFFF, 0xFFB020};
lv_label_set_text(p_rval[c], txt.c_str());
lv_obj_set_style_border_color(p_rtile[c], lv_color_hex(borda[est]), LV_PART_MAIN);
lv_obj_set_style_border_width(p_rtile[c], est ? 2 : 1, LV_PART_MAIN);
lv_obj_set_style_text_color(p_rval[c], lv_color_hex(cor[est]), LV_PART_MAIN);
lv_obj_set_style_opa(p_rtile[c], e == "unavailable" ? LV_OPA_50 : LV_OPA_COVER, 0);"""

RELOGIO = """auto agora = id(relogio).now();
if (!agora.is_valid()) return;
static const char *const dias[] = {"domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"};
static const char *const meses[] = {"jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"};
lv_obj_t *horas[] = {id(info_hora), id(pt_hora)};
lv_obj_t *datas[] = {id(info_data), id(pt_data)};
for (int c = 0; c < 2; c++) {
  lv_label_set_text_fmt(horas[c], "%02d:%02d", agora.hour, agora.minute);
  lv_label_set_text_fmt(datas[c], "%s, %d %s", dias[(agora.day_of_week + 6) % 7], agora.day_of_month, meses[(agora.month + 11) % 12]);
}
// Protetor de tela: muda o bloco de lugar a cada minuto (anti-marca)
static const int p_pty[] = """ + carr([str(v) for v in PT_POSICOES]) + """;
static int passo = 0;
if (id(dormindo)) {
  passo = (passo + 1) % """ + str(len(PT_POSICOES)) + """;
  lv_obj_set_y(id(pt_bloco), p_pty[passo]);
}"""

TEMPO_VAL = carr([str(t) for t, _ in TEMPOS])
TEMPO_TXT = sarr([n for _, n in TEMPOS])
SINC_CONFIG = """if (id(cfg_brilho) == nullptr || id(cfg_tempo) == nullptr) return;   // tela ainda não criada (início)
static const int p_tval[] = """ + TEMPO_VAL + """;
static const char *const p_ttxt[] = """ + TEMPO_TXT + """;
float b = id(brilho_tela).state;
if (std::isnan(b)) b = 100;
lv_slider_set_value(id(cfg_brilho), (int) b, LV_ANIM_OFF);
lv_label_set_text_fmt(id(cfg_brilho_txt), "%d%%", (int) b);
float t = id(tempo_tela).state;
if (std::isnan(t)) t = 60;
int sel = 0, melhor = 1 << 30;
for (int n = 0; n < """ + str(len(TEMPOS)) + """; n++) {
  int d = (p_tval[n] == 0) ? (t <= 0 ? 0 : (1 << 29)) : (t <= 0 ? (1 << 29) : abs((int) t - p_tval[n]));
  if (d < melhor) { melhor = d; sel = n; }
}
lv_slider_set_value(id(cfg_tempo), sel, LV_ANIM_OFF);
lv_label_set_text(id(cfg_tempo_txt), p_ttxt[sel]);"""

ABRIR_DISP = """id(disp_sel) = d;
id(luz_sel) = -1;
static const char *const p_dent[] = """ + D_ENT_ARR + """;
if (d >= 0 && d < """ + str(ND) + """) id(entidade_detalhe).publish_state(p_dent[d]);"""


# ------------------------------------------------------------------ botões (todas as páginas)
NB = len(BOTOES)
NS = len(SIMPLES)
BOTAO_NOMES = sarr([b["botao"] for b in BOTOES] + [c["botao"] for c in RESUMO])   # Resumo: índice NB + card
BOTAO_ENTS = sarr([b["entidade"] for b in BOTOES] + [c["entidade"] for c in RESUMO])
_TIPO = {"luz": 0, "disp": 1, "simples": 2}
TOQUE_EXECUTAR = "\n".join([
    "static const uint8_t p_t1[] = " + carr([str(b["t1"]) for b in BOTOES]) + ";",
    "static const uint8_t p_t2[] = " + carr([str(b["t2"]) for b in BOTOES]) + ";",
    "static const uint8_t p_tipo[] = " + carr([str(_TIPO[b["tipo"]]) for b in BOTOES]) + ";",
    "static const int p_idx[] = " + carr([str(b["idx"]) for b in BOTOES]) + ";",
    "if (b < 0 || b >= " + str(NB) + ") return;",
    "const uint8_t a = duplo ? p_t2[b] : p_t1[b];   // 1 = alternar, 2 = detalhes, 3 = ação personalizada",
    "const int i = p_idx[b];",
    "if (a == 1) {",
    "  if (p_tipo[b] == 0) id(alternar).execute(i);",
    "@@DISP<",
    "  else if (p_tipo[b] == 1) id(alternar_disp).execute(i);",
    "@@DISP>",
] + (["  else id(alternar_simples).execute(i);"] if NS else []) + [
    "} else if (a == 2) {",
    "  if (p_tipo[b] == 0) id(abrir_detalhe).execute(i);",
    "@@DISP<",
    "  else if (p_tipo[b] == 1) id(abrir_disp).execute(i);",
    "@@DISP>",
    "} else if (a == 3) {",
    "  id(acao_personalizada).execute(b);",
    "}",
])


def cadeia_disp():
    """Abre a página de detalhes do dispositivo d (mídia, ar ou persiana), só com as que existem."""
    tipos = ([("d < " + str(NM), "pagina_media")] if TEM_MEDIA else []) + \
            ([("d == " + str(D_AR), "pagina_ar")] if TEM_AR else []) + ([("true", "pagina_persiana")] if TEM_PE else [])

    def cadeia(ts):
        if len(ts) == 1:
            return f"- lvgl.page.show: {ts[0][1]}"
        return (f"- if:\n    condition:\n      lambda: return {ts[0][0]};\n    then:\n      - lvgl.page.show: {ts[0][1]}\n"
                f"    else:\n" + ind(cadeia(ts[1:]), 6))
    return cadeia(tipos) if tipos else ""


def cadeia_grade(anim):
    """Mostra a página de botões guardada em pag_grade (as páginas não aceitam id calculado)."""
    def mostrar(pg):
        if anim:
            return f"- lvgl.page.show: {{ id: pagina_b{pg + 1}, animation: {anim}, time: 220ms }}"
        return f"- lvgl.page.show: pagina_b{pg + 1}"

    def cadeia(pgs):
        if len(pgs) == 1:
            return mostrar(pgs[0])
        return (f"- if:\n    condition:\n      lambda: return id(pag_grade) == {pgs[0]};\n    then:\n      {mostrar(pgs[0])}\n"
                f"    else:\n" + ind(cadeia(pgs[1:]), 6))
    return cadeia(PAGS)


IR_PAGINA_GRADE = "if (nome != \"resumo\") {\n  id(pag_grade) = " + str(PAGS[0]) + ";\n" + "".join(
    f"  if (nome == \"buttonpage{pg + 1:02d}\") id(pag_grade) = {pg};\n" for pg in PAGS) + "}"

ACAO_SIMPLES_LAMBDA = "\n".join([
    "static const char *const p_sacao[] = " + sarr([ACAO_SIMPLES.get(b["dominio"], "") for b in SIMPLES]) + ";",
    "text_sensor::TextSensor *p_sst[] = " + carr([f"id(st_{b['chave']})" for b in SIMPLES]) + ";",
    "std::string a = (s >= 0 && s < " + str(NS) + ") ? p_sacao[s] : \"\";",
    "if (a == \"@lock\") a = p_sst[s]->state == \"locked\" ? \"lock.unlock\" : \"lock.lock\";",
    "else if (a == \"@vacuum\") a = p_sst[s]->state == \"cleaning\" ? \"vacuum.return_to_base\" : \"vacuum.start\";",
])
ATUALIZAR_SIMPLES = "\n".join([
    "static const char *const p_sdom[] = " + sarr([b["dominio"] for b in SIMPLES]) + ";",
    "static const char *const p_sdc[] = " + sarr([str(b["atributos"].get("device_class") or "") for b in SIMPLES]) + ";",
    "static const char *const p_sun[] = " + sarr([str(b["atributos"].get("unit_of_measurement") or "") for b in SIMPLES]) + ";",
    "text_sensor::TextSensor *p_sst[] = " + carr([f"id(st_{b['chave']})" for b in SIMPLES]) + ";",
    "lv_obj_t *p_sbtn[] = " + carr([f"id(btn_s_{b['chave']})" for b in SIMPLES]) + ";",
    "lv_obj_t *p_sval[] = " + carr([f"id(val_s_{b['chave']})" for b in SIMPLES]) + ";",
    "if (s < 0 || s >= " + str(NS) + ") return;",
]) + """
const std::string &e = p_sst[s]->state;
const std::string dom = p_sdom[s];
const std::string dc = p_sdc[s];
const char *un = p_sun[s];
const float num = NAN;
""" + cpp_estado() + """
lv_label_set_text(p_sval[s], txt.c_str());
lv_obj_set_state(p_sbtn[s], LV_STATE_CHECKED, lig);
lv_obj_set_style_opa(p_sbtn[s], e == "unavailable" ? LV_OPA_50 : LV_OPA_COVER, 0);"""

SCRIPTS_LINHAS = f"""  - id: atualizar_linha
    mode: queued
    max_runs: 10
    parameters:
      c: int
    then:
      - lambda: |-
{ind(ATUALIZAR_LINHA, 10)}
""" if PT_LINHAS else ""

ACAO_RESUMO_LAMBDA = "\n".join([
    "static const char *const p_racao[] = " + sarr([ACAO_RESUMO.get(c["dominio"], "") for c in RESUMO]) + ";",
    "text_sensor::TextSensor *p_rst[] = " + carr([f"id(rs_{c['chave']})" for c in RESUMO]) + ";",
    "std::string a = (c >= 0 && c < " + str(len(RESUMO)) + ") ? p_racao[c] : \"\";",
    "if (a == \"@lock\") a = p_rst[c]->state == \"locked\" ? \"lock.unlock\" : \"lock.lock\";",
    "else if (a == \"@vacuum\") a = p_rst[c]->state == \"cleaning\" ? \"vacuum.return_to_base\" : \"vacuum.start\";",
])
if RESUMO:
    SCRIPTS_RESUMO = f"""  - id: atualizar_resumo
    mode: queued
    max_runs: 10
    parameters:
      c: int
    then:
      - lambda: |-
{ind(ATUALIZAR_RESUMO, 10)}

  - id: alternar_resumo
    parameters:
      c: int
    then:
      - if:
          condition:
            lambda: |-
{ind(ACAO_RESUMO_LAMBDA, 14)}
              return !a.empty();
          then:
            - homeassistant.action:
                action: !lambda |-
{ind(ACAO_RESUMO_LAMBDA, 18)}
                  return a;
                data:
                  entity_id: !lambda 'static const char *const p_rent[] = {sarr([c["entidade"] for c in RESUMO])}; return std::string(p_rent[c]);'
"""
else:
    SCRIPTS_RESUMO = ""

if NS:
    SCRIPTS_SIMPLES = f"""  - id: alternar_simples
    parameters:
      s: int
    then:
      - if:
          condition:
            lambda: |-
{ind(ACAO_SIMPLES_LAMBDA, 14)}
              return !a.empty();
          then:
            - homeassistant.action:
                action: !lambda |-
{ind(ACAO_SIMPLES_LAMBDA, 18)}
                  return a;
                data:
                  entity_id: !lambda 'static const char *const p_sent[] = {sarr([b["entidade"] for b in SIMPLES])}; return std::string(p_sent[s]);'

  - id: atualizar_simples
    parameters:
      s: int
    then:
      - lambda: |-
{ind(ATUALIZAR_SIMPLES, 10)}
"""
else:
    SCRIPTS_SIMPLES = ""

# Toque num botão: sem ação no toque duplo, age na hora; com ela, espera 400 ms pelo 2º toque
TOQUE_DUPLO_TMPL = """uint32_t agora = millis();
if (id(ult_idx) == @B@ && agora - id(ult_ms) < 400) {
  id(ult_idx) = -1;
  id(espera_toque).stop();
  id(toque_executar).execute(@B@, true);
} else {
  id(ult_idx) = @B@;
  id(ult_ms) = agora;
  id(espera_toque).execute(@B@);
}"""

# Aumenta a roda de cor para ocupar todo o widget e esconde a coluna da direita dele
AJUSTA_RODA = """lv_obj_t *raiz = id(det_cor)->obj;
lv_obj_set_style_bg_opa(raiz, LV_OPA_TRANSP, LV_PART_MAIN);
lv_obj_set_style_border_width(raiz, 0, LV_PART_MAIN);
lv_obj_t *roda = lv_obj_get_child(raiz, 0);
lv_obj_t *meio = lv_obj_get_child(raiz, 1);
if (roda != nullptr) {
  lv_obj_set_style_bg_opa(roda, LV_OPA_TRANSP, LV_PART_MAIN);
  lv_obj_set_size(roda, lv_pct(100), lv_pct(100));
  lv_obj_set_style_align(roda, LV_ALIGN_CENTER, LV_PART_MAIN);
}
if (meio != nullptr) lv_obj_set_hidden(meio, true);"""

out = []
w = out.append

w("""substitutions:
  ic_teto: "\\U000F0769"      # ceiling-light
  ic_lampada: "\\U000F0335"   # lightbulb
  ic_abajur: "\\U000F06B5"    # lamp
  ic_fita: "\\U000F12BA"      # string-lights
  ic_desligar: "\\U000F0425"  # power
  ic_fechar: "\\U000F0156"    # close
  ic_tv: "\\U000F0502"        # television
  ic_caixa: "\\U000F04C3"     # speaker
  ic_grupo: "\\U000F0D38"     # speaker-multiple
  ic_ar: "\\U000F001B"        # air-conditioner
  ic_persiana: "\\U000F111C"  # window-shutter
  ic_play: "\\U000F040A"      # play
  ic_pause: "\\U000F03E4"     # pause
  ic_prox: "\\U000F04AD"      # skip-next
  ic_ant: "\\U000F04AE"       # skip-previous
  ic_vol: "\\U000F057E"       # volume-high
  ic_vol_mais: "\\U000F075D"  # volume-plus
  ic_vol_menos: "\\U000F075E" # volume-minus
  ic_mais: "\\U000F0415"      # plus
  ic_menos: "\\U000F0374"     # minus
  ic_auto: "\\U000F006A"      # autorenew
  ic_frio: "\\U000F0717"      # snowflake
  ic_seco: "\\U000F058E"      # water-percent
  ic_vent: "\\U000F0210"      # fan
  ic_quente: "\\U000F0238"    # fire
  ic_subir: "\\U000F0143"     # chevron-up
  ic_parar: "\\U000F04DB"     # stop
  ic_descer: "\\U000F0140"    # chevron-down
  ic_luzes: "\\U000F1253"     # lightbulb-group
  ic_janela: "\\U000F11DB"    # window-closed-variant
  ic_armario: "\\U000F0F90"   # wardrobe
  ic_midia: "\\U000F075A"     # music
  ic_config: "\\U000F0493"    # cog
  ic_tempo: "\\U000F051B"     # timer-outline
  ic_brilho: "\\U000F00DF"    # brightness-6
@SUBS_ICONES@
esphome:
  name: ${name}
  friendly_name: ${friendly_name}
  comment: Guition Essential
  project:
    name: victorvcunha.guition-essential
    version: """ + VERSAO + """
  on_boot:
    priority: -100
    then:
      - lambda: |-
          // a interface e o pacote base (remoto) precisam ser da mesma versão
          static_assert(std::string_view(ESPHOME_PROJECT_VERSION) == "@VERSAO@",
                        "Guition Essential: a interface foi gerada para a versao @VERSAO@, mas o pacote base e de outra "
                        "versao. Use o gerar_painel.py da mesma versao do ref: do pacote remoto.");
""" + ind(AJUSTA_RODA, 10) + """
      - text_sensor.template.publish:
          id: versao_firmware
          state: \"""" + VERSAO + """\"
      - script.execute: publicar_pagina
      - light.turn_on:
          id: backlight
          brightness: !lambda return id(brilho_tela).state / 100.0f;

esp32:
  variant: esp32s3
  cpu_frequency: 240MHz
  flash_size: 16MB
  framework:
    type: esp-idf
    advanced:
      # -O2: mais rápido (precisa de mais RAM na máquina que compila)
      compiler_optimization: PERF
      # o chip de flash da placa é Boya; não carregar drivers de outros fabricantes economiza IRAM
      flash_chip: boya

psram:
  mode: octal
  speed: 80MHz

logger:
  level: WARN
  logs:
    # o HA manda "None" para brilho/temperatura de luz apagada; não é erro
    homeassistant.sensor: ERROR

api:
  encryption:
    key: !secret interruptor-1-do-quarto-principal-api-key

ota:
  - platform: esphome
    encryption:
      key: !secret interruptor-1-do-quarto-principal-api-key
    on_begin:
      - light.turn_off: backlight

wifi:
  ssid: !secret wifi_ssid
  password: !secret wifi_password
  on_connect:
    - text_sensor.template.publish:
        id: nome_dispositivo
        # como no NSPanel: minúsculas, e o que não é letra ou número vira "_" (o nome usado nas ações esphome.*)
        state: !lambda |-
          std::string nome;
          bool sublinhado = false;
          for (const char &c : App.get_name()) {
            const unsigned char uc = static_cast<unsigned char>(c);
            if (std::isalnum(uc)) {
              nome += static_cast<char>(std::tolower(uc));
              sublinhado = false;
            } else if (!sublinhado) {
              nome += '_';
              sublinhado = true;
            }
          }
          return nome;

# ---------------------------------------------------------------------------
# Hardware
# ---------------------------------------------------------------------------
spi:
  - id: lcd_spi
    clk_pin: GPIO48
    mosi_pin: GPIO47

i2c:
  sda: GPIO19
  scl:
    number: GPIO45
    ignore_strapping_warning: true

display:
  - platform: mipi_rgb
    model: GUITION-4848S040
    id: tela
    update_interval: never
    auto_clear_enabled: false

touchscreen:
  - platform: gt911
    id: toque
    display: tela
    update_interval: 16ms     # lê o toque ~60x/s: reconhece deslizes rápidos
    calibration:
      x_min: 0
      x_max: 479
      y_min: 0
      y_max: 479
    transform:
      mirror_y: true
      mirror_x: true
    on_touch:
      # tela esmaecida ("Timeout Dimming"): o toque volta ao brilho normal e age normalmente
      - if:
          condition:
            lambda: return id(tela_dim) && !id(dormindo);
          then:
            - lambda: id(tela_dim) = false;
            - light.turn_on:
                id: backlight
                brightness: !lambda return id(brilho_tela).state / 100.0f;
    on_release:
      # dormindo ("Timeout Sleep"): o toque só acorda, na página de "Wake-up page"
      - if:
          condition:
            lambda: return id(dormindo);
          then:
            - script.execute: acordar

output:
  - platform: ledc
    id: backlight_pwm
    pin: GPIO38
    frequency: 150Hz

light:
  - platform: monochromatic
    id: backlight
    name: Tela
    internal: true            # o brilho é controlado pelas entidades "Display Brightness*"
    output: backlight_pwm
    restore_mode: ALWAYS_ON
    default_transition_length: 250ms

# ---------------------------------------------------------------------------
# Entidades no Home Assistant: mesmos nomes do NSPanel Essential
# ---------------------------------------------------------------------------
number:
  # Brilho da tela em uso
  - platform: template
    id: brilho_tela
    name: Display Brightness
    entity_category: config
    unit_of_measurement: "%"
    min_value: 1
    max_value: 100
    step: 1
    initial_value: 100
    optimistic: true
    restore_value: true
    on_value:
      - script.execute: sinc_config
      - script.execute: aplicar_brilho

  # Brilho da tela esmaecida (depois do "Timeout Dimming")
  - platform: template
    id: brilho_dim
    name: Display Brightness Dimdown
    entity_category: config
    unit_of_measurement: "%"
    min_value: 1
    max_value: 100
    step: 1
    initial_value: 25
    optimistic: true
    restore_value: true
    on_value:
      - script.execute: aplicar_brilho

  # Brilho da tela dormindo (depois do "Timeout Sleep"); 0 = apagada
  - platform: template
    id: brilho_sono
    name: Display Brightness Sleep
    entity_category: config
    unit_of_measurement: "%"
    min_value: 0
    max_value: 100
    step: 1
    initial_value: 0
    optimistic: true
    restore_value: true
    on_value:
      - script.execute: aplicar_brilho

  # Tempo sem toque até voltar à página principal; 0 = nunca
  - platform: template
    id: tempo_pagina
    name: Timeout Page
    icon: mdi:timer
    entity_category: config
    unit_of_measurement: s
    min_value: 0
    max_value: 86400
    step: 1
    initial_value: 15
    optimistic: true
    restore_value: true

  # Tempo sem toque até esmaecer a tela; 0 = nunca
  - platform: template
    id: tempo_dim
    name: Timeout Dimming
    icon: mdi:timer
    entity_category: config
    unit_of_measurement: s
    min_value: 0
    max_value: 86400
    step: 1
    initial_value: 30
    optimistic: true
    restore_value: true

  # Tempo sem toque até dormir; 0 = nunca
  - platform: template
    id: tempo_tela
    name: Timeout Sleep
    icon: mdi:timer
    entity_category: config
    unit_of_measurement: s
    min_value: 0
    max_value: 86400
    step: 1
    initial_value: 60
    optimistic: true
    restore_value: true
    on_value:
      - script.execute: sinc_config

select:
  # Página mostrada ao acordar
  - platform: template
    id: pagina_acordar
    name: Wake-up page
    icon: mdi:page-next-outline
    entity_category: config
    options: [""" + ", ".join(PAGINAS_ACORDAR) + """]
    initial_option: """ + PAGINAS_ACORDAR[0] + """
    optimistic: true
    restore_value: true

button:
  - platform: restart
    name: Restart

  - platform: factory_reset
    name: Factory reset
    disabled_by_default: true

# ---------------------------------------------------------------------------
# Capa do que está tocando (baixada do Home Assistant)
# ---------------------------------------------------------------------------
time:
  - platform: homeassistant
    id: relogio
    on_time_sync:
      - script.execute: atualizar_relogio
    on_time:
      - seconds: 0
        then:
          - script.execute: atualizar_relogio

@@MEDIA<
http_request:
  timeout: 10s

online_image:
  - id: capa
    url: """ + HA_URL + """/
    format: AUTO
    type: RGB565
    resize: 480x480
    update_interval: never
    on_download_finished:
      - lvgl.image.update:
          id: m_capa
          src: capa
      - if:
          condition:
            lambda: return id(disp_sel) >= 0 && id(disp_sel) < """ + str(len(MEDIA)) + """ && !id(capa_url).empty();
          then:
            - lvgl.widget.show: m_capa
    on_error:
      - lvgl.widget.hide: m_capa
@@MEDIA>

# ---------------------------------------------------------------------------
# Fontes
# ---------------------------------------------------------------------------
font:
  - file: "gfonts://Roboto"
    id: roboto_13
    size: 13
    glyphsets: [GF_Latin_Core]
  - file: "gfonts://Roboto"
    id: roboto_15
    size: 15
    glyphsets: [GF_Latin_Core]
  - file: "gfonts://Roboto"
    id: roboto_20
    size: 20
    glyphsets: [GF_Latin_Core]
  - file: "gfonts://Roboto@500"
    id: roboto_17
    size: 17
    glyphsets: [GF_Latin_Core]
  - file: "gfonts://Roboto@500"
    id: roboto_24
    size: 24
    glyphsets: [GF_Latin_Core]
  - file:
      type: web
      url: https://raw.githubusercontent.com/Templarian/MaterialDesign-Webfont/master/fonts/materialdesignicons-webfont.ttf
    id: mdi_30
    size: 30
    glyphs: ["${ic_teto}", "${ic_lampada}", "${ic_abajur}", "${ic_fita}", "${ic_desligar}", "${ic_fechar}",
             "${ic_tv}", "${ic_caixa}", "${ic_grupo}", "${ic_ar}", "${ic_persiana}",
             "${ic_vol}", "${ic_vol_mais}", "${ic_vol_menos}", "${ic_mais}", "${ic_menos}",
             "${ic_auto}", "${ic_frio}", "${ic_seco}", "${ic_vent}", "${ic_quente}",
             "${ic_subir}", "${ic_parar}", "${ic_descer}",
             "${ic_luzes}", "${ic_janela}", "${ic_armario}", "${ic_midia}",
             "${ic_config}", "${ic_tempo}", "${ic_brilho}"@GLIFOS_30@]
  - file:
      type: web
      url: https://raw.githubusercontent.com/Templarian/MaterialDesign-Webfont/master/fonts/materialdesignicons-webfont.ttf
    id: mdi_48
    size: 48
    glyphs: ["${ic_play}", "${ic_pause}", "${ic_prox}", "${ic_ant}", "${ic_vol_mais}", "${ic_vol_menos}",
             "${ic_subir}", "${ic_parar}", "${ic_descer}", "${ic_mais}", "${ic_menos}"]
  - file: "gfonts://Roboto@500"
    id: roboto_72
    size: 72
    glyphs: "0123456789-°:"
  - file: "gfonts://Roboto@300"
    id: roboto_120
    size: 120
    glyphs: "0123456789-:"

# ---------------------------------------------------------------------------
# Variáveis internas
# ---------------------------------------------------------------------------
globals:
  - id: luz_sel          # luz aberta na tela de detalhes (-1 = nenhuma)
    type: int
    initial_value: "-1"
  - id: ult_idx          # último botão clicado (detecção de clique duplo)
    type: int
    initial_value: "-1"
  - id: ult_ms
    type: uint32_t
    initial_value: "0"
  - id: sinc_ms          # momento em que a roda foi atualizada pelo HA (não reenviar)
    type: uint32_t
    initial_value: "0"
  - id: cor_r
    type: int
    initial_value: "255"
  - id: cor_g
    type: int
    initial_value: "255"
  - id: cor_b
    type: int
    initial_value: "255"
  - id: capa_url         # endereço da capa carregada
    type: std::string
    initial_value: '""'
  - id: pag_grade        # última página de botões aberta (0 a 3)
    type: int
    initial_value: "0"
  - id: tela_dim         # tela esmaecida pelo "Timeout Dimming"
    type: bool
    initial_value: "false"
  - id: dormindo         # protetor de tela aberto ("Timeout Sleep")
    type: bool
    initial_value: "false"
  - id: pagina_nome      # nome da página aberta (entidade "Current Page")
    type: std::string
    initial_value: '"@PRINCIPAL@"'
  - id: disp_sel         # dispositivo aberto nos detalhes (-1 = nenhum)
    type: int
    initial_value: "-1"
  - id: ar_alvo          # temperatura alvo mostrada no ar
    type: float
    initial_value: "NAN"
  - id: ar_ms            # último ajuste de temperatura feito no painel
    type: uint32_t
    initial_value: "0"
  - id: k_preset
    type: int
    initial_value: "2700"
""")

# ------------------------------------------------------------------ sensores
def gatilho_card(i):
    return f"""      - script.execute: {{ id: atualizar_card, idx: {i} }}"""


def gatilho_sinc(i):
    return f"""      - if:
          condition:
            lambda: return id(luz_sel) == {i};
          then:
            - script.execute: {{ id: sincronizar, idx: {i} }}"""


w("""# ---------------------------------------------------------------------------
# Estado das luzes vindo do Home Assistant
# ---------------------------------------------------------------------------
binary_sensor:""")
for i, l in enumerate(LUZES):
    w(f"""  - platform: homeassistant
    entity_id: {l[1]}
    id: ha_{l[0]}
    on_state:
{gatilho_card(i)}""")

if PT_ACORDAR:
    w("  # Sensores de acordar (protetor de tela)")
for n, e in enumerate(PT_ACORDAR):
    w(f"""  - platform: homeassistant
    entity_id: {e}
    id: bs_acordar_{n}
    internal: true
    on_press:
      - script.execute: acordar_sensor
    on_release:
      - lambda: if (!({ACORDADO})) lv_display_trigger_activity(nullptr);   # volta a contar os tempos""")

w("\nsensor:")
if PT_TEMP:
    w(f"""  - platform: homeassistant
    entity_id: {PT_TEMP['entidade']}
    id: pt_temp
    internal: true
    on_value:
      - lambda: |-
          if (std::isnan(x)) lv_label_set_text(id(pt_temp_val), "--");
          else lv_label_set_text_fmt(id(pt_temp_val), "%.1f {PT_TEMP['unidade']}", x);""")
for n, l in enumerate(PT_LINHAS):
    if l["numero"]:
        w(f"""  - platform: homeassistant
    entity_id: {l['entidade']}
    attribute: {l['numero']}
    id: ptn_{l['chave']}
    internal: true
    on_value:
      - script.execute: {{ id: atualizar_linha, c: {n} }}""")
for c in RESUMO:
    if c["numero"]:
        w(f"""  - platform: homeassistant
    entity_id: {c['entidade']}
    attribute: {c['numero']}
    id: rn_{c['chave']}
    internal: true
    on_value:
      - script.execute: {{ id: atualizar_resumo, c: {RESUMO.index(c)} }}""")
for i, l in enumerate(LUZES):
    if l[5]:
        w(f"""  - platform: homeassistant
    entity_id: {l[1]}
    attribute: brightness
    id: br_{l[0]}
    internal: true
    on_value:
{gatilho_card(i)}""")
    if l[6]:
        w(f"""  - platform: homeassistant
    entity_id: {l[1]}
    attribute: color_temp_kelvin
    id: k_{l[0]}
    internal: true
    on_value:
{gatilho_sinc(i)}""")


def gat_disp(d):
    return f"""      - script.execute: {{ id: atualizar_disp, d: {d} }}"""


# sensores numéricos dos dispositivos
for d, m in enumerate(MEDIA):
    w(f"""  - platform: homeassistant
    entity_id: {m[1]}
    attribute: supported_features
    id: mf_{m[0]}
    internal: true
    on_value:
{gat_disp(d)}""")
    if m[5]:
        w(f"""  - platform: homeassistant
    entity_id: {m[1]}
    attribute: volume_level
    id: mv_{m[0]}
    internal: true
    on_value:
{gat_disp(d)}""")
w(f"""@@AR<
  - platform: homeassistant
    entity_id: {AR[1]}
    attribute: temperature
    id: cl_temp
    internal: true
    on_value:
{gat_disp(D_AR)}
@@AR>
@@PE<
  - platform: homeassistant
    entity_id: {PERSIANA[1]}
    attribute: current_position
    id: cv_pos
    internal: true
    on_value:
{gat_disp(D_PE)}
@@PE>""")

w("""
text_sensor:
  # Entidades no Home Assistant: mesmos nomes do NSPanel Essential
  - platform: template
    id: pagina_atual
    name: Current Page
    icon: mdi:tablet-dashboard
    update_interval: never
  - platform: template
    id: entidade_detalhe
    name: Detailed Entity
    icon: mdi:tablet-dashboard
    update_interval: never
  - platform: template
    id: nome_dispositivo
    name: Device Name
    icon: mdi:identifier
    entity_category: diagnostic
    update_interval: never
  - platform: template
    id: versao_firmware
    name: "Version - Firmware"
    icon: mdi:tag-text-outline
    entity_category: diagnostic
    update_interval: never
""")
for n, l in enumerate(PT_LINHAS):
    w(f"""  - platform: homeassistant
    entity_id: {l['entidade']}
    id: pt_{l['chave']}
    internal: true
    on_value:
      - script.execute: {{ id: atualizar_linha, c: {n} }}""")
for n, c in enumerate(RESUMO):
    w(f"""  - platform: homeassistant
    entity_id: {c['entidade']}
    id: rs_{c['chave']}
    internal: true
    on_value:
      - script.execute: {{ id: atualizar_resumo, c: {n} }}""")
for n, b in enumerate(SIMPLES):
    w(f"""  - platform: homeassistant
    entity_id: {b['entidade']}
    id: st_{b['chave']}
    internal: true
    on_value:
      - script.execute: {{ id: atualizar_simples, s: {n} }}""")
for i, l in enumerate(LUZES):
    if l[7]:
        w(f"""  - platform: homeassistant
    entity_id: {l[1]}
    attribute: rgb_color
    id: rgb_{l[0]}
    internal: true
    on_value:
{gatilho_sinc(i)}
  - platform: homeassistant
    entity_id: {l[1]}
    attribute: color_mode
    id: modo_{l[0]}
    internal: true""")

# textos dos dispositivos
for d, m in enumerate(MEDIA):
    w(f"""  - platform: homeassistant
    entity_id: {m[1]}
    id: ms_{m[0]}
    internal: true
    on_value:
{gat_disp(d)}
  - platform: homeassistant
    entity_id: {m[1]}
    attribute: media_title
    id: mt_{m[0]}
    internal: true
    on_value:
{gat_disp(d)}
  - platform: homeassistant
    entity_id: {m[1]}
    attribute: media_artist
    id: ma_{m[0]}
    internal: true
    on_value:
{gat_disp(d)}
  - platform: homeassistant
    entity_id: {m[1]}
    attribute: entity_picture
    id: mp_{m[0]}
    internal: true
    on_value:
{gat_disp(d)}""")
w(f"""@@AR<
  - platform: homeassistant
    entity_id: {AR[1]}
    id: cl_estado
    internal: true
    on_value:
{gat_disp(D_AR)}
  - platform: homeassistant
    entity_id: {AR[1]}
    attribute: fan_mode
    id: cl_fan
    internal: true
    on_value:
{gat_disp(D_AR)}
  - platform: homeassistant
    entity_id: {AR[1]}
    attribute: swing_mode
    id: cl_swing
    internal: true
    on_value:
{gat_disp(D_AR)}
@@AR>
@@PE<
  - platform: homeassistant
    entity_id: {PERSIANA[1]}
    id: cv_estado
    internal: true
    on_value:
{gat_disp(D_PE)}
@@PE>""")

# ------------------------------------------------------------------ scripts
w(f"""
# ---------------------------------------------------------------------------
# Scripts
# ---------------------------------------------------------------------------
script:
  - id: alternar
    parameters:
      idx: int
    then:
      - homeassistant.action:
          action: light.toggle
          data:
            entity_id: {ent_lambda("idx")}

  # Espera um pouco após o 1º toque; se não vier o 2º, faz a ação do toque simples
  - id: espera_toque
    mode: restart
    parameters:
      b: int
    then:
      - delay: 400ms
      - lambda: |-
          id(ult_idx) = -1;
          id(toque_executar).execute(b, false);

  # O que um toque faz em cada botão: alternar, abrir os detalhes ou a ação personalizada (no HA)
  - id: toque_executar
    mode: parallel
    parameters:
      b: int
      duplo: bool
    then:
      - lambda: |-
{ind(TOQUE_EXECUTAR, 10)}

  - id: abrir_detalhe
    parameters:
      idx: int
    then:
      - lambda: |-
{ind(ABRIR, 10)}
      - script.execute:
          id: sincronizar
          idx: !lambda return idx;
      - lvgl.page.show: pagina_detalhe

  - id: fechar_detalhe
    then:
      - lambda: |-
          id(luz_sel) = -1;
          id(disp_sel) = -1;
          id(entidade_detalhe).publish_state("");
      - script.execute: mostrar_grade

  # Mostra a última página de botões aberta
  - id: mostrar_grade
    then:
{ind(cadeia_grade(None), 6)}

  # Vai para uma página de nível principal ("buttonpage01" a "buttonpage04" ou "resumo"), fechando os detalhes
  - id: ir_pagina
    mode: restart
    parameters:
      nome: string
    then:
      - lambda: |-
          id(luz_sel) = -1;
          id(disp_sel) = -1;
          id(entidade_detalhe).publish_state("");
{ind(IR_PAGINA_GRADE, 10)}
      - if:
          condition:
            lambda: return nome == "resumo";
          then:
            - lvgl.page.show: pagina_info
          else:
            - script.execute: mostrar_grade

  # Entidade "Current Page": a página aberta, ou "screensaver" com a tela dormindo
  - id: publicar_pagina
    then:
      - lambda: |-
          id(pagina_atual).publish_state(id(dormindo) ? std::string("screensaver") : id(pagina_nome));

  # Brilho conforme o estado da tela: em uso, esmaecida ou dormindo (0 = apagada)
  - id: aplicar_brilho
    then:
      - lambda: |-
          float b;
          if (id(dormindo)) {{
            b = id(brilho_sono).state;
            if (std::isnan(b)) b = 0;
          }} else if (id(tela_dim)) {{
            b = id(brilho_dim).state;
            if (std::isnan(b)) b = 25;
          }} else {{
            b = id(brilho_tela).state;
            if (std::isnan(b)) b = 100;
          }}
          auto call = (b > 0) ? id(backlight).turn_on() : id(backlight).turn_off();
          if (b > 0) call.set_brightness(b / 100.0f);
          call.perform();

  # "Timeout Sleep": abre o protetor de tela, no brilho de "Display Brightness Sleep"
  - id: dormir
    mode: single
    then:
      - if:
          condition:
            lambda: return !id(dormindo) && !({ACORDADO});
          then:
            - lambda: |-
                id(tela_dim) = false;
                id(dormindo) = true;
                id(luz_sel) = -1;
                id(disp_sel) = -1;
                id(entidade_detalhe).publish_state("");
            - lvgl.page.show: {{ id: pagina_protetor, animation: FADE_IN, time: 400ms }}
            - script.execute: atualizar_relogio
            - script.execute: publicar_pagina
            - script.execute: aplicar_brilho

  # Um toque no protetor de tela (ou um sensor de acordar): volta na página de "Wake-up page", no brilho normal
  - id: acordar
    mode: single
    then:
      - lambda: |-
          id(tela_dim) = false;
          id(dormindo) = false;
      - script.execute:
          id: ir_pagina
          nome: !lambda return id(pagina_acordar).current_option().str();
      - script.execute: publicar_pagina
      - script.execute: aplicar_brilho

  - id: acordar_sensor
    then:
      - lambda: lv_display_trigger_activity(nullptr);
      - if:
          condition:
            lambda: return id(dormindo);
          then:
            - script.execute: acordar
          else:
            - if:
                condition:
                  lambda: return id(tela_dim);
                then:
                  - lambda: id(tela_dim) = false;
                  - script.execute: aplicar_brilho

  - id: atualizar_card
    mode: queued
    max_runs: 20
    parameters:
      idx: int
    then:
      - lambda: |-
{ind(ATUALIZAR_CARD, 10)}

  - id: sincronizar
    mode: queued
    max_runs: 20
    parameters:
      idx: int
    then:
      - lambda: |-
{ind(SINC, 10)}

  - id: aplicar_preset
    parameters:
      n: int
    then:
      - lambda: |-
{ind(PRESET, 10)}

  # Envia a cor escolhida (com pequena espera para não inundar o HA)
  - id: enviar_cor
    mode: restart
    then:
      - delay: 400ms
      - homeassistant.action:
          action: light.turn_on
          data:
            entity_id: {ent_lambda("id(luz_sel)")}
          data_template:
            rgb_color: "{{{{ [r|int, g|int, b|int] }}}}"
          variables:
            r: !lambda return to_string(id(cor_r));
            g: !lambda return to_string(id(cor_g));
            b: !lambda return to_string(id(cor_b));

  - id: enviar_temp
    mode: restart
    then:
      - homeassistant.action:
          action: light.turn_on
          data:
            entity_id: {ent_lambda("id(luz_sel)")}
            color_temp_kelvin: !lambda return to_string(id(k_preset));
""")

AR_TOGGLE = "!lambda 'return std::string(d < " + str(NM) + " ? \"media_player.toggle\" : (d == " + str(D_AR) + " ? \"climate.toggle\" : \"cover.toggle\"));'"
w(f"""
  # ---------------- botões simples (nem luz, nem mídia, ar ou persiana)
{SCRIPTS_SIMPLES}
  # Ação personalizada: avisa o HA, e a automação do blueprint executa a ação configurada no botão
  - id: acao_personalizada
    parameters:
      b: int
    then:
      - homeassistant.event:
          event: esphome.guition_essential
          data:
            tipo: botao
            painel: ${{name}}
            botao: !lambda 'static const char *const p_bnome[] = {BOTAO_NOMES}; return std::string(p_bnome[b]);'
            entidade: !lambda 'static const char *const p_bent[] = {BOTAO_ENTS}; return std::string(p_bent[b]);'

  # ---------------- dispositivos (mídia, ar e persiana)
@@DISP<
  - id: alternar_disp
    parameters:
      d: int
    then:
      - homeassistant.action:
          action: {AR_TOGGLE}
          data:
            entity_id: {dent_lambda("d")}

  - id: abrir_disp
    parameters:
      d: int
    then:
      - lambda: |-
{ind(ABRIR_DISP, 10)}
      - script.execute:
          id: sinc_disp
          d: !lambda return d;
{ind(cadeia_disp(), 6)}

  - id: atualizar_disp
    mode: queued
    max_runs: 20
    parameters:
      d: int
    then:
      - lambda: |-
{ind(ATUALIZAR_DISP, 10)}

  - id: sinc_disp
    mode: queued
    max_runs: 20
    parameters:
      d: int
    then:
      - lambda: |-
{ind(SINC_DISP, 10)}
@@DISP>

@@MEDIA<
  - id: media_acao
    mode: queued
    parameters:
      acao: string
    then:
      - homeassistant.action:
          action: !lambda return acao;
          data:
            entity_id: {ment_lambda()}
@@MEDIA>

  - id: abrir_config
    then:
      - script.execute: sinc_config
      - lvgl.page.show: {{ id: pagina_config, animation: MOVE_LEFT, time: 220ms }}

  - id: sinc_config
    then:
      - lambda: |-
{ind(SINC_CONFIG, 10)}

{SCRIPTS_RESUMO}
{SCRIPTS_LINHAS}
  - id: atualizar_relogio
    then:
      - lambda: |-
{ind(RELOGIO, 10)}

@@AR<
  - id: enviar_ar_temp
    mode: restart
    then:
      - delay: 800ms
      - homeassistant.action:
          action: climate.set_temperature
          data:
            entity_id: {AR[1]}
            temperature: !lambda return to_string((int) lroundf(id(ar_alvo)));

  - id: ajustar_ar
    parameters:
      passo: int
    then:
      - lambda: |-
          float t = id(ar_alvo);
          if (std::isnan(t)) t = 23;
          t += passo;
          if (t < {AR[5]}) t = {AR[5]};
          if (t > {AR[6]}) t = {AR[6]};
          id(ar_alvo) = t;
          id(ar_ms) = millis();
          lv_label_set_text_fmt(id(ar_temp_txt), "%d°", (int) lroundf(t));
      - script.execute: enviar_ar_temp
@@AR>
""")


# ------------------------------------------------------------------ LVGL
w("""# ---------------------------------------------------------------------------
# Interface (LVGL)
# ---------------------------------------------------------------------------
lvgl:
  id: lvgl_comp
  displays: [tela]
  touchscreens: [toque]
  buffer_size: 25%
  rotation: 90            # cabo USB para baixo
  on_idle:
    # tempos sem toque, como no NSPanel (0 = nunca)
    # "Timeout Page": volta à página principal
    - timeout: !lambda |-
        float t = id(tempo_pagina).state;
        if (std::isnan(t)) t = 15;
        if (t <= 0) return (uint32_t) 0xFFFFFFFF;
        return (uint32_t) (t * 1000);
      then:
        - if:
            condition:
              lambda: return !id(dormindo) && id(pagina_nome) != "@PRINCIPAL@";
            then:
              - script.execute:
                  id: ir_pagina
                  nome: "@PRINCIPAL@"
    # "Timeout Dimming": esmaece a tela
    - timeout: !lambda |-
        float t = id(tempo_dim).state;
        if (std::isnan(t)) t = 30;
        if (t <= 0) return (uint32_t) 0xFFFFFFFF;
        return (uint32_t) (t * 1000);
      then:
        - if:
            condition:
              lambda: return !id(dormindo) && !id(tela_dim) && !(""" + ACORDADO + """);
            then:
              - lambda: id(tela_dim) = true;
              - script.execute: aplicar_brilho
    # "Timeout Sleep": dorme
    - timeout: !lambda |-
        float t = id(tempo_tela).state;
        if (std::isnan(t)) t = 60;
        if (t <= 0) return (uint32_t) 0xFFFFFFFF;
        return (uint32_t) (t * 1000);
      then:
        - if:
            condition:
              lambda: return !id(dormindo);
            then:
              - script.execute: dormir

  theme:
    button:
      bg_color: 0x16233D
      bg_opa: COVER
      radius: 16
      border_width: 1
      border_color: 0x2A3A5C
      shadow_width: 0
      text_color: 0x7E8BA3
      checked:
        bg_color: 0x1B2D4D
        border_width: 2
        border_color: 0x3BC9F5
        text_color: 0xFFC94D
      pressed:
        bg_color: 0x24375C

  style_definitions:
    - id: card_icone
      text_font: mdi_30
      align: TOP_MID
      y: 26
    - id: card_valor
      text_font: roboto_15
      text_color: 0xB8C4D8
      align: TOP_MID
      y: 62
    - id: card_nome
      text_font: roboto_17
      text_color: 0xFFFFFF
      align: BOTTOM_MID
      y: -24
    - id: card_amb
      text_font: roboto_15
      text_color: 0x8E9BB3
      align: BOTTOM_MID
      y: -5
    - id: painel
      bg_color: 0x16233D
      bg_opa: COVER
      radius: 16
      border_width: 1
      border_color: 0x2A3A5C
      pad_all: 8
    - id: texto_claro
      text_color: 0xE6ECF5
    - id: pilula
      radius: 22
      height: 44
      text_font: roboto_15
      text_color: 0xE6ECF5
    - id: bolinha
      width: 68
      height: 42
      radius: 21
      border_width: 2
      border_color: 0x2A3A5C
      bg_opa: COVER

  pages:
    # ---------------------------------------------------------------- grade
""")

CARD_ARC = """              - arc:
                  id: {aid}
                  align: TOP_MID
                  y: {y}
                  width: {tam}
                  height: {tam}
                  value: 0
                  adjustable: false
                  clickable: false
                  arc_width: 6
                  arc_color: 0x2A3A5C
                  indicator:
                    arc_width: 6
                    arc_color: 0x3BC9F5
                    arc_rounded: true
                  knob:
                    bg_opa: TRANSP
                    pad_all: 0"""

def grade(cid, colunas, linhas):
    return f"""                  - obj:
                      id: {cid}
                      width: 100%
                      height: 100%
                      bg_opa: TRANSP
                      border_width: 0
                      radius: 0
                      pad_all: 6
                      scrollable: false
                      layout:
                        type: grid
                        grid_columns: [{", ".join(["fr(1)"] * colunas)}]
                        grid_rows: [{", ".join(["fr(1)"] * linhas)}]
                        pad_row: 6
                        pad_column: 6
                      widgets:"""

def info_tiles(suf):
    out = []
    for c in RESUMO:
        n = RESUMO.index(c)
        if c["acao"]:
            acao = f"\n              - script.execute: {{ id: acao_personalizada, b: {NB + n} }}"
        elif ACAO_RESUMO.get(c["dominio"]):
            acao = f"\n              - script.execute: {{ id: alternar_resumo, c: {n} }}"
        else:
            acao = ""
        if acao:
            acao = "\n            pressed:\n              bg_color: 0x24375C\n            on_click:" + acao
        out.append(f"""        - obj:
            id: info_{c['chave']}{suf}
            styles: painel
            grid_cell_column_pos: {c['n'] % 3}
            grid_cell_row_pos: {c['n'] // 3}
            grid_cell_x_align: STRETCH
            grid_cell_y_align: STRETCH
            scrollable: false
            widgets:
              - label: {{ id: info_{c['chave']}_ic{suf}, align: TOP_LEFT, x: 0, y: 0, text_font: mdi_30, text_color: 0x8E9BB3, text: "${{{c['ic']}}}" }}
              - label: {{ align: TOP_LEFT, x: 36, y: 6, width: 100, long_mode: DOT, text_font: roboto_15, text_color: 0x8E9BB3, text: "{c['nome']}" }}
              - label:
                  id: info_{c['chave']}_val{suf}
                  align: BOTTOM_LEFT
                  x: 2
                  y: -2
                  width: 136
                  long_mode: DOT
                  text_font: roboto_20
                  styles: texto_claro
                  text: "--"{acao}""")
    return "\n".join(out)


def info_tela(suf):
    return f"""- obj:
    width: 100%
    height: 100%
    bg_opa: TRANSP
    border_width: 0
    radius: 0
    pad_all: 0
    scrollable: false
    widgets:
      - label:
          id: info_hora{suf}
          x: 18
          y: 6
          text_font: roboto_72
          styles: texto_claro
          text: "--:--"
      - label:
          x: 232
          y: 24
          width: 176
          long_mode: DOT
          text_font: roboto_17
          styles: texto_claro
          text: "{INFO_TITULO}"
      - label:
          id: info_data{suf}
          x: 232
          y: 50
          width: 176
          text_font: roboto_15
          text_color: 0x8E9BB3
          text: ""
      - button:
          align: TOP_RIGHT
          x: -12
          y: 12
          width: 56
          height: 56
          radius: 16
          widgets:
            - label: {{ align: CENTER, text_font: mdi_30, text_color: 0xE6ECF5, text: "${{ic_config}}" }}
          on_click:
            - script.execute: abrir_config
      - obj:
          x: 0
          y: 100
          width: 100%
          height: 380
          bg_opa: TRANSP
          border_width: 0
          radius: 0
          pad_all: 6
          scrollable: false
          layout:
            type: grid
            grid_columns: [fr(1), fr(1), fr(1)]
            grid_rows: [fr(1), fr(1), fr(1)]
            pad_row: 6
            pad_column: 6
          widgets:
{ind(info_tiles(suf), 4)}"""


def card(b):
    """Um botão da grade 4×3, na posição configurada."""
    n = BOTOES.index(b)
    k, nome, amb, ic = b["chave"], b["nome"], b["area"], b["ic"]
    if b["tipo"] == "luz":
        bid, extra = f"btn_{k}", CARD_ARC.format(aid="arc_" + k, y=6, tam=82) + "\n"
        val = f"val_{k}"
    elif b["tipo"] == "disp":
        bid, extra = f"btn_d_{k}", CARD_ARC.format(aid="arc_d_" + k, y=6, tam=82) + "\n"
        val = f"val_d_{k}"
    else:
        bid, extra, val = f"btn_s_{k}", "", f"val_s_{k}"
    if b["t1"] == NADA:
        click = ""
    elif b["t2"] == NADA:
        click = f"""
            on_click:
              - script.execute: {{ id: toque_executar, b: {n}, duplo: false }}"""
    else:
        click = """
            on_click:
              - lambda: |-
""" + ind(TOQUE_DUPLO_TMPL.replace("@B@", str(n)), 18)
    return f"""        - button:
            id: {bid}
            grid_cell_column_pos: {b["pos"] % COLUNAS}
            grid_cell_row_pos: {b["pos"] // COLUNAS}
            grid_cell_x_align: STRETCH
            grid_cell_y_align: STRETCH
            pad_all: 0
            widgets:
{extra}              - label: {{ styles: card_icone, text: "${{{ic}}}" }}
              - label: {{ id: {val}, styles: card_valor, text: "{"OFF" if b["tipo"] != "simples" else "--"}" }}
              - label: {{ styles: card_nome, text: "{nome}" }}
              - label: {{ styles: card_amb, text: "{amb}" }}{click}"""


def swipe(destino, anim, pag=None):
    """Ações de um deslize: cancela o toque em andamento e troca de página."""
    org = f"\n            id(pag_grade) = {pag};" if pag is not None else ""
    return f"""
        - lambda: |-
            lv_indev_wait_release(lv_indev_active());
            id(ult_idx) = -1;
            id(espera_toque).stop();{org}
        - lvgl.page.show: {{ id: {destino}, animation: {anim}, time: 220ms }}"""


for _i, pg in enumerate(PAGS):
    prox, ant = PAGS[(_i + 1) % len(PAGS)], PAGS[_i - 1]
    lados = "" if len(PAGS) == 1 else f"""
      on_swipe_left:{swipe(f"pagina_b{prox + 1}", "MOVE_LEFT", prox)}
      on_swipe_right:{swipe(f"pagina_b{ant + 1}", "MOVE_RIGHT", ant)}"""
    w(f"""    - id: pagina_b{pg + 1}
      bg_color: 0x0B1426
      scrollable: false
      pad_all: 6
      layout:
        type: grid
        grid_columns: [{", ".join(["fr(1)"] * COLUNAS)}]
        grid_rows: [{", ".join(["fr(1)"] * LINHAS)}]
        pad_row: 6
        pad_column: 6{lados}
      on_swipe_down:{swipe("pagina_info", "MOVE_BOTTOM")}
      widgets:
{chr(10).join(card(b) for b in BOTOES if b["pagina"] == pg)}
""")
w(f"""    - id: pagina_info
      bg_color: 0x0B1426
      scrollable: false
      pad_all: 0
      on_swipe_up:
        - lambda: lv_indev_wait_release(lv_indev_active());
{ind(cadeia_grade("MOVE_TOP"), 8)}
      widgets:
{ind(info_tela(""), 6)}
""")

# Página de detalhes (posições absolutas, tela 480x480)
dots = "\n".join(f"""              - button:
                  id: dot_{n}
                  styles: bolinha
                  bg_color: {PRESET_K[n][1]:#08x}
                  checked:
                    bg_color: {PRESET_K[n][1]:#08x}
                    border_width: 4
                    border_color: 0x3BC9F5
                  on_click:
                    - script.execute: {{ id: aplicar_preset, n: {n} }}""" for n in range(6))

w(f"""    # ------------------------------------------------------------- detalhes
    - id: pagina_detalhe
      bg_color: 0x0B1426
      scrollable: false
      pad_all: 0
      widgets:
        # Cabeçalho: nome | ligar/desligar | fechar
        - label:
            id: det_titulo
            x: 18
            y: 10
            width: 230
            long_mode: DOT
            text_font: roboto_24
            styles: texto_claro
            text: ""
        - label:
            id: det_sub
            x: 18
            y: 40
            width: 230
            long_mode: DOT
            text_font: roboto_13
            text_color: 0x7E8BA3
            text: ""
        - button:
            id: det_power
            styles: pilula
            align: TOP_RIGHT
            x: -74
            y: 10
            width: 140
            height: 48
            widgets:
              - label: {{ align: LEFT_MID, x: 6, text_font: mdi_30, text: "${{ic_desligar}}" }}
              - label: {{ id: det_power_txt, align: LEFT_MID, x: 44, text_font: roboto_15, text_color: 0xE6ECF5, text: "Ligar" }}
            on_click:
              - script.execute:
                  id: alternar
                  idx: !lambda return id(luz_sel);
        - button:
            id: det_fechar
            align: TOP_RIGHT
            x: -12
            y: 10
            width: 52
            height: 48
            radius: 14
            widgets:
              - label: {{ text_font: mdi_30, align: CENTER, text_color: 0xE6ECF5, text: "${{ic_fechar}}" }}
            on_click:
              - script.execute: fechar_detalhe

        # Área da esquerda: roda de cor / ícone
        - obj:
            id: det_esquerda
            styles: painel
            x: 12
            y: 68
            width: 318
            height: 342
            scrollable: false
            widgets:
              - color_picker:
                  id: det_cor
                  align: CENTER
                  wheel: true
                  sliders: [brightness]
                  width: 300
                  bg_opa: TRANSP
                  border_width: 0
                  shadow_width: 0
                  on_value:
                    - lambda: |-
                        if (millis() - id(sinc_ms) < 500) return;   // veio do HA, não reenviar
                        id(cor_r) = x.r;
                        id(cor_g) = x.g;
                        id(cor_b) = x.b;
                        id(enviar_cor).execute();

        # Coluna da direita: brilho
        - obj:
            id: det_bloco_brilho
            styles: painel
            x: 340
            y: 68
            width: 128
            height: 342
            scrollable: false
            widgets:
              - label: {{ id: det_brilho_txt, align: TOP_MID, y: 2, text_font: roboto_24, styles: texto_claro, text: "" }}
              - label: {{ align: TOP_MID, y: 30, text_font: roboto_13, text_color: 0x7E8BA3, text: "Brilho" }}
              - slider:
                  id: det_brilho
                  align: BOTTOM_MID
                  y: -4
                  width: 92
                  height: 270
                  min_value: 1
                  max_value: 100
                  radius: 22
                  bg_color: 0x2A3A5C
                  bg_opa: COVER
                  indicator:
                    bg_color: 0xF5E6C8
                    radius: 22
                  knob:
                    bg_opa: TRANSP
                    pad_all: 0
                  on_change:
                    - lambda: lv_label_set_text_fmt(id(det_brilho_txt), "%d%%", (int) x);
                  on_release:
                    - homeassistant.action:
                        action: light.turn_on
                        data:
                          entity_id: {ent_lambda("id(luz_sel)")}
                          brightness_pct: !lambda return to_string((int) x);

        # Temperaturas predefinidas
        - obj:
            id: det_dots
            x: 12
            y: 420
            width: 456
            height: 52
            bg_opa: TRANSP
            border_width: 0
            pad_all: 0
            scrollable: false
            layout:
              type: flex
              flex_flow: ROW
              flex_align_main: SPACE_EVENLY
              flex_align_cross: CENTER
            widgets:
{dots}
""")


# ------------------------------------------------------------------ páginas dos dispositivos
def cabecalho(pre, com_power=True):
    power = f"""        - button:
            id: {pre}_power
            styles: pilula
            align: TOP_RIGHT
            x: -74
            y: 10
            width: 140
            height: 48
            widgets:
              - label: {{ align: LEFT_MID, x: 6, text_font: mdi_30, text: "${{ic_desligar}}" }}
              - label: {{ id: {pre}_power_txt, align: LEFT_MID, x: 44, text_font: roboto_15, text_color: 0xE6ECF5, text: "Ligar" }}
            on_click:
              - script.execute:
                  id: alternar_disp
                  d: !lambda return id(disp_sel);
""" if com_power else ""
    return f"""        - label:
            id: {pre}_titulo
            x: 18
            y: 10
            width: 230
            long_mode: DOT
            text_font: roboto_24
            styles: texto_claro
            text: ""
        - label:
            id: {pre}_sub
            x: 18
            y: 40
            width: 230
            long_mode: DOT
            text_font: roboto_13
            text_color: 0x7E8BA3
            text: ""
{power}        - button:
            align: TOP_RIGHT
            x: -12
            y: 10
            width: 52
            height: 48
            radius: 14
            widgets:
              - label: {{ text_font: mdi_30, align: CENTER, text_color: 0xE6ECF5, text: "${{ic_fechar}}" }}
            on_click:
              - script.execute: fechar_detalhe
"""


def botao_redondo(bid, ic, x, y, tam, acao, fonte="mdi_48", extra=""):
    return f"""        - button:
            id: {bid}
            align: TOP_LEFT
            x: {x}
            y: {y}
            width: {tam}
            height: {tam}
            radius: {tam // 2}
            widgets:
              - label: {{ {extra}align: CENTER, text_font: {fonte}, text_color: 0xE6ECF5, text: "${{{ic}}}" }}
            on_click:
{acao}
"""


def m_acao(a):
    return f"""              - script.execute:
                  id: media_acao
                  acao: !lambda return std::string("{a}");"""


def m_tbotao(bid, ic, tam, acao, principal=False):
    cor = """
                  bg_color: 0x3BC9F5
                  border_width: 0
                  text_color: 0x0B1426
                  disabled:
                    bg_color: 0x2A3A5C
                    text_color: 0x46557A""" if principal else """
                  text_color: 0xE6ECF5
                  disabled:
                    text_color: 0x46557A
                    border_color: 0x1E2A44"""
    lid = "id: m_play_ic, " if bid == "m_play" else ""
    return f"""              - button:
                  id: {bid}
                  width: {tam}
                  height: {tam}
                  radius: {tam // 2}{cor}
                  widgets:
                    - label: {{ {lid}align: CENTER, text_font: mdi_48, text: "${{{ic}}}" }}
                  on_click:
{ind(m_acao(acao), 6)}"""


# ---- media player
w("@@MEDIA<")
w(f"""    # ------------------------------------------------------------- media player
    - id: pagina_media
      bg_color: 0x0B1426
      scrollable: false
      pad_all: 0
      widgets:
        - image:
            id: m_capa
            src: capa
            align: CENTER
            hidden: true
        - obj:
            id: m_veu
            x: 0
            y: 0
            width: 100%
            height: 100%
            radius: 0
            border_width: 0
            bg_color: 0x000000
            bg_opa: 45%
            scrollable: false
            clickable: false
{cabecalho("m")}
        - obj:
            styles: painel
            bg_opa: 55%
            x: 12
            y: 68
            width: 456
            height: 230
            scrollable: false
            widgets:
              - label:
                  id: m_musica
                  align: TOP_MID
                  y: 16
                  width: 420
                  long_mode: DOT
                  text_align: CENTER
                  text_font: roboto_24
                  styles: texto_claro
                  text: ""
              - label:
                  id: m_artista
                  align: TOP_MID
                  y: 50
                  width: 420
                  long_mode: DOT
                  text_align: CENTER
                  text_font: roboto_15
                  text_color: 0x8E9BB3
                  text: ""
              - obj:
                  id: m_transporte
                  align: BOTTOM_MID
                  y: -6
                  width: 430
                  height: 110
                  bg_opa: TRANSP
                  border_width: 0
                  pad_all: 0
                  scrollable: false
                  layout:
                    type: flex
                    flex_flow: ROW
                    flex_align_main: SPACE_EVENLY
                    flex_align_cross: CENTER
                  widgets:
{ind(m_tbotao("m_ant", "ic_ant", 80, "media_player.media_previous_track"), 6)}
{ind(m_tbotao("m_play", "ic_play", 100, "media_player.media_play_pause", principal=True), 6)}
{ind(m_tbotao("m_prox", "ic_prox", 80, "media_player.media_next_track"), 6)}
{ind(m_tbotao("m_stop", "ic_parar", 80, "media_player.media_stop"), 6)}

        # Volume com barra (caixas de som)
        - obj:
            id: m_bloco_vol
            styles: painel
            bg_opa: 55%
            x: 12
            y: 308
            width: 456
            height: 120
            scrollable: false
            widgets:
              - label: {{ align: LEFT_MID, x: 8, text_font: mdi_30, text_color: 0xB8C4D8, text: "${{ic_vol}}" }}
              - label: {{ id: m_vol_txt, align: RIGHT_MID, x: -8, text_font: roboto_17, styles: texto_claro, text: "" }}
              - slider:
                  id: m_vol
                  align: CENTER
                  x: -6
                  width: 300
                  height: 56
                  min_value: 0
                  max_value: 100
                  radius: 22
                  bg_color: 0x2A3A5C
                  bg_opa: COVER
                  indicator:
                    bg_color: 0xF5E6C8
                    radius: 22
                  knob:
                    bg_opa: TRANSP
                    pad_all: 0
                  on_change:
                    - lambda: lv_label_set_text_fmt(id(m_vol_txt), "%d%%", (int) x);
                  on_release:
                    - homeassistant.action:
                        action: media_player.volume_set
                        data:
                          entity_id: {ment_lambda()}
                          volume_level: !lambda return str_sprintf("%.2f", x / 100.0f);

        # Volume com botões (TV)
        - obj:
            id: m_bloco_passo
            styles: painel
            bg_opa: 55%
            x: 12
            y: 308
            width: 456
            height: 120
            scrollable: false
            widgets:
              - button:
                  styles: pilula
                  align: LEFT_MID
                  x: 10
                  width: 200
                  height: 84
                  radius: 20
                  widgets:
                    - label: {{ align: CENTER, text_font: mdi_48, text_color: 0xE6ECF5, text: "${{ic_vol_menos}}" }}
                  on_click:
{ind(m_acao("media_player.volume_down"), 6)}
              - button:
                  styles: pilula
                  align: RIGHT_MID
                  x: -10
                  width: 200
                  height: 84
                  radius: 20
                  widgets:
                    - label: {{ align: CENTER, text_font: mdi_48, text_color: 0xE6ECF5, text: "${{ic_vol_mais}}" }}
                  on_click:
{ind(m_acao("media_player.volume_up"), 6)}
""")

# ---- ar-condicionado
modos = "\n".join(f"""              - button:
                  id: ar_modo_{n}
                  width: 80
                  height: 86
                  radius: 16
                  checked:
                    bg_color: 0x1B2D4D
                    border_width: 2
                    border_color: 0x3BC9F5
                    text_color: 0x3BC9F5
                  widgets:
                    - label: {{ align: TOP_MID, y: 8, text_font: mdi_30, text: "${{{ic}}}" }}
                    - label: {{ align: BOTTOM_MID, y: -8, text_font: roboto_13, text: "{nome}" }}
                  on_click:
                    - homeassistant.action:
                        action: climate.set_hvac_mode
                        data:
                          entity_id: {AR[1]}
                          hvac_mode: "{modo}\"""" for n, (modo, ic, nome) in enumerate(AR_MODOS))
fans = "\n".join(f"""              - button:
                  id: ar_fan_{n}
                  width: 80
                  height: 44
                  radius: 22
                  checked:
                    bg_color: 0x1B2D4D
                    border_width: 2
                    border_color: 0x3BC9F5
                    text_color: 0x3BC9F5
                  widgets:
                    - label: {{ align: CENTER, text_font: roboto_15, text: "{nome}" }}
                  on_click:
                    - homeassistant.action:
                        action: climate.set_fan_mode
                        data:
                          entity_id: {AR[1]}
                          fan_mode: "{modo}\"""" for n, (modo, nome) in enumerate(AR_FANS))

LINHA = """            layout:
              type: flex
              flex_flow: ROW
              flex_align_main: SPACE_EVENLY
              flex_align_cross: CENTER"""

swings = "\n".join(f"""              - button:
                  id: ar_swing_{n}
                  align: RIGHT_MID
                  x: {-10 - (len(AR_SWING) - 1 - n) * 160}
                  width: 150
                  height: 46
                  radius: 23
                  checked:
                    bg_color: 0x1B2D4D
                    border_width: 2
                    border_color: 0x3BC9F5
                    text_color: 0x3BC9F5
                  widgets:
                    - label: {{ align: CENTER, text_font: roboto_15, text: "{nome}" }}
                  on_click:
                    - homeassistant.action:
                        action: climate.set_swing_mode
                        data:
                          entity_id: {AR[1]}
                          swing_mode: "{modo}\"""" for n, (modo, nome) in enumerate(AR_SWING))

w("@@MEDIA>")
w("@@AR<")
w(f"""    # ------------------------------------------------------------- ar-condicionado
    - id: pagina_ar
      bg_color: 0x0B1426
      scrollable: false
      pad_all: 0
      widgets:
{cabecalho("ar")}
        - obj:
            styles: painel
            x: 12
            y: 66
            width: 456
            height: 124
            scrollable: false
            widgets:
              - button:
                  align: LEFT_MID
                  x: 14
                  width: 88
                  height: 88
                  radius: 44
                  widgets:
                    - label: {{ align: CENTER, text_font: mdi_48, text_color: 0xE6ECF5, text: "${{ic_menos}}" }}
                  on_click:
                    - script.execute: {{ id: ajustar_ar, passo: -1 }}
              - label:
                  id: ar_temp_txt
                  align: CENTER
                  text_font: roboto_72
                  styles: texto_claro
                  text: "--°"
              - button:
                  align: RIGHT_MID
                  x: -14
                  width: 88
                  height: 88
                  radius: 44
                  widgets:
                    - label: {{ align: CENTER, text_font: mdi_48, text_color: 0xE6ECF5, text: "${{ic_mais}}" }}
                  on_click:
                    - script.execute: {{ id: ajustar_ar, passo: 1 }}
        - obj:
            styles: painel
            x: 12
            y: 198
            width: 456
            height: 100
            pad_all: 4
            scrollable: false
{LINHA}
            widgets:
{modos}
        - obj:
            styles: painel
            x: 12
            y: 306
            width: 456
            height: 82
            pad_top: 22
            pad_bottom: 4
            pad_left: 4
            pad_right: 4
            scrollable: false
{LINHA}
            widgets:
{fans}
        - label: {{ x: 24, y: 308, text_font: roboto_15, text_color: 0x8E9BB3, text: "Ventilação" }}
        - obj:
            styles: painel
            x: 12
            y: 396
            width: 456
            height: 76
            pad_all: 4
            scrollable: false
            widgets:
              - label: {{ align: LEFT_MID, x: 10, text_font: roboto_15, text_color: 0x8E9BB3, text: "Oscilação" }}
{swings}
""")

# ---- persiana
def pe_botao(ic, nome, y, acao):
    return f"""        - button:
            styles: pilula
            x: 40
            y: {y}
            width: 160
            height: 88
            radius: 20
            widgets:
              - label: {{ align: LEFT_MID, x: 10, text_font: mdi_48, text_color: 0xE6ECF5, text: "${{{ic}}}" }}
              - label: {{ align: LEFT_MID, x: 66, text_font: roboto_17, text_color: 0xE6ECF5, text: "{nome}" }}
            on_click:
              - homeassistant.action:
                  action: {acao}
                  data:
                    entity_id: {PERSIANA[1]}
"""

w("@@AR>")
w("@@PE<")
w(f"""    # ------------------------------------------------------------- persiana
    - id: pagina_persiana
      bg_color: 0x0B1426
      scrollable: false
      pad_all: 0
      widgets:
{cabecalho("pe", com_power=False)}
{pe_botao("ic_subir", "Abrir", 72, "cover.open_cover")}
{pe_botao("ic_parar", "Parar", 172, "cover.stop_cover")}
{pe_botao("ic_descer", "Fechar", 272, "cover.close_cover")}
        - obj:
            styles: painel
            x: 250
            y: 68
            width: 170
            height: 326
            scrollable: false
            widgets:
              - label: {{ id: pe_pos_txt, align: TOP_MID, y: 2, text_font: roboto_24, styles: texto_claro, text: "" }}
              - label: {{ align: TOP_MID, y: 30, text_font: roboto_13, text_color: 0x7E8BA3, text: "Abertura" }}
              - slider:
                  id: pe_pos
                  align: BOTTOM_MID
                  y: -4
                  width: 110
                  height: 256
                  min_value: 0
                  max_value: 100
                  radius: 22
                  bg_color: 0x2A3A5C
                  bg_opa: COVER
                  indicator:
                    bg_color: 0xF5E6C8
                    radius: 22
                  knob:
                    bg_opa: TRANSP
                    pad_all: 0
                  on_change:
                    - lambda: lv_label_set_text_fmt(id(pe_pos_txt), "%d%%", (int) x);
                  on_release:
                    - homeassistant.action:
                        action: cover.set_cover_position
                        data:
                          entity_id: {PERSIANA[1]}
                          position: !lambda return to_string((int) x);
""")


pe_pres = "\n".join(f"""              - button:
                  id: pe_pre_{n}
                  width: 78
                  height: 42
                  radius: 21
                  bg_color: 0x24375C
                  border_width: 2
                  border_color: 0x2A3A5C
                  checked:
                    bg_color: 0x24375C
                    border_width: 4
                    border_color: 0x3BC9F5
                  widgets:
                    - label: {{ align: CENTER, text_font: roboto_15, text_color: 0xE6ECF5, text: "{v}%" }}
                  on_click:
                    - homeassistant.action:
                        action: cover.set_cover_position
                        data:
                          entity_id: {PERSIANA[1]}
                          position: "{v}\"""" for n, v in enumerate(PE_PRESETS))
w(f"""        - obj:
            id: pe_presets
            x: 12
            y: 412
            width: 456
            height: 56
            bg_opa: TRANSP
            border_width: 0
            pad_all: 0
            scrollable: false
{LINHA}
            widgets:
{pe_pres}
""")


# ------------------------------------------------------------------ configurações da tela
w("@@PE>")
# ------------------------------------------------------------------ protetor de tela
_pt_itens = []
if PT_TEMP:
    _pt_itens.append(f"""            - obj:
                align: TOP_MID
                y: {PT_Y_TEMP}
                width: 220
                height: 40
                bg_opa: TRANSP
                border_width: 0
                pad_all: 0
                scrollable: false
                widgets:
                  - label: {{ align: LEFT_MID, x: 30, text_font: mdi_30, text_color: 0x{PT_COR_RELOGIO}, text: "${{{PT_TEMP['ic']}}}" }}
                  - label: {{ id: pt_temp_val, align: LEFT_MID, x: 70, text_font: roboto_24, text_color: 0x{PT_COR_RELOGIO}, text: "--" }}""")
for l, y in zip(PT_LINHAS, PT_Y_LINHAS):
    _pt_itens.append(f"""            - obj:
                align: TOP_MID
                y: {y}
                width: 400
                height: 38
                bg_opa: TRANSP
                border_width: 0
                pad_all: 0
                scrollable: false
                widgets:
                  - label: {{ align: LEFT_MID, width: 190, long_mode: DOT, text_font: roboto_20, text_color: 0x5E6B83, text: "{l['nome']}" }}
                  - label: {{ id: pt_{l['chave']}_val, align: RIGHT_MID, width: 200, long_mode: DOT, text_align: RIGHT, text_font: roboto_20, text_color: 0x{PT_COR_RELOGIO}, text: "--" }}""")
_pt_itens = ("\n" + "\n".join(_pt_itens)) if _pt_itens else ""
w(f"""    # ------------------------------------------------------------- protetor de tela
    - id: pagina_protetor
      bg_color: 0x{PT_COR_FUNDO}
      scrollable: false
      pad_all: 0
      widgets:
        - obj:
            id: pt_bloco
            x: 0
            y: {PT_POSICOES[0]}
            width: 480
            height: {PT_ALTURA}
            bg_opa: TRANSP
            border_width: 0
            radius: 0
            pad_all: 0
            scrollable: false
            widgets:
            - label: {{ id: pt_hora, align: TOP_MID, y: 0, text_font: roboto_120, text_color: 0x{PT_COR_RELOGIO}, text: "--:--" }}
            - label: {{ id: pt_data, align: TOP_MID, y: {PT_Y_DATA}, text_font: roboto_24, text_color: 0x{PT_COR_RELOGIO}, text: "" }}{_pt_itens}
""")

w(f"""    # ------------------------------------------------------------- configurações
    - id: pagina_config
      bg_color: 0x0B1426
      scrollable: false
      pad_all: 0
      widgets:
        - label:
            x: 18
            y: 10
            text_font: roboto_24
            styles: texto_claro
            text: "Configurações"
        - label:
            x: 18
            y: 40
            text_font: roboto_13
            text_color: 0x7E8BA3
            text: "Tela do painel"
        - button:
            align: TOP_RIGHT
            x: -12
            y: 10
            width: 52
            height: 48
            radius: 14
            widgets:
              - label: {{ text_font: mdi_30, align: CENTER, text_color: 0xE6ECF5, text: "${{ic_fechar}}" }}
            on_click:
              - lvgl.page.show: {{ id: pagina_info, animation: MOVE_RIGHT, time: 220ms }}

        # Brilho
        - obj:
            styles: painel
            x: 12
            y: 76
            width: 456
            height: 170
            scrollable: false
            widgets:
              - label: {{ align: TOP_LEFT, x: 4, y: 4, text_font: mdi_30, text_color: 0x8E9BB3, text: "${{ic_brilho}}" }}
              - label: {{ align: TOP_LEFT, x: 44, y: 8, text_font: roboto_20, text_color: 0x8E9BB3, text: "Brilho" }}
              - label: {{ id: cfg_brilho_txt, align: TOP_RIGHT, x: -6, y: 4, text_font: roboto_24, styles: texto_claro, text: "" }}
              - slider:
                  id: cfg_brilho
                  align: BOTTOM_MID
                  y: -14
                  width: 400
                  height: 56
                  min_value: 1
                  max_value: 100
                  radius: 22
                  bg_color: 0x2A3A5C
                  bg_opa: COVER
                  indicator:
                    bg_color: 0xF5E6C8
                    radius: 22
                  knob:
                    bg_opa: TRANSP
                    pad_all: 0
                  on_change:
                    - lambda: lv_label_set_text_fmt(id(cfg_brilho_txt), "%d%%", (int) x);
                    - light.turn_on:
                        id: backlight
                        transition_length: 0s
                        brightness: !lambda return x / 100.0f;
                  on_release:
                    - number.set:
                        id: brilho_tela
                        value: !lambda return x;

        # Tempo para apagar
        - obj:
            styles: painel
            x: 12
            y: 258
            width: 456
            height: 170
            scrollable: false
            widgets:
              - label: {{ align: TOP_LEFT, x: 4, y: 4, text_font: mdi_30, text_color: 0x8E9BB3, text: "${{ic_tempo}}" }}
              - label: {{ align: TOP_LEFT, x: 44, y: 8, text_font: roboto_20, text_color: 0x8E9BB3, text: "Apagar a tela após" }}
              - label: {{ id: cfg_tempo_txt, align: TOP_RIGHT, x: -6, y: 4, text_font: roboto_24, styles: texto_claro, text: "" }}
              - slider:
                  id: cfg_tempo
                  align: BOTTOM_MID
                  y: -14
                  width: 400
                  height: 56
                  min_value: 0
                  max_value: {len(TEMPOS) - 1}
                  radius: 22
                  bg_color: 0x2A3A5C
                  bg_opa: COVER
                  indicator:
                    bg_color: 0x3BC9F5
                    radius: 22
                  knob:
                    bg_opa: TRANSP
                    pad_all: 0
                  on_change:
                    - lambda: |-
                        static const char *const p_ttxt[] = {TEMPO_TXT};
                        int i = (int) x;
                        if (i < 0) i = 0;
                        if (i > {len(TEMPOS) - 1}) i = {len(TEMPOS) - 1};
                        lv_label_set_text(id(cfg_tempo_txt), p_ttxt[i]);
                  on_release:
                    - number.set:
                        id: tempo_tela
                        value: !lambda |-
                          static const int p_tval[] = {TEMPO_VAL};
                          int i = (int) x;
                          if (i < 0) i = 0;
                          if (i > {len(TEMPOS) - 1}) i = {len(TEMPOS) - 1};
                          return p_tval[i];
""")

texto = "\n".join(out).replace("@PRINCIPAL@", PAGINA_PRINCIPAL).replace("@VERSAO@", VERSAO)


def com_on_load(m):
    """Cada página, ao abrir, registra o nome dela para a entidade "Current Page"."""
    grade = re.fullmatch(r"pagina_b(\d)", m.group(1))
    guarda = f" id(pag_grade) = {int(grade.group(1)) - 1};" if grade else ""
    return m.group(0) + f"""      on_load:
        - lambda: id(pagina_nome) = "{PAGINAS[m.group(1)]}";{guarda}
        - script.execute: publicar_pagina
"""


_subs = "".join(f'  {k}: "\\U000{cp}"\n' for cp, k in sorted(ICONES_NOVOS.items(), key=lambda x: x[1]))
_glifos = "".join(f', "${{{k}}}"' for k in sorted(ICONES_NOVOS.values()))
texto = texto.replace("@SUBS_ICONES@", _subs).replace("@GLIFOS_30@", _glifos)
for _marca, _tem in MARCAS.items():
    if not _tem:
        texto = re.sub(rf"^[ \t]*@@{_marca}<\n.*?^[ \t]*@@{_marca}>\n", "", texto, flags=re.M | re.S)
texto = re.sub(r"^[ \t]*@@[A-Z]+[<>]\n", "", texto, flags=re.M)
assert "@@" not in texto, "marca sem par no YAML"
texto, n_pag = re.subn(r"^    - id: (pagina_\w+)\n", com_on_load, texto, flags=re.M)
assert n_pag == len(PAGINAS), f"{n_pag} páginas encontradas, {len(PAGINAS)} em PAGINAS"
# ------------------------------------------------------------------ base x interface
# A base (hardware, rede, fontes, entidades fixas) não depende da configuração: vai para o pacote remoto
# esphome/guition_essential.yaml. A interface (páginas, sensores, scripts) é gerada para cada painel.
SECOES_BASE = {"esp32", "psram", "logger", "api", "ota", "wifi", "spi", "i2c", "display", "touchscreen", "output",
               "light", "button", "time", "number"}
CABECALHO_BASE = f"""# Guition Essential {VERSAO}: pacote base (Guition ESP32-4848S040C_I, 4", 480x480, ST7701S + GT911, sem relés)
# Hardware, rede, fontes e as entidades fixas. Não depende das entidades do painel: é o mesmo para todos.
# Usado como pacote remoto (packages > url) pelo arquivo do dispositivo, junto com a interface gerada pelo blueprint.
# Substituições que o arquivo do dispositivo define: name, friendly_name, api_key, wifi_ssid, wifi_password, ha_url.
# Gerado por gerar_painel.py: não edite à mão
"""
CABECALHO_INTERFACE = f"""# Guition Essential {VERSAO}: interface do painel "{INFO_TITULO}"
# Páginas, sensores e scripts das entidades configuradas no blueprint (ou em config/*.json).
# - Toque: conforme "Comportamento do toque" (abrir detalhes ou alternar); o toque duplo faz o oposto
# - Botão com ação personalizada: o toque avisa o HA (evento esphome.guition_essential), que executa a ação
# Entra no arquivo do dispositivo como pacote local, junto com o pacote base esphome/guition_essential.yaml.
# Gerado por gerar_painel.py: não edite à mão
"""


def separar(texto):
    """Divide o YAML completo em (base, interface), seção por seção. Comentários e linhas vazias antes de uma
    seção vão com ela; dentro de esphome, o on_boot fica na interface; em font, só a mdi_30 (os ícones dependem
    da configuração); em substitutions, só os ícones icm_* (os ic_* são fixos)."""
    secoes, pend, atual = [], [], None
    for linha in texto.splitlines(True):
        m = re.match(r"^([a-z_0-9]+):", linha)
        if m:
            atual = [m.group(1), pend + [linha]]
            secoes.append(atual)
            pend = []
        elif atual is None or not linha.strip() or linha.startswith("#"):
            pend.append(linha)
        else:
            atual[1] += pend + [linha]
            pend = []
    if atual:
        atual[1] += pend
    base, interface = [], []
    for nome, linhas in secoes:
        if nome in SECOES_BASE:
            base += linhas
        elif nome == "substitutions":
            b = [l for l in linhas if not l.startswith("  icm_")]
            i = [l for l in linhas if l.startswith("  icm_")]
            base += b
            if i:
                interface += ["substitutions:\n"] + i + ["\n"]
        elif nome == "esphome":
            k = next(n for n, l in enumerate(linhas) if l.startswith("  on_boot:"))
            fim = next((n for n in range(k + 1, len(linhas)) if re.match(r"^  \S", linhas[n])), len(linhas))
            while fim > k and not linhas[fim - 1].strip():
                fim -= 1
            base += linhas[:k] + linhas[fim:]
            interface += ["esphome:\n"] + linhas[k:fim] + ["\n"]
        elif nome == "font":
            itens, cab = [], []
            for l in linhas:
                if l.startswith("  - "):
                    itens.append([l])
                elif itens:
                    itens[-1].append(l)
                else:
                    cab.append(l)
            mdi30 = [it for it in itens if any("id: mdi_30" in l for l in it)]
            outros = [it for it in itens if it not in mdi30]
            base += cab + sum(outros, [])
            interface += ["font:\n"] + sum(mdi30, []) + ["\n"]
        else:
            interface += linhas
    limpa = lambda ls: re.sub(r"\n{3,}", "\n\n", "".join(ls)).strip("\n") + "\n"
    return CABECALHO_BASE + "\n" + limpa(base), CABECALHO_INTERFACE + "\n" + limpa(interface)


# Chaves e Wi-Fi vêm das substituições do arquivo do dispositivo
texto = (texto.replace("!secret interruptor-1-do-quarto-principal-api-key", "${api_key}")
         .replace("!secret wifi_ssid", "${wifi_ssid}").replace("!secret wifi_password", "${wifi_password}"))
assert "!secret" not in texto, "segredo no YAML gerado"
TEXTO_BASE, texto = separar(texto)


def gravar(caminho, conteudo):
    """Grava só se mudou; devolve True quando gravou."""
    if os.path.exists(caminho):
        with open(caminho, encoding="utf-8") as f:
            if f.read() == conteudo:
                return False
    pasta = os.path.dirname(caminho)
    if pasta:
        os.makedirs(pasta, exist_ok=True)
    with open(caminho, "w", encoding="utf-8", newline="\n") as f:
        f.write(conteudo)
    return True


_base = ARGS.base or (None if ARGS.config_b64 else os.path.join(REPO, "esphome", "guition_essential.yaml"))
mudou = gravar(ARGS.saida, texto)
if _base:
    mudou = gravar(_base, TEXTO_BASE) or mudou
print("ok" if mudou else "sem mudanças")  # o blueprint só avisa quando o YAML muda
