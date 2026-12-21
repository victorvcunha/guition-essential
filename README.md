# Guition Essential

Painel de parede para o Home Assistant feito em **ESPHome + LVGL**, para a placa **Guition ESP32-4848S040C_I**: ESP32-S3, tela de 4" 480×480 ST7701S e touch capacitivo GT911.

Instale a **integração Guition Essential pelo Marketplace** do Home Assistant. Ela traz um **blueprint**, que funciona como formulário: ao salvar a automação, a integração gera a interface do painel e cria o dispositivo no **ESPHome Device Builder**, onde ele é instalado com um clique. O firmware junta essa interface a um **pacote remoto** com o hardware, a rede e as fontes, baixado deste repositório. Quando a integração é atualizada pelo Marketplace, o blueprint, o gerador e a versão do pacote remoto mudam juntos.

## Começar

- [Instalação](docs/instalacao.md): do zero até o painel funcionando, e como atualizar.

Resumo: no **Marketplace**, adicione `https://github.com/victorvcunha/guition-essential` como repositório personalizado (tipo Integração), baixe o Guition Essential, reinicie e adicione a integração. Crie uma automação a partir do blueprint **Guition Essential**, salve, e instale o painel pelo Device Builder (pelo cabo USB-C na primeira vez).
- [Plano do blueprint](docs/plano-blueprint.md): decisões, etapas e o que ainda falta.

## Telas

- **Páginas de botões:** até 4 páginas de 4×3 (as vazias ficam fora da navegação). Qualquer entidade e qualquer ícone MDI.
  - **Luzes:** arco de brilho, ícone, estado, nome e área. Nos detalhes, roda de cores (só nas luzes com cor), barra de brilho e 6 temperaturas de cor prontas.
  - **Mídia:** título e artista, controles (habilitados conforme o aparelho), volume e a capa do álbum de fundo.
  - **Ar-condicionado:** temperatura, modos, ventilação e oscilação.
  - **Persiana:** abrir, parar e fechar, barra de posição e posições prontas (0/25/50/75/100%).
  - **Outros domínios** (interruptor, ventilador, cena, script, botão, fechadura, aspirador, sensores...): mostram o estado em português e, quando dá, alternam com um toque.
  - **Comportamento do toque:** o toque simples abre os detalhes ou alterna; o toque duplo faz o oposto. Um botão com **ação personalizada** avisa o HA quando é tocado (evento `esphome.guition_essential`), e a automação do blueprint executa a ação.
- **Resumo:** relógio, data e uma grade 3×3 com 9 cards livres. Cada card mostra o estado em português (porta "Aberta" em âmbar, persiana "Aberta 40%", ar "Frio  23°", sensor com a unidade). Uma entidade `weather` mostra a condição com o ícone do tempo e a temperatura. O toque alterna o que pode ser alternado ou executa a ação personalizada do card.
- **Protetor de tela:** depois do "Timeout Sleep", relógio grande, data, temperatura (se houver um sensor no blueprint) e até 4 linhas de sensores. O bloco muda de lugar a cada minuto, para não marcar a tela. Um toque acorda o painel na página de "Wake-up page". Os sensores de acordar (presença, movimento, porta) acordam o painel e não o deixam esmaecer nem dormir enquanto estiverem ligados.
- **Configurações:** brilho da tela e tempo para dormir ("Display Brightness" e "Timeout Sleep").

**Navegação:** deslize para os lados troca as páginas de botões, em loop. Deslize para baixo abre o Resumo; para cima, volta.

**Tempos sem toque** (como no NSPanel Essential; 0 = nunca):

- **Timeout Page:** volta à página principal (a primeira página de botões).
- **Timeout Dimming:** esmaece a tela para o brilho "Dimdown". Um toque volta ao brilho normal.
- **Timeout Sleep:** abre o protetor de tela, no brilho "Sleep" (0 = apagada).

**Limites que ainda existem:** no máximo um ar-condicionado e uma persiana, e pelo menos uma luz. O gerador recusa uma configuração fora disso com uma mensagem clara.

## Entidades no Home Assistant

Os nomes são os mesmos do NSPanel Essential, para que as entidades dos dois painéis sigam o mesmo padrão.

