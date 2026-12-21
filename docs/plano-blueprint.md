# Plano: blueprint próprio do Guition Essential

Objetivo: definir as entidades do painel no Home Assistant por um blueprint, sem mexer no código, como no NSPanel Essential.
Os dois projetos ficam **separados**: o Guition tem um blueprint e um firmware próprios, com grades pensadas para a tela
quadrada (480×480). Quando um mecanismo do NSPanel já resolve um problema, ele é **copiado e adaptado**, sem dependência entre os
repositórios.

**Layout:**

| Página | Grade | Itens |
| :- | :-: | :- |
| Botões 1 a 4 | 4×3 (4 colunas, 3 linhas, como hoje) | 12 botões por página, 48 no total |
| Resumo | 3×3 | 9 cards |
| Protetor de tela | — | Inspirado no do NSPanel |
| Detalhes e configurações | — | As páginas de hoje, adaptadas |

**Seções do blueprint:** dispositivo, páginas de botões 1 a 4, Resumo, protetor de tela e Configurações Avançadas.

---

## 0. Decisão: formulário que gera o código

**Decidido em 20/12/2026: formulário + gerador. Em 21/12/2026: o formulário é um blueprint, e o YAML é instalado pelo
ESPHome Device Builder do HA.** As seções 1 a 7 descrevem a arquitetura de assinaturas, que foi descartada (o componente e a
prova da etapa 0 foram apagados); os campos (seção 3) e o layout (seção 2) continuam valendo.

**Como funciona:** o blueprint (`blueprints/guition_essential.yaml`, gerado pelo `gerar_blueprint.py`) é o formulário. Ao salvar
a automação, ele monta a configuração em JSON, com os atributos que o gerador precisa (modos de cor, faixa de temperatura,
recursos dos media players, modos do ar), e chama o `shell_command.guition_essential_gerar`, que roda o `gerar_painel.py` dentro
do HA e grava o YAML em `/config/esphome`. O gerador só grava quando o YAML muda; nesse caso, ou num erro, o blueprint cria uma
notificação. A instalação é pelo "Install" do Device Builder.

**Etapas:**

| Etapa | O que | Estado |
| :- | :- | :- |
| 1 | Gerador lê a configuração (JSON ou base64); blueprint com páginas, Resumo e avançadas; layout de hoje | Feita em 21/12/2026 |
| 2 | Páginas de botões genéricas: 4 páginas 4×3, qualquer domínio, qualquer ícone MDI, toque (Alternar/Abrir detalhes) e ação personalizada | Feita em 21/12/2026 (falta: mais de um ar ou persiana) |
| 3 | Resumo 3×3 com 9 cards livres e os ícones do tempo | Feita em 21/12/2026; mídia, ar e persiana passaram a ser opcionais |
| 4 | Protetor de tela com temperatura opcional | Feita em 21/12/2026 |
| 5 | Configurações Avançadas restantes (cores, indisponíveis, data e hora) | |

**Pacote remoto (21/12/2026):** o YAML saiu em duas partes. O pacote base (`esphome/guition_essential.yaml`: hardware,
rede, fontes e entidades fixas) é o mesmo para todos os painéis e vem do GitHub por `packages:` com `ref:` numa tag. A
interface (páginas, sensores e scripts) é gerada pelo blueprint para cada painel e entra como pacote local. O arquivo do
dispositivo só tem as substituições (nome, chaves, Wi-Fi, endereço do HA) e os dois pacotes, e o gerador não toca mais
nele. Um `static_assert` na interface confere se o pacote base é da mesma versão. Instalação e atualização: `docs/instalacao.md`.

**Integração (21/12/2026, versão 2026.12.2):** o `shell_command`, a cópia do gerador e a importação do blueprint saíram. A
integração `guition_essential`, instalada pelo Marketplace, traz o gerador e o blueprint, oferece a ação `guition_essential.gerar`
(que o blueprint chama) e, na primeira vez, cria o arquivo do dispositivo no Device Builder com uma chave da API nova e o
endereço do HA. Ao iniciar depois de uma atualização, ela instala o blueprint novo, troca o `ref:` dos arquivos marcados e
recarrega as automações, o que gera os painéis de novo. O blueprint agora filtra o evento dos botões pelo nome do painel.

