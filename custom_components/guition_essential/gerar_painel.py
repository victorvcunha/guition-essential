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
_args.add_argument("--idioma-ha", default="", help="idioma do Home Assistant (para \"idioma\": \"auto\")")
ARGS = _args.parse_args()


# Textos da tela e mensagens, por idioma (textos.json); até ler a configuração, o português
with open(os.path.join(PASTA, "textos.json"), encoding="utf-8") as f:
    TEXTOS = json.load(f)
TX = TEXTOS["pt"]


def erro(chave, **valores):
    """Erro de configuração: mensagem clara, no idioma do painel, sem traceback (aparece na notificação do HA)."""
    print(TX["erros"]["prefixo"] + TX["erros"][chave].format(**valores), file=sys.stderr)
    sys.exit(2)


if ARGS.config_b64:
    try:
        CONFIG = json.loads(base64.b64decode(ARGS.config_b64).decode("utf-8"))
    except ValueError as e:
        erro("json", e=e)
else:
    with open(ARGS.config, encoding="utf-8") as f:
        CONFIG = json.load(f)
if CONFIG.get("versao") != 1:
    erro("versao", v=repr(CONFIG.get("versao")))

# Idioma do painel: T("chave") e as tabelas de nomes e formatos em TX
IDIOMA = CONFIG.get("idioma") or "pt"
if IDIOMA == "auto":   # "Idioma do Home Assistant": português se o HA estiver em português; senão, inglês
    IDIOMA = "pt" if (ARGS.idioma_ha or "pt").lower().startswith("pt") else "en"
if IDIOMA not in TEXTOS or IDIOMA.startswith("_"):
    erro("idioma", i=repr(IDIOMA))
TX = TEXTOS[IDIOMA]
FMT = TX["formato"]


def T(chave):
    """Texto da tela no idioma do painel."""
    return TX["ui"][chave]


def cdec(var):
    """C++ que troca o ponto decimal do texto var pela vírgula, nos idiomas que usam vírgula."""
    return "" if FMT["decimal"] == "." else \
        f"for (char *c = {var}; *c; c++) if (*c == '.') *c = '{FMT['decimal']}';"


def cq(texto):
    """Texto como literal entre aspas, para C++ e para o YAML."""
    return '"' + texto.replace(chr(92), chr(92) * 2).replace('"', chr(92) + '"') + '"'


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
                "F051B": "ic_tempo", "F00DF": "ic_brilho", "F0F9C": "ic_base"}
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
# Fonte de ícones grandes (mdi_96): os ícones da previsão e das páginas de detalhe com um ícone grande
ICONES_96 = []


def cp_c(sub):
    """O ícone de uma substituição (ic_* ou icm_*) como texto C++ ("\\U000F0335")."""
    cp = next((c for c, k in ICONES_FIXOS.items() if k == sub), None) or \
        next((c for c, k in ICONES_NOVOS.items() if k == sub), None)
    return '"' + chr(92) + "U000" + cp + '"'
# Modos do ar que o painel sabe mostrar, na ordem dos botões: modo, ícone, nome
AR_MODOS_CONHECIDOS = [(m, ic, TX["ar_modos"][m]) for m, ic in
                       (("auto", "ic_auto"), ("cool", "ic_frio"), ("dry", "ic_seco"), ("fan_only", "ic_vent"),
                        ("heat", "ic_quente"))]
AR_FANS_CONHECIDOS = list(TX["ar_fans"].items())    # modo de ventilação, nome (na ordem da tabela)
AR_SWING_CONHECIDOS = list(TX["ar_swing"].items())  # modo de oscilação, nome
# Recursos de media_player (supported_features)
MP_VOLUME_SET, MP_PREVIOUS, MP_NEXT, MP_VOLUME_STEP = 4, 16, 32, 1024
CORES_HA = {"hs", "xy", "rgb", "rgbw", "rgbww"}
# Lista de escolha (efeitos da luz, modos do ventilador): no máximo tantos itens
LISTA_MAX = 24
# Ação do toque simples nos botões "simples" (nem luz, nem mídia, ar ou persiana); "" = só mostra o estado
ACAO_SIMPLES = {"switch": "homeassistant.toggle", "input_boolean": "homeassistant.toggle", "fan": "homeassistant.toggle",
                "automation": "homeassistant.toggle", "humidifier": "homeassistant.toggle",
                "siren": "homeassistant.toggle", "scene": "scene.turn_on", "script": "script.turn_on",
                "button": "button.press", "input_button": "input_button.press", "lock": "@lock", "vacuum": "@vacuum"}
# O que cada toque faz
NADA, ALTERNAR, DETALHES, PERSONALIZADA = 0, 1, 2, 3
TOQUE = (CONFIG.get("avancadas") or {}).get("toque") or "detalhes"
if TOQUE not in ("detalhes", "alternar"):
    erro("toque", t=repr(TOQUE))


def icone(slot):
    """A substituição (ic_* ou icm_*) do ícone do botão."""
    nome = (slot.get("icone") or "").removeprefix("mdi:")
    if not nome:
        dc = slot["atributos"].get("device_class")
        nome = ICONE_CLASSE.get((slot["dominio"], dc)) or ICONE_DOMINIO.get(slot["dominio"], "help-circle-outline")
    if nome not in MDI:
        erro("icone", ent=slot["entidade"], nome=nome)
    cp = MDI[nome]
    if cp in ICONES_FIXOS:
        return ICONES_FIXOS[cp]
    return ICONES_NOVOS.setdefault(cp, f"icm_{cp.lower()}")


_LIGA_AREA = ("do", "da", "de", "dos", "das", "no", "na", "nos", "nas", "em", "of", "in", "at")


def nome_sem_area(nome, areas):
    """Nome automático do botão: o nome da entidade sem o nome da área, quando a área está no começo ou no fim, e sem o
    "do/da/de" (ou "of/in/at") que sobra. "Luz Principal do Banheiro Principal" (área Banheiro Principal) vira
    "Luz Principal"; "Bedroom Light" (área Bedroom), "Light"."""
    nome = " ".join((nome or "").split())
    for area in sorted({" ".join((a or "").split()) for a in areas if a}, key=len, reverse=True):
        baixo, a = nome.lower(), area.lower()
        resto = None
        if baixo.endswith(a) and len(baixo) > len(a) and not baixo[-len(a) - 1].isalnum():
            resto = nome[:-len(a)].rstrip(" -–·,")
            palavras = resto.split()
            if palavras and palavras[-1].lower() in _LIGA_AREA:
                resto = " ".join(palavras[:-1])
        elif baixo.startswith(a) and len(baixo) > len(a) and not baixo[len(a)].isalnum():
            resto = nome[len(a):].lstrip(" -–·,")
            palavras = resto.split()
            if palavras and palavras[0].lower() in _LIGA_AREA:
                resto = " ".join(palavras[1:])
        if resto:
            nome = resto
            break
    return nome


if len(CONFIG.get("paginas") or []) != 4 or any(len(p) != 12 for p in CONFIG["paginas"]):
    erro("paginas")
# Destaque de botões e cards: auto (ligado, aberto; alerta em âmbar), ativo (em uso, em ciano),
# alerta (em uso, em âmbar) ou nunca
DESTAQUES = ("auto", "ativo", "alerta", "nunca")


def cpp_destaque(tabela, i, btn, em_uso, alerta="false", lig="lig"):
    """C++ que liga o destaque do botão btn: 0 = normal, 1 = ciano, 2 = âmbar (a borda do estado marcado)."""
    return f"""static const uint8_t p_bdest[] = {carr([str(DESTAQUES.index(x)) for x in tabela] or ["0"])};
{{
  const bool p_uso = {em_uso};
  int p_est = {alerta} ? 2 : ({lig} ? 1 : 0);
  if (p_bdest[{i}] == 1) p_est = p_uso ? 1 : 0;
  else if (p_bdest[{i}] == 2) p_est = p_uso ? 2 : 0;
  else if (p_bdest[{i}] == 3) p_est = 0;
  lv_obj_set_state({btn}, LV_STATE_CHECKED, p_est > 0);
  lv_obj_set_style_border_color({btn}, lv_color_hex(p_est == 2 ? 0xFFB020 : 0x3BC9F5), (lv_style_selector_t) LV_PART_MAIN | LV_STATE_CHECKED);
}}"""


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
            erro("chave", c=repr(b["chave"]))
        if not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", b["entidade"]):
            erro("entidade", e=repr(b["entidade"]))
        b["dominio"] = b["entidade"].split(".")[0]
        b["area"] = (b.get("area") or "").replace('"', "'")
        # Nome vazio no blueprint: o da entidade, sem a área (que já aparece na linha de baixo)
        b["nome"] = (b.get("nome") or nome_sem_area(b.get("nome_ha"), [b.get("area_ha"), b["area"]])
                     or b["entidade"].split(".")[1]).replace('"', "'")
        b["acao"] = bool(b.get("acao"))
        b["destaque"] = b.get("destaque") or "auto"
        if b["destaque"] not in DESTAQUES:
            erro("destaque_botao", b=b["botao"], d=repr(b["destaque"]))
        b["ic"] = icone(b)
        BOTOES.append(b)
if not BOTOES:
    erro("sem_botoes")
for _d in ("cover",):
    if sum(b["dominio"] == _d for b in BOTOES) > 1:
        erro("so_um", d=_d)


def modelo_luz(s):
    modos = set(s["atributos"].get("supported_color_modes") or ["onoff"])
    tem_ct = "color_temp" in modos
    efeitos = [str(x).replace('"', "'").replace("\\", "") for x in (s["atributos"].get("effect_list") or [])][:LISTA_MAX]
    return (s["chave"], s["entidade"], s["nome"], s["area"], s["ic"], modos != {"onoff"}, tem_ct,
            bool(modos & CORES_HA), int(s["atributos"].get("min_color_temp_kelvin") or 0) if tem_ct else 0,
            int(s["atributos"].get("max_color_temp_kelvin") or 0) if tem_ct else 0, efeitos)


def modelo_media(s):
    sf = int(s["atributos"].get("supported_features") or 0)
    return (s["chave"], s["entidade"], s["nome"], s["area"], s["ic"],
            bool(sf & MP_VOLUME_SET), bool(sf & MP_VOLUME_STEP), bool(sf & (MP_PREVIOUS | MP_NEXT)))


_luzes = [b for b in BOTOES if b["dominio"] == "light"]
_mps = [b for b in BOTOES if b["dominio"] == "media_player"]
_ars = [b for b in BOTOES if b["dominio"] == "climate"]
_pes = [b for b in BOTOES if b["dominio"] == "cover"]
_ves = [b for b in BOTOES if b["dominio"] == "fan"]
_ass = [b for b in BOTOES if b["dominio"] == "vacuum"]
_aqs = [b for b in BOTOES if b["dominio"] == "water_heater"]
TEM_MEDIA, TEM_AR, TEM_PE = bool(_mps), bool(_ars), bool(_pes)
TEM_VE, TEM_AS, TEM_AQ = bool(_ves), bool(_ass), bool(_aqs)

# chave, entity_id, nome, ambiente, ícone, brilho, temperatura, cor, kmin, kmax, efeitos
LUZES = [modelo_luz(b) for b in _luzes]
TEM_EFEITOS = any(l[10] for l in LUZES)
TEM_LISTA = TEM_EFEITOS or TEM_VE   # a lista de escolha existe quando alguém pode abri-la (o ar entra abaixo)
# chave, entity_id, nome, ambiente, ícone, volume por barra (volume_set), volume por +/- , anterior/próxima
MEDIA = [modelo_media(b) for b in _mps]

# Ares-condicionados: os modos que aparecem são os que o aparelho tem e que estão marcados no blueprint
# ("Ar-condicionado N - Modos exibidos", nas Configurações Avançadas; sem marcação, todos)
_ar_sel = {a.get("entidade"): list(a.get("modos") or []) for a in ((CONFIG.get("avancadas") or {}).get("ares") or [])
           if a and a.get("entidade")}


def modelo_ar(s):
    at = s["atributos"]
    hv = at.get("hvac_modes") or [m[0] for m in AR_MODOS_CONHECIDOS]
    sel = _ar_sel.get(s["entidade"]) or [m[0] for m in AR_MODOS_CONHECIDOS]
    return {"chave": s["chave"], "entidade": s["entidade"], "nome": s["nome"], "area": s["area"], "ic": s["ic"],
            "tmin": int(float(at.get("min_temp") or 16)), "tmax": int(float(at.get("max_temp") or 30)),
            "modos": [m[0] for m in AR_MODOS_CONHECIDOS if m[0] in hv and m[0] in sel],
            "fans": [f[0] for f in AR_FANS_CONHECIDOS if f[0] in (at.get("fan_modes") or [])],
            "swings": [w[0] for w in AR_SWING_CONHECIDOS if w[0] in (at.get("swing_modes") or [])]}


ARS = [modelo_ar(b) for b in _ars]
NA = len(ARS)
# Botões da página do ar: todos os modos, velocidades e oscilações de algum ar (cada ar mostra só os dele)
AR_MODOS = [m for m in AR_MODOS_CONHECIDOS if any(m[0] in a["modos"] for a in ARS)]
AR_FANS = [f for f in AR_FANS_CONHECIDOS if any(f[0] in a["fans"] for a in ARS)]
AR_SWING = [w for w in AR_SWING_CONHECIDOS if any(w[0] in a["swings"] for a in ARS)]
TEM_LISTA = TEM_LISTA or bool(AR_FANS) or bool(AR_SWING)   # Ventilação e Oscilação do ar abrem a lista
# Sem persiana, os valores abaixo só preenchem o código que é removido no fim (marca @@PE)
_pe = _pes[0] if TEM_PE else {"chave": "persiana", "entidade": "cover.ausente", "nome": "Persiana", "area": "",
                              "ic": "ic_persiana"}
PERSIANA = (_pe["chave"], _pe["entidade"], _pe["nome"], _pe["area"], _pe["ic"])
PE_PRESETS = [0, 25, 50, 75, 100]

# Ventiladores: recursos (supported_features) e modos predefinidos
FAN_VELOCIDADE, FAN_OSCILAR, FAN_PRESET = 1, 2, 8
VE_PRESETS = [0, 25, 50, 75, 100]


def modelo_ve(s):
    at = s["atributos"]
    sf = int(at.get("supported_features") or 0)
    return {"chave": s["chave"], "entidade": s["entidade"], "nome": s["nome"], "area": s["area"], "ic": s["ic"],
            "velocidade": bool(sf & FAN_VELOCIDADE), "oscilar": bool(sf & FAN_OSCILAR),
            "presets": [str(x).replace('"', "'") for x in (at.get("preset_modes") or [])] if sf & FAN_PRESET else []}


VES = [modelo_ve(b) for b in _ves]


# Aspiradores: o botão Base some quando o aparelho já está na base
def modelo_as(s):
    return {"chave": s["chave"], "entidade": s["entidade"], "nome": s["nome"], "area": s["area"], "ic": s["ic"]}


ASS = [modelo_as(b) for b in _ass]
for _a in ASS:
    _a["ic96"] = _a["ic"]
    ICONES_96.append(_a["ic"])


# Aquecedores de água: um alvo de temperatura, os modos (operation_list) e o liga/desliga
AQ_LIGA_DESLIGA = 8


def modelo_aq(s):
    at = s["atributos"]
    return {"chave": s["chave"], "entidade": s["entidade"], "nome": s["nome"], "area": s["area"], "ic": s["ic"],
            "tmin": int(float(at.get("min_temp") or 30)), "tmax": int(float(at.get("max_temp") or 70)),
            "modos": [str(x) for x in (at.get("operation_list") or []) if re.fullmatch(r"[a-z_]+", str(x))],
            "liga": bool(int(at.get("supported_features") or 0) & AQ_LIGA_DESLIGA)}


AQS = [modelo_aq(b) for b in _aqs]
AQ_MODOS = list(dict.fromkeys(m for a in AQS for m in a["modos"]))

