# Guition Essential

[English](README.md) · **Português**

Painel de parede para o Home Assistant feito em **ESPHome + LVGL**, para a placa **Guition ESP32-4848S040C_I**: ESP32-S3, tela de 4" 480×480 ST7701S e touch capacitivo GT911.

Instale a **integração Guition Essential pelo Marketplace** do Home Assistant. Ela traz um **blueprint**, que funciona como formulário: ao salvar a automação, a integração gera a interface do painel e cria o dispositivo no **ESPHome Device Builder**, onde ele é instalado com um clique. O firmware junta essa interface a um **pacote remoto** com o hardware, a rede e as fontes, baixado deste repositório. Quando a integração é atualizada pelo Marketplace, o blueprint, o gerador e a versão do pacote remoto mudam juntos.

## Começar

Resumo: no **Marketplace**, adicione `https://github.com/victorvcunha/guition-essential` como repositório personalizado (tipo Integração), baixe o Guition Essential, reinicie e adicione a integração. Crie uma automação a partir do blueprint **Guition Essential**, salve, e instale o painel pelo Device Builder (pelo cabo USB-C na primeira vez).

- [Instalação](docs/instalacao.md): do zero até o painel funcionando, e como atualizar.
- [Plano do blueprint](docs/plano-blueprint.md): decisões, etapas e o que ainda falta.

## Telas

| | | |
| :-: | :-: | :-: |
| <img src="docs/telas/botoes.png" width="240" alt="Página de botões"><br>Página de botões | <img src="docs/telas/resumo.png" width="240" alt="Resumo"><br>Resumo | <img src="docs/telas/previsao.png" width="240" alt="Previsão do tempo"><br>Previsão do tempo |
| <img src="docs/telas/luz.png" width="240" alt="Luz"><br>Luz | <img src="docs/telas/midia.png" width="240" alt="Reprodutor de mídia"><br>Reprodutor de mídia | <img src="docs/telas/ar.png" width="240" alt="Ar-condicionado"><br>Ar-condicionado |
| <img src="docs/telas/persiana.png" width="240" alt="Persiana"><br>Persiana | <img src="docs/telas/ventilador.png" width="240" alt="Ventilador"><br>Ventilador | <img src="docs/telas/aspirador.png" width="240" alt="Aspirador"><br>Aspirador |
| <img src="docs/telas/aquecedor.png" width="240" alt="Aquecedor de água"><br>Aquecedor de água | <img src="docs/telas/interruptor.png" width="240" alt="Interruptor"><br>Interruptor | <img src="docs/telas/protetor.png" width="240" alt="Protetor de tela"><br>Protetor de tela |

As imagens são simulações das telas, feitas a partir do layout e das cores do painel. Os ícones e algumas medidas podem diferir um pouco do aparelho.

- **Páginas de botões:** até 4 páginas de 4×3 (as vazias ficam fora da navegação), com pontinhos no rodapé mostrando a página aberta. Uma linha com menos botões se divide entre eles: um ocupa a linha toda, dois ficam com metade cada. Qualquer entidade e qualquer ícone MDI. O **destaque** de cada botão é configurável como nos cards do Resumo (automático, em uso, em uso na cor de alerta, ou nunca). Sem nome no blueprint, o botão usa o nome da entidade sem o nome da área, que já aparece embaixo ("Luz Principal da Suíte Principal" vira "Luz Principal").
  - **Luzes:** arco de brilho, ícone, estado, nome e área. Nos detalhes, roda de cores (só nas luzes com cor), barra de brilho, 6 temperaturas de cor prontas e o botão de efeitos (nas luzes que têm).
  - **Mídia:** título e artista, controles, volume e a capa do álbum de fundo. O que o aparelho não suporta fica apagado.
  - **Ar-condicionado:** temperatura e modos na largura toda; Ventilação e Oscilação em dois cards com o modo atual, que abrem a lista de escolha. Aceita vários aparelhos; nas Configurações Avançadas do blueprint dá para escolher os modos mostrados em cada um.
  - **Persiana:** abrir, parar e fechar, barra de posição e posições prontas (0/25/50/75/100%).
  - **Ventilador:** ligar, oscilação, modo (lista com os modos do aparelho), barra de velocidade e velocidades prontas.
  - **Aspirador:** estado, bateria, iniciar/pausar, parar e voltar para a base.
  - **Aquecedor de água:** temperatura alvo, modos e ligar/desligar.
  - **Interruptor, botão, cena e script:** um card grande que alterna ou aciona com um toque.
  - **Outros domínios** (fechadura, sensores...): mostram o estado no idioma do painel e, quando dá, alternam com um toque.
  - **Comportamento do toque:** o toque simples abre os detalhes ou alterna; o toque duplo faz o oposto. Um botão com **ação personalizada** avisa o HA quando é tocado (evento `esphome.guition_essential`), e a automação do blueprint executa a ação.
