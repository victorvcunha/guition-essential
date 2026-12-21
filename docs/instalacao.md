# Instalação

Este guia instala o Guition Essential numa **Guition ESP32-4848S040C_I** (sem base de relés), do zero até o painel
funcionando no Home Assistant, e explica como atualizar depois.

O painel tem três partes, que precisam estar na mesma versão:

1. **Pacote base** (`esphome/guition_essential.yaml`): hardware, rede, fontes e as entidades fixas. O Device Builder baixa
   do GitHub, na versão indicada em `ref:`.
2. **Gerador** (`gerar_painel.py` e `mdi_icones.json`): fica numa pasta do HA e gera a interface do painel a partir do
   blueprint.
3. **Blueprint** (`blueprints/guition_essential.yaml`): o formulário onde você escolhe as entidades.

Nos exemplos abaixo, a versão é `v2026.12.1` e o painel se chama `interruptor-1-quarto-principal`. Troque pelos seus.

## O que é preciso

- Home Assistant com o **ESPHome Device Builder** (o add-on ESPHome).
- Um jeito de criar arquivos em `/config`: o add-on **Terminal & SSH** (o mais rápido, com os comandos abaixo), o
  **File editor** ou o **Samba**.
- Para a primeira gravação: um cabo **USB-C de dados** e um computador com Chrome ou Edge.
  Depois disso, as atualizações são feitas pela rede (OTA).

## 1. Copiar o gerador para o Home Assistant

O gerador roda dentro do HA, que só tem a biblioteca padrão do Python; não há nada para instalar. No Terminal do HA:

```sh
mkdir -p /config/esphome/guition-essential
cd /config/esphome/guition-essential
V=v2026.12.1
wget -O gerar_painel.py https://raw.githubusercontent.com/victorvcunha/guition-essential/$V/gerar_painel.py
wget -O mdi_icones.json https://raw.githubusercontent.com/victorvcunha/guition-essential/$V/mdi_icones.json
```

Sem o Terminal, baixe os dois arquivos da página da versão no GitHub e copie para essa pasta pelo File editor ou pelo Samba.

A pasta fica dentro de `/config/esphome` para que o Device Builder enxergue a interface gerada. Arquivos em subpastas não
aparecem como dispositivos no Device Builder.

## 2. Criar o comando que o blueprint chama

No `configuration.yaml`:

```yaml
shell_command:
  guition_essential_gerar: "python3 /config/esphome/guition-essential/gerar_painel.py --config-b64 {{ config }} --saida {{ saida }}"
```

Reinicie o Home Assistant (**Configurações** > **Sistema** > botão de energia > **Reiniciar o Home Assistant**). Recarregar
o YAML não basta para criar um `shell_command` novo.

## 3. Importar o blueprint e gerar a interface

1. Em **Configurações** > **Automações e cenas** > **Blueprints** > **Importar blueprint**, use o endereço:

   ```text
   https://github.com/victorvcunha/guition-essential/blob/v2026.12.1/blueprints/guition_essential.yaml
   ```

2. Crie uma automação a partir do blueprint **Guition Essential**.
3. Em **Painel**, confira o **Arquivo da interface**:
   `/config/esphome/guition-essential/interruptor-1-quarto-principal.yaml`. Use um arquivo por painel.
4. Preencha as páginas de botões, o Resumo, o Protetor de tela e as Configurações Avançadas, e salve.
5. Uma notificação avisa que a interface foi gerada, ou mostra o erro (uma entidade que não existe, por exemplo).

A interface precisa existir antes do passo 5: o arquivo do dispositivo a inclui, e o Device Builder recusa a configuração
sem ela.

> [!IMPORTANT]
> Crie **uma automação por painel**, cada uma com o seu arquivo da interface.

## 4. Segredos

No Device Builder, clique em **Secrets** (no alto, à direita) e confira estas chaves (o exemplo está em
`secrets.example.yaml`):

```yaml
wifi_ssid: "minha-rede"
wifi_password: "minha-senha"
interruptor-1-do-quarto-principal-api-key: "..."   # chave da API e da OTA, uma por painel
ha_url: "http://192.168.0.10:8123"                 # endereço do HA, sem barra no fim (para as capas dos álbuns)
```

A chave da API pode ser a que o Device Builder cria no passo 5, ou uma nova, gerada com `openssl rand -base64 32`.

## 5. Criar o dispositivo no Device Builder

1. Clique em **+ New Device**, dê o nome do painel (`interruptor-1-quarto-principal`), escolha **ESP32-S3** e clique em
   **Skip**.
2. Clique em **Edit** no dispositivo criado. Se quiser usar a chave que ele gerou, copie o valor de `key:` da seção `api:` para os
   segredos.