# Botões que não têm página de dispositivo: mostram o estado e, quando o domínio permite, alternam
DOMINIOS_DISP = ("light", "media_player", "climate", "cover", "fan", "vacuum", "water_heater")
SIMPLES = [b for b in BOTOES if b["dominio"] not in DOMINIOS_DISP]
# Dos simples, os que ligam/desligam ou são acionados ganham a página de interruptor (um card grande)
DOMINIOS_INTERRUPTOR = ("switch", "input_boolean", "automation", "siren", "button", "input_button", "scene", "script")
for b in SIMPLES:
    b["pagina_int"] = b["dominio"] in DOMINIOS_INTERRUPTOR
TEM_INT = any(b["pagina_int"] for b in SIMPLES)
ICONES_96 += [b_["ic"] for b_ in SIMPLES if b_["pagina_int"]]

# Dispositivos com página de detalhes, na ordem dos índices d: mídia, ares, persiana, ventiladores, aspiradores, aquecedores
_dispositivos = _mps + _ars + _pes + _ves + _ass + _aqs
NM = len(MEDIA)
D_AR = NM                                  # primeiro ar
D_PE = D_AR + NA if TEM_PE else -100       # persiana (-100: não há)
D_VE = D_AR + NA + int(TEM_PE)             # primeiro ventilador
D_AS = D_VE + len(VES)                     # primeiro aspirador
D_AQ = D_AS + len(ASS)                     # primeiro aquecedor
ND = len(_dispositivos)
D_KEYS = [b["chave"] for b in _dispositivos]
D_ENT = [b["entidade"] for b in _dispositivos]
# O que o "alternar" faz em cada dispositivo ("@vacuum": iniciar ou voltar para a base, conforme o estado)
D_TOGGLE = (["media_player.toggle"] * NM + ["climate.toggle"] * NA + ["cover.toggle"] * int(TEM_PE) +
            ["fan.toggle"] * len(VES) + ["@vacuum"] * len(ASS) + ["homeassistant.toggle"] * len(AQS))


def faixa(ini, qtd):
    """Condição C++ para d entre ini e ini + qtd - 1."""
    return f"d >= {ini} && d < {ini + qtd}"


# Tipo, índice e o que cada toque faz, para cada botão
for b in BOTOES:
    if b["dominio"] == "light":
        b["tipo"], b["idx"] = "luz", _luzes.index(b)
        l = LUZES[b["idx"]]
        tem_det, pode_alternar = bool(l[5] or l[6] or l[7] or l[10]), True
    elif b in _dispositivos:
        b["tipo"], b["idx"] = "disp", _dispositivos.index(b)
        tem_det, pode_alternar = True, True
    else:
        b["tipo"], b["idx"] = "simples", SIMPLES.index(b)
        tem_det, pode_alternar = b["pagina_int"], bool(ACAO_SIMPLES.get(b["dominio"]))
    if b["acao"]:
        b["t1"], b["t2"] = PERSONALIZADA, (DETALHES if tem_det else NADA)
    elif b["tipo"] == "simples" and tem_det:
        # interruptores e botões: o toque sempre alterna ou aciona; o toque duplo abre o card grande
        b["t1"], b["t2"] = ALTERNAR, DETALHES
    elif tem_det and pode_alternar:
        b["t1"], b["t2"] = (DETALHES, ALTERNAR) if TOQUE == "detalhes" else (ALTERNAR, DETALHES)
    else:
        b["t1"], b["t2"] = (ALTERNAR if pode_alternar else NADA), NADA

# Páginas de botões com pelo menos um botão (as vazias ficam fora da navegação)
PAGS = sorted({b["pagina"] for b in BOTOES})

# Resumo (deslize de cima para baixo): 9 cards livres, em grade 3×3
INFO_TITULO = (CONFIG.get("titulo") or T("resumo")).replace('"', "'")
_resumo = CONFIG.get("resumo") or []
if len(_resumo) != 9:
    erro("cards")
# Condições do tempo (entidade weather): ícone e texto
_TEMPO_ICONES = {"clear-night": "weather-night", "cloudy": "weather-cloudy", "exceptional": "alert-circle-outline",
                 "fog": "weather-fog", "hail": "weather-hail", "lightning": "weather-lightning",
                 "lightning-rainy": "weather-lightning-rainy", "partlycloudy": "weather-partly-cloudy",
                 "pouring": "weather-pouring", "rainy": "weather-rainy", "snowy": "weather-snowy",
                 "snowy-rainy": "weather-snowy-rainy", "sunny": "weather-sunny", "windy": "weather-windy",
                 "windy-variant": "weather-windy-variant"}
TEMPO_CONDICOES = [(c, _TEMPO_ICONES[c], t) for c, t in TX["tempo"].items()]
# Estados comuns e binary_sensor por device_class, no idioma do painel (as mesmas tabelas do NSPanel Essential)
ESTADOS_PT = list(TX["estados"].items())
BS_CLASSES = [(c, lig, des) for c, (lig, des) in TX["binary_sensor"].items()]
# Atributo numérico que completa o estado no card do Resumo
RESUMO_NUMERO = {"weather": "temperature", "climate": "temperature", "cover": "current_position", "light": "brightness",
                 "fan": "percentage", "water_heater": "temperature"}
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
        erro("entidade", e=repr(c["entidade"]))
    c["dominio"] = c["entidade"].split(".")[0]
    c["nome"] = (c.get("nome") or c["entidade"].split(".")[1]).replace('"', "'")
    c["acao"] = bool(c.get("acao"))
    # Destaque: auto (alerta nas portas, fechaduras..., ativo no resto), ativo, alerta ou nunca
    c["destaque"] = c.get("destaque") or "auto"
    if c["destaque"] not in DESTAQUES:
        erro("destaque_card", n=_n + 1, d=repr(c["destaque"]))
    # Tocar abre os detalhes (quando a entidade tem página de detalhes no painel)
    c["detalhes"] = c.get("detalhes") is not False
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
    ICONES_96 += TEMPO_ICONES
    # Previsão do tempo: a entidade do primeiro card de tempo; o painel pede a previsão ao HA (o blueprint responde)
    TEMPO_ENT = next(c["entidade"] for c in RESUMO if c["dominio"] == "weather")
    PREV_IC = [icone({"icone": "mdi:" + ic, "entidade": "weather.x", "dominio": "weather", "atributos": {}})
               for ic in ("umbrella-outline", "water", "weather-windy")]

# Protetor de tela: relógio, data, temperatura (opcional) e até 4 linhas de sensores
_prot = CONFIG.get("protetor") or {}


def _cor(v, padrao):
    if isinstance(v, (list, tuple)) and len(v) == 3:
        return "%02X%02X%02X" % tuple(int(x) for x in v)
    v = str(v or "").strip().lstrip("#").upper()
    if not v:
        return padrao
    if not re.fullmatch(r"[0-9A-F]{6}", v):
        erro("cor", v=repr(v))
    return v


def _entidade(e, onde):
    if not re.fullmatch(r"[a-z_]+\.[a-z0-9_]+", e or ""):
        erro("entidade_em", onde=onde, e=repr(e))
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
    erro("linhas_pt")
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
_y = PT_Y_DATA + 46
PT_Y_TEMP = _y if PT_TEMP else None
if PT_TEMP:
    _y += 56
PT_Y_LINHAS = []
for _ in PT_LINHAS:
    PT_Y_LINHAS.append(_y)
    _y += 48
PT_ALTURA = _y
# Anti-marca: 6 posições na vertical, descendo e voltando (uma por minuto)
_ymin, _ymax = 12, max(12, 480 - PT_ALTURA - 12)
_pos = [round(_ymin + (_ymax - _ymin) * k / 5) for k in range(6)]
PT_POSICOES = _pos + _pos[-2:0:-1]

# Endereço do Home Assistant (vem do secrets.yaml do ESPHome, chave ha_url)
HA_URL = "${ha_url}"
# Versão do firmware (entidade "Version - Firmware" no HA)
VERSAO = "2026.12.9"
# Nomes das páginas na entidade "Current Page" do HA (dormindo, publica "screensaver", como no NSPanel)
PAGINAS = {**{f"pagina_b{p + 1}": f"buttonpage{p + 1:02d}" for p in PAGS}, "pagina_info": "resumo",
           "pagina_detalhe": "luz", "pagina_media": "midia", "pagina_ar": "ar",
           "pagina_persiana": "persiana", "pagina_config": "configuracoes", "pagina_protetor": "screensaver",
           "pagina_previsao": "previsao", "pagina_ventilador": "ventilador", "pagina_aspirador": "aspirador",
           "pagina_aquecedor": "aquecedor", "pagina_interruptor": "interruptor"}
for _pid, _tem in (("pagina_media", TEM_MEDIA), ("pagina_ar", TEM_AR), ("pagina_persiana", TEM_PE),
                   ("pagina_previsao", TEM_TEMPO), ("pagina_ventilador", TEM_VE), ("pagina_aspirador", TEM_AS),
                   ("pagina_aquecedor", TEM_AQ), ("pagina_interruptor", TEM_INT)):
    if not _tem:
        del PAGINAS[_pid]
# Opções da entidade "Wake-up page" (página mostrada ao acordar)
PAGINAS_ACORDAR = [f"buttonpage{p + 1:02d}" for p in PAGS] + ["resumo"]
# Página principal (blueprint): onde o painel começa, para onde o "Timeout Page" volta e o padrão do "Wake-up page".
# Uma página de botões sem botões não vale: fica a primeira que tiver.
PAGINA_PRINCIPAL = CONFIG.get("principal") or ""
if PAGINA_PRINCIPAL not in PAGINAS_ACORDAR:
    PAGINA_PRINCIPAL = PAGINAS_ACORDAR[0]
# Índice da página de botões principal (None quando a principal é o Resumo)
PAG_PRINCIPAL = int(PAGINA_PRINCIPAL[-2:]) - 1 if PAGINA_PRINCIPAL != "resumo" else None
# Opções do tempo para apagar a tela (segundos, texto); 0 = nunca
TEMPOS = [(15, "15 s"), (30, "30 s"), (60, "1 min"), (120, "2 min"), (300, "5 min"), (600, "10 min"), (1800, "30 min"), (0, T("nunca"))]

COLUNAS = 4
LINHAS = 3
SUBCOLUNAS = 12   # a grade tem 12 colunas finas: a linha se divide por 1, 2, 3 ou 4 botões
N = len(LUZES)
if N == 0:
    erro("sem_luz")
# Trechos marcados com @@X< ... @@X> saem do YAML quando o painel não tem X (veja o fim do arquivo)
MARCAS = {"MEDIA": TEM_MEDIA, "AR": TEM_AR, "PE": TEM_PE, "VE": TEM_VE, "AS": TEM_AS, "AQ": TEM_AQ, "INT": TEM_INT,
          "DISP": ND > 0, "TEMPO": TEM_TEMPO, "EFEITOS": TEM_EFEITOS,
          "LISTA": TEM_LISTA}

# Atalhos de cor (modo Cor) e de temperatura (modo Branco): valor enviado, cor da bolinha
PRESET_COR = [(0xFF3B30,), (0xFF9500,), (0xFFD60A,), (0x34C759,), (0x0A84FF,), (0xBF5AF2,)]
# Cor de fundo das páginas (o tema): a mesma do NSPanel Essential
FUNDO = "0x000000"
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
if (!ligada) lv_label_set_text(p_val[idx], """ + cq(T("desligado")) + """);
else if (p_tem_br[idx]) lv_label_set_text_fmt(p_val[idx], """ + cq(T("ligado_pct")) + """, pct);
else lv_label_set_text(p_val[idx], """ + cq(T("ligado")) + """);
""" + cpp_destaque([b["destaque"] for b in _luzes], "idx", "p_btn[idx]", "ligada", lig="ligada") + """
if (id(luz_sel) == idx) id(sincronizar).execute(idx);"""

ABRIR = TABELAS + """
id(luz_sel) = idx;
id(disp_sel) = -1;
id(simp_sel) = -1;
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
if (!ligada) snprintf(sub, sizeof(sub), """ + cq("%s  ·  " + T("desligada")) + """, p_amb[idx]);
else if (pct >= 0 && k > 0) snprintf(sub, sizeof(sub), "%s  ·  %d%%  ·  %d K", p_amb[idx], pct, k);
else if (pct >= 0) snprintf(sub, sizeof(sub), """ + cq("%s  ·  " + T("ligada") + "  ·  %d%%") + """, p_amb[idx], pct);
else snprintf(sub, sizeof(sub), """ + cq("%s  ·  " + T("ligada")) + """, p_amb[idx]);
lv_label_set_text(id(det_sub), sub);

// Botão liga/desliga (no cabeçalho)
lv_obj_set_state(id(det_power), LV_STATE_CHECKED, ligada);
lv_label_set_text(id(det_power_txt), ligada ? """ + cq(T("desligar")) + """ : """ + cq(T("ligar")) + """);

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