- **Resumo:** relógio, data e uma grade 3×3 com 9 cards livres (uma linha com menos cards se divide entre eles). Cada card mostra o estado no idioma do painel (porta "Aberta" em âmbar, persiana "Aberta 40%", ar "Resfriar  23°", sensor com a unidade), e o **destaque** de cada um é configurável (automático, em uso, alerta ou nunca). Uma entidade `weather` mostra a condição com o ícone do tempo e a temperatura. O toque abre os detalhes da entidade (opção por card), executa a ação personalizada ou alterna.
- **Previsão do tempo:** aberta pelo card do tempo no Resumo, mostra 5 dias (deslize para os lados para trocar o dia): condição, máxima e mínima, chance e volume de chuva e vento. A automação do blueprint busca a previsão quando o painel pede (ao ligar, a cada 30 minutos e ao abrir a página).
- **Protetor de tela:** depois do "Timeout Sleep", relógio grande, data, temperatura (se houver um sensor no blueprint) e até 4 linhas de sensores. O bloco muda de lugar a cada minuto, para não marcar a tela. Um toque acorda o painel na página de "Wake-up page". Os sensores de acordar (presença, movimento, porta) acordam o painel e não o deixam esmaecer nem dormir enquanto estiverem ligados.
- **Configurações:** brilho da tela e tempo para dormir ("Display Brightness" e "Timeout Sleep").
- **Idioma:** português ou inglês, nas Configurações Avançadas do blueprint (por padrão, o idioma do Home Assistant). Mudam os textos da tela, os números (vírgula ou ponto), a data e o relógio: 24 h em português, 12 h com AM/PM em inglês. O blueprint e as notificações da integração seguem o idioma do Home Assistant.

**Navegação:** deslize para os lados troca as páginas de botões, em loop. Deslize para baixo abre o Resumo; para cima, volta. No Resumo, deslizar para os lados leva à página principal, escolhida no blueprint.

**Tempos sem toque** (como no NSPanel Essential; 0 = nunca):

- **Timeout Page:** volta à página principal (escolhida no blueprint; por padrão, a primeira página de botões).
- **Timeout Dimming:** esmaece a tela para o brilho "Dimdown". Um toque volta ao brilho normal.
- **Timeout Sleep:** abre o protetor de tela, no brilho "Sleep" (0 = apagada).

**Limites que ainda existem:** no máximo uma persiana, e pelo menos uma luz. O gerador recusa uma configuração fora disso com uma mensagem clara.

## Entidades no Home Assistant

Os nomes são os mesmos do NSPanel Essential (em inglês, nos dois idiomas), para que as entidades dos dois painéis sigam o mesmo padrão. "Current Page" e "Detailed Entity" só são publicadas quando o valor muda.

| Entidade | Tipo | O que faz |
| :- | :- | :- |
| Display Brightness | number (config) | Brilho da tela em uso (1–100%) |
| Display Brightness Dimdown | number (config) | Brilho da tela esmaecida (1–100%) |
| Display Brightness Sleep | number (config) | Brilho do protetor de tela (0–100%; 0 = apagada) |
| Timeout Page | number (config) | Segundos sem toque até voltar à página principal |
| Timeout Dimming | number (config) | Segundos sem toque até esmaecer |
| Timeout Sleep | number (config) | Segundos sem toque até abrir o protetor de tela |
| Wake-up page | select (config) | Página ao acordar: `buttonpage01` a `buttonpage04` (as que existem) ou `resumo` |
| Current Page | sensor | Página aberta: `buttonpage01` a `buttonpage04`, `resumo`, `previsao`, `luz`, `midia`, `ar`, `persiana`, `ventilador`, `aspirador`, `aquecedor`, `interruptor`, `configuracoes`, ou `screensaver` |
| Detailed Entity | sensor | `entity_id` aberto nos detalhes (vazio fora deles) |
| Device Name | sensor (diagnóstico) | Nome do painel no formato das ações `esphome.*` |
| Version - Firmware | sensor (diagnóstico) | Versão do firmware (`VERSAO` no gerador) |
| Restart | button | Reinicia o painel |
| Factory reset | button (desativado por padrão) | Apaga as configurações salvas |

