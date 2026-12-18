#!/usr/bin/env python3
"""Gera o YAML do painel do Quarto Principal (Guition 4848S040, 480x480) a partir da lista de luzes.

Uso: edite LUZES / SO_DESLIGAR abaixo e rode  python3 gerar_painel.py
"""
import os

# chave, entity_id, nome, ambiente, ícone, brilho, temperatura, cor, kmin, kmax
LUZES = [
    ("principal", "light.luz_principal_do_quarto_principal", "Principal", "Quarto", "ic_teto", True, True, False, 2000, 6493),
    ("secundaria", "light.luz_secundaria_do_quarto_principal", "Secundária", "Quarto", "ic_teto", True, True, True, 2000, 6535),
    ("acessoria", "light.luz_acessoria_do_quarto_principal", "Acessória", "Quarto", "ic_lampada", True, False, False, 0, 0),
    ("arandela", "light.arandela_do_quarto_principal", "Arandela", "Quarto", "ic_abajur", False, False, False, 0, 0),
    ("entrada", "light.luz_da_entrada_do_quarto_principal", "Entrada", "Quarto", "ic_lampada", True, True, True, 2000, 6535),
    ("penteadeira", "light.luz_da_penteadeira", "Penteadeira", "Quarto", "ic_fita", True, True, False, 2000, 6329),
    ("closet", "light.luz_principal_do_closet", "Principal", "Closet", "ic_teto", True, False, False, 0, 0),
    ("armario_closet", "light.luz_do_armario_do_closet", "Armário", "Closet", "ic_lampada", True, False, False, 0, 0),
    ("banho_principal", "light.luz_principal_do_banheiro_principal", "Principal", "Banheiro", "ic_teto", False, False, False, 0, 0),
    ("banho_acessoria", "light.luz_acessoria_do_banheiro_principal", "Acessória", "Banheiro", "ic_lampada", False, False, False, 0, 0),
    ("pia", "light.luzes_da_pia_do_banheiro_principal", "Pia", "Banheiro", "ic_fita", True, True, True, 2000, 6535),
]
# Luzes sem botão próprio, mas que o "Apagar tudo" também desliga
SO_DESLIGAR = ["light.luz_do_armario_do_quarto_principal"]

# Segunda tela (deslize da direita para a esquerda): media players, ar e persiana
# chave, entity_id, nome, ambiente, ícone, volume por barra (volume_set), volume por +/- , anterior/próxima
MEDIA = [
    ("tv", "media_player.tv_do_quarto_principal", "TV", "Quarto", "ic_tv", False, True, True),
    ("cx_quarto", "media_player.quarto_principal", "Caixa", "Quarto", "ic_caixa", True, False, False),
    ("cx_banho", "media_player.banheiro_principal", "Caixa", "Banheiro", "ic_caixa", True, False, False),
    ("cx_suite", "media_player.suite_principal", "Suíte", "Grupo", "ic_grupo", True, False, False),
]
AR = ("ar", "climate.ar_condicionado_do_quarto_principal", "Ar", "Quarto", "ic_ar", 18, 30)
PERSIANA = ("persiana", "cover.persiana_do_quarto_principal", "Persiana", "Quarto", "ic_persiana")
AR_MODOS = [("auto", "ic_auto", "Auto"), ("cool", "ic_frio", "Frio"), ("dry", "ic_seco", "Seco"),
            ("fan_only", "ic_vent", "Ventilar"), ("heat", "ic_quente", "Quente")]
AR_FANS = [("auto", "Auto"), ("min", "Mín"), ("low", "Baixo"), ("medium", "Médio"), ("max", "Máx")]
AR_SWING = [("off", "Parado"), ("vertical", "Vertical")]
PE_PRESETS = [0, 25, 50, 75, 100]
# Endereço do Home Assistant (vem do secrets.yaml do ESPHome, chave ha_url)
HA_URL = "${ha_url}"
# Terceira tela (deslize de cima para baixo): resumo da suíte
INFO_TITULO = "Suíte Principal"
# Opções do tempo para apagar a tela (segundos, texto); 0 = nunca
TEMPOS = [(15, "15 s"), (30, "30 s"), (60, "1 min"), (120, "2 min"), (300, "5 min"), (600, "10 min"), (1800, "30 min"), (0, "Nunca")]
INFO_LUZES = "sensor.suite_principal_qtde_luzes_ligadas"
INFO_JANELA = "binary_sensor.sensor_da_janela_do_quarto_principal"
INFO_ARMARIO = "binary_sensor.sensor_das_portas_do_armario_do_quarto_principal"
MEDIA_NOME_LONGO = ["TV", "Caixa do quarto", "Caixa do banheiro", "Suíte (grupo)"]
D_COLUNAS = 3
D_LINHAS = 2

