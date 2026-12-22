#!/usr/bin/env python3
"""Gera o blueprint do Guition Essential (custom_components/guition_essential/blueprints/guition_essential.yaml).

O blueprint é o formulário do painel no Home Assistant; a integração o instala em blueprints/automation/guition_essential.
Ao salvar a automação (ou ao executá-la à mão), ele monta a configuração em JSON, com os atributos que o gerador precisa
(modos de cor, recursos dos media players, modos do ar...), e chama a ação guition_essential.gerar da integração, que
grava a interface (e, na primeira vez, o arquivo do dispositivo) para o ESPHome Device Builder.

Uso: python3 gerar_blueprint.py   (rode depois de mudar este arquivo e faça commit dos dois)
"""
import os

PAGINAS = 4
BOTOES = 12
CARDS = 9
# Atributos lidos de cada entidade na hora de gerar (o que não existir vai como null)
ATRIBUTOS = ["supported_color_modes", "min_color_temp_kelvin", "max_color_temp_kelvin", "supported_features",
             "device_class", "hvac_modes", "fan_modes", "swing_modes", "min_temp", "max_temp", "unit_of_measurement",
             "temperature_unit", "effect_list", "preset_modes", "operation_list"]
AR_MAX = 3   # aparelhos de ar com modos escolhidos nas Configurações Avançadas
AR_MODOS = [("auto", "Automático"), ("cool", "Resfriar"), ("dry", "Secar"), ("fan_only", "Ventilar"), ("heat", "Aquecer")]

out = []
w = out.append

w("""# Gerado por gerar_blueprint.py: não edite à mão.
blueprint:
  name: Guition Essential
  author: victorvcunha
  description: >-
    Formulário do painel Guition Essential (ESP32-4848S040C_I). Ao salvar a automação, o painel é gerado de novo para o
    ESPHome Device Builder, onde você instala com "Install". Também dá para gerar à mão, em "Executar ações".
    A mesma automação executa as ações personalizadas dos botões quando o painel avisa que foram tocados.
    Precisa da integração Guition Essential (instalada pelo Marketplace), que também mantém este blueprint atualizado.
    Uma automação por painel.
  homeassistant:
    min_version: 2024.10.0
  domain: automation
  input:
    painel:
      name: Painel
      icon: mdi:tablet-dashboard
      input:
        titulo:
          name: Título do Resumo
          default: Resumo
          selector:
            text:
        dispositivo:
          name: Nome do dispositivo
          description: >-
            O nome do painel no ESPHome: letras minúsculas, números e hífens. Na primeira vez, a integração cria o
            dispositivo com esse nome no Device Builder. Para um painel que já existe, use o nome dele.
          default: painel-guition
          selector:
            text:
        nome_amigavel:
          name: Nome no Home Assistant
          description: O nome do dispositivo no Home Assistant (só vale quando a integração cria o dispositivo).
          default: Painel Guition
          selector:
            text:
        principal:
          name: Página principal
          description: >-
            Onde o painel começa e para onde volta depois do "Timeout Page". Deslizar para o lado no Resumo também leva
            a ela. Uma página de botões vazia não vale: fica a primeira que tiver botões.
          default: buttonpage01
          selector:
            select:
              options:
                - label: Página de botões 1
                  value: buttonpage01
                - label: Página de botões 2
                  value: buttonpage02
                - label: Página de botões 3
                  value: buttonpage03
                - label: Página de botões 4
                  value: buttonpage04
                - label: Resumo
                  value: resumo""")

DESC_PAGINA = ("Grade de 4 colunas e 3 linhas: os botões 1 a 4 são a primeira linha. Uma linha com menos botões se "
               "divide entre eles (um ocupa a linha toda, dois ficam com metade cada). Qualquer entidade; área e ícone "
               "vazios usam os da entidade, e o nome vazio usa o da entidade sem o nome da área (“Luz Principal da "
               "Suíte” vira “Luz Principal”). A ação personalizada substitui o toque simples (o toque duplo abre "
               "os detalhes, se a entidade tiver). Têm detalhes: luzes, mídia, ar-condicionado, persiana (no máximo uma), "
               "ventilador, aspirador, aquecedor de água, interruptores, botões, cenas e scripts. É preciso pelo menos "
               "uma luz em alguma página.")
