# Instalação

[English](installation.md) · **Português**

Este guia instala o Guition Essential numa **Guition ESP32-4848S040C_I** (sem base de relés), do zero até o painel
funcionando no Home Assistant, e explica como atualizar depois.

O Guition Essential tem duas partes:

1. A **integração** Guition Essential, instalada pelo **Marketplace** do Home Assistant. Ela traz o blueprint (o
   formulário onde você escolhe as entidades) e o gerador, que transforma o formulário no código do painel.
2. O **firmware** do painel, compilado e instalado pelo **ESPHome Device Builder**. A parte que não muda de um painel
   para outro (hardware, rede, fontes) vem deste repositório como pacote remoto; a parte das entidades é gerada pela
   integração.

A integração mantém as duas partes na mesma versão: quando ela é atualizada, o blueprint, o gerador e a versão do pacote
remoto mudam juntos.

## O que é preciso

- Home Assistant 2026.12 ou mais novo, com o **ESPHome Device Builder** (o app ESPHome) 2026.12 ou mais novo e o Wi-Fi
  já configurado nele (as chaves `wifi_ssid` e `wifi_password` em **Secrets**, que o Device Builder cria na primeira vez
  que você o usa).
- Para a primeira gravação: um cabo **USB-C de dados** e um computador com Chrome ou Edge. Depois disso, as atualizações
  são feitas pela rede.

## 1. Instalar a integração

1. Abra o **Marketplace** (no menu lateral do Home Assistant).
2. No menu de três pontos, escolha **Repositórios personalizados**, cole `https://github.com/victorvcunha/guition-essential`,
   escolha o tipo **Integração** e clique em **Adicionar**.
3. Procure **Guition Essential**, abra e clique em **Baixar**.
4. Reinicie o Home Assistant (**Configurações** > **Sistema** > botão de energia > **Reiniciar o Home Assistant**).
5. Em **Configurações** > **Dispositivos e serviços** > **Adicionar integração**, procure **Guition Essential** e
   escolha. Ela é adicionada na hora, sem perguntas: a configuração dos painéis fica no blueprint.

Uma notificação avisa que a integração foi instalada. O blueprint **Guition Essential** já aparece em
**Configurações** > **Automações e cenas** > **Blueprints**.

## 2. Configurar o painel

1. Em **Blueprints**, clique em **Guition Essential** e crie uma automação.
2. Em **Painel**, dê o **Nome do dispositivo** (letras minúsculas, números e hífens, como `painel-sala`) e o **Nome no
   Home Assistant**.
3. Preencha as páginas de botões, o Resumo, o Protetor de tela e as Configurações Avançadas, e salve. Em
   **Configurações Avançadas** > **Idioma do painel**, escolha português ou inglês; por padrão, o painel segue o idioma
   do Home Assistant.

O blueprint e as notificações da integração aparecem no idioma do Home Assistant (português se ele estiver em
português; senão, inglês).

Ao salvar, a integração gera o painel e cria o dispositivo no ESPHome Device Builder, com uma chave da API própria. Uma
notificação avisa quando o painel foi criado, ou mostra o erro (uma entidade que não existe, por exemplo).

> [!IMPORTANT]
> Crie **uma automação por painel**, cada uma com o seu nome de dispositivo.

## 3. Primeira gravação (pelo cabo)

1. Ligue a placa ao computador pelo USB-C, fora da parede.
2. No ESPHome Device Builder, o painel já aparece com o nome que você deu. Abra o menu de três pontos dele, escolha
   **Install** e depois **Manual download** > **Factory format**. O firmware é compilado (a primeira vez demora alguns
   minutos) e baixado no computador.