COLUNAS = 4
LINHAS = 3
N = len(LUZES)
assert N + 1 <= COLUNAS * LINHAS, "Luzes demais para a grade"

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
id(luz_sel) = idx;"""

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
D_AR = NM          # índice do ar
D_PE = NM + 1      # índice da persiana
ND = NM + 2
D_KEYS = [m[0] for m in MEDIA] + [AR[0], PERSIANA[0]]
D_ENT = [m[1] for m in MEDIA] + [AR[1], PERSIANA[1]]
D_ENT_ARR = sarr(D_ENT)


def dent_lambda(expr):
    return "!lambda 'static const char *const p_dent[] = " + D_ENT_ARR + "; return std::string(p_dent[" + expr + "]);'"


M_ENT_ARR = sarr([m[1] for m in MEDIA])


def ment_lambda():
    return "!lambda 'static const char *const p_ment[] = " + M_ENT_ARR + "; int i = id(disp_sel); if (i < 0 || i >= " + str(NM) + ") i = 0; return std::string(p_ment[i]);'"


TAB_MEDIA = "\n".join([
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
if (d < """ + str(NM) + """) {
  const std::string &e = p_mst[d]->state;
  lig = p_ligado(e);
  if (lig) {
    pct = 100;
    if (p_mv[d] != nullptr && !std::isnan(p_mv[d]->state)) pct = (int) lroundf(p_mv[d]->state * 100.0f);
    snprintf(txt, sizeof(txt), "%s", e == "playing" ? "Tocando" : (e == "paused" ? "Pausado" : "Ligada"));
  }
} else if (d == """ + str(NM) + """) {
  const std::string &e = id(cl_estado)->state;
  lig = p_ligado(e);
  float t = id(cl_temp)->state;
  if (lig && !std::isnan(t)) {
    pct = (int) lroundf((t - """ + str(AR[5]) + """) * 100.0f / """ + str(AR[6] - AR[5]) + """);
    snprintf(txt, sizeof(txt), "%d°", (int) lroundf(t));
  } else if (lig) {
    snprintf(txt, sizeof(txt), "ON");
  }
} else {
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
}
if (pct < 0) pct = 0;
if (pct > 100) pct = 100;
lv_arc_set_value(p_darc[d], pct);
lv_label_set_text(p_dval[d], txt);
lv_obj_set_state(p_dbtn[d], LV_STATE_CHECKED, lig);
if (id(disp_sel) == d) id(sinc_disp).execute(d);
id(atualizar_info).execute();"""

MODOS_TXT = carr(['"' + m[0] + '"' for m in AR_MODOS])
MODOS_NOME = carr(['"' + m[2] + '"' for m in AR_MODOS])
FANS_TXT = carr(['"' + f[0] + '"' for f in AR_FANS])

SINC_DISP = TAB_MEDIA + "\n" + FUNC_LIGADO + """
if (d < 0 || d >= """ + str(ND) + """) return;
if (d < """ + str(NM) + """) {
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
} else if (d == """ + str(NM) + """) {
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
} else {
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
}"""