// Efeitos: o botão no cabeçalho (nas luzes que têm) e o efeito atual no card da cor
static const bool p_tem_ef[] = """ + carr([b(l[10]) for l in LUZES]) + """;
lv_obj_set_hidden(id(det_efeitos), !p_tem_ef[idx]);
lv_obj_set_width(id(det_titulo), p_tem_ef[idx] ? 176 : 230);
lv_obj_set_width(id(det_sub), p_tem_ef[idx] ? 176 : 230);""" + ("""
text_sensor::TextSensor *p_ef[] = """ + carr([f"id(ef_{l[0]})" if l[10] else "nullptr" for l in LUZES]) + """;
std::string ef = (ligada && p_ef[idx] != nullptr) ? p_ef[idx]->state : std::string("");
bool tem_ef = !ef.empty() && ef != "None" && ef != "unknown" && ef != "none" && ef != "off";
lv_label_set_text(id(det_efeito_txt), tem_ef ? ef.c_str() : "");""" if TEM_EFEITOS else "") + """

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
};
static const char *const p_dest[] = """ + sarr([a for a, _ in ESTADOS_PT]) + """;
static const char *const p_destt[] = """ + sarr([t for _, t in ESTADOS_PT]) + """;
auto p_traduz_disp = [](const std::string &e) -> const char * {
  for (int n = 0; n < """ + str(len(ESTADOS_PT)) + """; n++) if (e == p_dest[n]) return p_destt[n];
  return e.c_str();
};
(void) p_traduz_disp;"""

ATUALIZAR_DISP = TAB_MEDIA + "\n" + FUNC_LIGADO + "\n" + "\n".join([
    "lv_obj_t *p_dbtn[] = " + carr([f"id(btn_d_{k})" for k in D_KEYS]) + ";",
    "lv_obj_t *p_darc[] = " + carr([f"id(arc_d_{k})" for k in D_KEYS]) + ";",
    "lv_obj_t *p_dval[] = " + carr([f"id(val_d_{k})" for k in D_KEYS]) + ";",
    "if (d < 0 || d >= " + str(ND) + ") return;",
]) + """
bool lig = false;
int pct = 0;
char txt[24] = """ + cq(T("desligado")) + """;
if (false) {
@@MEDIA<
} else if (d < """ + str(NM) + """) {
  const std::string &e = p_mst[d]->state;
  lig = p_ligado(e);
  if (lig) {
    pct = 100;
    if (p_mv[d] != nullptr && !std::isnan(p_mv[d]->state)) pct = (int) lroundf(p_mv[d]->state * 100.0f);
    snprintf(txt, sizeof(txt), "%s", e == "playing" ? """ + cq(T("tocando")) + """ : (e == "paused" ? """ + cq(T("pausado")) + """ : """ + cq(T("ligado")) + """));
  }
@@MEDIA>
@@AR<
} else if (""" + faixa(D_AR, NA) + """) {
  const int j = d - """ + str(D_AR) + """;
  text_sensor::TextSensor *p_clst[] = """ + carr([f"id(cl_estado_{a['chave']})" for a in ARS]) + """;
  sensor::Sensor *p_clt[] = """ + carr([f"id(cl_temp_{a['chave']})" for a in ARS]) + """;
  static const int p_tmin[] = """ + carr([a["tmin"] for a in ARS]) + """;
  static const int p_tmax[] = """ + carr([a["tmax"] for a in ARS]) + """;
  const std::string &e = p_clst[j]->state;
  lig = p_ligado(e);
  float t = p_clt[j]->state;
  if (lig && !std::isnan(t)) {
    pct = (int) lroundf((t - p_tmin[j]) * 100.0f / std::max(1, p_tmax[j] - p_tmin[j]));
    snprintf(txt, sizeof(txt), "%d°", (int) lroundf(t));
  } else if (lig) {
    snprintf(txt, sizeof(txt), """ + cq(T("ligado")) + """);
  }
@@AR>
@@PE<
} else if (d == """ + str(D_PE) + """) {
  const std::string &e = id(cv_estado)->state;
  float p = id(cv_pos)->state;
  int pos = std::isnan(p) ? (e == "open" ? 100 : 0) : (int) lroundf(p);
  lig = pos > 0 || e == "opening";
  pct = pos;
  if (e == "opening") snprintf(txt, sizeof(txt), """ + cq(T("abrindo")) + """);
  else if (e == "closing") snprintf(txt, sizeof(txt), """ + cq(T("fechando")) + """);
  else if (pos <= 0) snprintf(txt, sizeof(txt), """ + cq(T("fechada")) + """);
  else if (pos >= 100) snprintf(txt, sizeof(txt), """ + cq(T("aberta")) + """);
  else snprintf(txt, sizeof(txt), "%d%%", pos);
@@PE>
@@VE<
} else if (""" + faixa(D_VE, len(VES)) + """) {
  const int j = d - """ + str(D_VE) + """;
  text_sensor::TextSensor *p_vst[] = """ + carr([f"id(ve_st_{v['chave']})" for v in VES]) + """;
  sensor::Sensor *p_vpct[] = """ + carr([f"id(ve_pct_{v['chave']})" for v in VES]) + """;
  lig = p_vst[j]->state == "on";
  float v = p_vpct[j]->state;
  pct = lig ? (std::isnan(v) ? 100 : (int) lroundf(v)) : 0;
  if (lig && !std::isnan(v)) snprintf(txt, sizeof(txt), """ + cq(T("ligado_pct")) + """, (int) lroundf(v));
  else if (lig) snprintf(txt, sizeof(txt), """ + cq(T("ligado")) + """);
@@VE>
@@AS<
} else if (""" + faixa(D_AS, len(ASS)) + """) {
  const int j = d - """ + str(D_AS) + """;
  text_sensor::TextSensor *p_ast[] = """ + carr([f"id(as_st_{a['chave']})" for a in ASS]) + """;
  sensor::Sensor *p_abat[] = """ + carr([f"id(as_bat_{a['chave']})" for a in ASS]) + """;
  const std::string &e = p_ast[j]->state;
  lig = e == "cleaning" || e == "returning";
  pct = std::isnan(p_abat[j]->state) ? 0 : (int) lroundf(p_abat[j]->state);
  snprintf(txt, sizeof(txt), "%s", p_traduz_disp(e));
@@AS>
@@AQ<
} else if (""" + faixa(D_AQ, len(AQS)) + """) {
  const int j = d - """ + str(D_AQ) + """;
  text_sensor::TextSensor *p_qst[] = """ + carr([f"id(aq_st_{a['chave']})" for a in AQS]) + """;
  sensor::Sensor *p_qt[] = """ + carr([f"id(aq_alvo_{a['chave']})" for a in AQS]) + """;
  static const int p_qmin[] = """ + carr([a["tmin"] for a in AQS]) + """;
  static const int p_qmax[] = """ + carr([a["tmax"] for a in AQS]) + """;
  const std::string &e = p_qst[j]->state;
  lig = p_ligado(e);
  float t = p_qt[j]->state;
  if (lig && !std::isnan(t)) {
    pct = (int) lroundf((t - p_qmin[j]) * 100.0f / std::max(1, p_qmax[j] - p_qmin[j]));
    snprintf(txt, sizeof(txt), "%d°", (int) lroundf(t));
  } else if (lig) {
    snprintf(txt, sizeof(txt), "%s", p_traduz_disp(e));
  }
@@AQ>
}
if (pct < 0) pct = 0;
if (pct > 100) pct = 100;
lv_arc_set_value(p_darc[d], pct);
lv_label_set_text(p_dval[d], txt);
""" + cpp_destaque([b["destaque"] for b in _dispositivos], "d", "p_dbtn[d]", "lig") + """
if (id(disp_sel) == d) id(sinc_disp).execute(d);"""

MODOS_TXT = carr(['"' + m[0] + '"' for m in AR_MODOS] or ['""'])
MODOS_NOME = carr(['"' + m[2] + '"' for m in AR_MODOS] or ['""'])
FANS_TXT = carr(['"' + f[0] + '"' for f in AR_FANS] or ['""'])
SWINGS_TXT = carr(['"' + x[0] + '"' for x in AR_SWING] or ['""'])

SINC_DISP = TAB_MEDIA + "\n" + FUNC_LIGADO + """
if (d < 0 || d >= """ + str(ND) + """) return;
if (false) {
@@MEDIA<
} else if (d < """ + str(NM) + """) {
  // ---- media player
  const std::string &e = p_mst[d]->state;
  bool lig = p_ligado(e);
  lv_label_set_text(id(m_titulo), p_mnome[d]);
  const char *est = !lig ? """ + cq(T("desligado")) + """ : p_traduz_disp(e);
  lv_label_set_text_fmt(id(m_sub), "%s  ·  %s", p_mamb[d], est);
  lv_obj_set_state(id(m_power), LV_STATE_CHECKED, lig);
  lv_label_set_text(id(m_power_txt), lig ? """ + cq(T("desligar")) + """ : """ + cq(T("ligar")) + """);
  const std::string &tit = p_mtit[d]->state;
  const std::string &art = p_mart[d]->state;
  bool tem_tit = lig && !tit.empty() && tit != "unknown" && tit != "None";
  lv_label_set_text(id(m_musica), tem_tit ? tit.c_str() : (lig ? """ + cq(T("nada_tocando")) + """ : """ + cq(T("desligada")) + """));
  bool tem_art = tem_tit && !art.empty() && art != "unknown" && art != "None";
  lv_label_set_text(id(m_artista), tem_art ? art.c_str() : "");
  lv_label_set_text(id(m_play_ic), e == "playing" ? "\\U000F03E4" : "\\U000F040A");
  // Anterior / próxima / parar: ficam apagados quando o aparelho não aceita no momento
  int f = std::isnan(p_mf[d]->state) ? 0 : (int) p_mf[d]->state;
  lv_obj_set_state(id(m_ant), LV_STATE_DISABLED, !(lig && (f & 16)));
  lv_obj_set_state(id(m_prox), LV_STATE_DISABLED, !(lig && (f & 32)));
  lv_obj_set_state(id(m_stop), LV_STATE_DISABLED, !(lig && (f & 4096)));
  lv_obj_set_state(id(m_play), LV_STATE_DISABLED, !(lig && (f & (1 | 16384))));
  lv_obj_set_state(id(m_power), LV_STATE_DISABLED, !(f & (128 | 256)));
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
} else if (""" + faixa(D_AR, NA) + """) {
  // ---- ar-condicionado: cada ar mostra só os modos, velocidades e oscilações dele, na largura toda
  const int j = d - """ + str(D_AR) + """;
  static const char *const p_arnome[] = """ + sarr([a["nome"] for a in ARS]) + """;
  text_sensor::TextSensor *p_clst[] = """ + carr([f"id(cl_estado_{a['chave']})" for a in ARS]) + """;
  text_sensor::TextSensor *p_clfan[] = """ + carr([f"id(cl_fan_{a['chave']})" for a in ARS]) + """;
  text_sensor::TextSensor *p_clsw[] = """ + carr([f"id(cl_swing_{a['chave']})" for a in ARS]) + """;
  sensor::Sensor *p_clt[] = """ + carr([f"id(cl_temp_{a['chave']})" for a in ARS]) + """;
  sensor::Sensor *p_clamb[] = """ + carr([f"id(cl_amb_{a['chave']})" for a in ARS]) + """;
  lv_label_set_text(id(ar_titulo), p_arnome[j]);
  static const char *const p_modos[] = """ + MODOS_TXT + """;
  static const char *const p_mnomes[] = """ + MODOS_NOME + """;
  static const char *const p_fans[] = """ + FANS_TXT + """;
  static const char *const p_swings[] = """ + SWINGS_TXT + """;
  static const bool p_vmodo[][""" + str(max(1, len(AR_MODOS))) + """] = """ + carr([carr([b(m[0] in a["modos"]) for m in AR_MODOS] or ["false"]) for a in ARS]) + """;
  static const bool p_vfan[][""" + str(max(1, len(AR_FANS))) + """] = """ + carr([carr([b(f[0] in a["fans"]) for f in AR_FANS] or ["false"]) for a in ARS]) + """;
  static const bool p_vsw[][""" + str(max(1, len(AR_SWING))) + """] = """ + carr([carr([b(w_[0] in a["swings"]) for w_ in AR_SWING] or ["false"]) for a in ARS]) + """;
  lv_obj_t *p_bmodo[] = """ + carr([f"id(ar_modo_{n})" for n in range(len(AR_MODOS))] or ["nullptr"]) + """;
  static const char *const p_fnomes[] = """ + sarr([x[1] for x in AR_FANS] or [""]) + """;
  static const char *const p_swnomes[] = """ + sarr([x[1] for x in AR_SWING] or [""]) + """;
  const std::string &e = p_clst[j]->state;
  bool lig = p_ligado(e);
  const char *nm = """ + cq(T("desligado")) + """;
  for (int n = 0; n < """ + str(len(AR_MODOS)) + """; n++) {
    bool sel = lig && e == p_modos[n];
    if (sel) nm = p_mnomes[n];
    lv_obj_set_hidden(p_bmodo[n], !p_vmodo[j][n]);
    lv_obj_set_state(p_bmodo[n], LV_STATE_CHECKED, sel);
  }
  if (lig && e == "heat_cool") nm = """ + cq(T("auto")) + """;
  const float amb = p_clamb[j]->state;
  if (!std::isnan(amb)) {
    char a[16];
    snprintf(a, sizeof(a), "%.1f", amb);
    """ + cdec("a") + """
    lv_label_set_text_fmt(id(ar_sub), """ + cq(T("ambiente_c") + "  ·  %s") + """, a, nm);
  } else {
    lv_label_set_text(id(ar_sub), nm);
  }
  lv_obj_set_state(id(ar_power), LV_STATE_CHECKED, lig);
  lv_label_set_text(id(ar_power_txt), lig ? """ + cq(T("desligar")) + """ : """ + cq(T("ligar")) + """);
  // Ventilação e Oscilação: o card mostra o modo atual (tocar abre a lista); some se o ar não tiver
  bool tem_fan = false, tem_sw = false;
  const char *fnm = "--", *swnm = "--";
  const std::string &f = p_clfan[j]->state;
  for (int n = 0; n < """ + str(len(AR_FANS)) + """; n++) {
    tem_fan |= p_vfan[j][n];
    if (f == p_fans[n]) fnm = p_fnomes[n];
  }
  const std::string &sw = p_clsw[j]->state;
  for (int n = 0; n < """ + str(len(AR_SWING)) + """; n++) {
    tem_sw |= p_vsw[j][n];
    if (sw == p_swings[n]) swnm = p_swnomes[n];
  }
  lv_label_set_text(id(ar_fan_txt), fnm);
  lv_label_set_text(id(ar_swing_txt), swnm);
  lv_obj_set_hidden(id(ar_bloco_fan), !tem_fan);
  lv_obj_set_hidden(id(ar_bloco_swing), !tem_sw);
  float t = p_clt[j]->state;
  if (!std::isnan(t) && millis() - id(ar_ms) > 3000) id(ar_alvo) = t;
  if (std::isnan(id(ar_alvo))) lv_label_set_text(id(ar_temp_txt), "--°");
  else lv_label_set_text_fmt(id(ar_temp_txt), "%d°", (int) lroundf(id(ar_alvo)));
@@AR>
@@PE<
} else if (d == """ + str(D_PE) + """) {
  // ---- persiana
  lv_label_set_text(id(pe_titulo), """ + cq(T("persiana")) + """);
  const std::string &e = id(cv_estado)->state;
  float p = id(cv_pos)->state;
  int pos = std::isnan(p) ? (e == "open" ? 100 : 0) : (int) lroundf(p);
  const char *est = e == "opening" ? """ + cq(T("abrindo")) + """ : (e == "closing" ? """ + cq(T("fechando")) + """ : (pos <= 0 ? """ + cq(T("fechada")) + """ : (pos >= 100 ? """ + cq(T("aberta")) + """ : """ + cq(T("parcial")) + """)));
  lv_label_set_text_fmt(id(pe_sub), "%s  ·  %s", \"""" + PERSIANA[3] + """\", est);
  lv_slider_set_value(id(pe_pos), pos, LV_ANIM_OFF);
  lv_label_set_text_fmt(id(pe_pos_txt), "%d%%", pos);
  static const int p_pe_pre[] = """ + carr([str(v) for v in PE_PRESETS]) + """;
  lv_obj_t *p_pe_btn[] = """ + carr([f"id(pe_pre_{n})" for n in range(len(PE_PRESETS))]) + """;
  bool movendo = (e == "opening" || e == "closing");
  for (int n = 0; n < """ + str(len(PE_PRESETS)) + """; n++) lv_obj_set_state(p_pe_btn[n], LV_STATE_CHECKED, !movendo && abs(pos - p_pe_pre[n]) <= 2);
@@PE>
@@VE<
} else if (""" + faixa(D_VE, len(VES)) + """) {
  // ---- ventilador
  const int j = d - """ + str(D_VE) + """;
  static const char *const p_vnome[] = """ + sarr([v["nome"] for v in VES]) + """;
  static const char *const p_vamb[] = """ + sarr([v["area"] for v in VES]) + """;
  static const bool p_vvel[] = """ + carr([b(v["velocidade"]) for v in VES]) + """;
  static const bool p_vosc[] = """ + carr([b(v["oscilar"]) for v in VES]) + """;
  static const bool p_vpre[] = """ + carr([b(v["presets"]) for v in VES]) + """;
  text_sensor::TextSensor *p_vst[] = """ + carr([f"id(ve_st_{v['chave']})" for v in VES]) + """;
  text_sensor::TextSensor *p_vos[] = """ + carr([f"id(ve_osc_{v['chave']})" for v in VES]) + """;
  text_sensor::TextSensor *p_vmo[] = """ + carr([f"id(ve_modo_{v['chave']})" for v in VES]) + """;
  sensor::Sensor *p_vpct[] = """ + carr([f"id(ve_pct_{v['chave']})" for v in VES]) + """;
  const bool lig = p_vst[j]->state == "on";
  const float v = p_vpct[j]->state;
  const int pct = (lig && !std::isnan(v)) ? (int) lroundf(v) : -1;
  lv_label_set_text(id(ve_titulo), p_vnome[j]);
  if (pct >= 0) lv_label_set_text_fmt(id(ve_sub), """ + cq("%s  ·  " + T("ligado_pct")) + """, p_vamb[j], pct);
  else lv_label_set_text_fmt(id(ve_sub), "%s  ·  %s", p_vamb[j], lig ? """ + cq(T("ligado")) + """ : """ + cq(T("desligado")) + """);
  lv_obj_set_state(id(ve_liga), LV_STATE_CHECKED, lig);
  lv_label_set_text(id(ve_liga_txt), lig ? """ + cq(T("ligado")) + """ : """ + cq(T("desligado")) + """);
  const std::string &os = p_vos[j]->state;
  lv_obj_set_hidden(id(ve_osc), !p_vosc[j]);
  lv_obj_set_state(id(ve_osc), LV_STATE_CHECKED, lig && (os == "True" || os == "true" || os == "on"));
  const std::string &mo = p_vmo[j]->state;
  lv_obj_set_hidden(id(ve_modo), !p_vpre[j]);
  bool tem_modo = !mo.empty() && mo != "None" && mo != "unknown";
  lv_label_set_text(id(ve_modo_txt), tem_modo ? mo.c_str() : """ + cq(T("modo")) + """);
  lv_obj_set_hidden(id(ve_bloco_vel), !p_vvel[j]);
  lv_obj_set_hidden(id(ve_presets), !p_vvel[j]);
  if (pct >= 0) {
    lv_slider_set_value(id(ve_vel), pct, LV_ANIM_OFF);
    lv_label_set_text_fmt(id(ve_vel_txt), "%d%%", pct);
  } else {
    lv_slider_set_value(id(ve_vel), 0, LV_ANIM_OFF);
    lv_label_set_text(id(ve_vel_txt), "--");
  }
  static const int p_vp[] = """ + carr(VE_PRESETS) + """;
  lv_obj_t *p_vbp[] = """ + carr([f"id(ve_pre_{n})" for n in range(len(VE_PRESETS))]) + """;
  for (int n = 0; n < """ + str(len(VE_PRESETS)) + """; n++)
    lv_obj_set_state(p_vbp[n], LV_STATE_CHECKED, (p_vp[n] == 0 && !lig) || (pct >= 0 && p_vp[n] > 0 && abs(pct - p_vp[n]) <= 12));
@@VE>
@@AS<
} else if (""" + faixa(D_AS, len(ASS)) + """) {
  // ---- aspirador
  const int j = d - """ + str(D_AS) + """;
  static const char *const p_anome[] = """ + sarr([a["nome"] for a in ASS]) + """;
  static const char *const p_aamb[] = """ + sarr([a["area"] for a in ASS]) + """;
  static const char *const p_aic[] = """ + carr([cp_c(a["ic96"]) for a in ASS]) + """;
  text_sensor::TextSensor *p_ast[] = """ + carr([f"id(as_st_{a['chave']})" for a in ASS]) + """;
  sensor::Sensor *p_abat[] = """ + carr([f"id(as_bat_{a['chave']})" for a in ASS]) + """;
  const std::string &e = p_ast[j]->state;
  const float bat = p_abat[j]->state;
  lv_label_set_text(id(as_titulo), p_anome[j]);
  if (!std::isnan(bat)) lv_label_set_text_fmt(id(as_sub), """ + cq("%s  ·  " + T("bateria_pct")) + """, p_aamb[j], (int) lroundf(bat));
  else lv_label_set_text(id(as_sub), p_aamb[j]);
  lv_label_set_text(id(as_ic), p_aic[j]);
  lv_label_set_text(id(as_estado), e.empty() ? "--" : p_traduz_disp(e));
  const bool limpando = e == "cleaning" || e == "returning";
  lv_obj_set_state(id(as_card), LV_STATE_CHECKED, limpando);
  lv_label_set_text(id(as_iniciar_ic), e == "cleaning" ? "\\U000F03E4" : "\\U000F040A");
  lv_label_set_text(id(as_iniciar_txt), e == "cleaning" ? """ + cq(T("pausar")) + """ : """ + cq(T("iniciar")) + """);
  lv_obj_set_hidden(id(as_base), e == "docked");
@@AS>
@@AQ<
} else if (""" + faixa(D_AQ, len(AQS)) + """) {
  // ---- aquecedor de água
  const int j = d - """ + str(D_AQ) + """;
  static const char *const p_qnome[] = """ + sarr([a["nome"] for a in AQS]) + """;
  static const char *const p_qmodos[] = """ + sarr(AQ_MODOS or [""]) + """;
  static const bool p_qvis[][""" + str(max(1, len(AQ_MODOS))) + """] = """ + carr([carr([b(m in a["modos"]) for m in AQ_MODOS] or ["false"]) for a in AQS]) + """;
  static const bool p_qliga[] = """ + carr([b(a["liga"]) for a in AQS]) + """;
  lv_obj_t *p_qbm[] = """ + carr([f"id(aq_modo_{n})" for n in range(len(AQ_MODOS))] or ["nullptr"]) + """;
  text_sensor::TextSensor *p_qst[] = """ + carr([f"id(aq_st_{a['chave']})" for a in AQS]) + """;
  sensor::Sensor *p_qt[] = """ + carr([f"id(aq_alvo_{a['chave']})" for a in AQS]) + """;
  sensor::Sensor *p_qa[] = """ + carr([f"id(aq_atual_{a['chave']})" for a in AQS]) + """;
  const std::string &e = p_qst[j]->state;
  const bool lig = p_ligado(e);
  lv_label_set_text(id(aq_titulo), p_qnome[j]);
  const float at = p_qa[j]->state;
  if (!std::isnan(at)) lv_label_set_text_fmt(id(aq_sub), """ + cq(T("atual_c") + "  ·  %s") + """, (int) lroundf(at), lig ? p_traduz_disp(e) : """ + cq(T("desligado")) + """);
  else lv_label_set_text(id(aq_sub), lig ? p_traduz_disp(e) : """ + cq(T("desligado")) + """);
  bool tem_modo = false;
  for (int n = 0; n < """ + str(len(AQ_MODOS)) + """; n++) {
    tem_modo |= p_qvis[j][n];
    lv_obj_set_hidden(p_qbm[n], !p_qvis[j][n]);
    lv_obj_set_state(p_qbm[n], LV_STATE_CHECKED, e == p_qmodos[n]);
  }
  lv_obj_set_hidden(id(aq_bloco_modos), !tem_modo);
  lv_obj_set_hidden(id(aq_liga), !p_qliga[j]);
  lv_obj_set_state(id(aq_liga), LV_STATE_CHECKED, lig);
  lv_label_set_text(id(aq_liga_txt), lig ? """ + cq(T("desligar")) + """ : """ + cq(T("ligar")) + """);
  const float t = p_qt[j]->state;
  if (!std::isnan(t) && millis() - id(aq_ms) > 3000) id(aq_alvo_g) = t;
  if (std::isnan(id(aq_alvo_g))) lv_label_set_text(id(aq_temp_txt), "--°");
  else lv_label_set_text_fmt(id(aq_temp_txt), "%d°", (int) lroundf(id(aq_alvo_g)));
@@AQ>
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
    return """bool lig = false, alerta = false, positivo = false;
int cond = -1;
std::string txt;
// Estados comuns em português (os mesmos do NSPanel Essential)
static const char *const p_est[] = """ + sarr([a for a, _ in ESTADOS_PT]) + """;
static const char *const p_estt[] = """ + sarr([t for _, t in ESTADOS_PT]) + """;
auto p_traduz = [&](const std::string &s) -> std::string {
  for (int n = 0; n < """ + str(len(ESTADOS_PT)) + """; n++) if (s == p_est[n]) return p_estt[n];
  return s;
};
if (e.empty() || e == "unknown") {
  txt = "--";
} else if (e == "unavailable") {
  txt = """ + cq(T("indisp")) + """;
} else if (dom == "sensor" || dom == "input_number" || dom == "number") {
  char *fim = nullptr;
  float v = strtof(e.c_str(), &fim);
  if (fim != e.c_str() && *fim == '\\0') {
    char t[16];
    snprintf(t, sizeof(t), (fabsf(v) >= 100 || v == (float) (int) v) ? "%.0f" : "%.1f", v);
    """ + cdec("t") + """
    txt = t;
    positivo = v > 0;
    if (un[0] != '\\0') txt += std::string(strcmp(un, "%") == 0 ? "" : " ") + un;
  } else {
    txt = p_traduz(e);
  }
} else if (dom == "binary_sensor") {
  lig = e == "on";
  static const char *const p_dc[] = """ + sarr([c for c, _, _ in BS_CLASSES]) + """;
  static const char *const p_dcon[] = """ + sarr([a for _, a, _ in BS_CLASSES]) + """;
  static const char *const p_dcoff[] = """ + sarr([b for _, _, b in BS_CLASSES]) + """;
  txt = lig ? """ + cq(T("ligado")) + """ : """ + cq(T("desligado")) + """;
  for (int n = 0; n < """ + str(len(BS_CLASSES)) + """; n++) if (dc == p_dc[n]) txt = lig ? p_dcon[n] : p_dcoff[n];
  alerta = lig && (dc == "door" || dc == "window" || dc == "opening" || dc == "garage_door" || dc == "moisture" ||
                   dc == "smoke" || dc == "gas" || dc == "carbon_monoxide" || dc == "problem" || dc == "safety" ||
                   dc == "tamper" || dc == "lock");
} else if (dom == "lock") {
  lig = alerta = e != "locked";
  txt = p_traduz(e);
} else if (dom == "scene" || dom == "button" || dom == "input_button") {
  txt = "";   // o estado é a hora do último uso
} else if (dom == "script") {
  lig = e == "on";
  txt = lig ? """ + cq(T("rodando")) + """ : "";
} else if (dom == "light") {
  lig = e == "on";
  txt = lig ? """ + cq(T("ligado")) + """ : """ + cq(T("desligado")) + """;
  if (lig && !std::isnan(num)) { char t[16]; snprintf(t, sizeof(t), " %d%%", (int) lroundf(num * 100.0f / 255.0f)); txt += t; }
} else if (dom == "cover") {
  lig = e == "open" || e == "opening";
  txt = p_traduz(e);
  if (e == "open" && !std::isnan(num) && num < 99.5f) { char t[16]; snprintf(t, sizeof(t), " %d%%", (int) lroundf(num)); txt += t; }
} else if (dom == "climate" || dom == "water_heater") {
  lig = e != "off";
  txt = p_traduz(e);
  if (lig && !std::isnan(num)) { char t[16]; snprintf(t, sizeof(t), "  %d°", (int) lroundf(num)); txt += t; }
} else if (dom == "fan") {
  lig = e == "on";
  txt = lig ? """ + cq(T("ligado")) + """ : """ + cq(T("desligado")) + """;
  if (lig && !std::isnan(num)) { char t[16]; snprintf(t, sizeof(t), " %d%%", (int) lroundf(num)); txt += t; }
} else if (dom == "media_player") {
  lig = !(e == "off" || e == "standby" || e == "idle");
  txt = p_traduz(e);
} else if (dom == "vacuum" || dom == "lawn_mower") {
  lig = e == "cleaning" || e == "returning" || e == "mowing";
  alerta = e == "error";
  txt = p_traduz(e);
} else if (dom == "alarm_control_panel") {
  lig = e != "disarmed";
  alerta = e == "triggered";
  txt = p_traduz(e);
""" + tempo + """} else {
  lig = e == "on";
  txt = p_traduz(e);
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
(void) alerta; (void) lig; (void) cond; (void) positivo;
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
// 0 = normal, 1 = ativo (ciano), 2 = alerta (âmbar), conforme o Destaque do card
// (auto, ativo, alerta, nunca); um valor numérico conta como ativo só se for maior que 0
static const uint8_t p_rdest[] = """ + carr([str(("auto", "ativo", "alerta", "nunca").index(c["destaque"])) for c in RESUMO]) + """;
const bool em_uso = lig || positivo;
int est = alerta ? 2 : (lig ? 1 : 0);
if (p_rdest[c] == 1) est = em_uso ? 1 : 0;
else if (p_rdest[c] == 2) est = em_uso ? 2 : 0;
else if (p_rdest[c] == 3) est = 0;
static const uint32_t borda[] = {0x2A3A5C, 0x3BC9F5, 0xFFB020};
static const uint32_t cor[] = {0xE6ECF5, 0xFFFFFF, 0xFFB020};
lv_label_set_text(p_rval[c], txt.c_str());
lv_obj_set_style_border_color(p_rtile[c], lv_color_hex(borda[est]), LV_PART_MAIN);
lv_obj_set_style_border_width(p_rtile[c], est ? 2 : 1, LV_PART_MAIN);
lv_obj_set_style_text_color(p_rval[c], lv_color_hex(cor[est]), LV_PART_MAIN);
lv_obj_set_style_opa(p_rtile[c], e == "unavailable" ? LV_OPA_50 : LV_OPA_COVER, 0);"""

RELOGIO = """auto agora = id(relogio).now();
if (!agora.is_valid()) return;
static const char *const dias[] = """ + sarr(TX["dias_data"]) + """;
static const char *const meses[] = """ + sarr(TX["meses"]) + """;
lv_obj_t *horas[] = {id(info_hora), id(pt_hora)};
lv_obj_t *datas[] = {id(info_data), id(pt_data)};""" + ("""
lv_obj_t *ampm[] = {id(info_ampm), id(pt_ampm)};
int h12 = agora.hour % 12;
if (h12 == 0) h12 = 12;""" if FMT["relogio_12h"] else "") + """
for (int c = 0; c < 2; c++) {""" + ("""
  // 12 h: a hora nos dígitos grandes e o AM/PM ao lado, menor (as fontes grandes só têm dígitos)
  lv_label_set_text_fmt(horas[c], "%d:%02d", h12, agora.minute);
  lv_label_set_text(ampm[c], agora.hour < 12 ? "AM" : "PM");
  lv_obj_update_layout(horas[c]);
  lv_obj_align_to(ampm[c], horas[c], LV_ALIGN_OUT_RIGHT_BOTTOM, 6, c == 0 ? -12 : -22);""" if FMT["relogio_12h"] else """
  lv_label_set_text_fmt(horas[c], "%02d:%02d", agora.hour, agora.minute);""") + ("""
  lv_label_set_text_fmt(datas[c], "%s, %s %d", dias[(agora.day_of_week + 6) % 7], meses[(agora.month + 11) % 12], agora.day_of_month);"""
  if FMT["data_mes_antes"] else """
  lv_label_set_text_fmt(datas[c], "%s, %d %s", dias[(agora.day_of_week + 6) % 7], agora.day_of_month, meses[(agora.month + 11) % 12]);""") + """
}
// Protetor de tela: muda o bloco de lugar a cada minuto (anti-marca)
static const int p_pty[] = """ + carr([str(v) for v in PT_POSICOES]) + """;
static int passo = 0;
if (id(dormindo)) {
  passo = (passo + 1) % """ + str(len(PT_POSICOES)) + """;
  lv_obj_set_y(id(pt_bloco), p_pty[passo]);
}"""

# Previsão do tempo: mostra o dia prev_dia (data, condição, máxima e mínima, chuva, precipitação e vento)
SINC_PREVISAO = ("""
static const char *const p_cond[] = """ + sarr([c for c, _, _ in TEMPO_CONDICOES]) + """;
static const char *const p_ctxt[] = """ + sarr([t for _, _, t in TEMPO_CONDICOES]) + """;
static const char *const p_cic[] = """ + carr(['"' + chr(92) + "U000" + MDI[ic] + '"' for _, ic, _ in TEMPO_CONDICOES]) + """;
static const char *const dias[] = """ + sarr(TX["dias"]) + """;
static const char *const meses[] = """ + sarr(TX["meses"]) + """;
lv_obj_t *p_pt[] = {id(prev_pt_0), id(prev_pt_1), id(prev_pt_2), id(prev_pt_3), id(prev_pt_4)};
const int n = std::min((int) id(prev_datas).size(), 5);
int d = id(prev_dia);
if (d >= n) d = n - 1;
if (d < 0) d = 0;
id(prev_dia) = d;
for (int k = 0; k < 5; k++) {
  lv_obj_set_hidden(p_pt[k], k >= n);
  lv_obj_set_style_bg_color(p_pt[k], lv_color_hex(k == d ? 0xE6ECF5 : 0x2A3A5C), LV_PART_MAIN);
}
auto val = [d](const std::vector<float> &v) { return d < (int) v.size() ? v[d] : -999.0f; };
if (n == 0) {
  lv_label_set_text(id(prev_sub), """ + cq(T("sem_previsao")) + """);
  lv_label_set_text(id(prev_cond_txt), """ + cq(T("sem_previsao")) + """);
  lv_label_set_text(id(prev_max_txt), "--°");
  lv_label_set_text(id(prev_min_txt), "");
  lv_label_set_text(id(prev_chuva_txt), "--");
  lv_label_set_text(id(prev_mm_txt), "--");
  lv_label_set_text(id(prev_vento_txt), "--");
  return;
}
// Data: "Hoje", "Amanhã" ou o dia da semana, e o dia do mês
int ano = 0, mes = 1, dia = 1;
sscanf(id(prev_datas)[d].c_str(), "%d-%d-%d", &ano, &mes, &dia);
if (mes < 1 || mes > 12) mes = 1;
static const int p_t[] = {0, 3, 2, 5, 0, 3, 5, 1, 4, 6, 2, 4};
const int y = ano - (mes < 3);
const int dow = ((y + y / 4 - y / 100 + y / 400 + p_t[mes - 1] + dia) % 7 + 7) % 7;
std::string nome = dias[dow];
auto agora = id(relogio).now();
if (agora.is_valid()) {
  auto amanha = ESPTime::from_epoch_local(agora.timestamp + 86400);
  if (agora.year == ano && agora.month == mes && agora.day_of_month == dia) nome = """ + cq(T("hoje")) + """;
  else if (amanha.year == ano && amanha.month == mes && amanha.day_of_month == dia) nome = """ + cq(T("amanha")) + """;
}
""" + ('lv_label_set_text_fmt(id(prev_sub), "%s, %s %d", nome.c_str(), meses[mes - 1], dia);' if FMT["data_mes_antes"] else
        'lv_label_set_text_fmt(id(prev_sub), "%s, %d %s", nome.c_str(), dia, meses[mes - 1]);') + """
// Condição
const std::string c = d < (int) id(prev_cond).size() ? id(prev_cond)[d] : std::string("");
int cond = -1;
for (int k = 0; k < """ + str(len(TEMPO_CONDICOES)) + """; k++) if (c == p_cond[k]) cond = k;
lv_label_set_text(id(prev_cond_txt), cond >= 0 ? p_ctxt[cond] : (c.empty() ? "--" : c.c_str()));
lv_label_set_text(id(prev_ic), cond >= 0 ? p_cic[cond] : p_cic[7]);
// Temperaturas, chuva, precipitação e vento (-999 = o serviço não informou)
const float mx = val(id(prev_max)), mn = val(id(prev_min));
if (mx > -900) lv_label_set_text_fmt(id(prev_max_txt), "%d°", (int) lroundf(mx));
else lv_label_set_text(id(prev_max_txt), "--°");
if (mn > -900) lv_label_set_text_fmt(id(prev_min_txt), "/ %d°", (int) lroundf(mn));
else lv_label_set_text(id(prev_min_txt), "");
const float ch = val(id(prev_chuva)), mm = val(id(prev_mm)), ve = val(id(prev_vento));
if (ch > -900) lv_label_set_text_fmt(id(prev_chuva_txt), "%d%%", (int) lroundf(ch));
else lv_label_set_text(id(prev_chuva_txt), "--");
if (mm > -900) {
  char t[16];
  snprintf(t, sizeof(t), "%.1f mm", mm);
  """ + cdec("t") + """
  lv_label_set_text(id(prev_mm_txt), t);
}
else lv_label_set_text(id(prev_mm_txt), "--");
if (ve > -900) lv_label_set_text_fmt(id(prev_vento_txt), "%d %s", (int) lroundf(ve), id(prev_un_vento).c_str());
else lv_label_set_text(id(prev_vento_txt), "--");""") if TEM_TEMPO else ""

# Lista de escolha: os itens (efeitos da luz aberta ou modos do ventilador aberto), com o atual destacado
_ef_todos = [e for l in LUZES for e in l[10]]
_ef_ini = [sum(len(x[10]) for x in LUZES[:i]) for i in range(len(LUZES))]
_vp_todos = [m for v in VES for m in v["presets"]]
_vp_ini = [sum(len(x["presets"]) for x in VES[:i]) for i in range(len(VES))]
_af_todos = [x for a in ARS for x in a["fans"]]
_af_ini = [sum(len(x["fans"]) for x in ARS[:i]) for i in range(len(ARS))]
_as_todos = [x for a in ARS for x in a["swings"]]
_as_ini = [sum(len(x["swings"]) for x in ARS[:i]) for i in range(len(ARS))]
_FAN_NOME, _SW_NOME = dict(AR_FANS_CONHECIDOS), dict(AR_SWING_CONHECIDOS)
LISTA_N = max([len(l[10]) for l in LUZES] + [len(v["presets"]) for v in VES] +
              [len(a["fans"]) for a in ARS] + [len(a["swings"]) for a in ARS] + [1])
_lista_ar = "".join(f"""
}} else if (t == {t}) {{
  static const char *const p_av[] = {sarr(todos or [""])};
  static const char *const p_an[] = {sarr([nomes[x] for x in todos] or [""])};
  static const int p_ini[] = {carr(ini)};
  static const int p_qtd[] = {carr([len(a[campo]) for a in ARS])};
  text_sensor::TextSensor *p_aat[] = {carr([f"id({sid}_{a['chave']})" for a in ARS])};
  const int j = id(disp_sel) - {D_AR};
  if (j < 0 || j >= {NA}) return;
  for (int k = 0; k < p_qtd[j]; k++) {{
    id(lista_itens).push_back(p_av[p_ini[j] + k]);
    id(lista_rotulos).push_back(p_an[p_ini[j] + k]);
  }}
  atual = p_aat[j]->state;
  lv_label_set_text(id(lista_titulo), "{titulo}");""" for t, todos, nomes, ini, campo, sid, titulo in
    [(3, _af_todos, _FAN_NOME, _af_ini, "fans", "cl_fan", T("ventilacao")),
     (4, _as_todos, _SW_NOME, _as_ini, "swings", "cl_swing", T("oscilacao"))]) if ARS else ""
ABRIR_LISTA = """id(lista_tipo) = t;
id(lista_itens).clear();
id(lista_rotulos).clear();
std::string atual;
if (t == 1) {
  static const char *const p_ef[] = """ + sarr(_ef_todos or [""]) + """;
  static const int p_ini[] = """ + carr(_ef_ini) + """;
  static const int p_qtd[] = """ + carr([len(l[10]) for l in LUZES]) + """;""" + ("""
  text_sensor::TextSensor *p_efs[] = """ + carr([f"id(ef_{l[0]})" if l[10] else "nullptr" for l in LUZES]) + """;""" if TEM_EFEITOS else "") + """
  const int i = id(luz_sel);
  if (i < 0 || i >= """ + str(N) + """) return;
  for (int k = 0; k < p_qtd[i]; k++) id(lista_itens).push_back(p_ef[p_ini[i] + k]);""" + ("""
  if (p_efs[i] != nullptr) atual = p_efs[i]->state;""" if TEM_EFEITOS else "") + """
  lv_label_set_text(id(lista_titulo), """ + cq(T("efeito")) + """);""" + _lista_ar + """
} else {""" + ("""
  static const char *const p_vp[] = """ + sarr(_vp_todos or [""]) + """;
  static const int p_ini[] = """ + carr(_vp_ini) + """;
  static const int p_qtd[] = """ + carr([len(v["presets"]) for v in VES]) + """;
  text_sensor::TextSensor *p_vmo[] = """ + carr([f"id(ve_modo_{v['chave']})" for v in VES]) + """;
  const int j = id(disp_sel) - """ + str(D_VE) + """;
  if (j < 0 || j >= """ + str(len(VES)) + """) return;
  for (int k = 0; k < p_qtd[j]; k++) id(lista_itens).push_back(p_vp[p_ini[j] + k]);
  atual = p_vmo[j]->state;""" if VES else "") + """
  lv_label_set_text(id(lista_titulo), """ + cq(T("modo")) + """);
}
lv_obj_t *p_lb[] = """ + carr([f"id(lista_b_{n})" for n in range(LISTA_N)]) + """;
lv_obj_t *p_lt[] = """ + carr([f"id(lista_t_{n})" for n in range(LISTA_N)]) + """;
const int n = id(lista_itens).size();
while ((int) id(lista_rotulos).size() < n) id(lista_rotulos).push_back(id(lista_itens)[id(lista_rotulos).size()]);
for (int k = 0; k < """ + str(LISTA_N) + """; k++) {
  lv_obj_set_hidden(p_lb[k], k >= n);
  if (k < n) lv_label_set_text(p_lt[k], id(lista_rotulos)[k].c_str());
  lv_obj_set_state(p_lb[k], LV_STATE_CHECKED, k < n && id(lista_itens)[k] == atual);
}
// A lista tem a altura dos itens (botões de 56 px, 8 px entre eles), até 368 px; acima disso, rola
int alt = n * 64 - 8;
if (alt < 56) alt = 56;
if (alt > 368) alt = 368;
lv_obj_set_height(id(lista_rolagem), alt);
lv_obj_set_height(id(lista_painel), alt + 64);
lv_obj_scroll_to_y(id(lista_rolagem), 0, LV_ANIM_OFF);"""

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
id(simp_sel) = -1;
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
    "id(volta_resumo) = false;",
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
    "@@INT<",
    "  else if (p_tipo[b] == 2) id(abrir_simples).execute(i);",
    "@@INT>",
    "} else if (a == 3) {",
    "  id(acao_personalizada).execute(b);",
    "}",
])