3. Abra o [ESPHome Web](https://web.esphome.io/) no Chrome ou no Edge, clique em **Connect**, escolha a porta da placa e
   instale o arquivo baixado.
   Se a porta não aparecer, desligue o cabo e ligue de novo segurando o botão **BOOT** da placa.
4. Depois da gravação, a placa reinicia e entra no Wi-Fi.

Se o Device Builder parar a compilação com "Killed signal ... cc1plus", faltou memória no HA: veja
[Pouca memória para compilar](#pouca-memória-para-compilar).

## 4. Integrar ao Home Assistant

1. O HA normalmente descobre o painel sozinho e mostra uma notificação; confirme. Se não descobrir, adicione pela
   integração **ESPHome** com o nome ou o IP do painel. A chave da API está no arquivo do painel no Device Builder
   (`api_key`).
2. Na página do dispositivo (**Configurações** > **Dispositivos e serviços** > **ESPHome**), em **Configurar**, ative
   **Permitir que o dispositivo execute ações do Home Assistant**. Sem isso, os botões não acionam nada.

Pronto: o painel mostra a página principal (por padrão, a primeira página de botões).

## Mudar as entidades

1. Abra a automação do painel, mude o que quiser e salve. A notificação avisa que o painel foi gerado de novo.
2. No Device Builder, clique em **Install** > **Wirelessly** no painel.

Para gerar de novo sem mudar nada, use **Executar ações** na automação.

## Atualizar

1. O **Marketplace** avisa quando há uma versão nova da integração. Atualize e reinicie o Home Assistant.
2. Depois de reiniciar, a integração atualiza o blueprint e a versão do pacote remoto nos arquivos dos painéis, e gera
   os painéis de novo. Uma notificação avisa quando terminar. O nome do blueprint mostra a versão instalada, como
   "Guition Essential (v2026.12.9)".
3. No Device Builder, clique em **Install** > **Wirelessly** em cada painel.

## Painel de uma versão anterior

Se o painel já existia antes da integração, o arquivo dele no Device Builder é de outro formato, e a integração não mexe
nele. A notificação avisa isso ao salvar a automação. Para passar para o formato novo:

1. No blueprint, use o mesmo **Nome do dispositivo** que o painel tem no Device Builder.
2. No Device Builder, clique em **Edit** no painel e troque o conteúdo pelo modelo abaixo (o mesmo de
   `exemplos/dispositivo.yaml`). Mantenha a sua chave da API: assim o Home Assistant continua reconhecendo o painel.

   ```yaml
   substitutions:
     name: interruptor-1-quarto-principal          # nome do dispositivo (o mesmo do blueprint)
     friendly_name: Interruptor 1 Quarto Principal # nome que aparece no Home Assistant
     api_key: !secret interruptor-1-do-quarto-principal-api-key   # a sua chave da API
     wifi_ssid: !secret wifi_ssid
     wifi_password: !secret wifi_password
     ha_url: !secret ha_url                        # ex.: http://192.168.0.10:8123 (sem barra no fim), para as capas

   packages:
     base:
       url: https://github.com/victorvcunha/guition-essential
       ref: v2026.12.9  # versão do Guition Essential (a integração atualiza)
       refresh: 1d
       files:
         - esphome/guition_essential.yaml
     interface: !include guition-essential/interruptor-1-quarto-principal.yaml
   ```

   Mantenha o comentário da linha do `ref:`: é por ele que a integração sabe que pode atualizar a versão.
3. Salve a automação de novo (ou use **Executar ações**) e clique em **Install** > **Wirelessly**.

Se você tinha instalado a versão 2026.12.1 pelo caminho manual, apague também o `shell_command.guition_essential_gerar`
do `configuration.yaml` e a pasta `/config/esphome/guition-essential/gerar_painel.py` (a integração não usa mais).

## Personalizar

### Substitutions

As opções do próprio dispositivo ficam em `substitutions:`, no começo do arquivo do painel. As seis são obrigatórias, e a
integração já as preenche quando cria o arquivo.

| Substitution | Para que serve | Valor criado pela integração | Ao mudar |
|---|---|---|---|
| `name` | Nome do dispositivo na rede e no ESPHome; também identifica o painel para o blueprint | O **Nome do dispositivo** do blueprint | Não mude só aqui: tem de ser igual ao do blueprint, senão as ações personalizadas e a previsão de 5 dias param |
| `friendly_name` | Nome que aparece no Home Assistant | O **Nome no Home Assistant** do blueprint (sem ele, o `name`) | Pode mudar à vontade |
| `api_key` | Chave da API e da instalação sem fio (OTA) | Uma chave nova, só deste painel | Evite: a próxima instalação tem de ser pelo cabo USB-C, e o Home Assistant pede a chave nova |
| `wifi_ssid` | Nome da rede Wi-Fi | `!secret wifi_ssid` | Instale no painel antes de desligar a rede antiga |
| `wifi_password` | Senha da rede Wi-Fi | `!secret wifi_password` | Igual ao `wifi_ssid` |
| `ha_url` | Endereço do Home Assistant, para baixar as capas dos álbuns | O endereço do Home Assistant (se não o encontrar, `!secret ha_url`) | Use um endereço que o painel alcance, sem barra no fim, como `http://192.168.0.10:8123` |

As mudanças só valem depois de **Install** no Device Builder. O idioma, as entidades, as cores e os tempos não ficam
aqui: são campos do blueprint. As substitutions `ic_*` e `icm_*`, dentro dos pacotes, são os ícones da tela e não
precisam ser definidas.

### Outros ajustes

O que você escrever no fim do arquivo do painel no Device Builder (abaixo de `packages:`) se junta aos pacotes e vale
mais que eles: outro nível de log, um sensor a mais... A integração só mexe na linha do `ref:`.

## Problemas comuns

### A notificação não aparece ao salvar a automação

- Confira se a integração está instalada e configurada (**Dispositivos e serviços** > **Guition Essential**).
- Abra o rastreamento da automação: a resposta da ação `guition_essential.gerar` mostra a saída do gerador.

### "Configuration is invalid" no Device Builder

- **Um `!include` que não existe:** a interface ainda não foi gerada. Salve a automação ou use **Executar ações**.
- **`wifi_ssid` ou `wifi_password` não encontrados:** crie as duas chaves em **Secrets**, no Device Builder.
- **`ha_url` não encontrado:** num painel de antes, crie a chave em **Secrets** com o endereço do HA, sem barra no fim.

### "a interface foi gerada para a versão ..."

O gerador e o pacote remoto ficaram em versões diferentes (a linha do `ref:` foi mudada à mão, ou perdeu o comentário).
Coloque no `ref:` a versão da integração (em **Dispositivos e serviços** > **Guition Essential**) e gere o painel de novo.

### Pouca memória para compilar

A otimização `PERF` usa uns 3–4 GB de RAM ao compilar. Se o HA tem menos, acrescente ao fim do arquivo do painel:

```yaml
esp32:
  framework:
    advanced:
      compiler_optimization: SIZE
```

### Os botões não fazem nada

Ative **Permitir que o dispositivo execute ações do Home Assistant** (passo 4).