**Etapa 1, conferências feitas:** com `config/quarto-principal.json`, o YAML gerado é idêntico, byte a byte, ao das listas fixas
de antes. O template do blueprint foi renderizado no HA com os campos do painel de hoje, e a configuração resultante gera um YAML
válido no `esphome config` (muda só os IDs, derivados da posição, e o que veio do HA quando o campo ficou vazio). Falta testar no
HA de verdade: o gatilho `automation_reloaded`, o `shell_command` e a instalação pelo Device Builder.

**Etapa 2:** os botões guardam a posição configurada (página e célula da grade). Cada botão tem um tipo: luz (detalhes de
hoje), dispositivo (mídia, ar ou persiana, detalhes de hoje) ou simples (os outros domínios: mostra o estado e alterna quando o
domínio permite). O toque simples e o duplo saem de "Comportamento do toque"; a ação personalizada dispara o evento
`esphome.guition_essential` (`tipo: botao`, `botao: p1_b12`, `entidade`, `painel`), e a automação do blueprint executa a ação
do botão. O "Apagar todas" deixou de ser um card fixo: no exemplo, é o sensor de luzes ligadas com uma ação personalizada.
Os ícones vêm de `mdi_icones.json`; os que o YAML ainda não tinha viram substituições `icm_*` e entram na fonte `mdi_30`.

**Etapa 3:** o Resumo tem 9 cards livres (entidade, nome, ícone e ação personalizada no blueprint). O texto do estado sai de um
trecho C++ compartilhado com os botões simples (`cpp_estado()` no gerador), que também marca alerta (âmbar) para porta ou janela
aberta, fechadura destrancada, alarme disparado. Weather, clima, persiana e luz ganham um atributo numérico no card
(temperatura, posição, brilho). Os 15 ícones do tempo só entram na fonte quando há um card de tempo. O "Apagar todas" do Resumo
virou ação personalizada, como o da página 1, e o campo "apagar também" saiu. Mídia, ar e persiana ficaram opcionais: o
código que depende de cada um vai entre marcas `@@MEDIA<`/`@@MEDIA>` (e `AR`, `PE`, `DISP`) e sai do YAML quando a entidade
não existe.

**Etapa 4:** dormir deixou de congelar a tela (`lvgl.pause`): abre a página `pagina_protetor` e marca `dormindo`, que substitui
o `is_paused` nos tempos, no brilho e na entidade "Current Page" (que mostra "screensaver"). O bloco (relógio em Roboto 300
de 120 px, só com os dígitos, data, temperatura e linhas) tem altura calculada pelo gerador; as linhas vazias não entram, e
as de baixo sobem. A cada minuto, o `atualizar_relogio` muda o bloco de lugar entre 6 posições, descendo e voltando. O texto
das linhas sai do mesmo `cpp_estado()` dos botões e do Resumo. Os sensores de acordar chamam `acordar_sensor` ao ligar; os
tempos de esmaecer e dormir são bloqueados enquanto algum está ligado, e o `lv_display_trigger_activity` volta a contá-los
quando o último desliga. A suíte não tem sensor de temperatura nem de presença, então o exemplo fica sem os dois; uma
configuração de teste com eles foi validada e compilada.

### Comparação que levou à decisão

