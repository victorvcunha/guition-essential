# Guition Essential: contexto para o Claude Code

Painel ESPHome/LVGL do Quarto Principal (suíte) do Victor, numa Guition ESP32-4848S040C_I sem base de relés. Interface e documentação em português.

## Regras

- **Nunca edite à mão o `painel-quarto-principal.yaml` (interface) nem o `esphome/guition_essential.yaml` (pacote base, remoto).** Os dois são gerados pelo `gerar_painel.py`. Mude o gerador, rode `python3 gerar_painel.py` e faça commit de tudo. O CI falha se não baterem com o gerador.
- **Base x interface:** o que não depende das entidades vai para o pacote base (`SECOES_BASE` no gerador), que tem de sair igual para qualquer configuração. O arquivo do dispositivo (`exemplos/dispositivo.yaml` no HA, `dispositivo-local.yaml` no repositório) define as substituições e junta os dois pacotes. Uma versão nova (`VERSAO`) pede uma tag `vAAAA.MM.N`; a interface confere a versão do pacote base ao compilar.
- **As entidades vêm da configuração**, não do código: do blueprint no HA ou de `config/quarto-principal.json` (o que o CI usa). Esse JSON reproduz o painel de hoje.
- **Nunca edite o blueprint à mão** (`custom_components/guition_essential/blueprints/guition_essential.yaml`). Ele é gerado pelo `gerar_blueprint.py`; rode e faça commit dos dois.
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