for p in range(1, PAGINAS + 1):
    w(f"""    pagina_{p}:
      name: Página de botões {p}
      icon: mdi:numeric-{p}-box-outline
      description: "{DESC_PAGINA}"
      collapsed: true
      input:""")
    for b in range(1, BOTOES + 1):
        pre = f"p{p}_b{b}"
        w(f"""        {pre}_entidade:
          name: "Botão {b}: entidade"
          default: ""
          selector:
            entity:
        {pre}_nome:
          name: "Botão {b}: nome"
          default: ""
          selector:
            text:
        {pre}_area:
          name: "Botão {b}: área"
          default: ""
          selector:
            text:
        {pre}_icone:
          name: "Botão {b}: ícone"
          default: ""
          selector:
            icon:
        {pre}_destaque:
          name: "Botão {b}: destaque"
          description: Quando o botão fica realçado.
          default: auto
          selector:
            select:
              options:
                - label: "Automático (ligado, aberto, alerta...)"
                  value: auto
                - label: Quando estiver em uso
                  value: ativo
                - label: Quando estiver em uso, na cor de alerta
                  value: alerta
                - label: Nunca
                  value: nunca
        {pre}_acao:
          name: "Botão {b}: ação personalizada"
          default: []
          selector:
            action:""")

w("""    resumo:
      name: Resumo
      icon: mdi:view-grid-outline
      description: >-
        Grade de 3×3: os cards 1 a 3 são a primeira linha. Cada card mostra o estado da entidade em português; uma
        entidade weather mostra a condição do tempo com o ícone e a temperatura, e o toque abre a previsão de 5 dias. O
        toque abre os detalhes (se a entidade tiver e o card permitir), executa a ação personalizada ou alterna o que
        pode ser alternado (luz, persiana, ar, mídia, interruptor...). Uma linha com menos cards se divide entre eles.
      collapsed: true
      input:""")
for c in range(1, CARDS + 1):
    w(f"""        card_{c}_entidade:
          name: "Card {c}: entidade"
          default: ""
          selector:
            entity:
        card_{c}_nome:
          name: "Card {c}: nome"
          default: ""
          selector:
            text:
        card_{c}_icone:
          name: "Card {c}: ícone"
          default: ""
          selector:
            icon:
        card_{c}_destaque:
          name: "Card {c}: destaque"
          description: Quando o card fica realçado.
          default: auto
          selector:
            select:
              options:
                - label: "Automático (ligado, aberto, alerta...)"
                  value: auto
                - label: Quando estiver em uso
                  value: ativo
                - label: Quando estiver em uso, na cor de alerta
                  value: alerta
                - label: Nunca
                  value: nunca
        card_{c}_detalhes:
          name: "Card {c}: tocar abre os detalhes"
          description: >-
            Se a entidade tem detalhes no painel (ou é o tempo, que abre a previsão de 5 dias), o toque os abre.
            Desligado, o toque alterna a entidade.
          default: true
          selector:
            boolean:
        card_{c}_acao:
          name: "Card {c}: ação personalizada"
          default: []
          selector:
            action:""")

w("""    protetor:
      name: Protetor de tela
      icon: mdi:monitor-shimmer
      description: >-
        Aparece depois do "Timeout Sleep", no brilho de "Display Brightness Sleep": relógio, data, temperatura e até 4
        linhas de sensores. O bloco muda de lugar a cada minuto, para não marcar a tela. Um toque acorda o painel.
      collapsed: true
      input:
        pt_temperatura:
          name: Sensor de temperatura
          description: Opcional. Sem ele, a temperatura não aparece.
          default: ""
          selector:
            entity:
              filter:
                - domain: sensor
                  device_class: temperature""")
for n in range(1, 5):
    w(f"""        pt_linha_{n}_entidade:
          name: "Linha {n}: entidade"
          default: ""
          selector:
            entity:
        pt_linha_{n}_nome:
          name: "Linha {n}: nome"
          description: Vazio, o nome da entidade.
          default: ""
          selector:
            text:""")