Os valores de página de "Current Page" e "Wake-up page" são os mesmos nos dois idiomas, então as automações continuam funcionando se o idioma mudar. Do NSPanel ficaram de fora só as entidades de hardware que a placa não tem (relés, botões físicos, sensor de temperatura) e as do Nextion e do blueprint (TFT, "Version - TFT" e "Version - Blueprint").

## Arquivos

| Arquivo | O que é |
| :- | :- |
| `custom_components/guition_essential/` | **A integração**, que o Marketplace instala: a ação `guition_essential.gerar`, o gerador (`gerar_painel.py`), os textos da tela em português e inglês (`textos.json`), os ícones (`mdi_icones.json`) e o blueprint nos dois idiomas |
| `esphome/guition_essential.yaml` | **Pacote base** (remoto): hardware, rede, fontes e as entidades fixas. O mesmo para todos os painéis. Gerado |
| `painel-quarto-principal.yaml` | **Interface** do painel de exemplo: páginas, sensores e scripts das entidades. Gerado |
| `exemplos/dispositivo.yaml` | Modelo do arquivo do dispositivo (a integração cria um igual) |
| `dispositivo-local.yaml` | O mesmo, com o pacote base local: é o que o CI valida e compila |
| `gerar_painel.py` | Atalho para o gerador da integração, para usar no repositório |
| `gerar_blueprint.py` | Gera o blueprint (em português e em inglês), dentro da integração |
| `config/quarto-principal.json` | A configuração do painel de exemplo, no formato que o blueprint manda |
| `hacs.json` | Dados do repositório para o Marketplace |

## Sem o Home Assistant

1. Edite `config/quarto-principal.json` (mesmo formato que o blueprint manda; qualquer ícone de `custom_components/guition_essential/mdi_icones.json`; `"idioma": "en"` para inglês).
2. Gere com `python3 gerar_painel.py` (ou `--config outro.json --saida outro.yaml`).
3. Copie `secrets.example.yaml` para `secrets.yaml`, preencha, e compile e instale o `dispositivo-local.yaml` com o ESPHome.

## Mudando o código

- O gerador fica em `custom_components/guition_essential/gerar_painel.py` (o `gerar_painel.py` da raiz é um atalho). Ele gera a interface e o pacote base; `gerar_blueprint.py` gera o blueprint em português e em inglês. Nenhum arquivo gerado é editado à mão, e o CI confere se batem com os geradores.
- **Idiomas:** os textos da tela ficam em `textos.json` (`pt` e `en`, com as mesmas chaves); o gerador não tem texto visível escrito no código. Os textos do blueprint ficam lado a lado no `gerar_blueprint.py`. O CI também gera e compila um painel em inglês.
- O gerador roda dentro do HA, como subprocesso da integração, então só usa a biblioteca padrão do Python. O que mexe em arquivos na integração fica em `arquivos.py`, sem nada do HA, para poder ser testado fora dele.
- O que não depende das entidades vai para o pacote base: o gerador separa as duas partes (`SECOES_BASE`), e o pacote tem de sair igual para qualquer configuração.
- **Versão:** `VERSAO` no gerador e `version` no `manifest.json` da integração, sempre iguais (o CI confere). O nome do blueprint também a mostra ("Guition Essential (v2026.12.8)"), e a integração instala o blueprint em `blueprints/automation/victorvcunha/guition_essential_blueprint.yaml`, o mesmo padrão do NSPanel Essential. Ao compilar, a interface confere se o pacote base é da mesma versão. Uma versão nova pede uma tag `vAAAA.MM.N` e uma release no GitHub: a tag é o `ref:` do pacote remoto, e o Marketplace oferece as releases como atualizações.

## Detalhes técnicos

- ESPHome **2026.12.2** ou mais novo (o mínimo é 2026.12.0; ESP-IDF 6.1, LVGL 9). O CI valida e compila com essa versão a cada push.
- Tela: `mipi_rgb`, modelo `GUITION-4848S040`, `rotation: 90` (cabo para baixo); touch calibrado de 0 a 479, com `mirror_x` e `mirror_y`.
- Desempenho: CPU a 240 MHz e `compiler_optimization: PERF`. A compilação precisa de uns 3–4 GB de RAM livres; com menos, use `SIZE`. `flash_chip: boya`.
- Visual: fundo preto (`#000000`) e fontes Roboto de 17 a 28 px no texto (o nome e a área do botão ficam em 17 e 15), além dos números grandes.
- Ícones: Material Design Icons; os fixos estão nas substituições `ic_*` do pacote base, e os da configuração nas `icm_*` da interface.

## Licença

MIT