def cadeia_disp():
    """Abre a página de detalhes do dispositivo d (mídia, ar ou persiana), só com as que existem."""
    tipos = ([("d < " + str(NM), "pagina_media")] if TEM_MEDIA else []) + \
            ([(faixa(D_AR, NA), "pagina_ar")] if TEM_AR else []) + ([(f"d == {D_PE}", "pagina_persiana")] if TEM_PE else []) + \
            ([(faixa(D_VE, len(VES)), "pagina_ventilador")] if TEM_VE else []) + \
            ([(faixa(D_AS, len(ASS)), "pagina_aspirador")] if TEM_AS else []) + \
            ([(faixa(D_AQ, len(AQS)), "pagina_aquecedor")] if TEM_AQ else [])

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
(void) cond;
lv_label_set_text(p_sval[s], txt.c_str());
""" + cpp_destaque([b["destaque"] for b in SIMPLES], "s", "p_sbtn[s]", "lig || positivo", alerta="alerta") + """
lv_obj_set_style_opa(p_sbtn[s], e == "unavailable" ? LV_OPA_50 : LV_OPA_COVER, 0);
@@INT<
if (id(simp_sel) == s) {
  static const char *const p_snome[] = """ + sarr([b_["nome"] for b_ in SIMPLES]) + """;
  static const char *const p_samb[] = """ + sarr([b_["area"] for b_ in SIMPLES]) + """;
  static const char *const p_sic[] = """ + carr([cp_c(b_["ic"]) if b_["pagina_int"] else '""' for b_ in SIMPLES]) + """;
  lv_label_set_text(id(int_titulo), p_snome[s]);
  lv_label_set_text(id(int_sub), p_samb[s]);
  lv_label_set_text(id(int_ic), p_sic[s]);
  lv_label_set_text(id(int_estado), txt.empty() ? """ + cq(T("acionar")) + """ : txt.c_str());
  lv_obj_set_state(id(int_card), LV_STATE_CHECKED, lig);
}
@@INT>"""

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
  ic_base: "\\U000F0F9C"      # home-import-outline
@SUBS_ICONES@
esphome:
  name: ${name}
  friendly_name: ${friendly_name}
  comment: Guition Essential
  min_version: 2026.12.0   # image: platform online_image (capa da mídia)
  project:
    name: victorvcunha.guition-essential
    version: """ + VERSAO + """
  on_boot:
    priority: -100
    then:
      - lambda: |-
          // a interface e o pacote base (remoto) precisam ser da mesma versão
          static_assert(std::string_view(ESPHOME_PROJECT_VERSION) == "@VERSAO@",
                        """ + cq(TX["erros"]["pacote_versao"]) + """);
""" + ind(AJUSTA_RODA, 10) + """
      - text_sensor.template.publish:
          id: versao_firmware
          state: \"""" + VERSAO + """\"
      - script.execute:
          id: ir_pagina
          nome: "@PRINCIPAL@"
@@TEMPO<
      - script.execute: pedir_previsao
@@TEMPO>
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
@@TEMPO<
  # A previsão do tempo, mandada pelo blueprint quando o painel pede (evento esphome.guition_essential, tipo previsao)
  actions:
    - action: previsao
      variables:
        datas: string[]
        condicoes: string[]
        maximas: float[]
        minimas: float[]
        chuva: float[]
        mm: float[]
        vento: float[]
        unidade_vento: string
      then:
        - lambda: |-
            id(prev_datas) = datas;
            id(prev_cond) = condicoes;
            id(prev_max) = maximas;
            id(prev_min) = minimas;
            id(prev_chuva) = chuva;
            id(prev_mm) = mm;
            id(prev_vento) = vento;
            id(prev_un_vento) = unidade_vento;
            id(prev_ms) = millis();
        - script.execute: sinc_previsao
@@TEMPO>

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
    initial_option: """ + PAGINA_PRINCIPAL + """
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

# Capa da mídia: plataforma online_image do image (a forma antiga, "online_image:", sai no ESPHome 2027.1)
image:
  - platform: online_image
    id: capa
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
    id: roboto_15
    size: 15
    glyphsets: [GF_Latin_Core]
    ignore_missing_glyphs: true   # acentos combinantes do conjunto que a Roboto não tem
  - file: "gfonts://Roboto"
    id: roboto_17
    size: 17
    glyphsets: [GF_Latin_Core]
    ignore_missing_glyphs: true   # acentos combinantes do conjunto que a Roboto não tem
  - file: "gfonts://Roboto"
    id: roboto_18
    size: 18
    glyphsets: [GF_Latin_Core]
    ignore_missing_glyphs: true   # acentos combinantes do conjunto que a Roboto não tem
  - file: "gfonts://Roboto"
    id: roboto_24
    size: 24
    glyphsets: [GF_Latin_Core]
    ignore_missing_glyphs: true   # acentos combinantes do conjunto que a Roboto não tem
  - file: "gfonts://Roboto@500"
    id: roboto_m17
    size: 17
    glyphsets: [GF_Latin_Core]
    ignore_missing_glyphs: true   # acentos combinantes do conjunto que a Roboto não tem
  - file: "gfonts://Roboto@500"
    id: roboto_m20
    size: 20
    glyphsets: [GF_Latin_Core]
    ignore_missing_glyphs: true   # acentos combinantes do conjunto que a Roboto não tem
  - file: "gfonts://Roboto@500"
    id: roboto_m28
    size: 28
    glyphsets: [GF_Latin_Core]
    ignore_missing_glyphs: true   # acentos combinantes do conjunto que a Roboto não tem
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
             "${ic_subir}", "${ic_parar}", "${ic_descer}", "${ic_mais}", "${ic_menos}", "${ic_base}"]
@@GRANDE<
  - file:
      type: web
      url: https://raw.githubusercontent.com/Templarian/MaterialDesign-Webfont/master/fonts/materialdesignicons-webfont.ttf
    id: mdi_96
    size: 96
    glyphs: [@GLIFOS_96@]
@@GRANDE>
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
  - id: volta_resumo     # detalhes abertos pelo Resumo: o X volta para ele
    type: bool
    initial_value: "false"
  - id: simp_sel         # interruptor/botão aberto no card grande (-1 = nenhum)
    type: int
    initial_value: "-1"
@@AQ<
  - id: aq_alvo_g        # temperatura alvo mostrada no aquecedor
    type: float
    initial_value: "NAN"
  - id: aq_ms            # último ajuste de temperatura feito no painel
    type: uint32_t
    initial_value: "0"
@@AQ>
@@LISTA<
  - id: lista_tipo       # o que a lista de escolha mostra (1 = efeitos, 2 = modos do ventilador)
    type: int
    initial_value: "0"
  - id: lista_itens      # valores enviados ao HA
    type: std::vector<std::string>
  - id: lista_rotulos    # o que a lista mostra (vazio: os próprios valores)
    type: std::vector<std::string>
@@LISTA>
@@TEMPO<
  # Previsão do tempo (até 5 dias), como o blueprint mandou
  - id: prev_datas
    type: std::vector<std::string>
  - id: prev_cond
    type: std::vector<std::string>
  - id: prev_max
    type: std::vector<float>
  - id: prev_min
    type: std::vector<float>
  - id: prev_chuva
    type: std::vector<float>
  - id: prev_mm
    type: std::vector<float>
  - id: prev_vento
    type: std::vector<float>
  - id: prev_un_vento
    type: std::string
  - id: prev_ms          # quando a previsão chegou (0 = nunca)
    type: uint32_t
    initial_value: "0"
  - id: prev_dia         # dia mostrado (0 = o primeiro)
    type: int
    initial_value: "0"
@@TEMPO>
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
    # Sem isto, o primeiro estado (a luz já apagada ao ligar o painel) não atualiza o card, que fica em "–"
    trigger_on_initial_state: true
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
          else {{
            char t[24];
            snprintf(t, sizeof(t), "%.1f", x);
            {cdec("t")}
            lv_label_set_text_fmt(id(pt_temp_val), "%s {PT_TEMP['unidade']}", t);
          }}""")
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