w("""        pt_acordar:
          name: Sensores de acordar
          description: >-
            Presença, movimento, porta... Ligados, acordam o painel e não o deixam esmaecer nem dormir.
          default: []
          selector:
            entity:
              multiple: true
              filter:
                - domain: binary_sensor
        pt_cor_relogio:
          name: Cor do relógio
          default: [142, 155, 179]
          selector:
            color_rgb:
        pt_cor_fundo:
          name: Cor do fundo
          default: [0, 0, 0]
          selector:
            color_rgb:""")

w("""    avancadas:
      name: Configurações Avançadas
      icon: mdi:cog-outline
      collapsed: true
      input:
        toque:
          name: Comportamento do toque
          description: >-
            O que o toque simples faz nas entidades que têm detalhes (luzes com brilho, cor ou temperatura, mídia, ar e
            persiana). O toque duplo faz o oposto. Entidades sem detalhes sempre alternam com um toque.
          default: detalhes
          selector:
            select:
              options:
                - label: Abrir detalhes
                  value: detalhes
                - label: Alternar (ligar/desligar)
                  value: alternar""")
for n in range(1, AR_MAX + 1):
    w(f"""        ar_{n}_entidade:
          name: "Ar-condicionado {n}"
          description: Opcional. Um ar-condicionado dos botões, para escolher os modos que a página dele mostra.
          default: ""
          selector:
            entity:
              filter:
                - domain: climate
        ar_{n}_modos:
          name: "Ar-condicionado {n}: modos"
          description: Os modos mostrados (os que o aparelho não tiver ficam de fora). Nenhum marcado, todos.
          default: []
          selector:
            select:
              multiple: true
              options:""")
    for v, nome in AR_MODOS:
        w(f"""                - label: {nome}
                  value: {v}""")
w("""
mode: queued
max: 10

triggers:
  # Salvar qualquer automação recarrega as automações; o gerador só grava se o YAML mudou
  - trigger: event
    event_type: automation_reloaded
    id: gerar
  # Toque num botão com ação personalizada
  - trigger: event
    event_type: esphome.guition_essential
    event_data:
      tipo: botao
      painel: !input dispositivo
    id: botao
  # O painel pede a previsão de 5 dias (ao ligar, a cada 30 minutos e ao abrir a página da previsão)
  - trigger: event
    event_type: esphome.guition_essential
    event_data:
      tipo: previsao
      painel: !input dispositivo
    id: previsao

variables:
  titulo: !input titulo
  dispositivo: !input dispositivo
  nome_amigavel: !input nome_amigavel
  principal: !input principal
  toque: !input toque
  pt_temperatura: !input pt_temperatura
  pt_acordar: !input pt_acordar
  pt_cor_relogio: !input pt_cor_relogio
  pt_cor_fundo: !input pt_cor_fundo
  pt_linhas:""")
for n in range(1, 5):
    w(f"""    - entidade: !input pt_linha_{n}_entidade
      nome: !input pt_linha_{n}_nome""")
w("  ares:")
for n in range(1, AR_MAX + 1):
    w(f"""    - entidade: !input ar_{n}_entidade
      modos: !input ar_{n}_modos""")
for p in range(1, PAGINAS + 1):
    w(f"  pagina_{p}:")
    for b in range(1, BOTOES + 1):
        pre = f"p{p}_b{b}"
        w(f"""    - entidade: !input {pre}_entidade
      nome: !input {pre}_nome
      area: !input {pre}_area
      icone: !input {pre}_icone
      destaque: !input {pre}_destaque
      acao: !input {pre}_acao""")
w("  cards:")
for c in range(1, CARDS + 1):
    w(f"""    - entidade: !input card_{c}_entidade
      nome: !input card_{c}_nome
      icone: !input card_{c}_icone
      destaque: !input card_{c}_destaque
      detalhes: !input card_{c}_detalhes
      acao: !input card_{c}_acao""")