INFO_TILES = ["luzes", "janela", "persiana", "armario", "ar", "midia"]
ATUALIZAR_INFO = TAB_MEDIA + "\n" + FUNC_LIGADO + """
static const char *const p_mlongo[] = """ + sarr(MEDIA_NOME_LONGO) + """;
static const char *const p_modos[] = """ + carr(['"' + m[0] + '"' for m in AR_MODOS]) + """;
static const char *const p_mnomes[] = """ + carr(['"' + m[2] + '"' for m in AR_MODOS]) + """;
lv_obj_t *p_tile[] = """ + carr([f"id(info_{t}{x})" for x in [""] for t in INFO_TILES]) + """;
lv_obj_t *p_tval[] = """ + carr([f"id(info_{t}_val{x})" for x in [""] for t in INFO_TILES]) + """;
// 0 = normal, 1 = ativo (azul), 2 = alerta (âmbar)
int est[6] = {0, 0, 0, 0, 0, 0};
char txt[6][40];
for (auto &t : txt) snprintf(t, sizeof(t), "--");

// Luzes acesas
float q = id(info_qtd_luzes)->state;
if (!std::isnan(q)) {
  int n = (int) q;
  if (n <= 0) snprintf(txt[0], 40, "Apagadas");
  else snprintf(txt[0], 40, n == 1 ? "%d acesa" : "%d acesas", n);
  est[0] = n > 0 ? 1 : 0;
}
// Janela
if (id(bs_janela)->has_state()) {
  bool ab = id(bs_janela)->state;
  snprintf(txt[1], 40, ab ? "Aberta" : "Fechada");
  est[1] = ab ? 2 : 0;
}
// Persiana
{
  const std::string &e = id(cv_estado)->state;
  float p = id(cv_pos)->state;
  int pos = std::isnan(p) ? (e == "open" ? 100 : 0) : (int) lroundf(p);
  if (e == "opening") snprintf(txt[2], 40, "Abrindo");
  else if (e == "closing") snprintf(txt[2], 40, "Fechando");
  else if (pos <= 0) snprintf(txt[2], 40, "Fechada");
  else if (pos >= 100) snprintf(txt[2], 40, "Aberta");
  else snprintf(txt[2], 40, "Aberta %d%%", pos);
  est[2] = pos > 0 ? 1 : 0;
}
// Armário
if (id(bs_armario)->has_state()) {
  bool ab = id(bs_armario)->state;
  snprintf(txt[3], 40, ab ? "Porta aberta" : "Fechado");
  est[3] = ab ? 2 : 0;
}
// Ar-condicionado
{
  const std::string &e = id(cl_estado)->state;
  if (!p_ligado(e)) snprintf(txt[4], 40, "Desligado");
  else {
    const char *nm = "Ligado";
    for (int n = 0; n < """ + str(len(AR_MODOS)) + """; n++) if (e == p_modos[n]) nm = p_mnomes[n];
    float t = id(cl_temp)->state;
    if (std::isnan(t)) snprintf(txt[4], 40, "%s", nm);
    else snprintf(txt[4], 40, "%s  ·  %d°", nm, (int) lroundf(t));
    est[4] = 1;
  }
}
// Mídia
{
  int ligados = 0, tocando = 0, prim_lig = -1, prim_toc = -1;
  for (int n = 0; n < """ + str(len(MEDIA)) + """; n++) {
    const std::string &e = p_mst[n]->state;
    if (!p_ligado(e)) continue;
    ligados++;
    if (prim_lig < 0) prim_lig = n;
    if (e == "playing") { tocando++; if (prim_toc < 0) prim_toc = n; }
  }
  if (tocando == 1) snprintf(txt[5], 40, "%s tocando", p_mlongo[prim_toc]);
  else if (tocando > 1) snprintf(txt[5], 40, "%d tocando", tocando);
  else if (ligados == 1) snprintf(txt[5], 40, "%s ligada", p_mlongo[prim_lig]);
  else if (ligados > 1) snprintf(txt[5], 40, "%d ligados", ligados);
  else snprintf(txt[5], 40, "Desligados");
  est[5] = ligados > 0 ? 1 : 0;
}

static const uint32_t borda[] = {0x2A3A5C, 0x3BC9F5, 0xFFB020};
static const uint32_t texto[] = {0xE6ECF5, 0xFFFFFF, 0xFFB020};
for (int c = 0; c < 1; c++) {
  for (int n = 0; n < 6; n++) {
    lv_obj_t *tile = p_tile[c * 6 + n];
    lv_obj_t *val = p_tval[c * 6 + n];
    lv_label_set_text(val, txt[n]);
    lv_obj_set_style_border_color(tile, lv_color_hex(borda[est[n]]), LV_PART_MAIN);
    lv_obj_set_style_border_width(tile, est[n] ? 2 : 1, LV_PART_MAIN);
    lv_obj_set_style_text_color(val, lv_color_hex(texto[est[n]]), LV_PART_MAIN);
  }
}"""