def sensor_ha(ent, atributo, sid, gatilho):
    """Um sensor (ou text_sensor) homeassistant interno que chama o gatilho ao mudar."""
    attr = f"\n    attribute: {atributo}" if atributo else ""
    return f"""  - platform: homeassistant
    entity_id: {ent}{attr}
    id: {sid}
    internal: true
    on_value:
{gatilho}"""


_num = []
for _j, _a in enumerate(ARS):
    _num += [sensor_ha(_a["entidade"], "temperature", f"cl_temp_{_a['chave']}", gat_disp(D_AR + _j)),
             sensor_ha(_a["entidade"], "current_temperature", f"cl_amb_{_a['chave']}", gat_disp(D_AR + _j))]
for _j, _v in enumerate(VES):
    _num.append(sensor_ha(_v["entidade"], "percentage", f"ve_pct_{_v['chave']}", gat_disp(D_VE + _j)))
for _j, _a in enumerate(ASS):
    _num.append(sensor_ha(_a["entidade"], "battery_level", f"as_bat_{_a['chave']}", gat_disp(D_AS + _j)))
for _j, _a in enumerate(AQS):
    _num += [sensor_ha(_a["entidade"], "temperature", f"aq_alvo_{_a['chave']}", gat_disp(D_AQ + _j)),
             sensor_ha(_a["entidade"], "current_temperature", f"aq_atual_{_a['chave']}", gat_disp(D_AQ + _j))]