attrs = ", ".join(f"{a}=state_attr(b.entidade, '{a}')" for a in ATRIBUTOS)
attrs_c = attrs.replace("b.entidade", "c.entidade")
w("""  configuracao: >-
    {%- set ns = namespace(paginas=[], pagina=[], resumo=[], linhas=[], ares=[]) -%}
    {%- for pagina in [pagina_1, pagina_2, pagina_3, pagina_4] -%}
      {%- set ns.pagina = [] -%}
      {%- for b in pagina -%}
        {%- if b.entidade -%}
          {%- set ns.pagina = ns.pagina + [dict(
                entidade=b.entidade,
                nome=b.nome or '',
                nome_ha=state_attr(b.entidade, 'friendly_name') or '',
                area=b.area or area_name(b.entidade) or '',
                area_ha=area_name(b.entidade) or '',
                icone=b.icone or '',
                destaque=b.destaque or 'auto',
                acao=(b.acao | count > 0) if b.acao else false,
                atributos=dict(""" + attrs + """))] -%}
        {%- else -%}
          {%- set ns.pagina = ns.pagina + [none] -%}
        {%- endif -%}
      {%- endfor -%}
      {%- set ns.paginas = ns.paginas + [ns.pagina] -%}
    {%- endfor -%}
    {%- for c in cards -%}
      {%- if c.entidade -%}
        {%- set ns.resumo = ns.resumo + [dict(
              entidade=c.entidade,
              nome=c.nome or state_attr(c.entidade, 'friendly_name') or '',
              icone=c.icone or '',
              destaque=c.destaque or 'auto',
              detalhes=c.detalhes is not false,
              acao=(c.acao | count > 0) if c.acao else false,
              atributos=dict(""" + attrs_c + """))] -%}
      {%- else -%}
        {%- set ns.resumo = ns.resumo + [none] -%}
      {%- endif -%}
    {%- endfor -%}
    {%- for a in ares -%}
      {%- if a.entidade -%}
        {%- set ns.ares = ns.ares + [dict(entidade=a.entidade,
              modos=a.modos if a.modos is list else ([a.modos] if a.modos else []))] -%}
      {%- endif -%}
    {%- endfor -%}
    {%- set ns.linhas = [] -%}
    {%- for l in pt_linhas -%}
      {%- if l.entidade -%}
        {%- set ns.linhas = ns.linhas + [dict(
              entidade=l.entidade,
              nome=l.nome or state_attr(l.entidade, 'friendly_name') or '',
              atributos=dict(device_class=state_attr(l.entidade, 'device_class'),
                             unit_of_measurement=state_attr(l.entidade, 'unit_of_measurement'),
                             temperature_unit=state_attr(l.entidade, 'temperature_unit')))] -%}
      {%- else -%}
        {%- set ns.linhas = ns.linhas + [none] -%}
      {%- endif -%}
    {%- endfor -%}
    {%- set protetor = dict(
          temperatura=dict(entidade=pt_temperatura,
                           atributos=dict(unit_of_measurement=state_attr(pt_temperatura, 'unit_of_measurement')))
                      if pt_temperatura else none,
          linhas=ns.linhas,
          acordar=pt_acordar if pt_acordar is list else ([pt_acordar] if pt_acordar else []),
          cor_relogio=pt_cor_relogio,
          cor_fundo=pt_cor_fundo) -%}
    {{ dict(versao=1, titulo=titulo, principal=principal, paginas=ns.paginas, resumo=ns.resumo, protetor=protetor,
            avancadas=dict(toque=toque, ares=ns.ares)) | to_json }}

actions:
  - choose:
      - conditions:
          - condition: trigger
            id: previsao
        sequence:
          - action: weather.get_forecasts
            target:
              entity_id: "{{ trigger.event.data.entidade }}"
            data:
              type: daily
            response_variable: resposta
            continue_on_error: true
          - variables:
              dias: "{{ ((resposta or {}).get(trigger.event.data.entidade) or {}).get('forecast', [])[:5] }}"
          - condition: template
            value_template: "{{ dias | count > 0 }}"
          - action: "esphome.{{ dispositivo | replace('-', '_') }}_previsao"
            continue_on_error: true
            data:
              datas: "{{ dias | map(attribute='datetime') | map('as_datetime') | map('as_local') | map('string') | map('truncate', 10, true, '') | list }}"
              condicoes: "{{ dias | map(attribute='condition') | map('default', '', true) | list }}"
              maximas: "{{ dias | map(attribute='temperature', default=-999) | map('float', -999) | list }}"
              minimas: "{{ dias | map(attribute='templow', default=-999) | map('float', -999) | list }}"
              chuva: "{{ dias | map(attribute='precipitation_probability', default=-999) | map('float', -999) | list }}"
              mm: "{{ dias | map(attribute='precipitation', default=-999) | map('float', -999) | list }}"
              vento: "{{ dias | map(attribute='wind_speed', default=-999) | map('float', -999) | list }}"
              unidade_vento: "{{ state_attr(trigger.event.data.entidade, 'wind_speed_unit') or 'km/h' }}"
      - conditions:
          - condition: trigger
            id: botao
        sequence:
          - choose:""")