| | Blueprint (este plano) | Formulário + gerador |
| :- | :- | :- |
| Trocar uma entidade | Na hora, pela tela do blueprint no HA; o painel grava o vínculo e reinicia sozinho | Editar o formulário, gerar, compilar (alguns minutos) e mandar por OTA |
| Firmware | Componente de assinaturas, NVS, envio com marcador de fim, reinício quando um vínculo muda | Igual ao de hoje: sensores `homeassistant` com o `entity_id` fixo |
| Limite de entidades | 128 vínculos (dá para subir; a NVS tem folga) | Só a memória da placa |
| Ícones | Um por tipo de entidade (fonte fixa no firmware) | Qualquer ícone MDI: o gerador põe na fonte só os usados |
| Nomes, áreas e textos | Chegam do HA a cada conexão | Ficam no firmware; mudar exige compilar |
| Páginas de detalhe | Retrato da entidade enviado pelo blueprint | As de hoje, sem mudança |
| Configurações Avançadas | Ações do blueprint para o painel | Opções do gerador (cores, toque, protetor de tela) |
| Dependências | Blueprint no HA e a opção "Allow the device to perform Home Assistant actions" | Python e ESPHome na máquina que compila (ou o add-on do ESPHome no HA) |
| Risco | Mais código novo no firmware (NVS, reinícios, envios sobrepostos) | Pouco código novo; o risco é a compilação no Windows |
| Trabalho estimado | Etapas 0 a 7 da seção 5 | Formulário + gerador com as grades novas (Resumo, protetor de tela) |

**Formas de fazer o formulário:**

- **Arquivo de configuração** (`painel.yaml` com as entidades, nomes e opções): o mais simples; o gerador lê e valida.
- **Página local** (HTML servido pelo próprio script): mais parecida com o blueprint, com listas de entidades lidas do HA.
- **Add-on ou integração no HA:** o mais próximo do blueprint, mas é um projeto à parte.

**Estado da etapa 0 quando a análise começou:** a conta da NVS está feita (seção 5) e o componente
`components/guition_essential` (assinaturas.h/.cpp, adaptado do NSPanel) e a configuração de prova `prova/prova-assinaturas.yaml`
estão escritos, mas **não foram validados nem compilados**. Se a escolha for o formulário, esses arquivos podem ser descartados.

## 1. Como o painel recebe as entidades

O ponto central é que, hoje, cada entidade é um sensor `homeassistant` com o `entity_id` fixo na compilação. Com o blueprint, o
painel precisa descobrir as entidades depois de instalado. São três peças:

### Assinaturas (estados)

O blueprint manda ao painel os **vínculos**: qual entidade alimenta qual componente. O painel guarda os vínculos na memória flash
(NVS), reinicia uma vez e, a partir daí, recebe os estados direto pela API nativa, sem automação rodando a cada mudança.

- É o mecanismo do NSPanel (`components/nspanel_essential/api_subscriptions.cpp` e `docs/api_subscribe.md`), testado lá. A ideia
  é **copiá-lo** para um componente do Guition (`components/guition_essential`), trocando a escrita no Nextion pela escrita nos
  objetos LVGL.
- O reinício é necessário porque o ESPHome não aceita uma assinatura nova depois da conexão. Ele só acontece quando os vínculos
  mudam; envios iguais não reiniciam.
- Vínculos por botão: o **estado** e, quando houver, o **valor** (brilho das luzes, posição das persianas, velocidade dos
  ventiladores, temperatura dos climas). No pior caso: 48 botões × 2 + 9 cards × 2 + 5 sensores do protetor (4 linhas e a
  temperatura) + sensores de acordar ≈ **123 vínculos**. O limite fica em 128, o padrão do NSPanel.

### Configurações que não são estado

O blueprint manda, uma vez por conexão, o que não muda com o estado: nomes, áreas, ações personalizadas, cores e formatos. Isso
fica na PSRAM e não causa reinício (como o `buttons_setup` do NSPanel).

### Comandos

- **Ações comuns** (ligar/desligar, brilho, posição, temperatura, mídia): o próprio painel chama o HA com `homeassistant.action`,
  como hoje. É o caminho mais rápido, e o `entity_id` vem dos vínculos.
- **Ação personalizada e entidades de automação:** o painel manda um evento ao HA (`esphome.guition_essential`) e o blueprint
  executa.

### Páginas de detalhe

