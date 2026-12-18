# Guition Essential: contexto para o Claude Code

Painel ESPHome/LVGL do Quarto Principal (suíte) do Victor, numa Guition ESP32-4848S040C_I sem base de relés. Interface e documentação em português.

## Regras

- **Nunca edite o `painel-quarto-principal.yaml` à mão.** Ele é gerado pelo `gerar_painel.py`. Mude o gerador, rode `python3 gerar_painel.py` e faça commit dos dois. O CI falha se o YAML não bater com o gerador.
- Valide com `esphome config painel-quarto-principal.yaml` e compile antes de dar algo por pronto.
- O painel no HA se chama `interruptor-1-quarto-principal`. As chaves da API e da OTA vêm de `!secret interruptor-1-do-quarto-principal-api-key`, e o endereço do HA de `!secret ha_url`.
- Requer a opção "Allow the device to perform Home Assistant actions" na integração ESPHome.

## Armadilhas já conhecidas

- **Arrays em lambdas C++:** use o prefixo `p_`. Nomes como `BR` colidem com macros do Xtensa.
- **IDs:** use `lv_obj_set_hidden` e `lv_obj_set_state(obj, estado, bool)`. Os IDs dos widgets precisam ser únicos; os binary sensors usam o prefixo `bs_`.
- **Strings em YAML:** valores como `"off"` precisam de aspas, senão viram booleano (modos de swing e hvac).
- **f-strings no gerador:** chaves `{}` de C++ dentro de f-string precisam ser `{{ }}`.
- **Memória na compilação:** `compiler_optimization: PERF` usa muita RAM ao compilar ("Killed signal ... cc1plus" = falta de memória). Nesse caso, use `SIZE`.
- **Ícones MDI:** confira o código no `materialdesignicons.css` antes de usar.
- **Roda de cores:** o `color_picker` é ajustado no `on_boot` (roda em 100%, segundo filho escondido, fundo transparente).
- **Logger:** `level: WARN`, e `homeassistant.sensor: ERROR`, porque o HA manda "None" para o brilho e a temperatura de luz apagada.

## Paleta (compartilhada com o NSPanel Essential)

- Fundo `#0B1426`.
- Card `#16233D` com borda `#2A3A5C`; ligado `#1B2D4D` com borda ciano `#3BC9F5`.
- Ícone ligado âmbar `#FFC94D`, desligado `#7E8BA3`.
- Texto `#E6ECF5` e `#B8C4D8`; alerta `#FFB020`.

## Ideias pendentes

- Animação entre as páginas: ainda pode ficar mais fluida.
- Ícone de temperatura, se a placa ganhar sensor.