if _num:
    w("\n".join(_num))
w(f"""@@PE<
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
_txt = []
for _j, _a in enumerate(ARS):
    _txt += [sensor_ha(_a["entidade"], None, f"cl_estado_{_a['chave']}", gat_disp(D_AR + _j)),
             sensor_ha(_a["entidade"], "fan_mode", f"cl_fan_{_a['chave']}", gat_disp(D_AR + _j)),
             sensor_ha(_a["entidade"], "swing_mode", f"cl_swing_{_a['chave']}", gat_disp(D_AR + _j))]
for _j, _v in enumerate(VES):
    _txt += [sensor_ha(_v["entidade"], None, f"ve_st_{_v['chave']}", gat_disp(D_VE + _j)),
             sensor_ha(_v["entidade"], "oscillating", f"ve_osc_{_v['chave']}", gat_disp(D_VE + _j)),
             sensor_ha(_v["entidade"], "preset_mode", f"ve_modo_{_v['chave']}", gat_disp(D_VE + _j))]
for _j, _a in enumerate(ASS):
    _txt.append(sensor_ha(_a["entidade"], None, f"as_st_{_a['chave']}", gat_disp(D_AS + _j)))
for _j, _a in enumerate(AQS):
    _txt.append(sensor_ha(_a["entidade"], None, f"aq_st_{_a['chave']}", gat_disp(D_AQ + _j)))
for _i, _l in enumerate(LUZES):
    if _l[10]:
        _txt.append(sensor_ha(_l[1], "effect", f"ef_{_l[0]}", gatilho_sinc(_i)))
if _txt:
    w("\n".join(_txt))
w(f"""@@PE<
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
          id(simp_sel) = -1;
          if (!id(entidade_detalhe).has_state() || id(entidade_detalhe).state != std::string("")) id(entidade_detalhe).publish_state("");
      - if:
          condition:
            lambda: return id(volta_resumo);
          then:
            - lambda: id(volta_resumo) = false;
            - lvgl.page.show: pagina_info
          else:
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
@@LISTA<
      - lvgl.widget.hide: lista
@@LISTA>
      - lambda: |-
          id(luz_sel) = -1;
          id(disp_sel) = -1;
          id(simp_sel) = -1;
          id(volta_resumo) = false;
          if (!id(entidade_detalhe).has_state() || id(entidade_detalhe).state != std::string("")) id(entidade_detalhe).publish_state("");
{ind(IR_PAGINA_GRADE, 10)}
      - if:
          condition:
            lambda: return nome == "resumo";
          then:
            - lvgl.page.show: pagina_info
          else:
            - script.execute: mostrar_grade

  # Entidade "Current Page": a página aberta, ou "screensaver" com a tela dormindo
  # (ela e "Detailed Entity" só são publicadas quando o valor muda)
  - id: publicar_pagina
    then:
      - lambda: |-
          const std::string pag = id(dormindo) ? std::string("screensaver") : id(pagina_nome);
          if (!id(pagina_atual).has_state() || id(pagina_atual).state != pag) id(pagina_atual).publish_state(pag);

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
                id(simp_sel) = -1;
                if (!id(entidade_detalhe).has_state() || id(entidade_detalhe).state != std::string("")) id(entidade_detalhe).publish_state("");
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

# Alternar um dispositivo: o serviço de cada um ("@vacuum": iniciar ou voltar para a base, conforme o estado)
AR_TOGGLE = """!lambda |-
            static const char *const p_tg[] = """ + sarr(D_TOGGLE) + """;
            std::string a = (d >= 0 && d < """ + str(ND) + """) ? p_tg[d] : "homeassistant.toggle";""" + ("""
            text_sensor::TextSensor *p_ast[] = """ + carr([f"id(as_st_{a['chave']})" for a in ASS]) + """;
            if (a == "@vacuum") a = p_ast[d - """ + str(D_AS) + """]->state == "cleaning" ? "vacuum.return_to_base" : "vacuum.start";""" if ASS else "") + """
            return a;"""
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
@@TEMPO<
  # Pede a previsão ao HA: a automação do blueprint busca (weather.get_forecasts) e manda pela ação "previsao"
  - id: pedir_previsao
    mode: single
    then:
      - wait_until:
          condition: api.connected
          timeout: 120s
      - if:
          condition: api.connected
          then:
            - homeassistant.event:
                event: esphome.guition_essential
                data:
                  tipo: previsao
                  painel: ${{name}}
                  entidade: {TEMPO_ENT if TEM_TEMPO else ""}
  - id: sinc_previsao
    then:
      - lambda: |-
{ind(SINC_PREVISAO, 10)}
  - id: abrir_previsao
    then:
      - lambda: id(prev_dia) = 0;
      - script.execute: sinc_previsao
      - lvgl.page.show: {{ id: pagina_previsao, animation: MOVE_LEFT, time: 220ms }}
      - if:
          condition:
            lambda: return id(prev_ms) == 0 || millis() - id(prev_ms) > 30UL * 60UL * 1000UL;
          then:
            - script.execute: pedir_previsao
  - id: mudar_dia
    parameters:
      passo: int
    then:
      - lambda: |-
          lv_indev_wait_release(lv_indev_active());
          int n = std::min((int) id(prev_datas).size(), 5);
          int d = id(prev_dia) + passo;
          if (d < 0 || d >= n) return;
          id(prev_dia) = d;
          id(sinc_previsao).execute();
@@TEMPO>

@@AR<
  - id: enviar_ar_temp
    mode: restart
    then:
      - delay: 800ms
      - homeassistant.action:
          action: climate.set_temperature
          data:
            entity_id: {dent_lambda("id(disp_sel)")}
            temperature: !lambda return to_string((int) lroundf(id(ar_alvo)));

  - id: ajustar_ar
    parameters:
      passo: int
    then:
      - lambda: |-
          static const int p_tmin[] = {carr([a["tmin"] for a in ARS])};
          static const int p_tmax[] = {carr([a["tmax"] for a in ARS])};
          int j = id(disp_sel) - {D_AR};
          if (j < 0 || j >= {NA}) return;
          float t = id(ar_alvo);
          if (std::isnan(t)) t = 23;
          t += passo;
          if (t < p_tmin[j]) t = p_tmin[j];
          if (t > p_tmax[j]) t = p_tmax[j];
          id(ar_alvo) = t;
          id(ar_ms) = millis();
          lv_label_set_text_fmt(id(ar_temp_txt), "%d°", (int) lroundf(t));
      - script.execute: enviar_ar_temp
@@AR>
@@AQ<
  - id: enviar_aq_temp
    mode: restart
    then:
      - delay: 800ms
      - homeassistant.action:
          action: water_heater.set_temperature
          data:
            entity_id: {dent_lambda("id(disp_sel)")}
            temperature: !lambda return to_string((int) lroundf(id(aq_alvo_g)));
  - id: ajustar_aq
    parameters:
      passo: int
    then:
      - lambda: |-
          static const int p_qmin[] = {carr([a["tmin"] for a in AQS])};
          static const int p_qmax[] = {carr([a["tmax"] for a in AQS])};
          int j = id(disp_sel) - {D_AQ};
          if (j < 0 || j >= {len(AQS)}) return;
          float t = id(aq_alvo_g);
          if (std::isnan(t)) t = (p_qmin[j] + p_qmax[j]) / 2;
          t += passo;
          if (t < p_qmin[j]) t = p_qmin[j];
          if (t > p_qmax[j]) t = p_qmax[j];
          id(aq_alvo_g) = t;
          id(aq_ms) = millis();
          lv_label_set_text_fmt(id(aq_temp_txt), "%d°", (int) lroundf(t));
      - script.execute: enviar_aq_temp
@@AQ>
@@LISTA<
  # Lista de escolha (efeitos da luz, modos do ventilador): t = 1 efeitos da luz aberta, 2 modos do ventilador aberto
  - id: abrir_lista
    parameters:
      t: int
    then:
      - lambda: |-
{ind(ABRIR_LISTA, 10)}
      - lvgl.widget.show: lista
  - id: escolher_lista
    parameters:
      n: int
    then:
      - lvgl.widget.hide: lista
      - if:
          condition:
            lambda: return n >= 0 && n < (int) id(lista_itens).size();
          then:
            - if:
                condition:
                  lambda: return id(lista_tipo) == 1;
                then:
                  - homeassistant.action:
                      action: light.turn_on
                      data:
                        entity_id: {ent_lambda("id(luz_sel)")}
                        effect: !lambda return id(lista_itens)[n];
            - if:
                condition:
                  lambda: return id(lista_tipo) == 2;
                then:
                  - homeassistant.action:
                      action: fan.set_preset_mode
                      data:
                        entity_id: {dent_lambda("id(disp_sel)")}
                        preset_mode: !lambda return id(lista_itens)[n];
            - if:
                condition:
                  lambda: return id(lista_tipo) == 3;
                then:
                  - homeassistant.action:
                      action: climate.set_fan_mode
                      data:
                        entity_id: {dent_lambda("id(disp_sel)")}
                        fan_mode: !lambda return id(lista_itens)[n];
            - if:
                condition:
                  lambda: return id(lista_tipo) == 4;
                then:
                  - homeassistant.action:
                      action: climate.set_swing_mode
                      data:
                        entity_id: {dent_lambda("id(disp_sel)")}
                        swing_mode: !lambda return id(lista_itens)[n];
@@LISTA>
@@INT<
  - id: abrir_simples
    parameters:
      s: int
    then:
      - lambda: |-
          id(simp_sel) = s;
          id(luz_sel) = -1;
          id(disp_sel) = -1;
          static const char *const p_sent[] = {sarr([b_["entidade"] for b_ in SIMPLES])};
          if (s >= 0 && s < {NS}) if (!id(entidade_detalhe).has_state() || id(entidade_detalhe).state != std::string(p_sent[s])) id(entidade_detalhe).publish_state(p_sent[s]);
      - script.execute:
          id: atualizar_simples
          s: !lambda return s;
      - lvgl.page.show: pagina_interruptor
@@INT>
""")


# A previsão é pedida de novo a cada 30 minutos
w("""@@TEMPO<
interval:
  - interval: 30min
    then:
      - script.execute: pedir_previsao
@@TEMPO>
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
    # Card de 146 px: arco de 82 px no topo (as pontas descem até uns 77 px), o ícone no centro dele e o status
    # logo abaixo das pontas, antes do nome (que começa por volta de 102 px)
    - id: card_icone
      text_font: mdi_30
      align: TOP_MID
      y: 26
    - id: card_valor
      text_font: roboto_18
      text_color: 0xB8C4D8
      align: TOP_MID
      y: 80
    - id: card_nome
      text_font: roboto_m17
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
      text_font: roboto_18
      text_color: 0xE6ECF5
    - id: bolinha
      width: 68
      height: 42
      radius: 21
      border_width: 2
      border_color: 0x2A3A5C
      bg_opa: COVER

@@LISTA<
  # Lista de escolha (efeitos da luz, modos do ventilador), por cima de qualquer página
  top_layer:
    widgets:
      - obj:
          id: lista
          hidden: true
          x: 0
          y: 0
          width: 480
          height: 480
          radius: 0
          border_width: 0
          pad_all: 0
          bg_color: 0x000000
          bg_opa: 70%
          scrollable: false
          on_click:
            - lvgl.widget.hide: lista
          widgets:
            - obj:
                id: lista_painel
                styles: painel
                align: CENTER
                width: 420
                height: 440
                scrollable: false
                widgets:
                  - label: { id: lista_titulo, x: 8, y: 4, text_font: roboto_m28, styles: texto_claro, text: "" }
                  - obj:
                      id: lista_rolagem
                      x: 0
                      y: 48
                      width: 100%
                      height: 368
                      bg_opa: TRANSP
                      border_width: 0
                      radius: 0
                      pad_all: 0
                      layout:
                        type: flex
                        flex_flow: COLUMN
                        pad_row: 8
                      widgets:
@LISTA_ITENS@
@@LISTA>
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

def detalhe_do_card(c):
    """Ações que abrem os detalhes da entidade do card, quando o painel tem página para ela (a mesma entidade numa
    página de botões); senão, None."""
    if c["dominio"] == "weather" and c["entidade"] == TEMPO_ENT:
        return "script.execute: abrir_previsao"
    for b in BOTOES:
        if b["entidade"] != c["entidade"]:
            continue
        if b["tipo"] == "luz" and DETALHES in (b["t1"], b["t2"]):
            return f"script.execute: {{ id: abrir_detalhe, idx: {b['idx']} }}"
        if b["tipo"] == "disp":
            return f"script.execute: {{ id: abrir_disp, d: {b['idx']} }}"
        if b["tipo"] == "simples" and b["pagina_int"]:
            return f"script.execute: {{ id: abrir_simples, s: {b['idx']} }}"
    return None


def info_tiles(suf):
    out = []
    for c in RESUMO:
        n = RESUMO.index(c)
        det = detalhe_do_card(c) if c["detalhes"] else None
        if det:
            acao = f"\n              - lambda: id(volta_resumo) = true;\n              - {det}"
        elif c["acao"]:
            acao = f"\n              - script.execute: {{ id: acao_personalizada, b: {NB + n} }}"
        elif ACAO_RESUMO.get(c["dominio"]):
            acao = f"\n              - script.execute: {{ id: alternar_resumo, c: {n} }}"
        else:
            acao = ""
        if acao:
            acao = "\n            pressed:\n              bg_color: 0x24375C\n            on_click:" + acao
        # A linha se divide entre os cards configurados nela (como nas páginas de botões)
        da_linha = [o for o in RESUMO if o["n"] // 3 == c["n"] // 3]
        k = len(da_linha)
        vao = 6 // k
        largura = (468 - 6 * (k - 1)) // k - 16   # largura útil do card (grade de 468 px, painel com 8 px de margem)
        out.append(f"""        - obj:
            id: info_{c['chave']}{suf}
            styles: painel
            grid_cell_column_pos: {da_linha.index(c) * vao}
            grid_cell_column_span: {vao}
            grid_cell_row_pos: {c['n'] // 3}
            grid_cell_x_align: STRETCH
            grid_cell_y_align: STRETCH
            scrollable: false
            widgets:
              - label: {{ id: info_{c['chave']}_ic{suf}, align: TOP_LEFT, x: 0, y: 0, text_font: mdi_30, text_color: 0x8E9BB3, text: "${{{c['ic']}}}" }}
              - label: {{ align: TOP_LEFT, x: 36, y: 6, width: {largura - 36}, long_mode: DOT, text_font: roboto_18, text_color: 0x8E9BB3, text: "{c['nome']}" }}
              - label:
                  id: info_{c['chave']}_val{suf}
                  align: BOTTOM_LEFT
                  x: 2
                  y: -2
                  width: {largura - 2}
                  long_mode: DOT
                  text_font: roboto_24
                  styles: texto_claro
                  text: "--"{acao}""")
    return "\n".join(out)


def _info_ampm(suf):
    """No relógio de 12 h, o AM/PM ao lado da hora (posicionado a cada minuto)."""
    return f"""      - label: {{ id: info_ampm{suf}, text_font: roboto_m20, styles: texto_claro, text: "" }}
""" if FMT["relogio_12h"] else ""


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
{_info_ampm(suf)}      - label:
          x: 232
          y: 24
          width: 176
          long_mode: DOT
          text_font: roboto_m20
          styles: texto_claro
          text: "{INFO_TITULO}"
      - label:
          id: info_data{suf}
          x: 232
          y: 50
          width: 176
          text_font: roboto_18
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
            grid_columns: [fr(1), fr(1), fr(1), fr(1), fr(1), fr(1)]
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
    # A linha se divide entre os botões configurados nela: 1 ocupa a linha toda, 2 a metade cada, 3 um terço cada
    da_linha = [o for o in BOTOES if o["pagina"] == b["pagina"] and o["pos"] // COLUNAS == b["pos"] // COLUNAS]
    vao = SUBCOLUNAS // len(da_linha)
    return f"""        - button:
            id: {bid}
            grid_cell_column_pos: {da_linha.index(b) * vao}
            grid_cell_column_span: {vao}
            grid_cell_row_pos: {b["pos"] // COLUNAS}
            grid_cell_x_align: STRETCH
            grid_cell_y_align: STRETCH
            pad_all: 0
            widgets:
{extra}              - label: {{ styles: card_icone, text: "${{{ic}}}" }}
              - label: {{ id: {val}, styles: card_valor, text: "--" }}
              - label: {{ styles: card_nome, width: 94%, long_mode: DOT, text_align: CENTER, text: "{nome}" }}
              - label: {{ styles: card_amb, width: 94%, long_mode: DOT, text_align: CENTER, text: "{amb}" }}{click}"""


def swipe(destino, anim, pag=None):
    """Ações de um deslize: cancela o toque em andamento e troca de página."""
    org = f"\n            id(pag_grade) = {pag};" if pag is not None else ""
    return f"""
        - lambda: |-
            lv_indev_wait_release(lv_indev_active());
            id(ult_idx) = -1;
            id(espera_toque).stop();{org}
        - lvgl.page.show: {{ id: {destino}, animation: {anim}, time: 220ms }}"""


def pontinhos(pg):
    """Pontinhos no rodapé das páginas de botões: um por página ativa, o da página aberta aceso."""
    if len(PAGS) < 2:
        return ""
    pts = "\n".join(f"""            - obj:
                width: 9
                height: 9
                radius: 5
                border_width: 0
                pad_all: 0
                clickable: false
                bg_color: {"0xE6ECF5" if p == pg else "0x2A3A5C"}""" for p in PAGS)
    return f"""
        - obj:
            align: BOTTOM_MID
            y: -6
            width: {len(PAGS) * 9 + (len(PAGS) - 1) * 10}
            height: 9
            bg_opa: TRANSP
            border_width: 0
            radius: 0
            pad_all: 0
            scrollable: false
            clickable: false
            layout:
              type: flex
              flex_flow: ROW
              pad_column: 10
            widgets:
{pts}"""


ALTURA_GRADE = 480 if len(PAGS) < 2 else 462   # sobra espaço para os pontinhos
for _i, pg in enumerate(PAGS):
    prox, ant = PAGS[(_i + 1) % len(PAGS)], PAGS[_i - 1]
    lados = "" if len(PAGS) == 1 else f"""
      on_swipe_left:{swipe(f"pagina_b{prox + 1}", "MOVE_LEFT", prox)}
      on_swipe_right:{swipe(f"pagina_b{ant + 1}", "MOVE_RIGHT", ant)}"""
    w(f"""    - id: pagina_b{pg + 1}
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0{lados}
      on_swipe_down:{swipe("pagina_info", "MOVE_BOTTOM")}
      widgets:
        - obj:
            x: 0
            y: 0
            width: 480
            height: {ALTURA_GRADE}
            bg_opa: TRANSP
            border_width: 0
            radius: 0
            pad_all: 6
            scrollable: false
            layout:
              type: grid
              grid_columns: [{", ".join(["fr(1)"] * SUBCOLUNAS)}]
              grid_rows: [{", ".join(["fr(1)"] * LINHAS)}]
              pad_row: 6
              pad_column: 6
            widgets:
{ind(chr(10).join(card(b) for b in BOTOES if b["pagina"] == pg), 4)}{pontinhos(pg)}
""")
# Resumo: deslizar para os lados volta à página principal (quando ela é uma página de botões)
_lados_info = "" if PAG_PRINCIPAL is None else f"""
      on_swipe_left:{swipe(f"pagina_b{PAG_PRINCIPAL + 1}", "MOVE_LEFT", PAG_PRINCIPAL)}
      on_swipe_right:{swipe(f"pagina_b{PAG_PRINCIPAL + 1}", "MOVE_RIGHT", PAG_PRINCIPAL)}"""
w(f"""    - id: pagina_info
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0{_lados_info}
      on_swipe_up:
        - lambda: lv_indev_wait_release(lv_indev_active());
{ind(cadeia_grade("MOVE_TOP"), 8)}
      widgets:
{ind(info_tela(""), 6)}
""")

# Fileira de botões que ocupam a largura toda: os visíveis dividem o espaço (os escondidos não contam)
LINHA = """            layout:
              type: flex
              flex_flow: ROW
              flex_align_cross: CENTER
              pad_column: 6"""

# Página de detalhes (posições absolutas, tela 480x480)
# O efeito atual da luz, no canto de baixo do card da cor
_det_efeito = """              - label:
                  id: det_efeito_txt
                  align: BOTTOM_LEFT
                  x: 4
                  y: -2
                  width: 290
                  long_mode: DOT
                  text_font: roboto_18
                  text_color: 0xB8C4D8
                  text: ""
""" if TEM_EFEITOS else ""
# Ícone do botão de efeitos (sem luz com efeitos, o botão fica escondido e usa um ícone que já existe)
IC_EFEITOS = icone({"icone": "mdi:auto-fix", "entidade": "light.x", "dominio": "light", "atributos": {}}) \
    if TEM_EFEITOS else "ic_config"
dots = "\n".join(f"""              - button:
                  id: dot_{n}
                  styles: bolinha
                  flex_grow: 1
                  bg_color: {PRESET_K[n][1]:#08x}
                  checked:
                    bg_color: {PRESET_K[n][1]:#08x}
                    border_width: 4
                    border_color: 0x3BC9F5
                  on_click:
                    - script.execute: {{ id: aplicar_preset, n: {n} }}""" for n in range(6))

w(f"""    # ------------------------------------------------------------- detalhes
    - id: pagina_detalhe
      bg_color: {FUNDO}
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
            text_font: roboto_m28
            styles: texto_claro
            text: ""
        - label:
            id: det_sub
            x: 18
            y: 46
            width: 230
            long_mode: DOT
            text_font: roboto_17
            text_color: 0x7E8BA3
            text: ""
        - button:
            id: det_efeitos
            x: 200
            y: 10
            width: 52
            height: 48
            radius: 14
            hidden: true
            widgets:
              - label: {{ text_font: mdi_30, align: CENTER, text_color: 0xE6ECF5, text: "${{{IC_EFEITOS}}}" }}
            on_click:
              - {"script.execute: { id: abrir_lista, t: 1 }" if TEM_LISTA else "lambda: return;"}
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
              - label: {{ id: det_power_txt, align: LEFT_MID, x: 44, text_font: roboto_18, text_color: 0xE6ECF5, text: {cq(T('ligar'))} }}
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

{_det_efeito}        # Coluna da direita: brilho
        - obj:
            id: det_bloco_brilho
            styles: painel
            x: 340
            y: 68
            width: 128
            height: 342
            scrollable: false
            widgets:
              - label: {{ id: det_brilho_txt, align: TOP_MID, y: 2, text_font: roboto_m28, styles: texto_claro, text: "" }}
              - label: {{ align: TOP_MID, y: 36, text_font: roboto_17, text_color: 0x7E8BA3, text: {cq(T('brilho'))} }}
              - slider:
                  id: det_brilho
                  align: BOTTOM_MID
                  y: -4
                  width: 92
                  height: 262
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
{LINHA}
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
              - label: {{ id: {pre}_power_txt, align: LEFT_MID, x: 44, text_font: roboto_18, text_color: 0xE6ECF5, text: {cq(T('ligar'))} }}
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
            text_font: roboto_m28
            styles: texto_claro
            text: ""
        - label:
            id: {pre}_sub
            x: 18
            y: 46
            width: 230
            long_mode: DOT
            text_font: roboto_17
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
      bg_color: {FUNDO}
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
                  text_font: roboto_m28
                  styles: texto_claro
                  text: ""
              - label:
                  id: m_artista
                  align: TOP_MID
                  y: 56
                  width: 420
                  long_mode: DOT
                  text_align: CENTER
                  text_font: roboto_18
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
              - label: {{ id: m_vol_txt, align: RIGHT_MID, x: -8, text_font: roboto_m20, styles: texto_claro, text: "" }}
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
ESCOLHIDO = """                  checked:
                    bg_color: 0x1B2D4D
                    border_width: 2
                    border_color: 0x3BC9F5
                    text_color: 0x3BC9F5"""
ENT_DISP = dent_lambda("id(disp_sel)")
modos = "\n".join(f"""              - button:
                  id: ar_modo_{n}
                  height: 70
                  flex_grow: 1
                  radius: 16
{ESCOLHIDO}
                  widgets:
                    - label: {{ align: TOP_MID, y: 8, text_font: mdi_30, text: "${{{ic}}}" }}
                    - label: {{ align: BOTTOM_MID, y: -8, text_font: roboto_17, text: "{nome}" }}
                  on_click:
                    - homeassistant.action:
                        action: climate.set_hvac_mode
                        data:
                          entity_id: {ENT_DISP}
                          hvac_mode: "{modo}\"""" for n, (modo, ic, nome) in enumerate(AR_MODOS))


def ar_card(bid, nome, tid, t):
    """Card de Ventilação ou Oscilação: o modo atual; tocar abre a lista com os modos do ar."""
    return f"""              - button:
                  id: {bid}
                  height: 100%
                  flex_grow: 1
                  radius: 16
                  widgets:
                    - label: {{ align: TOP_MID, y: 8, text_font: roboto_17, text_color: 0x8E9BB3, text: "{nome}" }}
                    - label: {{ id: {tid}, align: BOTTOM_MID, y: -8, text_font: roboto_m20, text_color: 0xE6ECF5, text: "--" }}
                  on_click:
                    - {f"script.execute: {{ id: abrir_lista, t: {t} }}" if TEM_LISTA else "lambda: return;"}"""


_ar_modos_painel = f"""        - obj:
            styles: painel
            x: 12
            y: 279
            width: 456
            height: 84
            pad_all: 6
            scrollable: false
{LINHA}
            widgets:
{modos}
""" if AR_MODOS else ""

w("@@MEDIA>")
w("@@AR<")
w(f"""    # ------------------------------------------------------------- ar-condicionado
    - id: pagina_ar
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0
      widgets:
{cabecalho("ar")}
        - obj:
            styles: painel
            x: 12
            y: 84
            width: 456
            height: 180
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
{_ar_modos_painel}        - obj:
            x: 12
            y: 375
            width: 456
            height: 84
            bg_opa: TRANSP
            border_width: 0
            radius: 0
            pad_all: 0
            scrollable: false
            layout:
              type: flex
              flex_flow: ROW
              pad_column: 12
            widgets:
{ar_card("ar_bloco_fan", T("ventilacao"), "ar_fan_txt", 3)}
{ar_card("ar_bloco_swing", T("oscilacao"), "ar_swing_txt", 4)}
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
              - label: {{ align: LEFT_MID, x: 66, text_font: roboto_m20, text_color: 0xE6ECF5, text: "{nome}" }}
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
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0
      widgets:
{cabecalho("pe", com_power=False)}
{pe_botao("ic_subir", T("abrir"), 72, "cover.open_cover")}
{pe_botao("ic_parar", T("parar"), 172, "cover.stop_cover")}
{pe_botao("ic_descer", T("fechar"), 272, "cover.close_cover")}
        - obj:
            styles: painel
            x: 250
            y: 68
            width: 170
            height: 326
            scrollable: false
            widgets:
              - label: {{ id: pe_pos_txt, align: TOP_MID, y: 2, text_font: roboto_m28, styles: texto_claro, text: "" }}
              - label: {{ align: TOP_MID, y: 36, text_font: roboto_17, text_color: 0x7E8BA3, text: {cq(T('abertura'))} }}
              - slider:
                  id: pe_pos
                  align: BOTTOM_MID
                  y: -4
                  width: 110
                  height: 248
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
                  height: 48
                  flex_grow: 1
                  radius: 21
                  bg_color: 0x24375C
                  border_width: 2
                  border_color: 0x2A3A5C
                  checked:
                    bg_color: 0x24375C
                    border_width: 4
                    border_color: 0x3BC9F5
                  widgets:
                    - label: {{ align: CENTER, text_font: roboto_18, text_color: 0xE6ECF5, text: "{v}%" }}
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
# ------------------------------------------------------------------ ventilador
if TEM_VE:
    _ic_osc = icone({"icone": "mdi:arrow-oscillating", "entidade": "fan.x", "dominio": "fan", "atributos": {}})
    _ic_modo = icone({"icone": "mdi:tune-variant", "entidade": "fan.x", "dominio": "fan", "atributos": {}})
    _ve_pres = "\n".join(f"""              - button:
                  id: ve_pre_{n}
                  height: 52
                  flex_grow: 1
                  radius: 16
{ESCOLHIDO}
                  widgets:
                    - label: {{ align: CENTER, text_font: roboto_18, text: "{v}%" }}
                  on_click:
                    - homeassistant.action:
                        action: fan.set_percentage
                        data:
                          entity_id: {ENT_DISP}
                          percentage: "{v}\"""" for n, v in enumerate(VE_PRESETS))

    # Oscilação: liga se está desligada e vice-versa
    _ve_osc_acao = ("                    - homeassistant.action:\n"
                    "                        action: fan.oscillate\n"
                    "                        data:\n"
                    f"                          entity_id: {ENT_DISP}\n"
                    "                          oscillating: !lambda 'return std::string(lv_obj_has_state(id(ve_osc), "
                    "LV_STATE_CHECKED) ? \"false\" : \"true\");'")

    def ve_botao(bid, ic, lid, texto, acao):
        lbl = f"id: {lid}, " if lid else ""
        return f"""              - button:
                  id: {bid}
                  width: 100%
                  flex_grow: 1
                  radius: 16
                  widgets:
                    - label: {{ align: TOP_MID, y: 12, text_font: mdi_30, text: "${{{ic}}}" }}
                    - label: {{ {lbl}align: BOTTOM_MID, y: -10, width: 150, long_mode: DOT, text_align: CENTER, text_font: roboto_18, text_color: 0xE6ECF5, text: "{texto}" }}
                  on_click:
{acao}"""
    w(f"""@@VE<
    # ------------------------------------------------------------- ventilador
    - id: pagina_ventilador
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0
      widgets:
{cabecalho("ve", com_power=False)}
        - obj:
            x: 12
            y: 76
            width: 170
            height: 328
            bg_opa: TRANSP
            border_width: 0
            radius: 0
            pad_all: 0
            scrollable: false
            layout:
              type: flex
              flex_flow: COLUMN
              pad_row: 8
            widgets:
{ve_botao("ve_liga", "ic_desligar", "ve_liga_txt", T("desligado"), '''                    - script.execute:
                        id: alternar_disp
                        d: !lambda return id(disp_sel);''')}
{ve_botao("ve_osc", _ic_osc, None, T("oscilacao_ve"), _ve_osc_acao)}
{ve_botao("ve_modo", _ic_modo, "ve_modo_txt", T("modo"), '''                    - script.execute: { id: abrir_lista, t: 2 }''')}
        - obj:
            id: ve_bloco_vel
            styles: painel
            x: 190
            y: 76
            width: 278
            height: 328
            scrollable: false
            widgets:
              - label: {{ id: ve_vel_txt, align: TOP_MID, y: 2, text_font: roboto_m28, styles: texto_claro, text: "--" }}
              - label: {{ align: TOP_MID, y: 36, text_font: roboto_17, text_color: 0x7E8BA3, text: {cq(T('velocidade'))} }}
              - slider:
                  id: ve_vel
                  align: BOTTOM_MID
                  y: -4
                  width: 110
                  height: 246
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
                    - lambda: lv_label_set_text_fmt(id(ve_vel_txt), "%d%%", (int) x);
                  on_release:
                    - homeassistant.action:
                        action: fan.set_percentage
                        data:
                          entity_id: {ENT_DISP}
                          percentage: !lambda return to_string((int) x);
        - obj:
            id: ve_presets
            x: 12
            y: 414
            width: 456
            height: 56
            bg_opa: TRANSP
            border_width: 0
            radius: 0
            pad_all: 0
            scrollable: false
{LINHA}
            widgets:
{_ve_pres}
@@VE>
""")
# ------------------------------------------------------------------ aspirador
if TEM_AS:
    _as_st = carr([f"id(as_st_{a['chave']})" for a in ASS])

    def as_botao(bid, ic, ic_id, txt, txt_id, acao):
        return f"""              - button:
                  id: {bid}
                  height: 100%
                  flex_grow: 1
                  radius: 16
                  widgets:
                    - label: {{ {ic_id}align: TOP_MID, y: 12, text_font: mdi_48, text_color: 0xE6ECF5, text: "${{{ic}}}" }}
                    - label: {{ {txt_id}align: BOTTOM_MID, y: -12, text_font: roboto_18, text_color: 0xE6ECF5, text: "{txt}" }}
                  on_click:
                    - homeassistant.action:
                        action: {acao}
                        data:
                          entity_id: {ENT_DISP}"""
    _as_iniciar = f"""!lambda |-
                          text_sensor::TextSensor *p_ast[] = {_as_st};
                          int j = id(disp_sel) - {D_AS};
                          if (j < 0 || j >= {len(ASS)}) j = 0;
                          return std::string(p_ast[j]->state == "cleaning" ? "vacuum.pause" : "vacuum.start");"""
    w(f"""@@AS<
    # ------------------------------------------------------------- aspirador
    - id: pagina_aspirador
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0
      widgets:
{cabecalho("as", com_power=False)}
        - button:
            id: as_card
            x: 12
            y: 76
            width: 456
            height: 244
            radius: 16
            clickable: false
            widgets:
              - label: {{ id: as_ic, align: TOP_MID, y: 22, text_font: mdi_96, text: "" }}
              - label: {{ id: as_estado, align: BOTTOM_MID, y: -26, text_font: roboto_m28, text_color: 0xE6ECF5, text: "--" }}
        - obj:
            x: 12
            y: 330
            width: 456
            height: 140
            bg_opa: TRANSP
            border_width: 0
            radius: 0
            pad_all: 0
            scrollable: false
{LINHA}
            widgets:
{as_botao("as_iniciar", "ic_play", "id: as_iniciar_ic, ", T("iniciar"), "id: as_iniciar_txt, ", _as_iniciar)}
{as_botao("as_parar", "ic_parar", "", T("parar"), "", "vacuum.stop")}
{as_botao("as_base", "ic_base", "", T("base"), "", "vacuum.return_to_base")}
@@AS>
""")
# ------------------------------------------------------------------ aquecedor de água
if TEM_AQ:
    _aq_nomes = dict(ESTADOS_PT)
    _aq_modos = "\n".join(f"""              - button:
                  id: aq_modo_{n}
                  height: 100%
                  flex_grow: 1
                  radius: 16
{ESCOLHIDO}
                  widgets:
                    - label: {{ align: CENTER, width: 100, long_mode: DOT, text_align: CENTER, text_font: roboto_18, text: "{_aq_nomes.get(m, m)}" }}
                  on_click:
                    - homeassistant.action:
                        action: water_heater.set_operation_mode
                        data:
                          entity_id: {ENT_DISP}
                          operation_mode: "{m}\"""" for n, m in enumerate(AQ_MODOS)) or \
        """              - label: { text: "" }"""
    w(f"""@@AQ<
    # ------------------------------------------------------------- aquecedor de água
    - id: pagina_aquecedor
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0
      widgets:
{cabecalho("aq", com_power=False)}
        - obj:
            styles: painel
            x: 12
            y: 76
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
                    - script.execute: {{ id: ajustar_aq, passo: -1 }}
              - label:
                  id: aq_temp_txt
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
                    - script.execute: {{ id: ajustar_aq, passo: 1 }}
        - obj:
            id: aq_bloco_modos
            styles: painel
            x: 12
            y: 210
            width: 456
            height: 100
            pad_all: 6
            scrollable: false
{LINHA}
            widgets:
{_aq_modos}
        - button:
            id: aq_liga
            styles: pilula
            x: 12
            y: 320
            width: 456
            height: 80
            radius: 20
            widgets:
              - label: {{ align: CENTER, x: -50, text_font: mdi_30, text: "${{ic_desligar}}" }}
              - label: {{ id: aq_liga_txt, align: CENTER, x: 20, text_font: roboto_24, text_color: 0xE6ECF5, text: {cq(T('ligar'))} }}
            on_click:
              - homeassistant.action:
                  action: !lambda 'return std::string(lv_obj_has_state(id(aq_liga), LV_STATE_CHECKED) ? "water_heater.turn_off" : "water_heater.turn_on");'
                  data:
                    entity_id: {ENT_DISP}
@@AQ>
""")
# ------------------------------------------------------------------ interruptor / botão (card grande)
w(f"""@@INT<
    # ------------------------------------------------------------- interruptor e botão
    - id: pagina_interruptor
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0
      widgets:
        - label:
            id: int_titulo
            x: 18
            y: 10
            width: 380
            long_mode: DOT
            text_font: roboto_m28
            styles: texto_claro
            text: ""
        - label:
            id: int_sub
            x: 18
            y: 46
            width: 380
            long_mode: DOT
            text_font: roboto_17
            text_color: 0x7E8BA3
            text: ""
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
              - script.execute: fechar_detalhe
        - button:
            id: int_card
            x: 90
            y: 84
            width: 300
            height: 370
            radius: 24
            widgets:
              - label: {{ id: int_ic, align: CENTER, y: -46, text_font: mdi_96, text: "" }}
              - label: {{ id: int_estado, align: CENTER, y: 80, text_font: roboto_m28, text_color: 0xE6ECF5, text: "" }}
            on_click:
              - script.execute:
                  id: alternar_simples
                  s: !lambda return id(simp_sel);
@@INT>
""")
# ------------------------------------------------------------------ protetor de tela
_pt_itens = []
if PT_TEMP:
    _pt_itens.append(f"""            - obj:
                align: TOP_MID
                y: {PT_Y_TEMP}
                width: 240
                height: 44
                bg_opa: TRANSP
                border_width: 0
                pad_all: 0
                scrollable: false
                widgets:
                  - label: {{ align: LEFT_MID, x: 30, text_font: mdi_30, text_color: 0x{PT_COR_RELOGIO}, text: "${{{PT_TEMP['ic']}}}" }}
                  - label: {{ id: pt_temp_val, align: LEFT_MID, x: 70, text_font: roboto_m28, text_color: 0x{PT_COR_RELOGIO}, text: "--" }}""")
for l, y in zip(PT_LINHAS, PT_Y_LINHAS):
    _pt_itens.append(f"""            - obj:
                align: TOP_MID
                y: {y}
                width: 440
                height: 44
                bg_opa: TRANSP
                border_width: 0
                pad_all: 0
                scrollable: false
                widgets:
                  - label: {{ align: LEFT_MID, width: 210, long_mode: DOT, text_font: roboto_24, text_color: 0x5E6B83, text: "{l['nome']}" }}
                  - label: {{ id: pt_{l['chave']}_val, align: RIGHT_MID, width: 220, long_mode: DOT, text_align: RIGHT, text_font: roboto_24, text_color: 0x{PT_COR_RELOGIO}, text: "--" }}""")
_pt_itens = ("\n" + "\n".join(_pt_itens)) if _pt_itens else ""
_pt_ampm = (f"""
            - label: {{ id: pt_ampm, text_font: roboto_m28, text_color: 0x{PT_COR_RELOGIO}, text: "" }}"""
            if FMT["relogio_12h"] else "")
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
            - label: {{ id: pt_data, align: TOP_MID, y: {PT_Y_DATA}, text_font: roboto_m28, text_color: 0x{PT_COR_RELOGIO}, text: "" }}{_pt_ampm}{_pt_itens}
""")

# ------------------------------------------------------------------ previsão do tempo
if TEM_TEMPO:
    _prev_info = "\n".join(f"""              - obj:
                  styles: painel
                  height: 100%
                  flex_grow: 1
                  scrollable: false
                  widgets:
                    - label: {{ align: TOP_MID, y: 0, text_font: mdi_30, text_color: 0x8E9BB3, text: "${{{ic}}}" }}
                    - label: {{ id: {lid}, align: CENTER, y: 6, text_font: roboto_24, styles: texto_claro, text: "--" }}
                    - label: {{ align: BOTTOM_MID, y: 0, text_font: roboto_17, text_color: 0x8E9BB3, text: "{nome}" }}"""
                           for ic, lid, nome in zip(PREV_IC, ("prev_chuva_txt", "prev_mm_txt", "prev_vento_txt"),
                                                    (T("chuva"), T("precipitacao"), T("vento"))))
    _prev_pts = "\n".join(f"""              - obj:
                  id: prev_pt_{k}
                  width: 9
                  height: 9
                  radius: 5
                  border_width: 0
                  pad_all: 0
                  clickable: false
                  bg_color: 0x2A3A5C""" for k in range(5))
    w(f"""@@TEMPO<
    # ------------------------------------------------------------- previsão do tempo
    - id: pagina_previsao
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0
      on_swipe_left:
        - script.execute: {{ id: mudar_dia, passo: 1 }}
      on_swipe_right:
        - script.execute: {{ id: mudar_dia, passo: -1 }}
      on_swipe_up:
        - lambda: lv_indev_wait_release(lv_indev_active());
        - lvgl.page.show: {{ id: pagina_info, animation: MOVE_TOP, time: 220ms }}
      widgets:
        - label:
            x: 18
            y: 10
            width: 380
            long_mode: DOT
            text_font: roboto_m28
            styles: texto_claro
            text: {cq(T('previsao_tempo'))}
        - label:
            id: prev_sub
            x: 18
            y: 46
            width: 380
            long_mode: DOT
            text_font: roboto_17
            text_color: 0x7E8BA3
            text: ""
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
        - obj:
            styles: painel
            x: 12
            y: 76
            width: 456
            height: 230
            scrollable: false
            widgets:
              - label: {{ id: prev_ic, align: LEFT_MID, x: 8, text_font: mdi_96, text_color: 0xFFC94D, text: "" }}
              - label: {{ id: prev_cond_txt, align: TOP_LEFT, x: 150, y: 24, width: 280, long_mode: DOT, text_font: roboto_m28, styles: texto_claro, text: "" }}
              - label: {{ id: prev_max_txt, align: TOP_LEFT, x: 146, y: 80, text_font: roboto_72, styles: texto_claro, text: "--°" }}
              - label: {{ id: prev_min_txt, align: TOP_LEFT, x: 300, y: 112, text_font: roboto_m28, text_color: 0x8E9BB3, text: "" }}
        - obj:
            x: 12
            y: 316
            width: 456
            height: 118
            bg_opa: TRANSP
            border_width: 0
            radius: 0
            pad_all: 0
            scrollable: false
            layout:
              type: flex
              flex_flow: ROW
              pad_column: 8
            widgets:
{_prev_info}
        - obj:
            align: BOTTOM_MID
            y: -14
            width: 85
            height: 9
            bg_opa: TRANSP
            border_width: 0
            radius: 0
            pad_all: 0
            scrollable: false
            clickable: false
            layout:
              type: flex
              flex_flow: ROW
              flex_align_main: CENTER
              pad_column: 10
            widgets:
{_prev_pts}
@@TEMPO>
""")
w(f"""    # ------------------------------------------------------------- configurações
    - id: pagina_config
      bg_color: {FUNDO}
      scrollable: false
      pad_all: 0
      widgets:
        - label:
            x: 18
            y: 10
            text_font: roboto_m28
            styles: texto_claro
            text: {cq(T('configuracoes'))}
        - label:
            x: 18
            y: 46
            text_font: roboto_17
            text_color: 0x7E8BA3
            text: {cq(T('tela_painel'))}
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
              - label: {{ align: TOP_LEFT, x: 44, y: 8, text_font: roboto_24, text_color: 0x8E9BB3, text: {cq(T('brilho'))} }}
              - label: {{ id: cfg_brilho_txt, align: TOP_RIGHT, x: -6, y: 4, text_font: roboto_m28, styles: texto_claro, text: "" }}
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
              - label: {{ align: TOP_LEFT, x: 44, y: 8, text_font: roboto_24, text_color: 0x8E9BB3, text: {cq(T('apagar_tela_apos'))} }}
              - label: {{ id: cfg_tempo_txt, align: TOP_RIGHT, x: -6, y: 4, text_font: roboto_m28, styles: texto_claro, text: "" }}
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

_itens = "\n".join(f"""                        - button:
                            id: lista_b_{n}
                            width: 100%
                            height: 56
                            radius: 14
                            widgets:
                              - label: {{ id: lista_t_{n}, align: LEFT_MID, x: 8, width: 360, long_mode: DOT, text_font: roboto_24, text_color: 0xE6ECF5, text: "" }}
                            on_click:
                              - script.execute: {{ id: escolher_lista, n: {n} }}""" for n in range(LISTA_N))
texto = "\n".join(out).replace("@PRINCIPAL@", PAGINA_PRINCIPAL).replace("@VERSAO@", VERSAO).replace("@LISTA_ITENS@", _itens)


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
texto = texto.replace("@GLIFOS_96@", ", ".join(f'"${{{k}}}"' for k in dict.fromkeys(ICONES_96)))
MARCAS["GRANDE"] = bool(ICONES_96)
for _marca, _tem in MARCAS.items():
    if not _tem:
        texto = re.sub(rf"^[ \t]*@@{_marca}<\n.*?^[ \t]*@@{_marca}>\n", "", texto, flags=re.M | re.S)
texto = re.sub(r"^[ \t]*@@[A-Z]+[<>]\n", "", texto, flags=re.M)
assert "@@" not in texto, "marca sem par no YAML: " + texto[texto.find("@@") - 200:texto.find("@@") + 60]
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
        if nome in SECOES_BASE and nome != "api":
            base += linhas
        elif nome == "substitutions":
            b = [l for l in linhas if not l.startswith("  icm_")]
            i = [l for l in linhas if l.startswith("  icm_")]
            base += b
            if i:
                interface += ["substitutions:\n"] + i + ["\n"]
        elif nome == "api":
            k = next((n for n, l in enumerate(linhas) if l.startswith("  actions:")), None)
            if k is None:
                base += linhas
                continue
            fim = next((n for n in range(k + 1, len(linhas)) if re.match(r"^  \S", linhas[n])), len(linhas))
            while k > 0 and linhas[k - 1].startswith("  #"):
                k -= 1
            while fim > k and not linhas[fim - 1].strip():
                fim -= 1
            base += linhas[:k] + linhas[fim:]
            interface += ["api:\n"] + linhas[k:fim] + ["\n"]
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
            mdi30 = [it for it in itens if any(re.search(r"id: mdi_(30|96)$", l.rstrip()) for l in it)]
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