**Hoje**, cada atributo que um detalhe mostra é um sensor `homeassistant` fixo, assinado o tempo todo, com o detalhe aberto ou
não. Uma luz com cor, por exemplo, tem 5 (estado, brilho, temperatura, cor e modo), e uma mídia tem 6 (estado, título, artista,
capa, recursos e volume). São 62 assinaturas no total. O que cada aparelho suporta (brilho, temperatura, cor, faixa em kelvin,
volume por barra ou por +/−) está escrito nas listas do gerador. Por isso, o detalhe abre na hora, já com tudo preenchido.

**Com o blueprint**, isso não funciona mais, por dois motivos:

- Uma assinatura nova só vale depois de um reinício, então não dá para assinar os atributos de uma entidade só quando o detalhe
  dela abre.
- Assinar de antemão todos os atributos de todos os botões daria umas 6 assinaturas por botão: cerca de 290 para 48 botões, a
  maioria nunca usada. Isso passa do limite e da memória onde os vínculos ficam guardados.

**O retrato**, como no NSPanel, resolve os dois:

1. Ao abrir um detalhe, o painel publica a entidade em "Detailed Entity" (a entidade que já existe).
2. O blueprint percebe a mudança, lê o estado e os atributos da entidade (brilho, temperatura de cor, cor, modos suportados,
   faixa em kelvin, título, artista, `entity_picture`, volume, recursos...) e chama a ação `entity_snapshot` do painel com
   tudo de uma vez.
