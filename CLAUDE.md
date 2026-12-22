# Guition Essential: contexto para o Claude Code

Painel ESPHome/LVGL do Quarto Principal (suíte) do Victor, numa Guition ESP32-4848S040C_I sem base de relés. A tela, o blueprint e as notificações existem em português e em inglês; a documentação tem o inglês como idioma principal (`README.md`, `docs/installation.md`) e a versão em português (`README.pt-BR.md`, `docs/instalacao.md`). O código, os comentários e as notas internas ficam em português.

## Regras

- **Nunca edite à mão o `painel-quarto-principal.yaml` (interface) nem o `esphome/guition_essential.yaml` (pacote base, remoto).** Os dois são gerados pelo `gerar_painel.py`. Mude o gerador, rode `python3 gerar_painel.py` e faça commit de tudo. O CI falha se não baterem com o gerador.
- **Base x interface:** o que não depende das entidades vai para o pacote base (`SECOES_BASE` no gerador), que tem de sair igual para qualquer configuração. O arquivo do dispositivo (`exemplos/dispositivo.yaml` no HA, `dispositivo-local.yaml` no repositório) define as substituições e junta os dois pacotes. Uma versão nova (`VERSAO`) pede uma tag `vAAAA.MM.N`; a interface confere a versão do pacote base ao compilar.
- **As entidades vêm da configuração**, não do código: do blueprint no HA ou de `config/quarto-principal.json` (o que o CI usa). Esse JSON reproduz o painel de hoje.
- **Nunca edite os blueprints à mão** (`custom_components/guition_essential/blueprints/guition_essential.yaml`, em português, e `guition_essential_en.yaml`, em inglês). Os dois saem do `gerar_blueprint.py`, com os textos lado a lado em `L("pt", "en")` e os mesmos campos e valores; rode e faça commit de tudo. A integração instala o do idioma do HA (português se o HA estiver em português; senão, inglês), sempre em `blueprints/automation/victorvcunha/guition_essential_blueprint.yaml`, o mesmo padrão do NSPanel Essential. O nome do blueprint mostra a versão (`Guition Essential (vAAAA.MM.N)`, lida de `VERSAO`), então o blueprint muda a cada versão. Até a 2026.12.7 ele ficava em `guition_essential/guition_essential.yaml`: a integração troca esse caminho no `automations.yaml` (`migrar_blueprint`) e apaga o arquivo antigo.
- **A integração** (`custom_components/guition_essential/`) é o que o Marketplace (o HACS incorporado ao HA) instala: o gerador, os ícones e o blueprint ficam dentro dela. O `gerar_painel.py` da raiz é só um atalho. `VERSAO` no gerador e `version` no `manifest.json` andam juntos.
- O gerador roda também dentro do HA (subprocesso da ação `guition_essential.gerar`), então só pode usar a biblioteca padrão do Python.
- **Ícones:** `custom_components/guition_essential/mdi_icones.json` (nome → código) foi extraído da própria fonte `materialdesignicons-webfont.ttf` que o ESPHome baixa. Se a fonte ganhar ícones novos, extraia de novo.
- Valide com `esphome config dispositivo-local.yaml` e compile antes de dar algo por pronto.
- O painel no HA se chama `interruptor-1-quarto-principal`. No arquivo do dispositivo, as substituições `api_key` (chave da API e da OTA) e `ha_url` vêm de `!secret interruptor-1-do-quarto-principal-api-key` e `!secret ha_url`; os pacotes não usam `!secret`.
- **Entidades no HA:** mesmos nomes (em inglês) do NSPanel Essential, para os dois painéis seguirem o mesmo padrão. Ao criar uma entidade nova, confira se o NSPanel tem uma equivalente e use o nome dela. A lista está no README.
- Requer a opção "Allow the device to perform Home Assistant actions" na integração ESPHome.

## Armadilhas já conhecidas

- **Arrays em lambdas C++:** use o prefixo `p_`. Nomes como `BR` colidem com macros do Xtensa.
- **IDs:** use `lv_obj_set_hidden` e `lv_obj_set_state(obj, estado, bool)`. Os IDs dos widgets precisam ser únicos; os binary sensors usam o prefixo `bs_`.
- **Strings em YAML:** valores como `"off"` precisam de aspas, senão viram booleano (modos de swing e hvac).
- **f-strings no gerador:** chaves `{}` de C++ dentro de f-string precisam ser `{{ }}`.
- **Memória na compilação:** `compiler_optimization: PERF` usa muita RAM ao compilar ("Killed signal ... cc1plus" = falta de memória). Nesse caso, use `SIZE`.
- **Ícones MDI nos cards** vêm de `mdi_icones.json`; nos ícones fixos do YAML (substituições `ic_*`), confira o código lá também.
- **Roda de cores:** o `color_picker` é ajustado no `on_boot` (roda em 100%, segundo filho escondido, fundo transparente).
- **Compilar no Windows:** a pasta do projeto fica no OneDrive, que trava e some com arquivos da `.esphome` no meio da build ("Acesso negado", cabeçalhos que não existem). Compile com `$env:ESPHOME_DATA_DIR='C:\eb'` (caminho curto, fora do OneDrive) e `$env:ESPHOME_ESP_IDF_PREFIX='C:\eidf'`, pelo PowerShell.
- **Logger:** `level: WARN`, e `homeassistant.sensor: ERROR`, porque o HA manda "None" para o brilho e a temperatura de luz apagada.

## Idiomas (português e inglês)

- **Textos da tela** ficam em `custom_components/guition_essential/textos.json` (`pt` e `en`, mesmas chaves e mesma ordem). No gerador, use `T("chave")` (texto), `cq(...)` (literal entre aspas para C++/YAML) e as tabelas de `TX`; não escreva texto visível direto no código. O português tem de sair idêntico ao de antes.
- Relógio: 24 h em português, 12 h com AM/PM em inglês.
- Documentação do projeto e do GitHub: o inglês é o idioma principal (o README que abre por padrão); o português fica como versão traduzida. Na tradução, revise se o texto está atualizado.
- Ao mudar a documentação, mude as duas versões juntas (`README.md` e `README.pt-BR.md`, `docs/installation.md` e `docs/instalacao.md`).
- As notificações da integração ficam em `MENSAGENS`, no `__init__.py` (`pt` e `en`). A integração e o blueprint escolhem o idioma pelo do HA: português se ele começar com `pt`; senão, inglês.
- O CI também gera, valida e compila o painel em inglês, e confere se o pacote base sai igual.
- Os nomes das entidades no HA continuam em inglês, como no NSPanel.

## Paleta (compartilhada com o NSPanel Essential)

- Fundo `#000000` (constante `FUNDO` no gerador).
- Card `#16233D` com borda `#2A3A5C`; ligado `#1B2D4D` com borda ciano `#3BC9F5`.
- Ícone ligado âmbar `#FFC94D`, desligado `#7E8BA3`.
- Texto `#E6ECF5` e `#B8C4D8`; alerta `#FFB020`.

## Fontes

- O usuário não gosta de fontes pequenas. Texto em 17, 18, 24 e 20/28 medium; o nome do botão (17 medium) e a área (15) ficam como estão, por escolha dele.

## Ideias pendentes

- Deixados para depois (vindos do NSPanel Essential): timer, alarme, umidificador, inclinação e bateria da persiana, faixa aquecer/resfriar do ar.

- Animação entre as páginas: ainda pode ficar mais fluida.
- Ícone de temperatura, se a placa ganhar sensor.