for p in range(1, PAGINAS + 1):
    for b in range(1, BOTOES + 1):
        w(f"""              - conditions:
                  - condition: template
                    value_template: "{{{{ trigger.event.data.botao == 'p{p}_b{b}' }}}}"
                sequence: !input p{p}_b{b}_acao""")
for c in range(1, CARDS + 1):
    w(f"""              - conditions:
                  - condition: template
                    value_template: "{{{{ trigger.event.data.botao == 'r{c}' }}}}"
                sequence: !input card_{c}_acao""")
w("""    default:
      - action: guition_essential.gerar
        data:
          config: "{{ configuracao }}"
          dispositivo: "{{ dispositivo }}"
          nome_amigavel: "{{ nome_amigavel }}"
        response_variable: resultado
      - choose:
          - conditions:
              - condition: template
                value_template: "{{ resultado.returncode != 0 }}"
            sequence:
              - action: persistent_notification.create
                data:
                  notification_id: "guition_essential_{{ dispositivo }}"
                  title: Guition Essential
                  message: "O painel {{ dispositivo }} não foi gerado: {{ resultado.stderr or resultado.stdout }}"
          - conditions:
              - condition: template
                value_template: "{{ resultado.dispositivo == 'criado' }}"
            sequence:
              - action: persistent_notification.create
                data:
                  notification_id: "guition_essential_{{ dispositivo }}"
                  title: Guition Essential
                  message: >-
                    O painel {{ dispositivo }} foi criado no ESPHome Device Builder. Na primeira vez, instale pelo cabo
                    USB-C: no Device Builder, abra o menu do painel, escolha "Install" e depois "Manual download"
                    (veja o guia de instalação). Depois, as atualizações vão pela rede. {{ resultado.stderr }}
          - conditions:
              - condition: template
                value_template: "{{ resultado.dispositivo == 'sem_interface' }}"
            sequence:
              - action: persistent_notification.create
                data:
                  notification_id: "guition_essential_{{ dispositivo }}"
                  title: Guition Essential
                  message: >-
                    A interface do painel {{ dispositivo }} foi gerada, mas o arquivo {{ dispositivo }}.yaml do Device
                    Builder não a inclui (é de uma versão anterior). Troque o conteúdo dele pelo modelo do guia de
                    instalação, mantendo a sua chave da API, e clique em "Install".
          - conditions:
              - condition: template
                value_template: "{{ 'sem mudanças' not in resultado.stdout }}"
            sequence:
              - action: persistent_notification.create
                data:
                  notification_id: "guition_essential_{{ dispositivo }}"
                  title: Guition Essential
                  message: >-
                    O painel {{ dispositivo }} foi gerado de novo. Para aplicar, abra o ESPHome Device Builder e clique em
                    "Install" no painel. {{ resultado.stderr }}""")

caminho = os.path.join(os.path.dirname(os.path.abspath(__file__)), "custom_components", "guition_essential", "blueprints",
                       "guition_essential.yaml")
os.makedirs(os.path.dirname(caminho), exist_ok=True)
with open(caminho, "w", encoding="utf-8", newline="\n") as f:
    f.write("\n".join(out) + "\n")
print("ok")