3. O painel preenche a página com o retrato.
4. Enquanto o detalhe está aberto, cada mudança da entidade gera um retrato novo, com um intervalo mínimo ("Atualização dos
   detalhes", seção 3.5).
5. Ao fechar, "Detailed Entity" fica vazio e o blueprint para.

| | Hoje | Com o retrato |
| :- | :- | :- |
| De onde vêm os atributos | Sensores fixos, assinados sempre | Do blueprint, só da entidade aberta |
| O que o aparelho suporta | Escrito nas listas do gerador | Lido dos atributos (`supported_color_modes`, `min_color_temp_kelvin`, `supported_features`...) |
| Ao abrir | Já preenchido | Abre na hora e se preenche quando o retrato chega (uma fração de segundo) |
| Comandos (brilho, cor, volume...) | Direto do painel | Igual: direto do painel |
| Eco de um ajuste feito no painel | O painel ignora as atualizações logo depois de um ajuste (como hoje na roda de cor) | Igual |
| Se a automação do blueprint estiver desligada | — | O detalhe abre vazio. Os cards continuam funcionando, porque usam as assinaturas |

Os cards das páginas de botões não dependem do retrato: estado e valor (o arco de brilho) vêm das assinaturas e mudam na hora.

---

## 2. Layout no Guition (480×480)

Paleta do `CLAUDE.md`. Os cards usam o visual do NSPanel: fundo `#16233D` com borda `#2A3A5C` e, ligado, `#1B2D4D` com borda
ciano `#3BC9F5`.

### Páginas de botões (4×3, como hoje)

- A grade de hoje: 4 colunas por 3 linhas, com cards de cerca de **114×152**, mais os pontinhos de página no rodapé.
- Conteúdo, como nos cards de hoje: **arco de brilho**, **ícone** (o do tipo da entidade, seção 4), **estado** ("Ligado", "80%", "23 °C"), **nome** (uma linha,
  cortado com reticências) e **área** (fonte menor, `#8E9BB3`).
- O arco mostra o valor do vínculo de valor (brilho, posição, velocidade) e fica vazio quando a entidade não tem valor.
- Página sem nenhum botão é pulada. Botão vazio fica sem desenho, sem abrir buraco nos outros.
- Indisponível: segue a opção "Aparência das entidades indisponíveis" (seção 3.5).

### Resumo (3×3)

- **Cabeçalho** (cerca de 80 px): relógio grande, a data embaixo e a engrenagem à direita, que abre as configurações.
- **9 cards livres em 3×3**, de cerca de **150×125**: ícone e nome em cima, valor grande embaixo. Não há card fixo, porque a
  placa não tem sensor de temperatura.
  - Cada card tem destaque (ativo, alerta ou nunca) e um toque que abre o detalhe ou roda uma ação.
  - **Card com uma entidade `weather`:** mostra o tempo agora, com o ícone da condição (seção 4), a condição em português
    ("Nublado", "Chuva"...) e a temperatura do atributo `temperature`.
- Os cards de hoje (luzes, janela, persiana, armário, ar e mídia) viram cards configurados no blueprint, e as ações deles
  ("apagar as luzes", "fechar a persiana") viram a "Ação ao tocar".

### Protetor de tela

Inspirado no do NSPanel:

- Um **bloco** com o relógio (bem grande), a data, a temperatura (do sensor do blueprint, com o ícone de termômetro) e **até 4
  linhas de sensores**: o nome à esquerda, mais escuro, e o estado à direita, na cor do relógio.
- As linhas ocupam a largura toda. As linhas sem sensor são puladas, e as outras sobem.
- **Anti-marca:** o bloco muda de lugar a cada minuto, só na vertical, descendo e depois voltando. A tela é quadrada, então devem
  ser umas 5 ou 6 posições.
- Estados em português pelas tabelas do `melhorias_para_guition.md` (seção 7): `binary_sensor` pelo `device_class` e os estados
  comuns. Números com no máximo 1 casa decimal. Sem HA, `--`.
- Sem sensor de temperatura no blueprint, a linha da temperatura não aparece, e o resto do bloco sobe.
- Brilho de "Display Brightness Sleep". Um toque acorda na página de "Wake-up page". Os sensores de acordar acordam o painel e o
  mantêm aceso enquanto estiverem ligados.
- Diferente de hoje, a tela dormindo mostra o protetor de tela, não a grade congelada.

### Navegação

- Deslize para os lados entre as páginas de botões ativas, em loop.
- Puxar para baixo abre o Resumo, e empurrar para cima volta para a página de origem.
- Um deslize nunca aciona o botão em que o dedo começou.
- O toque simples segue a opção "Comportamento do toque" (seção 3.5), e o toque duplo faz o oposto.

### Outras páginas

- **Detalhes:** as páginas de hoje (luz com a **roda de cor**, mídia com a **capa do álbum**, ar e persiana), alimentadas pelo
  retrato em vez dos sensores fixos. Ventilador, interruptor/botão e as outras vêm depois.
- **Configurações:** a página de hoje (brilho e tempos), aberta pela engrenagem do Resumo.

---

## 3. O blueprint

As entradas seguem os nomes do NSPanel quando há equivalente, em português onde são do projeto. Cada seção fica recolhida.

### 3.1 Dispositivo

| Campo | O que é |
| :- | :- |
| Painel | O dispositivo ESPHome, filtrado pelo modelo `guition-essential` (do `esphome.project`) |

### 3.2 Páginas de botões 1 a 4

12 botões por página, com 4 campos cada:

| Campo | Padrão | O que é |
| :- | :- | :- |
| Botão N - Entidade | vazio | A entidade (luz, interruptor, persiana, ventilador, clima, mídia, cena, script, automação, botão...) |
| Botão N - Nome | vazio | Linha 1. Vazio: o nome da entidade **sem o nome da área**, como no NSPanel ("Luz Principal do Banheiro Principal" → "Luz Principal") |
| Botão N - Área | vazio | Linha 2. Vazio: a área da entidade ou do dispositivo dela |
| Botão N - Ação personalizada | vazio | Quando preenchida, o toque que alternaria roda esta ação no lugar do liga/desliga. O estado do card continua sendo o da entidade |

São 4 campos × 48 botões = 192 campos. Ficam de fora:

- **Ícone:** cada tipo de entidade tem um ícone fixo (seção 4).
- **Confirmar:** sem página de confirmação.
- **Cor do ícone por botão:** vale a cor global (seção 3.5).
- **Entidade de estado:** quem precisar pode apontar o botão para um `script` e usar a ação personalizada.

### 3.3 Resumo

| Campo | O que é |
| :- | :- |
| Card N - Entidade, Nome (N = 1 a 9) | Como nos botões; o ícone é o do tipo da entidade (ou o da condição, numa entidade `weather`) |
| Card N - Destaque | Ativo (borda ciano), Alerta (borda e valor âmbar `#FFB020`) ou Nunca |
| Card N - Tocar abre os detalhes | Sim (padrão) ou Não |
| Card N - Ação ao tocar | Ação usada quando o toque não abre os detalhes |

### 3.4 Protetor de tela

| Campo | O que é |
| :- | :- |
| Cor do relógio | Padrão `#8E9BB3` |
| Cor do fundo | Padrão `#000000` |
| Sensor de temperatura | Opcional. Sem ele, a temperatura não aparece no protetor de tela |
| Linha N - Sensor, Linha N - Nome (N = 1 a 4) | Nome vazio: o nome da entidade |
| Sensores de acordar | Presença, porta... acordam e mantêm aceso |

### 3.5 Configurações Avançadas

Das Configurações Avançadas do NSPanel, ficam as que fazem sentido aqui. Algumas opções que no NSPanel estão em outras seções
(localização, páginas de detalhe, versões) entram aqui, para o blueprint ter só as quatro seções principais.

| Campo | Do NSPanel | Padrão | O que é |
| :- | :- | :- | :- |
| Aparência das entidades indisponíveis | Unavailable entities - Button appearance | Apagada | Mostrar desligada, apagada ou escondida |
| Comportamento do toque | Buttons - Tap behavior | Alternar | Como no NSPanel: **Alternar** (o toque liga/desliga) ou **Abrir os detalhes** (o toque abre os detalhes). O **toque duplo faz o oposto**: com Alternar, abre os detalhes; com Abrir os detalhes, liga/desliga. Entidades sem detalhe (cena, script, botão) só disparam |
| Esconder valores zerados | Values - Hide when zero | Não | Não mostra "0%" e afins |
| Cor do ícone ligado | Icon fallback color ON | `#FFC94D` | Cor padrão dos ícones ligados |
| Cor do ícone desligado | Icon fallback color OFF | `#7E8BA3` | Cor padrão dos ícones desligados |
| Botão de automação | Button action for automation entities | Alternar | Alternar (liga/desliga) ou Disparar |
| Intervalo entre comandos | Command Delay | 10 ms | Pausa entre as chamadas ao painel |
| Intervalo entre comandos no início | Command Delay During Boot | 50 ms | Pausa no envio inicial, que é maior |
| Prefixo das ações | Action Prefix Override | vazio | Nome do painel nas ações `esphome.*`, quando o automático falhar |
| Formato da data | Localization - Date Format | `%A, %d %b` | Data do Resumo e do protetor de tela |
| Formato da hora | Localization - Time Format | `%H:%M` | |
| Separador decimal | Localization | `,` | |
| Atualização dos detalhes | Entity details pages | 1 s | Intervalo mínimo entre retratos enquanto um detalhe está aberto |
| Versão desatualizada | Versioning | Avisar | Avisar ou ignorar quando o firmware e o blueprint não combinam |

Ficam de fora: tudo que é de hardware que a placa não tem (botões físicos, relés, sensor de temperatura), o TFT e as barras dos
botões.

---

## 4. Firmware

### Componente `guition_essential`

O que copiar do NSPanel e adaptar:

| Do NSPanel | Para quê |
| :- | :- |
| `api_subscriptions.cpp/.h` | Vínculos, gravação na NVS, reinício e classificação do estado (ativo, inativo, transição, indisponível) |
| `icon_rules.h` | Ícone pelo domínio, classe e estado |
| `base.cpp` (`fire_ha_event`) | Eventos ao HA |
| `versioning.cpp` | Versão do blueprint e conferência |
| `page_light`, `page_cover`, `page_media_player`, `page_climate` (a lógica) | Ler os retratos das páginas de detalhe |
| `text.cpp` | Estados em português e formatação de números |

A escrita na tela é nova: uma tabela `(página, componente) → objeto LVGL`, gerada pelo `gerar_painel.py`.

### Ações registradas no HA

| Ação | O que faz |
| :- | :- |
| `subscribe`, `subscribe_end` | Os vínculos, com o marcador de fim |
| `buttons_setup` | Nome, área e se há ação personalizada, para os 12 botões de uma página |
| `summary_setup` | Nome, destaque e toque dos cards do Resumo |
| `screensaver_setup` | Nomes das linhas e cores |
| `settings` | As Configurações Avançadas que o painel usa |
| `entity_snapshot` | O retrato de uma entidade para o detalhe aberto |

### Ícones

Um ícone fixo por tipo de entidade, sem escolha no blueprint. A fonte tem só esses ícones e os dos controles de hoje, como agora.
O estado aparece pela cor (âmbar ligado, cinza desligado), não por um ícone diferente.

| Tipo | Ícone MDI |
| :- | :- |
| `light` | lightbulb |
| `switch`, `input_boolean` | toggle-switch-variant |
| `fan` | fan |
| `cover` | window-shutter |
| `climate` | air-conditioner |
| `media_player` | speaker (`device_class: tv`: television) |
| `scene` | palette |
| `script` | script-text |
| `automation` | robot |
| `button`, `input_button` | gesture-tap-button |
| `lock` | lock |
| `vacuum` | robot-vacuum |
| `humidifier` | air-humidifier |
| `water_heater` | water-boiler |
| `alarm_control_panel` | shield-home |
| `binary_sensor` | pela classe: door, window-closed-variant, motion-sensor; as outras: checkbox-blank-circle-outline |
| `sensor` | pela classe: thermometer, water-percent, flash; as outras: gauge |
| `weather` | pela condição (tabela abaixo) |
| outros | help-circle-outline |

`sensor` e `binary_sensor` usam a classe do dispositivo porque, sem ela, todos teriam o mesmo ícone. Eles aparecem nos cards do
Resumo. Os códigos de cada ícone são conferidos no `materialdesignicons.css` na hora de implementar.

As luzes deixam de ter ícones diferentes (teto, lâmpada, abajur, fita): todas passam a usar a mesma lâmpada.

**Tempo (`weather`):** a exceção à regra de um ícone por tipo. A condição vira ícone e texto, como no NSPanel:

| Condição | Ícone MDI | Texto |
| :- | :- | :- |
| `clear-night` | weather-night | Céu limpo |
| `cloudy` | weather-cloudy | Nublado |
| `exceptional` | alert-circle-outline | Alerta |
| `fog` | weather-fog | Neblina |
| `hail` | weather-hail | Granizo |
| `lightning` | weather-lightning | Raios |
| `lightning-rainy` | weather-lightning-rainy | Tempestade |
| `partlycloudy` | weather-partly-cloudy | Nuvens |
| `pouring` | weather-pouring | Chuva forte |
| `rainy` | weather-rainy | Chuva |
| `snowy` | weather-snowy | Neve |
| `snowy-rainy` | weather-snowy-rainy | Neve e chuva |
| `sunny` | weather-sunny | Ensolarado |
| `windy` | weather-windy | Ventania |
| `windy-variant` | weather-windy-variant | Vento |

O termômetro (thermometer) da linha de temperatura do protetor de tela já está na tabela de `sensor`.

### Gerador

O `gerar_painel.py` continua, mas deixa de ter entidades. Ele passa a gerar o layout: as 48 vagas de botões, os 9 cards, o
protetor de tela, as páginas de detalhe e a tabela de componentes. As listas `LUZES`, `MEDIA`, `AR` e `PERSIANA` saem.

### Entidades no HA

As de hoje (mesmos nomes do NSPanel), mais "Version - Blueprint".

---

## 5. Etapas

| Etapa | Entrega | Pronto quando |
| :-: | :- | :- |
| 0 | **Provas de conceito:** vínculos copiados do NSPanel com 1 card em LVGL; 128 vínculos cabendo na NVS | Um card muda sozinho quando a luz muda no HA; tamanho da NVS medido |
| 1 | Componente `guition_essential`: vínculos, `buttons_setup`, eventos, versões, "Version - Blueprint" | Ações aparecem no HA e os vínculos sobrevivem ao reinício |
| 2 | 4 páginas de botões 4×3, navegação, páginas vazias puladas, pontinhos, comportamentos do toque | 48 vagas desenhadas a partir de dados de teste |
| 3 | **Blueprint v1:** dispositivo, páginas de botões e Configurações Avançadas | Botões configurados pelo blueprint, com estado, toque, toque duplo e ação personalizada |
| 4 | Resumo 3×3 e engrenagem; seção do Resumo no blueprint | 9 cards com destaque e toque, inclusive um de tempo |
| 5 | Protetor de tela; seção no blueprint | Relógio, data, temperatura, 4 sensores, movimento, `--` sem HA, sensores de acordar |
| 6 | Detalhes pelo retrato: luz, mídia, ar e persiana; depois os outros | O detalhe abre com o estado certo e acompanha as mudanças |
| 7 | Migração do Quarto Principal | Painel igual ao de hoje, configurado só pelo blueprint; entidades antigas removidas |
| 8 | Opcional: previsão do tempo, aberta pelo card de tempo | — |

---

### Medição da NVS (etapa 0)

A NVS desta placa tem 448 KB (`0x70000`), cerca de 13.900 entradas úteis.

| Cenário | Bytes empacotados | Blocos de 480 B | Entradas da NVS |
| :- | -: | -: | -: |
| Painel de hoje (31 vínculos) | 1.997 | 5 | ~86 |
| 128 vínculos com `entity_id` de 60 caracteres | 13.184 | 28 | ~477 |
| 128 vínculos com todos os campos no máximo | 24.320 | 51 | ~868 |

Mesmo o pior caso usa menos de 7% da NVS: o espaço não é um risco aqui (no NSPanel a partição é bem menor).

## 6. Decisões tomadas

1. ~~Comportamento do toque~~: decidido. Segue o NSPanel, com as duas opções no blueprint (seção 3.5). O toque duplo de hoje
   sai.
2. ~~Campos por botão~~: decidido. Entidade, nome, área e ação personalizada (seção 3.2). O ícone é fixo por tipo de
   entidade (seção 4).
3. ~~Cards do Resumo~~: decidido. Os 9 livres, com os 15 ícones do tempo para um card `weather` (seção 4). O protetor de tela
   tem um campo próprio para o sensor de temperatura (seção 3.4).
4. ~~"Apagar todas"~~: decidido. Só por configuração, sem card especial no firmware:
   - **Botão:** entidade = sensor da quantidade de luzes ligadas (`sensor.suite_principal_qtde_luzes_ligadas`) e ação
     personalizada = `light.turn_off` com as luzes da suíte. Fica aceso enquanto houver luz ligada, mostra quantas são e apaga
     tudo no toque.
   - **Card do Resumo:** o mesmo sensor, com destaque "Ativo" e "Ação ao tocar" apagando as luzes, como o card "Luzes" de hoje.
   - O ícone é o de `sensor` sem classe (gauge).

---

## 7. Riscos

| Risco | Como tratar |
| :- | :- |
| 128 vínculos não caberem na NVS | Medir na etapa 0; o NSPanel grava os vínculos compactados. Alternativa: partição NVS maior |
| 48 cards pesarem na memória do LVGL | Cerca de 7 objetos por card (com o arco); com a PSRAM octal, o risco é baixo. Medir na etapa 2 |
| O reinício a cada mudança de vínculos incomodar | Só acontece quando o blueprint muda as entidades, não no uso normal |
| Compilar no Windows | Usar `ESPHOME_ESP_IDF_PREFIX` com caminho curto e compilar pelo PowerShell, ou ligar o `LongPathsEnabled` |