3. Apague todo o conteúdo e cole o arquivo do dispositivo (o mesmo de `exemplos/dispositivo.yaml`), trocando os nomes:

   ```yaml
   substitutions:
     name: interruptor-1-quarto-principal          # nome do dispositivo (o mesmo do passo 1)
     friendly_name: Interruptor 1 Quarto Principal # nome que aparece no Home Assistant
     api_key: !secret interruptor-1-do-quarto-principal-api-key
     wifi_ssid: !secret wifi_ssid
     wifi_password: !secret wifi_password
     ha_url: !secret ha_url

   packages:
     base:
       url: https://github.com/victorvcunha/guition-essential
       ref: v2026.12.1
       refresh: 1d
       files:
         - esphome/guition_essential.yaml
     interface: !include guition-essential/interruptor-1-quarto-principal.yaml
   ```

   O caminho do `!include` é o **Arquivo da interface** do blueprint, relativo a `/config/esphome`.
4. Clique em **Save** e depois em **Validate**, que deve terminar com "Configuration is valid".

O que você escrever abaixo de `packages:` se junta ao pacote e vale mais que ele: é o lugar das personalizações (outro
nível de log, um sensor a mais...).

## 6. Primeira gravação (pelo cabo)

1. Ligue a placa ao computador pelo USB-C, fora da parede.
2. No Device Builder, abra o menu de três pontos do painel, escolha **Install** e depois **Manual download** >
   **Factory format**. O firmware é compilado (a primeira vez demora alguns minutos) e baixado no computador.
3. Abra o [ESPHome Web](https://web.esphome.io/) no Chrome ou no Edge, clique em **Connect**, escolha a porta da placa e
   instale o arquivo baixado.
   Se a porta não aparecer, desligue o cabo e ligue de novo segurando o botão **BOOT** da placa.
4. Depois da gravação, a placa reinicia e entra na rede Wi-Fi dos segredos.

Se o Device Builder parar a compilação com "Killed signal ... cc1plus", faltou memória no HA: veja
[Pouca memória para compilar](#pouca-memória-para-compilar).

## 7. Integrar ao Home Assistant

1. O HA normalmente descobre o painel sozinho e mostra uma notificação. Se não descobrir, adicione pela integração
   **ESPHome** com o nome ou o IP do painel, e a chave da API.
2. Na página do dispositivo (**Configurações** > **Dispositivos e serviços** > **ESPHome**), em **Configurar**, ative
   **Permitir que o dispositivo execute ações do Home Assistant**. Sem isso, os botões não acionam nada.

Pronto: o painel mostra a primeira página de botões.

## Mudar as entidades

1. Abra a automação do blueprint, mude o que quiser e salve. A notificação avisa que a interface mudou.
2. No Device Builder, clique em **Install** no painel (**Wirelessly**).

Para gerar de novo sem mudar nada (depois de atualizar o gerador, por exemplo), use **Executar ações** na automação.

## Atualizar o Guition Essential

As três partes mudam juntas, sempre para a mesma versão:

1. **Gerador:** repita os comandos do passo 1 com a versão nova (`V=v2026.12.2`, por exemplo).
2. **Blueprint:** em **Blueprints**, abra o menu do Guition Essential e escolha **Reimportar blueprint** (se a versão nova
   mudou o blueprint, as notas da versão avisam).
3. **Pacote base:** no arquivo do dispositivo, troque `ref: v2026.12.1` pela versão nova e salve.
4. **Interface:** na automação, use **Executar ações**, para gerar a interface com o gerador novo.
5. No Device Builder, clique em **Install** > **Wirelessly**.

Se o gerador e o `ref:` forem de versões diferentes, a compilação para com uma mensagem clara
("a interface foi gerada para a versão ..."), em vez de gravar um firmware quebrado.

Para seguir sempre a versão mais nova, sem trocar o `ref:` a cada vez, use `ref: main`. Nesse caso, atualize o gerador
também a partir de `main`, e o `refresh: 1d` faz o Device Builder baixar o pacote de novo uma vez por dia.

## Problemas comuns

### "Configuration is invalid" com um `!include` que não existe

A interface ainda não foi gerada, ou o caminho do `!include` não bate com o **Arquivo da interface** do blueprint. Salve a
automação (ou use **Executar ações**) e confira o caminho.

### A notificação não aparece ao salvar a automação

- Confira se o `shell_command.guition_essential_gerar` existe (**Ferramentas de desenvolvedor** > **Ações**). Se não existir,
  reinicie o HA.
- Abra o rastreamento da automação: a resposta do comando mostra a saída do gerador.

### Pouca memória para compilar

A otimização `PERF` usa uns 3–4 GB de RAM ao compilar. Se o HA tem menos, acrescente ao arquivo do dispositivo, abaixo de
`packages:`:

```yaml
esp32:
  framework:
    advanced:
      compiler_optimization: SIZE
```

### Os botões não fazem nada

Ative **Permitir que o dispositivo execute ações do Home Assistant** (passo 7).
