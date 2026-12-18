# Guition Essential

Painel de parede para o Home Assistant feito em **ESPHome + LVGL**, para a placa **Guition ESP32-4848S040C_I**: ESP32-S3, tela de 4" 480×480 ST7701S e touch capacitivo GT911.

O YAML do ESPHome é gerado por um script Python (`gerar_painel.py`). As entidades ficam em listas no começo do script, e o gerador monta páginas, cards, lambdas e ícones.

## Telas

- **Luzes:** grade 4×3 de cards com arco de brilho, ícone, status, nome e cômodo, mais um card "Apagar todas".
  - Toque simples abre os detalhes; toque duplo liga ou desliga. Luz sem brilho liga e desliga com um toque.
  - **Detalhes da luz:** roda de cores (só nas luzes com cor), barra de brilho e 6 temperaturas de cor prontas.
- **Dispositivos:** media players, ar-condicionado e persiana.
  - **Mídia:** título e artista, controles (habilitados conforme o aparelho), volume e a capa do álbum de fundo.
  - **Ar-condicionado:** temperatura, modos, ventilação e oscilação.
  - **Persiana:** abrir, parar e fechar, barra de posição e posições prontas (0/25/50/75/100%).
- **Resumo:** relógio, data e cards de status (luzes, janela, persiana, armário, ar e mídia). Ficam destacados quando estão ativos ou em alerta, e um toque age neles: apaga as luzes, fecha a persiana, desliga o ar ou desliga a mídia.
- **Configurações:** brilho da tela e tempo para apagar.

**Navegação:**
- Deslize para os lados troca entre Luzes e Dispositivos, em loop.
- Deslize para baixo abre o Resumo; para cima, volta.

**No Home Assistant:** o painel expõe as entidades "Tempo para apagar a tela" (0 = nunca), "Brilho da tela" e "Reiniciar painel".

## Como usar

1. Edite as listas no começo do `gerar_painel.py`: `LUZES`, `SO_DESLIGAR`, `MEDIA`, `AR`, `PERSIANA`, `INFO_*` e assim por diante.
2. Gere o YAML:
   ```bash
   python3 gerar_painel.py
   ```
3. No ESPHome, adicione ao `secrets.yaml` as chaves listadas em `secrets.example.yaml` (incluindo `ha_url`).
4. Compile e instale o `painel-quarto-principal.yaml`.
5. No Home Assistant, em **Configurações → Dispositivos e serviços → ESPHome → (o painel) → Configurar**, ative **"Allow the device to perform Home Assistant actions"**. Sem isso, os botões não acionam nada.

## Detalhes técnicos

- Versões:
  - ESPHome **2026.11.3** (ESP-IDF 5.5, LVGL 9).
  - O CI valida e compila com essa versão a cada push.
- Tela:
  - `mipi_rgb`, modelo `GUITION-4848S040`.
  - `rotation: 90`, com o cabo para baixo.
  - Touch calibrado de 0 a 479, com `mirror_x` e `mirror_y`.
- Desempenho:
  - CPU a 240 MHz e `compiler_optimization: PERF`. A compilação precisa de uns 3–4 GB de RAM livres; com menos, use `SIZE`.
  - `flash_chip: boya`.
- Ícones: Material Design Icons; os códigos estão nas substitutions `ic_*`.

## Licença

MIT