| Entidade | Tipo | O que faz |
| :- | :- | :- |
| Display Brightness | number (config) | Brilho da tela em uso (1–100%) |
| Display Brightness Dimdown | number (config) | Brilho da tela esmaecida (1–100%) |
| Display Brightness Sleep | number (config) | Brilho do protetor de tela (0–100%; 0 = apagada) |
| Timeout Page | number (config) | Segundos sem toque até voltar à página principal |
| Timeout Dimming | number (config) | Segundos sem toque até esmaecer |
| Timeout Sleep | number (config) | Segundos sem toque até abrir o protetor de tela |
| Wake-up page | select (config) | Página ao acordar: `buttonpage01` a `buttonpage04` (as que existem) ou `resumo` |
| Current Page | sensor | Página aberta: `buttonpage01` a `buttonpage04`, `resumo`, `luz`, `midia`, `ar`, `persiana`, `configuracoes`, ou `screensaver` |
| Detailed Entity | sensor | `entity_id` aberto nos detalhes (vazio fora deles) |
| Device Name | sensor (diagnóstico) | Nome do painel no formato das ações `esphome.*` |
| Version - Firmware | sensor (diagnóstico) | Versão do firmware (`VERSAO` no gerador) |
| Restart | button | Reinicia o painel |
| Factory reset | button (desativado por padrão) | Apaga as configurações salvas |

Do NSPanel ficaram de fora só as entidades de hardware que a placa não tem (relés, botões físicos, sensor de temperatura) e as do Nextion e do blueprint (TFT, "Version - TFT" e "Version - Blueprint").

## Arquivos

| Arquivo | O que é |
| :- | :- |
| `custom_components/guition_essential/` | **A integração**, que o Marketplace instala: a ação `guition_essential.gerar`, o gerador (`gerar_painel.py`), os ícones (`mdi_icones.json`) e o blueprint |
| `esphome/guition_essential.yaml` | **Pacote base** (remoto): hardware, rede, fontes e as entidades fixas. O mesmo para todos os painéis. Gerado |
| `painel-quarto-principal.yaml` | **Interface** do painel de exemplo: páginas, sensores e scripts das entidades. Gerado |
| `exemplos/dispositivo.yaml` | Modelo do arquivo do dispositivo (a integração cria um igual) |
| `dispositivo-local.yaml` | O mesmo, com o pacote base local: é o que o CI valida e compila |
| `gerar_painel.py` | Atalho para o gerador da integração, para usar no repositório |
| `gerar_blueprint.py` | Gera o blueprint, dentro da integração |
| `config/quarto-principal.json` | A configuração do painel de exemplo, no formato que o blueprint manda |
| `hacs.json` | Dados do repositório para o Marketplace |

## Sem o Home Assistant

1. Edite `config/quarto-principal.json` (mesmo formato que o blueprint manda; qualquer ícone de `custom_components/guition_essential/mdi_icones.json`).
2. Gere com `python3 gerar_painel.py` (ou `--config outro.json --saida outro.yaml`).
3. Copie `secrets.example.yaml` para `secrets.yaml`, preencha, e compile e instale o `dispositivo-local.yaml` com o ESPHome.

## Mudando o código

- O gerador fica em `custom_components/guition_essential/gerar_painel.py` (o `gerar_painel.py` da raiz é um atalho). Ele gera a interface e o pacote base; `gerar_blueprint.py` gera o blueprint. Nenhum arquivo gerado é editado à mão, e o CI confere se batem com os geradores.
- O gerador roda dentro do HA, como subprocesso da integração, então só usa a biblioteca padrão do Python. O que mexe em arquivos na integração fica em `arquivos.py`, sem nada do HA, para poder ser testado fora dele.
- O que não depende das entidades vai para o pacote base: o gerador separa as duas partes (`SECOES_BASE`), e o pacote tem de sair igual para qualquer configuração.
- **Versão:** `VERSAO` no gerador e `version` no `manifest.json` da integração, sempre iguais (o CI confere). Ao compilar, a interface confere se o pacote base é da mesma versão. Uma versão nova pede uma tag `vAAAA.MM.N` e uma release no GitHub: a tag é o `ref:` do pacote remoto, e o Marketplace oferece as releases como atualizações.

## Detalhes técnicos

- ESPHome **2026.11.3** (ESP-IDF 5.5, LVGL 9). O CI valida e compila com essa versão a cada push.
- Tela: `mipi_rgb`, modelo `GUITION-4848S040`, `rotation: 90` (cabo para baixo); touch calibrado de 0 a 479, com `mirror_x` e `mirror_y`.
- Desempenho: CPU a 240 MHz e `compiler_optimization: PERF`. A compilação precisa de uns 3–4 GB de RAM livres; com menos, use `SIZE`. `flash_chip: boya`.
- Ícones: Material Design Icons; os fixos estão nas substituições `ic_*` do pacote base, e os da configuração nas `icm_*` da interface.

## Licença

MIT