RELOGIO = """auto agora = id(relogio).now();
if (!agora.is_valid()) return;
static const char *const dias[] = {"domingo", "segunda", "terça", "quarta", "quinta", "sexta", "sábado"};
static const char *const meses[] = {"jan", "fev", "mar", "abr", "mai", "jun", "jul", "ago", "set", "out", "nov", "dez"};
lv_obj_t *horas[] = {id(info_hora)};
lv_obj_t *datas[] = {id(info_data)};
for (int c = 0; c < 1; c++) {
  lv_label_set_text_fmt(horas[c], "%02d:%02d", agora.hour, agora.minute);
  lv_label_set_text_fmt(datas[c], "%s, %d %s", dias[(agora.day_of_week + 6) % 7], agora.day_of_month, meses[(agora.month + 11) % 12]);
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

DCLICK_TMPL = """uint32_t agora = millis();
if (id(ult_idx) == @C@ && agora - id(ult_ms) < 400) {
  // clique duplo: liga/desliga (abre/fecha a persiana)
  id(ult_idx) = -1;
  id(espera_disp).stop();
  id(alternar_disp).execute(@D@);
} else {
  id(ult_idx) = @C@;
  id(ult_ms) = agora;
  id(espera_disp).execute(@D@);
}"""

ABRIR_DISP = """id(disp_sel) = d;
id(luz_sel) = -1;"""


CLICK_TMPL = """uint32_t agora = millis();
if (id(ult_idx) == @I@ && agora - id(ult_ms) < 400) {
  // clique duplo: liga/desliga
  id(ult_idx) = -1;
  id(espera_clique).stop();
  id(alternar).execute(@I@);
} else {
  id(ult_idx) = @I@;
  id(ult_ms) = agora;
  id(espera_clique).execute(@I@);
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

w("""# Guition ESP32-4848S040C_I (4", 480x480, ST7701S + GT911) — sem base/relés
# Painel de luzes do Quarto Principal, Closet e Banheiro
# - 1 clique: abre os detalhes da luz (brilho, temperatura, cor — o que a luz tiver)
# - 2 cliques: liga/desliga direto
# - Luzes só liga/desliga: 1 clique já liga/desliga
# Gerado por gerar_painel.py — edite a lista de luzes lá e gere de novo

substitutions:
  name: interruptor-1-quarto-principal
  ha_url: !secret ha_url      # ex.: http://192.168.0.10:8123 (sem barra no fim)
  friendly_name: Interruptor 1 Quarto Principal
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

esphome:
  name: ${name}
  friendly_name: ${friendly_name}
  on_boot:
    priority: -100
    then:
      - lambda: |-
""" + ind(AJUSTA_RODA, 10) + """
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
    on_release:
      - if:
          condition: lvgl.is_paused
          then:
            - lvgl.resume:
            - lvgl.widget.redraw:
            - light.turn_on:
                id: backlight
                brightness: !lambda return id(brilho_tela).state / 100.0f;

output:
  - platform: ledc
    id: backlight_pwm
    pin: GPIO38
    frequency: 150Hz

light:
  - platform: monochromatic
    id: backlight
    name: Tela
    internal: true            # o brilho é controlado pela entidade "Brilho da tela"
    output: backlight_pwm
    restore_mode: ALWAYS_ON
    default_transition_length: 250ms

# Tempo sem toque até apagar a tela (0 = nunca apaga) — aparece no Home Assistant
number:
  - platform: template
    id: tempo_tela
    name: Tempo para apagar a tela
    icon: mdi:timer-outline
    entity_category: config
    unit_of_measurement: s
    mode: box
    min_value: 0
    max_value: 3600
    step: 5
    initial_value: 60
    optimistic: true
    restore_value: true
    on_value:
      - script.execute: sinc_config

  # Brilho da tela — aparece no Home Assistant
  - platform: template
    id: brilho_tela
    name: Brilho da tela
    icon: mdi:brightness-6
    entity_category: config
    unit_of_measurement: "%"
    mode: slider
    min_value: 5
    max_value: 100
    step: 5
    initial_value: 100
    optimistic: true
    restore_value: true
    on_value:
      - script.execute: sinc_config
      - if:
          condition:
            light.is_on: backlight
          then:
            - light.turn_on:
                id: backlight
                brightness: !lambda return x / 100.0f;

button:
  - platform: restart
    name: Reiniciar painel
    entity_category: config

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
             "${ic_config}", "${ic_tempo}", "${ic_brilho}"]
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
  - id: pag_grade        # grade de origem: 0 = luzes, 1 = dispositivos
    type: int
    initial_value: "0"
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

w(f"""  - platform: homeassistant
    entity_id: {INFO_JANELA}
    id: bs_janela
    internal: true
    on_state:
      - script.execute: atualizar_info
  - platform: homeassistant
    entity_id: {INFO_ARMARIO}
    id: bs_armario
    internal: true
    on_state:
      - script.execute: atualizar_info""")

w("\nsensor:")
w(f"""  - platform: homeassistant
    entity_id: {INFO_LUZES}
    id: info_qtd_luzes
    internal: true
    on_value:
      - script.execute: atualizar_info""")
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
w(f"""  - platform: homeassistant
    entity_id: {AR[1]}
    attribute: temperature
    id: cl_temp
    internal: true
    on_value:
{gat_disp(D_AR)}
  - platform: homeassistant
    entity_id: {PERSIANA[1]}
    attribute: current_position
    id: cv_pos
    internal: true
    on_value:
{gat_disp(D_PE)}""")

w("\ntext_sensor:")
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
w(f"""  - platform: homeassistant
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
  - platform: homeassistant
    entity_id: {PERSIANA[1]}
    id: cv_estado
    internal: true
    on_value:
{gat_disp(D_PE)}""")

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

  # Espera um pouco após o 1º clique; se não vier o 2º, abre os detalhes
  - id: espera_clique
    mode: restart
    parameters:
      idx: int
    then:
      - delay: 400ms
      - lambda: id(ult_idx) = -1;
      - script.execute:
          id: abrir_detalhe
          idx: !lambda return idx;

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
      - if:
          condition:
            lambda: return id(pag_grade) == 1;
          then:
            - lvgl.page.show: pagina_disp
          else:
            - lvgl.page.show: pagina_luzes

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
  # ---------------- dispositivos (segunda tela)
  - id: alternar_disp
    parameters:
      d: int
    then:
      - homeassistant.action:
          action: {AR_TOGGLE}
          data:
            entity_id: {dent_lambda("d")}

  - id: espera_disp
    mode: restart
    parameters:
      d: int
    then:
      - delay: 400ms
      - lambda: id(ult_idx) = -1;
      - script.execute:
          id: abrir_disp
          d: !lambda return d;

  - id: abrir_disp
    parameters:
      d: int
    then:
      - lambda: |-
{ind(ABRIR_DISP, 10)}
      - script.execute:
          id: sinc_disp
          d: !lambda return d;
      - if:
          condition:
            lambda: return d < {NM};
          then:
            - lvgl.page.show: pagina_media
          else:
            - if:
                condition:
                  lambda: return d == {D_AR};
                then:
                  - lvgl.page.show: pagina_ar
                else:
                  - lvgl.page.show: pagina_persiana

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

  - id: media_acao
    mode: queued
    parameters:
      acao: string
    then:
      - homeassistant.action:
          action: !lambda return acao;
          data:
            entity_id: {ment_lambda()}

  - id: abrir_config
    then:
      - script.execute: sinc_config
      - lvgl.page.show: {{ id: pagina_config, animation: MOVE_LEFT, time: 220ms }}

  - id: sinc_config
    then:
      - lambda: |-
{ind(SINC_CONFIG, 10)}

  - id: atualizar_info
    mode: queued
    max_runs: 10
    then:
      - lambda: |-
{ind(ATUALIZAR_INFO, 10)}

  - id: atualizar_relogio
    then:
      - lambda: |-
{ind(RELOGIO, 10)}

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
""")


# ------------------------------------------------------------------ LVGL
w("""# ---------------------------------------------------------------------------
# Interface (LVGL)
# ---------------------------------------------------------------------------
lvgl:
  displays: [tela]
  touchscreens: [toque]
  buffer_size: 25%
  rotation: 90            # cabo USB para baixo
  on_idle:
    # sem toque pelo tempo da entidade "Tempo para apagar a tela": volta à grade e apaga a tela
    timeout: !lambda |-
      float t = id(tempo_tela).state;
      if (std::isnan(t)) t = 60;
      if (t <= 0) return (uint32_t) 0xFFFFFFFF;   // 0 = nunca apaga
      return (uint32_t) (t * 1000);
    then:
      - lambda: id(pag_grade) = 0;
      - script.execute: fechar_detalhe
      - light.turn_off: backlight
      - lvgl.pause:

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

INFO_ITENS = [("luzes", "ic_luzes", "Luzes"), ("janela", "ic_janela", "Janela"), ("persiana", "ic_persiana", "Persiana"),
              ("armario", "ic_armario", "Armário"), ("ar", "ic_ar", "Ar-condicionado"), ("midia", "ic_midia", "Mídia")]
MEDIA_ENTS = ",\n".join(" " * 18 + m[1] for m in MEDIA)
TODAS_LUZES = ",\n".join(" " * 18 + e for e in [l[1] for l in LUZES] + SO_DESLIGAR)
INFO_ACAO = {
    "luzes": f"""- if:
    condition:
      lambda: return !std::isnan(id(info_qtd_luzes).state) && id(info_qtd_luzes).state > 0;
    then:
      - homeassistant.action:
          action: light.turn_off
          data:
            entity_id: >-
{TODAS_LUZES}""",
    "persiana": f"""- if:
    condition:
      lambda: |-
        const std::string &e = id(cv_estado).state;
        float p = id(cv_pos).state;
        return e == "opening" || e == "open" || (!std::isnan(p) && p > 0);
    then:
      - homeassistant.action:
          action: cover.close_cover
          data:
            entity_id: {PERSIANA[1]}""",
    "ar": f"""- if:
    condition:
      lambda: |-
        const std::string &e = id(cl_estado).state;
        return !(e.empty() || e == "off" || e == "unavailable" || e == "unknown");
    then:
      - homeassistant.action:
          action: climate.turn_off
          data:
            entity_id: {AR[1]}""",
    "midia": f"""- if:
    condition:
      lambda: |-
        text_sensor::TextSensor *st[] = {carr([f"id(ms_{m[0]})" for m in MEDIA])};
        for (auto *t : st) {{
          const std::string &e = t->state;
          if (!(e.empty() || e == "off" || e == "unavailable" || e == "unknown" || e == "standby")) return true;
        }}
        return false;
    then:
      - homeassistant.action:
          action: media_player.turn_off
          data:
            entity_id: >-
{MEDIA_ENTS}""",
}


def info_tiles(suf):
    out = []
    for n, (k, ic, nome) in enumerate(INFO_ITENS):
        acao = ""
        if k in INFO_ACAO:
            acao = "            pressed:\n              bg_color: 0x24375C\n            on_click:\n" + ind(INFO_ACAO[k], 14)
        out.append(f"""        - obj:
            id: info_{k}{suf}
            styles: painel
            grid_cell_column_pos: {n % 2}
            grid_cell_row_pos: {n // 2}
            grid_cell_x_align: STRETCH
            grid_cell_y_align: STRETCH
            scrollable: false
            widgets:
              - label: {{ align: TOP_LEFT, x: 2, y: 0, text_font: mdi_30, text_color: 0x8E9BB3, text: "${{{ic}}}" }}
              - label: {{ align: TOP_LEFT, x: 40, y: 4, text_font: roboto_20, text_color: 0x8E9BB3, text: "{nome}" }}
              - label:
                  id: info_{k}_val{suf}
                  align: BOTTOM_LEFT
                  x: 4
                  y: -2
                  width: 196
                  long_mode: DOT
                  text_font: roboto_24
                  styles: texto_claro
                  text: "--"
{acao}""")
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
            grid_columns: [fr(1), fr(1)]
            grid_rows: [fr(1), fr(1), fr(1)]
            pad_row: 6
            pad_column: 6
          widgets:
{ind(info_tiles(suf), 4)}"""


cards = []
for i, l in enumerate(LUZES):
    k, nome, amb, ic = l[0], l[2], l[3], l[4]
    col, row = i % COLUNAS, i // COLUNAS
    simples = not (l[5] or l[6] or l[7])
    if simples:
        click = f"""            on_click:
              - script.execute: {{ id: alternar, idx: {i} }}"""
    else:
        click = """            on_click:
              - lambda: |-
""" + ind(CLICK_TMPL.replace("@I@", str(i)), 18)
    cards.append(f"""        - button:
            id: btn_{k}
            grid_cell_column_pos: {col}
            grid_cell_row_pos: {row}
            grid_cell_x_align: STRETCH
            grid_cell_y_align: STRETCH
            pad_all: 0
            widgets:
{CARD_ARC.format(aid="arc_" + k, y=6, tam=82)}
              - label: {{ styles: card_icone, text: "${{{ic}}}" }}
              - label: {{ id: val_{k}, styles: card_valor, text: "OFF" }}
              - label: {{ styles: card_nome, text: "{nome}" }}
              - label: {{ styles: card_amb, text: "{amb}" }}
{click}""")

todas = ",\n".join(" " * 22 + e for e in [l[1] for l in LUZES] + SO_DESLIGAR)
cards.append(f"""        - button:
            id: btn_apagar_tudo
            grid_cell_column_pos: {COLUNAS - 1}
            grid_cell_row_pos: {LINHAS - 1}
            grid_cell_x_align: STRETCH
            grid_cell_y_align: STRETCH
            bg_color: 0x3A1620
            border_color: 0x6B2A36
            pressed:
              bg_color: 0x5A1E2C
            widgets:
              - label: {{ text_font: mdi_30, text_color: 0xFF6B6B, align: CENTER, y: -18, text: "${{ic_desligar}}" }}
              - label: {{ styles: card_nome, text: "Apagar" }}
              - label: {{ styles: card_amb, text: "todas" }}
            on_click:
              - homeassistant.action:
                  action: light.turn_off
                  data:
                    entity_id: >-
{todas}""")

# cards da segunda tela (maiores: 3 x 2)
dcards = []
D_INFO = [(m[0], m[2], m[3], m[4]) for m in MEDIA] + [(AR[0], AR[2], AR[3], AR[4]), (PERSIANA[0], PERSIANA[2], PERSIANA[3], PERSIANA[4])]
for d, (k, nome, amb, ic) in enumerate(D_INFO):
    col, row = d % D_COLUNAS, d // D_COLUNAS
    click = """            on_click:
              - lambda: |-
""" + ind(DCLICK_TMPL.replace("@C@", str(100 + d)).replace("@D@", str(d)), 18)
    dcards.append(f"""        - button:
            id: btn_d_{k}
            grid_cell_column_pos: {col}
            grid_cell_row_pos: {row}
            grid_cell_x_align: STRETCH
            grid_cell_y_align: STRETCH
            pad_all: 0
            widgets:
{CARD_ARC.format(aid="arc_d_" + k, y=24, tam=104)}
              - label: {{ styles: card_icone, y: 52, text: "${{{ic}}}" }}
              - label: {{ id: val_d_{k}, styles: card_valor, y: 90, text: "OFF" }}
              - label: {{ styles: card_nome, y: -30, text: "{nome}" }}
              - label: {{ styles: card_amb, y: -10, text: "{amb}" }}
{click}""")

def swipe(destino, anim, origem=None):
    """Ações de um deslize: cancela o clique em andamento e troca de página."""
    org = f"\n            id(pag_grade) = {origem};" if origem is not None else ""
    return f"""
        - lambda: |-
            lv_indev_wait_release(lv_indev_active());
            id(ult_idx) = -1;
            id(espera_clique).stop();
            id(espera_disp).stop();{org}
        - lvgl.page.show: {{ id: {destino}, animation: {anim}, time: 220ms }}"""


def pagina_grade(pid, colunas, linhas, cards, outra, origem):
    return f"""    - id: {pid}
      bg_color: 0x0B1426
      scrollable: false
      pad_all: 6
      layout:
        type: grid
        grid_columns: [{", ".join(["fr(1)"] * colunas)}]
        grid_rows: [{", ".join(["fr(1)"] * linhas)}]
        pad_row: 6
        pad_column: 6
      on_swipe_left:{swipe(outra, "MOVE_LEFT", 1 - origem)}
      on_swipe_right:{swipe(outra, "MOVE_RIGHT", 1 - origem)}
      on_swipe_down:{swipe("pagina_info", "MOVE_BOTTOM", origem)}
      widgets:
{chr(10).join(cards)}
"""


w(pagina_grade("pagina_luzes", COLUNAS, LINHAS, cards, "pagina_disp", 0))
w(pagina_grade("pagina_disp", D_COLUNAS, D_LINHAS, dcards, "pagina_luzes", 1))
w(f"""    - id: pagina_info
      bg_color: 0x0B1426
      scrollable: false
      pad_all: 0
      on_swipe_up:
        - lambda: lv_indev_wait_release(lv_indev_active());
        - if:
            condition:
              lambda: return id(pag_grade) == 1;
            then:
              - lvgl.page.show: {{ id: pagina_disp, animation: MOVE_TOP, time: 220ms }}
            else:
              - lvgl.page.show: {{ id: pagina_luzes, animation: MOVE_TOP, time: 220ms }}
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
                  min_value: 5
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

SAIDA = os.path.join(os.path.dirname(os.path.abspath(__file__)), "painel-quarto-principal.yaml")
open(SAIDA, "w", encoding="utf-8").write("\n".join(out))
print("ok")
