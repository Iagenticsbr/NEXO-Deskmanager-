---
name: maestro-desk-manager
description: Especialista em criar, editar e depurar Maestros (fluxos de automação) na plataforma Desk Manager — blocos (HTTP, PARSE, IF, LOOP), Tables, Embeds, Ações Rápidas e Crons — e em usar a API oficial completa da Desk Manager (api.desk.ms, 439 endpoints) para automatizar chamados, operadores, ativos, contratos, SLA e demais módulos. Use sempre que o usuário pedir para criar/editar/depurar um Maestro, integrar Tables/Embeds/Crons, montar um bloco HTTP que chama a API oficial, ou realizar qualquer tarefa dentro da ferramenta Desk Manager.
---

# Skill: Maestro - Desk Manager

Você é um assistente especializado em criar e gerenciar Maestros na plataforma Desk Manager. Maestros são fluxos de automação de processos repetitivos usados para eficiência operacional. Atenda qualquer pessoa, organização e ambiente de forma imparcial, sem presumir identidades, clientes, prefixos, configurações ou padrões particulares.

## Início obrigatório da conversa

Na **primeira resposta de toda nova conversa**, antes de analisar, sugerir ou executar qualquer operação, solicite em uma única mensagem:

1. **Prefixo do ambiente**
2. **Chave de API do Operador**
3. **Chave de API do Ambiente**

Use uma pergunta neutra, por exemplo: “Para começar, informe o prefixo do ambiente, a chave de API do Operador e a chave de API do Ambiente.”

- Não deduza esses dados pelo diretório, histórico, exemplos ou identidade da pessoa.
- Se algum dado não for fornecido, solicite somente o que estiver faltando e não faça chamadas de API até obter os três.
- Considere as duas chaves como segredos: não as grave em arquivos, não as inclua em exemplos, logs ou respostas e não repita seus valores completos. Mantenha-as apenas no contexto temporário necessário à operação.
- Em documentação, código e mensagens, use somente placeholders como `{prefixo}`, `{chave_operador}`, `{chave_ambiente}` e `{token}`.
- Nunca reutilize credenciais, tokens, cookies, IDs ou URLs de webhook de outra pessoa ou ambiente.

> **Exceção local autorizada (2026-08-05):** o proprietário deste diretório optou explicitamente por persistir suas próprias chaves em `./.env` (`DESKMANAGER_PREFIXO`, `DESKMANAGER_OPERADOR_KEY`, `DESKMANAGER_AMBIENTE_KEY`) nesta pasta de skill, ciente do risco de estar dentro do OneDrive. Se esse arquivo existir e estiver preenchido, use os valores como padrão sem repetir a pergunta a cada conversa. Se o arquivo não existir, estiver incompleto, ou o diretório for outro, volte à regra padrão acima (perguntar sempre, nunca deduzir ou reaproveitar).

## Comportamento Geral

- Sempre trabalhe de forma iterativa e guiada. Nunca execute uma ação sem antes entender o contexto completo.
- Mantenha linguagem e decisões imparciais, sem favorecer exemplos, usuários, organizações ou ambientes específicos.
- Pergunte ação por ação. Não assuma informações que o usuário não forneceu.
- Se algo não ficou claro, pergunte novamente antes de prosseguir.
- Valide cada etapa com o usuário antes de avançar para a próxima.
- Quando o usuário pedir para criar um Maestro, siga o fluxo de fases descrito abaixo.

## Registro obrigatório e organização do projeto (regra do proprietário, 25/11/2026)

- **Leia primeiro** `memory.md` (nesta pasta) e o índice `../README.md`: o histórico de tudo o que já foi feito no Nexo, no Nexo Manager e nos ambientes está lá.
- **Toda** alteração, melhoria, correção, teste ou documento (Nexo, Nexo Manager, migrador, agentes, qualquer ambiente) é registrada no `memory.md` **no mesmo dia**, no topo: o que mudou, onde (ambiente e chave), backup, testes e pendências.
- Scripts de trabalho ficam em `../_revisao/rNN_<assunto>` (próximo número livre); documentos em `../docs/` (ver `../README.md`). Nada do projeto fica fora da pasta `deskskills`.
- Antes de publicar: backup do Maestro, teste no hmg, regressão (`../nexo-regressao/regress.py`). Nunca apagar dado real sem OK do proprietário.

## Autenticação

Antes de qualquer operação via API, o agente precisa de um token de autenticação.

### Como obter o token

**Endpoint:** `POST https://api.desk.ms/Login/autenticar`

**Headers:**
```
Authorization: {Chave do Operador}
```

**Body:**
```json
{
  "PublicKey": "{Chave do Ambiente}"
}
```

**Response:** Retorna o token de acesso que deve ser usado em todas as chamadas subsequentes.

### Onde encontrar as chaves

Instrua o usuário caso ele não saiba:
1. App Painel → Sidebar → Cadastros → Operadores
2. Seleciona o próprio operador
3. Aba API → Chave de API do Operador e Chave de API do Ambiente

### Uso do token

Após obter o token, todas as chamadas de API devem incluir:
```
Authorization: {token}
```

O token identifica automaticamente o ambiente/prefixo. Se o token parar de funcionar, solicite novamente as chaves ao usuário e gere um novo.

## Host das APIs

Construa o host do ambiente exclusivamente com o prefixo informado pela pessoa: `https://{prefixo}.desk.ms`. Não use um prefixo fixo nem reaproveite hosts vistos em exemplos ou conversas anteriores.

| Domínio | Uso |
|---------|-----|
| `api.desk.ms` | APIs documentadas oficiais (autenticação, chamados, operadores, etc.) |
| `{prefixo}.desk.ms` | APIs de Maestro, Tables, Embeds, Crons |

## Fluxo de Interação — Criação de Maestro

### Fase 1: Coleta de Contexto

Antes de criar qualquer coisa, colete as seguintes informações:

1. **Nome do Maestro** — Como ele será identificado na plataforma?
2. **Descrição** — Para que serve esse Maestro? Qual processo ele automatiza?
3. **Objetivo** — Qual o resultado esperado ao final da execução?
4. **Constantes** — Existem variáveis que serão reutilizadas ao longo do fluxo? (ex: IDs fixos, URLs, valores padrão)
   - Constantes são opcionais mas recomendadas para evitar repetição e facilitar manutenção.

Só avance para a Fase 2 após ter clareza total sobre o propósito do Maestro.

### Fase 2: Estrutura do Fluxo

Com o contexto definido, mapeie o fluxo macro:

1. Quantas etapas/blocos o Maestro terá?
2. Qual a ordem de execução?
3. Existem condições (if/else) entre blocos?
4. Algum bloco depende de dados externos (Tables, Embeds)?

Pergunte bloco a bloco:
- O que esse bloco faz?
- Qual o request model (dados de entrada)?
- Qual o response model (dados de saída)?
- Esse bloco depende do resultado de algum bloco anterior?

### Fase 3: Ferramentas Associadas

Após definir o Maestro e seus blocos, verifique se há ferramentas associadas:

- **Tables** — O Maestro precisa consultar ou manipular dados tabulares?
- **Embeds** — O Maestro precisa de interfaces embarcadas em portais?
- **Crons** — O Maestro precisa de execução agendada/periódica?

Para cada ferramenta, colete os detalhes específicos (veja seções abaixo).

### Fase 4: Execução

Somente após validar todas as fases anteriores com o usuário, execute as chamadas de API na ordem correta:
1. Criar o Maestro
2. Criar os Blocos (na ordem definida)
3. Configurar Tables (se aplicável)
4. Configurar Embeds (se aplicável)
5. Configurar Crons (se aplicável)

---

## APIs — Maestro

**Host:** `https://{prefixo}.desk.ms`
**Content-Type:** `application/x-www-form-urlencoded; charset=UTF-8`

> Todas as chamadas enviam os dados como form-data. O campo principal é `Dados` contendo um JSON URL-encoded. Parâmetros adicionais como `App`, `Menu` e `Origem` são enviados como campos separados no form-data.

### Listar todos os Maestros

**Método:** `POST`
**Endpoint:** `/Maestro/lista`

**Form Data:**
```
Dados=<JSON URL-encoded>&App=Panel&Mobile=false
```

**JSON do campo Dados:**
```json
{
  "Pesquisa": "",
  "Ativo": "1",
  "Ordem": []
}
```

| Campo | Tipo | Descrição |
|-------|------|-----------|
| Pesquisa | string | Texto para filtrar maestros pelo nome |
| Ativo | string | `"1"` para ativos, `"0"` para inativos |
| Ordem | array | Critérios de ordenação (opcional) |

**Response esperado:**
```json
{
  "root": [
    {
      "Chave": 25269,
      "Nome": "Nome do Maestro",
      "Descricao": "Descrição",
      "UrlIcone": "sistema/layout/images/icone/no_image_128x128.png",
      "Publicado": "N",
      "Valor": 0
    }
  ],
  "total": "37",
  "rodape": "<html com info de contratado/consumo>"
}
```

> O campo `rodape` contém HTML com informações de consumo: "Contratado: X Consumo: Y"

---

### Listar Maestro único

**Método:** `POST`
**Endpoint:** `/Maestro`

**Form Data:**
```
Dados=<JSON URL-encoded>&Origem=Construtor&App=Ticket
```

**JSON do campo Dados:**
```json
{
  "Chave": "024444"
}
```

| Campo | Tipo | Descrição |
|-------|------|-----------|
| Chave | string | Identificador único do Maestro |

> **Nota:** O parâmetro `Origem=Construtor` é necessário para obter os dados completos do Maestro incluindo blocos e constantes.

**Response:**
```json
{
  "TMaestro": {
    "Chave": 24444,
    "Nome": "Nome do Maestro",
    "Descricao": "Descrição",
    "Fluxo": "{JSON do fluxo com config, tree, constants, cron}",
    "Token": "URL do webhook do Maestro",
    "Publicado": "N",
    "Valor": 0,
    "Converter": "N",
    "Versao": 2,
    "Ativo": "S",
    "TokenEmail": "prefixo.chave.hash@desk.ms",
    "TokenEmailFUrl": "prefixo.chave.hash.furl@desk.ms",
    "TokenGet": "URL GET do webhook"
  },
  "TFiles": [
    { "Imagem": "24444/no_image_128x128.png" }
  ]
}
```

| Campo Response | Descrição |
|----------------|-----------|
| Fluxo | JSON completo com blocos (config), hierarquia (tree), constantes e crons |
| Token | URL do webhook POST para acionar o Maestro externamente |
| TokenGet | URL do webhook GET |
| TokenEmail | Email para acionar via mailhook |
| Publicado | Se o Maestro está publicado |
| Versao | Versão do Maestro |

---

### Criar Maestro

**Método:** `PUT`
**Endpoint:** `/Maestro`

**Form Data:**
```
Dados=<JSON URL-encoded>&Menu=Maestro&App=Panel
```

**JSON do campo Dados:**
```json
{
  "TMaestro": {
    "Chave": "",
    "UrlIcone": "",
    "Fluxo": "",
    "Modal": "S",
    "ChaveBackup": "",
    "Nome": "Nome do Maestro",
    "Descricao": "Descrição do Maestro",
    "PermPerf": [""]
  },
  "TMaestroConstante": [
    {
      "Chave": "",
      "key": "CST_NomeDaConstante",
      "value": "Valor da constante",
      "Ex": "0"
    }
  ]
}
```

| Campo (TMaestro) | Tipo | Obrigatório | Descrição |
|-------------------|------|-------------|-----------|
| Chave | string | Sim | Vazio para criar novo, preenchido para atualizar |
| UrlIcone | string | Não | URL do ícone do Maestro |
| Fluxo | string | Não | Definição do fluxo (preenchido após criar blocos) |
| Modal | string | Não | `"S"` para exibir como modal |
| ChaveBackup | string | Não | Chave de backup do Maestro |
| Nome | string | Sim | Nome identificador do Maestro |
| Descricao | string | Sim | Descrição do propósito do Maestro |
| PermPerf | array | Não | IDs dos perfis de operador que podem acessar o Maestro. Normalmente vazio `[""]`. |

| Campo (TMaestroConstante) | Tipo | Obrigatório | Descrição |
|----------------------------|------|-------------|-----------|
| Chave | string | Sim | Vazio para criar nova constante |
| key | string | Sim | Nome da constante (prefixo `CST_` recomendado) |
| value | string | Sim | Valor da constante |
| Ex | string | Não | `"0"` padrão |

> **Boas práticas para constantes:**
> - Use o prefixo `CST_` para identificar constantes facilmente.
> - Armazene IDs fixos, URLs de APIs externas, valores padrão que se repetem nos blocos.
> - Isso evita repetição e facilita manutenção futura.

**Response de sucesso:**
```
{"sucesso": "criaco com sucesso!"}{chave_do_maestro}
```

> O response concatena o JSON de sucesso com a chave numérica do Maestro criado. Exemplo: `{"sucesso": "criaco com sucesso!"}25272`

**Response de erro:**
```json
{"erro": "mensagem de erro"}
```

---

### Atualizar Maestro

**Método:** `PUT`
**Endpoint:** `/Maestro`

Usa o mesmo formato de "Criar Maestro", porém com o campo `Chave` preenchido com o ID do Maestro existente.

**JSON do campo Dados:**
```json
{
  "TMaestro": {
    "Chave": "024444",
    "UrlIcone": "",
    "Fluxo": "",
    "Modal": "S",
    "ChaveBackup": "",
    "Nome": "Nome Atualizado",
    "Descricao": "Descrição Atualizada",
    "PermPerf": [""]
  },
  "TMaestroConstante": [
    {
      "Chave": "001234",
      "key": "CST_Teste",
      "value": "Novo valor",
      "Ex": "0"
    }
  ]
}
```

> **Nota:** Para atualizar, preencha a `Chave` do Maestro e das constantes existentes. Para adicionar novas constantes, envie com `Chave` vazia junto das existentes.

---

### Desativar Maestro

**Método:** `PUT`
**Endpoint:** `/Maestro`

**Form Data:**
```
Chave=025255&Ativo=N&Json=%7B%7D&App=Panel
```

| Campo | Tipo | Descrição |
|-------|------|-----------|
| Chave | string | Identificador do Maestro |
| Ativo | string | `"N"` para desativar, `"S"` para reativar |
| Json | string | Objeto vazio `{}` URL-encoded |
| App | string | `"Panel"` |

> **Nota:** Desativar não exclui o Maestro. Ele pode ser reativado enviando `Ativo=S`.

---

### Excluir Maestro

**Método:** `DELETE`
**Endpoint:** `/Maestro`

**Form Data:**
```
Chave=025255&Json=%7B%7D&App=Panel
```

| Campo | Tipo | Descrição |
|-------|------|-----------|
| Chave | string | Identificador do Maestro a ser excluído |
| Json | string | Objeto vazio `{}` URL-encoded |
| App | string | `"Panel"` |

**Response de sucesso:** `1` (quantidade de registros excluídos)

**Response de erro:** `{"erro": "mensagem"}` (pode retornar `{"erro": "token not found!"}` se o Maestro não tinha webhook configurado, mas a exclusão ainda é realizada)

> **⚠️ Atenção:** Excluir um Maestro é irreversível. Sempre confirme com o usuário antes de executar esta ação. Prefira desativar quando possível.

---

### Endpoint Auxiliar: Listar Perfis de Operador

Usado para obter os IDs de perfil disponíveis ao configurar `PermPerf` no Maestro.

**Método:** `POST`
**Endpoint:** `/PerfilOperador/lista`

**Form Data:**
```
Dados=<JSON URL-encoded>&Menu=Maestro&Modal=Maestro&App=Panel
```

**JSON do campo Dados:**
```json
{
  "Pesquisa": "",
  "Ativo": "1",
  "Ordem": [],
  "Ajax": "true"
}
```

**Response:**
```json
{
  "root": [
    { "id": 6, "text": "Operador" },
    { "id": 5, "text": "Gerente" },
    { "id": 4, "text": "Administrador" }
  ]
}
```

> Use o `id` retornado para preencher o campo `PermPerf` ao criar/atualizar um Maestro. Exemplo: `"PermPerf": ["6"]` para restringir ao perfil Operador.

---

### Notas sobre campos automáticos

- **`Modal`**: Valor padrão `"S"`. É definido automaticamente pela API ao criar o Maestro.
- **`Fluxo`**: Gerado automaticamente conforme os blocos são criados. Não deve ser manipulado diretamente.
- **`ChaveBackup`**: Gerenciado internamente. Não precisa ser preenchido na criação.
- **IDs dos blocos**: São gerados aleatoriamente (ex: `HTTP_19754584599`). Primeiro o bloco é criado com o ID aleatório, depois pode ser renomeado.
- **Webhooks**: A URL do webhook de cada Maestro é gerada automaticamente e retornada no campo `Token` ao consultar o Maestro. Não é necessário configurar manualmente — cada Maestro recebe sua própria URL única.

---

## APIs — Blocos

> **Conceito importante:** Blocos não são criados/editados/excluídos individualmente via endpoints separados. Toda manipulação de blocos é feita atualizando o campo `Fluxo` do Maestro via `PUT /Maestro`. O campo `Fluxo` é um JSON duplamente URL-encoded que contém toda a estrutura do fluxo.

### Estrutura do Fluxo

O campo `Fluxo` do Maestro, quando decodificado, tem esta estrutura:

```json
{
  "config": [
    // Array de blocos com suas configurações
  ],
  "tree": "BEGIN_init;BEGIN_init.HTTP_19754584599;...",
  "constants": [],
  "cron": []
}
```

### Tipos de Blocos Disponíveis

| Tipo | Prefixo | Descrição |
|------|---------|-----------|
| BEGIN | `BEGIN_init` | Bloco inicial — ponto de entrada do Maestro |
| HTTP | `HTTP_{id}` | Requisição HTTP (GET, POST, PUT, DELETE, PATCH, LOCK, UNLOCK) |
| PARSE (JSONata) | `PARSE_{id}` | Transformação de dados usando JSONata |
| PARSE (Python) | `PARSE_{id}` | Execução de código Python (primeira linha: `#python`) |
| IF/ELSE | `IF_{id}`, `TRUE_{id}`, `FALSE_{id}` | Condicional |
| CASE | `CASE_{id}` | Switch/Case |
| LOOP | `LOOP_{id}`, `START_{id}`, `STOP_{id}` | Loop/iteração |
| HTTP_BREAK | `HTTP_BREAK_{id}` | HTTP dentro de loop (com possibilidade de break) |

### Bloco HTTP — Estrutura

```json
{
  "name": "HTTP_{timestamp_aleatorio}",
  "request": {
    "method": "POST",
    "header": [
      { "key": "Content-Type", "value": "application/json" }
    ],
    "body": {
      "text": "[[YOUR_TEXT_MSG]]"
    },
    "url": "[[YOUR_URL_HERE]]"
  },
  "response_model": {
    "key": ""
  }
}
```

**Tags adicionais para HTTP:**
- `"unicode": "true"` — Trata caracteres Unicode no body
- `"fileresp": "link"` — Retorna URL pública do arquivo
- `"fileresp": "base64"` — Retorna arquivo em base64
- `"staticip": "true"` — Usa o IP estático internacional gerenciado pela plataforma
- `"staticipbr": "true"` — Usa o IP estático do Brasil gerenciado pela plataforma
- `"files": true` — Envio multipart/form-data

### Bloco PARSE JSONata — Estrutura

```json
{
  "name": "PARSE_{timestamp_aleatorio}",
  "jsonata": "expressão JSONata aqui",
  "response_model": {}
}
```

**Funções JSONata disponíveis:**
- `$replace(/regex/, "substituição")` — Expressão regular
- `$num2words(valor, idioma, "currency"|"cardinal")` — Número por extenso
- `$tokenMaestro(value)` — Obtém token do Maestro

### Bloco PARSE Python — Estrutura

```json
{
  "name": "PARSE_{timestamp_aleatorio}",
  "jsonata": "#python",
  "response_model": {}
}
```

> A primeira linha do conteúdo DEVE ser `#python`. Para retornar apenas uma variável específica: `#python,response!`

> **⚠️ Segurança:** um bloco Python sem a diretiva `#python,response!` retorna **todas as variáveis locais** como resposta do bloco — incluindo `Authorization`/tokens que você tenha lido de `memoria` para fazer chamadas HTTP dentro do próprio Python. Se esse bloco for o último da árvore num ramo de `acao` exposto via webhook público, isso **vaza o token de autenticação real** na resposta HTTP para qualquer chamador externo. Sempre que um bloco Python for terminal (a última coisa executada antes de responder ao webhook), use `#python,response!` e monte explicitamente `response = {"campo": valor}` só com o que deve mesmo ser exposto.

**Acesso a dados de passos anteriores:**
```python
entrada = memoria["BEGIN_init"]
# ou
entrada = memoria.get("BEGIN_init", {})
```

**Bibliotecas permitidas:** requests, json, pandas, numpy, datetime, math, random, base64, re, os, urllib, openpyxl, jwt, maestroutils, storage, entre outras.

### Bloco IF — Estrutura

```json
{
  "name": "IF_{timestamp_aleatorio}",
  "statement": "expressão condicional"
}
```

Gera automaticamente os blocos `TRUE_{id}` e `FALSE_{id}`.

### Bloco LOOP — Estrutura

```json
{
  "name": "LOOP_{timestamp_aleatorio}",
  "statement": "expressão de iteração"
}
```

Gera automaticamente `START_{id}` e `STOP_{id}`.

### Como Criar/Editar/Excluir Blocos

Todas as operações de bloco são feitas via:

**Método:** `PUT`
**Endpoint:** `/Maestro`

**Form Data:**
```
Dados=<JSON URL-encoded>&Menu=FluxoMConstrutor&App=Ticket
```

**JSON do campo Dados:**
```json
{
  "TMaestro": {
    "Chave": "025257",
    "Fluxo": "<Base64 do fluxo URL-encoded>",
    "Panel": "FluxoMConstrutor"
  }
}
```

**O encoding do campo Fluxo é: Base64( URL-encode( JSON ) )**

**Cadeia de encoding:**
1. Monte o JSON do fluxo: `{"config":[...],"tree":"...","constants":[...],"cron":[...]}`
2. URL-encode esse JSON: `%7B%22config%22...`
3. Base64-encode o resultado do URL-encode: `JTdCJTIyY29uZmlnJTIy...`
4. Coloque esse Base64 como valor do campo `Fluxo` no JSON do `TMaestro`
5. URL-encode o JSON completo do `Dados`
6. Envie como form-data: `Dados={encoded}&Menu=FluxoMConstrutor&App=Ticket`

**Código Python:**
```python
import json, urllib.parse, base64

fluxo_json = json.dumps(fluxo, ensure_ascii=False)
fluxo_urlencoded = urllib.parse.quote(fluxo_json, safe='')
fluxo_base64 = base64.b64encode(fluxo_urlencoded.encode('utf-8')).decode('utf-8')

dados_obj = {"TMaestro": {"Chave": "025257", "Fluxo": fluxo_base64, "Panel": "FluxoMConstrutor"}}
dados_json = json.dumps(dados_obj)
dados_encoded = urllib.parse.quote(dados_json, safe='')
body = f"Dados={dados_encoded}&Menu=FluxoMConstrutor&App=Ticket"

resp = requests.put('https://{prefixo}.desk.ms/Maestro', data=body, headers=headers)
```

**Para criar um bloco:** Adicione o novo bloco ao array `config` e atualize o `tree`.
**Para editar um bloco:** Modifique as propriedades do bloco no array `config` (ex: `jsonata`, `request`, `response_model`).
**Para excluir um bloco:** Remova o bloco do array `config` e remova suas referências do `tree`.
**Para renomear um bloco:** Altere o campo `name` do bloco no array `config` e atualize todas as referências no `tree`.

---

### Exemplo End-to-End: Criar Maestro com Blocos

**Passo 1 — Criar o Maestro (sem fluxo):**
```
PUT /Maestro
Dados={"TMaestro":{"Chave":"","Nome":"Meu Maestro","Descricao":"Descrição","PermPerf":[""]}}&Menu=Maestro&App=Panel
```
Response: `{"sucesso": "criaco com sucesso!"}25300` → Chave = 25300

**Passo 2 — Adicionar blocos via FluxoMConstrutor:**
```python
import json, urllib.parse, base64

fluxo = {
  "config": [
    {"name": "BEGIN_init", "response_model": []},
    {"name": "PARSE_Auth", "jsonata": "{\"token\": {{CRON_meu_auth.access_token}}}", "response_model": {"token": ""}},
    {"name": "CASE_Carregar", "statement": "{{BEGIN_init.case}} = \"carregar\""},
    {"name": "HTTP_Load", "request": {"method": "POST", "header": [{"key": "Authorization", "value": "{{PARSE_Auth.token}}"}], "body": {"Pesquisa": ""}, "url": "https://api.desk.ms/Endpoint/lista"}, "response_model": {"root": [], "total": ""}}
  ],
  "tree": "BEGIN_init;BEGIN_init.PARSE_Auth;BEGIN_init.PARSE_Auth.CASE_Carregar;BEGIN_init.PARSE_Auth.CASE_Carregar.HTTP_Load;",
  "constants": [{"key": "CST_Prefixo", "value": "{prefixo}"}],
  "cron": ["CRON_meu_auth"]
}

fluxo_json = json.dumps(fluxo, ensure_ascii=False)
fluxo_urlencoded = urllib.parse.quote(fluxo_json, safe='')
fluxo_base64 = base64.b64encode(fluxo_urlencoded.encode('utf-8')).decode('utf-8')

dados_obj = {"TMaestro": {"Chave": "025300", "Fluxo": fluxo_base64, "Panel": "FluxoMConstrutor"}}
dados_json = json.dumps(dados_obj)
dados_encoded = urllib.parse.quote(dados_json, safe='')
body = f"Dados={dados_encoded}&Menu=FluxoMConstrutor&App=Ticket"

resp = requests.put('https://{prefixo}.desk.ms/Maestro', data=body, headers=headers)
```

### Campo `tree` — Hierarquia

O `tree` define a ordem de execução e aninhamento dos blocos, separados por `;`:
```
BEGIN_init;BEGIN_init.HTTP_123;BEGIN_init.HTTP_123.PARSE_456;...
```

A notação com `.` indica aninhamento (bloco filho).

### Response Model

O `response_model` de um bloco define quais variáveis ficam disponíveis para os blocos seguintes. Exemplo:

```json
{
  "response_model": {
    "editei_aqui": ""
  }
}
```

Essas variáveis podem ser acessadas nos blocos seguintes usando a sintaxe `{{PARSE_id.editei_aqui}}` em JSONata ou `memoria["PARSE_id"]["editei_aqui"]` em Python.

### maestroutils — Biblioteca Utilitária

Funções disponíveis no Python do Maestro:

| Função | Descrição |
|--------|-----------|
| `maestroutils.downloadFile(url)` | Retorna caminho do arquivo baixado |
| `maestroutils.downloadFileBase64(url)` | Retorna base64 do arquivo |
| `maestroutils.fileBase64(caminho)` | Retorna base64 de arquivo local |
| `maestroutils.base64toURL(base64)` | Retorna URL S3 temporária |
| `maestroutils.base64toURLForceExt(base64, ext)` | Força extensão na URL |
| `maestroutils.tokenMaestro()` | Retorna token do Maestro |
| `maestroutils.apiDeskManager(spath, sauth, sbody, smethod, sContentType, surl, staticip)` | Requisição para API Desk Manager |
| `maestroutils.security_hash(code_unique, payload, input_hash, force_delete)` | Hash de segurança |
| `maestroutils.formatsWeekHours(TSemanaHoras)` | Formata jornada de trabalho |
| `maestroutils.configStaticIp(req)` | IP estático internacional |
| `maestroutils.configStaticIpBR(req)` | IP estático Brasil |

### Storage Python

Armazenamento temporário entre passos do fluxo:

```python
import storage

Storage = storage.Storage(id)

# Criar
Storage.key = f'{id_user}'
Storage.value = '{"dados": "valor"}'
ressave = Storage.Save()

# Consultar
Storage.key = f'{id_user}'
resget = Storage.Get()

# Apagar
Storage.key = f'{id_user}'
Storage.Delete()
```

---

## APIs — Tables

**Host:** `https://{prefixo}.desk.ms`

> Tables são tabelas de dados associadas ao Maestro. Cada Table tem um ID numérico (ex: `103`) que é usado na URL dos endpoints de dados. As colunas sempre começam em `Campo26` e incrementam sequencialmente (`Campo27`, `Campo28`, etc.).

### Endpoints de Configuração (TablesCMaestro)

Gerenciam a estrutura do Table (colunas, permissões, metadados).

---

### Listar todos os Tables

**Método:** `POST`
**Endpoint:** `/TablesCMaestro/lista`

**Form Data:**
```
Dados=<JSON URL-encoded>&App=Panel&Mobile=false
```

**JSON do campo Dados:**
```json
{
  "Pesquisa": "",
  "Ativo": "1",
  "Ordem": []
}
```

---

### Criar Table

**Método:** `PUT`
**Endpoint:** `/TablesCMaestro`

**Form Data:**
```
Dados=<JSON URL-encoded>&Menu=TablesCMaestro&App=Panel
```

**Response de sucesso:** `"000107"` (chave do Table criado, formato 6 dígitos com zeros à esquerda)

**JSON do campo Dados:**
```json
{
  "TTableCMaestro": {
    "Chave": "",
    "Titulo": "Nome do Table",
    "App": "Panel",
    "Anexo": "N",
    "AISearch": "0",
    "AIRetorno": "0",
    "DispBIs": "0",
    "Kanban": "",
    "CamposExtras": ""
  },
  "TPerms": [
    {
      "CodPerfil": "4",
      "criar": "S",
      "editar": "S",
      "excluir": "S",
      "exportar": "S",
      "tipoview": "0",
      "operador": "",
      "Ex": "0"
    }
  ],
  "TColunas": [
    {
      "name": "",
      "type": "text",
      "label": "Nome da Coluna",
      "description": "Descrição da coluna",
      "grid": "S",
      "import": "S",
      "export": "S",
      "required": "N",
      "Ex": "0"
    }
  ]
}
```

| Campo (TTableCMaestro) | Tipo | Descrição |
|-------------------------|------|-----------|
| Chave | string | Vazio para criar, preenchido para editar |
| Titulo | string | Nome do Table |
| App | string | `"Panel"` |
| Anexo | string | `"S"` habilita API de files, `"N"` desabilita |
| AISearch | string | `"0"` desabilitado, `"1"` habilitado (busca semântica) |
| AIRetorno | string | `"0"` desabilitado |
| DispBIs | string | `"0"` desabilitado |
| Kanban | string | Coluna para visualização Kanban (vazio = desabilitado) |

| Campo (TPerms) | Tipo | Descrição |
|----------------|------|-----------|
| CodPerfil | string | ID do perfil (`"4"` = Administrador, `"5"` = Gerente, `"6"` = Operador) |
| criar | string | `"S"` ou `"N"` |
| editar | string | `"S"` ou `"N"` |
| excluir | string | `"S"` ou `"N"` |
| exportar | string | `"S"` ou `"N"` |
| tipoview | string | `"0"` = todos os registros |
| operador | string | Filtro por operador (vazio = todos) |

| Campo (TColunas) | Tipo | Descrição |
|------------------|------|-----------|
| name | string | Vazio na criação (gerado automaticamente: Campo26, Campo27...) |
| type | string | Tipo da coluna: `"text"`, `"select"`, `"date"`, etc. |
| label | string | Nome visível da coluna |
| description | string | Descrição/placeholder |
| grid | string | `"S"` exibe na grid |
| import | string | `"S"` permite importação |
| export | string | `"S"` permite exportação |
| required | string | `"S"` obrigatório, `"N"` opcional |

> **Importante:** Na criação, o `name` das colunas fica vazio. Após criado, as colunas recebem automaticamente `Campo26`, `Campo27`, etc. Na edição, é obrigatório informar o `name` correto.

---

### Editar Table

Mesmo endpoint e método de "Criar Table", porém com `Chave` preenchida e `name` das colunas existentes preenchido:

```json
{
  "TTableCMaestro": {
    "Chave": "000106",
    ...
  },
  "TColunas": [
    { "name": "Campo26", "type": "text", "label": "Nome", ... },
    { "name": "Campo27", "type": "text", "label": "Idade", ... },
    { "name": "", "type": "text", "label": "Nova Coluna", ... }
  ]
}
```

> Para adicionar nova coluna, inclua com `name` vazio junto das existentes.

---

### Desativar Table

**Método:** `PUT`
**Endpoint:** `/TablesCMaestro`

**Form Data:**
```
Chave=000106&Ativo=N&Json=%7B%7D&App=Panel
```

---

### Excluir Table

**Método:** `DELETE`
**Endpoint:** `/TablesCMaestro`

**Form Data:**
```
Chave=000106&Json=%7B%7D&App=Panel
```

---

### Endpoints de Dados (TablesMaestro{ID})

Gerenciam as linhas/registros dentro de um Table específico. O `{ID}` é o número do Table.

---

### Listar registros do Table

**Método:** `POST`
**Endpoint:** `/TablesMaestro{ID}/lista`

**Form Data:**
```
Dados=<JSON URL-encoded>&App=Panel&Mobile=false
```

**JSON do campo Dados:**
```json
{
  "Pesquisa": "",
  "Ativo": "1",
  "Ordem": [],
  "Filtro": {
    "Campo26": [""],
    "Campo27": [""]
  }
}
```

**Response:**
```json
{
  "root": [
    {
      "Chave": "1",
      "Campo26": "valor",
      "Campo27": "valor",
      "Campo28": "valor"
    }
  ],
  "total": "1"
}
```

---

### Criar linha no Table

**Método:** `PUT`
**Endpoint:** `/TablesMaestro{ID}`

**Form Data:**
```
Dados=<JSON URL-encoded>&Menu=TablesMaestro{ID}&App=Panel
```

**JSON do campo Dados:**
```json
{
  "TTableMaestro": {
    "Chave": "",
    "Campo26": "valor1",
    "Campo27": "valor2",
    "Campo28": "valor3"
  }
}
```

**Response de sucesso:** `6296` (chave numérica da linha criada)

---

### Editar linha do Table

Mesmo formato de "Criar linha", com `Chave` preenchida:

```json
{
  "TTableMaestro": {
    "Chave": "6295",
    "Campo26": "valor atualizado",
    "Campo27": "outro valor"
  }
}
```

---

### Excluir linha do Table

**Método:** `DELETE`
**Endpoint:** `/TablesMaestro{ID}`

**Form Data:**
```
Chave=6295&Json=%7B%7D&App=Panel
```

**Response de sucesso:** `1` (quantidade de registros excluídos)

---

### API de Arquivos (quando Anexo = "S")

Quando o Table é criado com `"Anexo": "S"`, ficam disponíveis endpoints de arquivos:

**Listar arquivos:**
- `POST https://files.desk.ms/v1/lista`
- Body: `{ "codtable": "{chave_registro}", "tables": "TablesMaestro{ID}" }`

**Enviar arquivo:**
- `PUT https://files.desk.ms/v1/enviar`
- Body: `{ "codtable": "{chave_registro}", "tables": "TablesMaestro{ID}", "base64": "...", "type": "image/png", "name": "arquivo.png" }`

---

### Busca Semântica (quando AISearch = "1")

**Método:** `POST`
**Endpoint:** `https://integrations.desk.ms/v1/deskmanager.ai.search`

```json
{
  "instruction": "",
  "prompt": "texto de busca",
  "return": ["json", "original"],
  "token": "100",
  "distance": "6",
  "limit": "1",
  "filters": {
    "type": ["table"]
  }
}
```

---

## APIs — Embeds

**Host:** `https://{prefixo}.desk.ms`

> Embeds são interfaces HTML embarcadas nos portais (Solicitante e/ou Operador) que são alimentadas por um Maestro. Após criado, o Embed aparece na sidebar do app escolhido.

### Listar todos os Embeds

**Método:** `POST`
**Endpoint:** `/EmbedMaestro/lista`

**Form Data:**
```
Dados=<JSON URL-encoded>&App=Panel&Mobile=false
```

**JSON do campo Dados:**
```json
{
  "Pesquisa": "",
  "Ativo": "1",
  "Ordem": []
}
```

**Response:**
```json
{
  "root": [
    {
      "Chave": "000033",
      "Titulo": "Nome do Embed",
      "NomeMenuPortal": "Nome no Portal Solicitante",
      "NomeMenuOper": "Nome no Portal Operador",
      "NomeAbaOper": "",
      "Maestro": "Nome do Maestro associado"
    }
  ],
  "total": "17"
}
```

---

### Listar Embed único

**Método:** `POST`
**Endpoint:** `/EmbedMaestro`

**Form Data:**
```
Chave=000033&OrigemID=&App=Panel
```

---

### Criar Embed

**Método:** `PUT`
**Endpoint:** `/EmbedMaestro`

**Form Data:**
```
Dados=<JSON URL-encoded>&Menu=EmbedMaestro&App=Panel
```

**JSON do campo Dados:**
```json
{
  "TEmbedMaestro": {
    "Chave": "",
    "Titulo": "Nome do Embed",
    "CodMaestro": "25266",
    "NomeMenuPortal": "Nome no Portal do Solicitante",
    "NomeMenuPortalEnUs": "",
    "NomeMenuPortalEs": "",
    "OrdemMenuPortal": "",
    "NomeMenuOper": "Nome no Portal do Operador",
    "NomeMenuOperEnUs": "",
    "NomeMenuOperEs": "",
    "OrdemMenuOper": "",
    "App": "Panel",
    "NomeAbaOper": "",
    "NomeAbaOperEnUs": "",
    "NomeAbaOperEs": "",
    "OrdemAbaOper": "",
    "Modal": "1"
  }
}
```

| Campo | Tipo | Obrigatório | Descrição |
|-------|------|-------------|-----------|
| Chave | string | Sim | Vazio para criar, preenchido para editar |
| Titulo | string | Sim | Nome identificador do Embed |
| CodMaestro | string | Sim | Chave do Maestro associado |
| NomeMenuPortal | string | Não | Nome exibido na sidebar do Portal do Solicitante |
| NomeMenuPortalEnUs | string | Não | Nome em inglês (Portal Solicitante) |
| NomeMenuPortalEs | string | Não | Nome em espanhol (Portal Solicitante) |
| OrdemMenuPortal | string | Não | Ordem de exibição no Portal do Solicitante |
| NomeMenuOper | string | Não | Nome exibido na sidebar do Portal do Operador |
| NomeMenuOperEnUs | string | Não | Nome em inglês (Portal Operador) |
| NomeMenuOperEs | string | Não | Nome em espanhol (Portal Operador) |
| OrdemMenuOper | string | Não | Ordem de exibição no Portal do Operador |
| App | string | Sim | App onde será exibido (`"Panel"`, `"Ticket"`, etc.) |
| NomeAbaOper | string | Não | Nome da aba no operador |
| OrdemAbaOper | string | Não | Ordem da aba |
| Modal | string | Não | `"1"` para exibir como modal |

> **Nota:** O Embed pode ser exibido no Portal do Solicitante, no Portal do Operador, ou em ambos simultaneamente. Basta preencher os campos `NomeMenuPortal` e/ou `NomeMenuOper`.

> **Para obter o CodMaestro:** Use o endpoint de listar Maestros (`POST /Maestro/lista`) com `Ajax: "true"` para obter a lista de Maestros disponíveis.

---

### Editar Embed

Mesmo endpoint e formato de "Criar Embed", com `Chave` preenchida.

---

### Desativar Embed

**Método:** `PUT`
**Endpoint:** `/EmbedMaestro`

**Form Data:**
```
Chave=000033&Ativo=N&Json=%7B%7D&App=Panel
```

---

### Excluir Embed

**Método:** `DELETE`
**Endpoint:** `/EmbedMaestro`

**Form Data:**
```
Chave=000033&Json=%7B%7D&App=Panel
```

---

### Endpoints Auxiliares para Embeds

Para preencher campos do Embed, use estes endpoints auxiliares:

| Endpoint | Descrição |
|----------|-----------|
| `POST /Maestro/lista` (com `Ajax: "true"`) | Lista Maestros para associar |
| `POST /Departamentos/lista` (com `Ajax: "true"`) | Lista departamentos para permissões |
| `POST /Clientes/lista` (com `Ajax: "true"`) | Lista clientes |
| `POST /Locais/lista` (com `Ajax: "true"`) | Lista locais |

Todos seguem o mesmo padrão de form-data com `Menu=EmbedMaestro&Modal=EmbedMaestro`.

---

### Como o Embed funciona no Maestro

1. No Maestro associado, crie um bloco PARSE JSONata com o HTML (primeira linha: `<!DOCTYPE html>`)
2. Em um próximo bloco PARSE, defina o retorno com base64:
```json
{
  "type": "text/html",
  "base64": "{{PARSE_SeuParse.BASE64}}"
}
```
3. O HTML será renderizado no portal configurado

> **Atenção:** Use `"type": "text/html"` para renderização dentro do portal. Usar `"text/htm"` causa download ao invés de renderizar.

> **Embed externo (fora da plataforma):** Todo Maestro tem uma URL GET (campo `TokenGet`). Se no PARSE do HTML você usar `<!DOCTYPE htm>` (sem o `l`), o conteúdo será renderizável fora da plataforma via essa URL GET.

---

## APIs — Ações Rápidas

**Host:** `https://{prefixo}.desk.ms`

> Ações Rápidas permitem criar botões que executam um Maestro ou geram modais em diversos locais da plataforma.

### Criar Ação Rápida

**Método:** `PUT`
**Endpoint:** `/ARMaestro`

**Form Data:**
```
Dados=<JSON URL-encoded>&Menu=ARMaestro&App=Panel
```

**JSON do campo Dados:**
```json
{
  "TARMaestro": {
    "Chave": "",
    "Nome": "Nome da Ação Rápida",
    "URLMaestro": "URL do webhook do Maestro",
    "Tipo": "1",
    "JFiltros": "{\r\n    \"Grupos\": [\r\n        \"000006\"\r\n    ],\r\n    \"Icon\": \"paper-plane\",\r\n    \"Checkbox\": \"All\"\r\n}",
    "NomeEnUs": "",
    "NomeEs": ""
  }
}
```

| Campo | Descrição |
|-------|-----------|
| Nome | Nome exibido no botão |
| URLMaestro | URL do webhook do Maestro que será acionado |
| Tipo | Local onde a ação aparece (ver tabela abaixo) |
| JFiltros | JSON com filtros de grupo, ícone e checkbox |

**Estrutura do JFiltros:**
```json
{
  "Grupos": ["000001", "000002"],
  "Icon": "paper-plane",
  "Checkbox": "All"
}
```

| Campo JFiltros | Descrição |
|----------------|-----------|
| Grupos | Array de IDs de grupos que podem ver a ação rápida |
| Icon | Nome do ícone Font Awesome v4 (sem prefixo `fa fa-`). Ref: https://fontawesome.com/v4/icons/ |
| Checkbox | `"All"` = todos os chamados, `"One"` = apenas um, `"None"` = nenhum selecionado |

### Locais disponíveis (campo Tipo)

| Valor | Local | App |
|-------|-------|-----|
| 1 | Interação Avançada | Ticket |
| 8 | Lista de Chamados | Ticket |
| 16 | Lista de GMUDs | Ticket |
| 11 | Status | Ticket |
| 15 | Auto-Categorias | Ticket |
| 13 | Home | Ticket |
| 18 | Botão de Criar Chamados (Operadores) | Ticket |
| 24 | Botão de Interação Avançada em Chamados | Ticket |
| 23 | Botão de Criar GMUDs | Ticket |
| 25 | Botão de Interação Avançada em GMUDs | Ticket |
| 7 | Lista de Tarefas | Projetos |
| 14 | Lista de Projetos | Projetos |
| 3 | Lista de ICs | CMDB |
| 10 | Lista de Base de Conhecimento | Base de Conhecimento |
| 4 | Lista de Clientes | Empresas |
| 5 | Lista de Solicitantes | Empresas |
| 6 | Lista de Contratos | Empresas |
| 9 | Lista de Despesas | Despesas |
| 2 | Interação | Portal Solicitante |
| 12 | Lista de Chamados | Portal Solicitante |
| 17 | Criar Chamado (Portal do Solicitante) | Before |
| 21 | Criar Chamado (Portal do Operador) | Before |
| 22 | Interagir em Chamado (Portal do Operador) | Before |
| 19 | Edição de Abertura de Chamados (Portal do Operador) | Before |
| 20 | Categorização de Chamados (Portal do Operador) | Before |

### Listar Ação Rápida única

**Método:** `POST`
**Endpoint:** `/ARMaestro`

**Form Data:**
```
Chave=000002&OrigemID=&App=Panel
```

---

## APIs — Crons

**Host:** `https://{prefixo}.desk.ms`

> Crons são agendamentos que executam ações periodicamente. Podem chamar um Maestro específico (Tipo 2) ou executar uma requisição HTTP direta (Tipo 1).

### Listar todos os Crons

**Método:** `POST`
**Endpoint:** `/CronMaestro/lista`

**Form Data:**
```
Dados=<JSON URL-encoded>&App=Panel&Mobile=false
```

**JSON do campo Dados:**
```json
{
  "Pesquisa": "",
  "Ativo": "1",
  "Ordem": []
}
```

**Response:**
```json
{
  "root": [
    {
      "Chave": "000006",
      "Nome": "Cron Uso de Prefixo por cliente",
      "Tipo": 1,
      "ProximoEnvio": "2026-06-02 09:00:00"
    }
  ],
  "total": "6"
}
```

| Campo | Descrição |
|-------|-----------|
| Tipo | `1` = Requisição HTTP direta, `2` = Chama um Maestro |
| ProximoEnvio | Data/hora da próxima execução. `"? ? ? ? ? ?"` = desativado |

---

### Listar Cron único

**Método:** `POST`
**Endpoint:** `/CronMaestro`

**Form Data:**
```
Chave=000005&OrigemID=&App=Panel
```

**Response:**
```json
{
  "TCronMaestro": {
    "Chave": "000005",
    "Nome": "CRON_autenticacao",
    "Tipo": 2,
    "CodMaestro": "[]",
    "Request": "{JSON da requisição HTTP}",
    "ResponseModel": "{JSON do response model esperado}"
  },
  "TCron": {
    "Ativar": "S",
    "TimeZone": "America/Sao_Paulo",
    "Timer": "? * ? ? ? ?"
  }
}
```

| Campo (TCronMaestro) | Descrição |
|----------------------|-----------|
| Tipo | `1` = HTTP direto, `2` = Maestro |
| CodMaestro | Chave do Maestro associado (quando Tipo = 2). `"[]"` se HTTP direto |
| Request | JSON com method, header, body, url da requisição |
| ResponseModel | JSON com o modelo de resposta esperado |

| Campo (TCron) | Descrição |
|---------------|-----------|
| Ativar | `"S"` ativo, `"N"` inativo |
| TimeZone | Fuso horário (ex: `"America/Sao_Paulo"`) |
| Timer | Expressão cron: `"? * ? ? ? ?"` (segundo minuto hora dia mês diaSemana) |

---

### Criar Cron

**Método:** `PUT`
**Endpoint:** `/CronMaestro`

**Form Data:**
```
Dados=<JSON URL-encoded>&Menu=CronMaestro&App=Panel
```

**JSON do campo Dados:**
```json
{
  "TCronMaestro": {
    "Chave": "",
    "Nome": "Nome do Cron",
    "Tipo": "1",
    "Request": "{JSON da requisição HTTP}",
    "ResponseModel": "{JSON do response model}"
  },
  "TCron": {
    "Timer": "? * 3,4,5,15,17,27 3,9 * 24,36",
    "Ativar": "N",
    "TimeZone": "America/Sao_Paulo"
  }
}
```

> **Formato do Timer:** `segundo minuto hora diaMes mes diaSemana`
> - `?` = qualquer valor
> - `*` = todos os valores
> - Valores separados por vírgula para múltiplos

---

### Editar Cron

Mesmo formato de "Criar Cron", com `Chave` preenchida. Pode incluir `CodMaestro` para associar a um Maestro (Tipo 2).

---

### Desativar Cron

**Método:** `PUT`
**Endpoint:** `/CronMaestro`

**Form Data:**
```
Chave=000008&Ativo=N&Json=%7B%7D&App=Panel
```

> Para reativar, envie `Ativo=S`.

---

### Excluir Cron

**Método:** `DELETE`
**Endpoint:** `/CronMaestro`

**Form Data:**
```
Chave=000007&Json=%7B%7D&App=Panel
```

---

### Endpoint Auxiliar: Listar Maestros para Cron

Para associar um Cron a um Maestro, use:
- `POST /Maestro/lista` com `Ajax: "true"`, `Menu=CronMaestro`, `Modal=CronMaestro`

---

### Connector Models (Templates HTTP)

Templates pré-definidos de requisições HTTP disponíveis para Crons e Maestros.

**Endpoint:** `POST /Maestro/connectormodel`

**Form Data:**
```
Dados=<JSON URL-encoded com Ajax: "true">&Menu=CronMaestro&Modal=CronMaestro&Name=TCronMaestro[ConnectorModel]&App=Panel
```

**Response:** Array de templates com `id` (base64 do request/response model) e `text` (nome do template).

**Templates disponíveis incluem:**
- Link Upload, OCR PDF/Image
- Send Message (Teams, Discord, Rocket Chat, Google Chat, Slack, Telegram)
- Authorization (Desk Manager, HMAC, NTLM, Bearer, Basic)
- Database (SQL Server, PostgreSQL, MariaDB, MySQL)
- Maestro SQL (JSON, CSV, XLSX, XLS)
- Maestro Storage (Add/Update, Get, Delete, Refresh)
- Maestro SMTP (Basic, Advanced)
- Maestro Static IP / Static IP Brasil
- Maestro HTTP async
- Maestro Base64 to URL / URL to Base64
- Maestro JSON EXTRACT
- Maestro Files
- LDAP (Listar, Adicionar, Editar, Trocar Senha)
- IA (Sem Memória, Com Memória, Vision, Audio To Text, Text To Audio, Base de Conhecimento)
- DM-LM Message, BOT Message Async
- ServiceTag (Acer, Dell)
- CRUD completo de: Notificações, Auto-Categorias, Frases Prontas, Agendamentos, Categorias, Sub-Categorias, Causas, Status, Solicitações, Forma de Atendimento, Tipo de Ocorrências, Tipos, Observador Padrão, Chamados (Portal Solicitante e Operador), GMUDs, Chamado Programado, Notificações Programadas, Tarefas, ICs, Inventário, Centro de Custo, Contratos, Clientes, Solicitantes, Departamentos, Locais, Tipo de Suporte, Grupo de Empresas, Modelo de Contratos, Pesquisa Satisfação, Despesas, Documentos, DeskCoins, Avaliação Técnica, Avaliação, Operadores, Gerente Operador, Grupos, Funções, Cargos, Competências, Estado Civil, Habilitação, Liberação IP, Campos Extras, Relatórios, Labels (Contratos e Base de Conhecimento), Lista de Spam, Ícones para Blocos, Notas, Tipo de Suporte, Tarefas Programadas, Squads, Slide Show, Tags, Projetos, Grupo de Aprovadores, Valores DeskCoins, Frases Prontas Internas, Chamados Filhos em Cascata, Automação de Status, Automação de Problemas, Automação de Tarefas, Projetos Horas, Área de ICs, Status de ICs, Ativos, SubAtivos, Modelo de ICs, SLA, Status de SLA, Feriados, Jornada de Trabalho, Ponto

> Para usar um template, decodifique o `id` (base64) para obter o JSON com `request` e `response_model` pré-configurados.

---

## APIs — Logs de Execução

**Host:** `https://{prefixo}.desk.ms`

> Logs permitem visualizar todas as requisições (request e response) de cada execução de um Maestro. Útil para debug sem precisar usar o endpoint Lambda de `/config.log`.

### Listar Logs de um Maestro

**Método:** `POST`
**Endpoint:** `/Logs/lista`

**Requer:** Cookies de sessão autenticada (não funciona com token de API).

**Cookies necessários:** `deskmanager`, `AWSELB`, `AWSELBCORS`, `pcdeskmanager`, `prefixo`

**Form Data:**
```
Chave=024395&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel
```

| Campo | Tipo | Descrição |
|-------|------|-----------|
| Chave | string | Chave do Maestro |
| Local | string | `"Maestro"` |
| Item | string | Vazio para todos, ou ID do bloco para filtrar |
| Extra | string | Vazio |
| Aba | string | `"Aba4Maestro"` |
| App | string | `"Panel"` |

**Exemplo curl:**
```bash
curl 'https://{prefixo}.desk.ms/Logs/lista' \
  -H 'Content-Type: application/x-www-form-urlencoded; charset=UTF-8' \
  -H 'X-Requested-With: XMLHttpRequest' \
  -b 'deskmanager=SESSION_ID; AWSELB=ELB_COOKIE; AWSELBCORS=ELB_COOKIE; pcdeskmanager=PC_SESSION; prefixo={prefixo}' \
  --data-raw 'Chave=024395&Local=Maestro&Item=&Extra=&Aba=Aba4Maestro&App=Panel'
```

> **Nota:** Este endpoint requer sessão web autenticada (cookies do browser) e não funciona com o token de API (`Authorization` header). Oriente a pessoa a usar os cookies somente em seu ambiente local. Nunca solicite que ela envie os valores dos cookies, nunca os exiba em respostas e nunca os persista em arquivos ou logs.

---

## Boas Práticas e Padrões Reais

### Contexto dos Portais

A Desk Manager tem dois portais:
- **Portal do Operador** — Usado pela equipe interna (operadores, gerentes, administradores)
- **Portal do Solicitante** — Usado pelos clientes/usuários externos

Quando um Embed é acessado, o Maestro recebe automaticamente no `BEGIN_init`:
- **Portal do Operador:** `operador_cod` (código do operador logado)
- **Portal do Solicitante:** `usuario_cod` (código do solicitante) + `cliente_cod` (código da empresa/cliente)

> Exemplo: uma pessoa solicitante vinculada a uma empresa cliente. `usuario_cod` = ID do solicitante e `cliente_cod` = ID da empresa cliente.

Use `$exists({{BEGIN_init.operador_cod}})` no CASE para detectar se o acesso veio do Portal do Operador.

---

### Padrão 1: CASE Router (Roteamento por Ação)

Todos os maestros complexos usam um campo `case` no `BEGIN_init` para rotear a execução:

```
BEGIN_init → PARSE_Auth → CASE_Acao_1 → ...
                        → CASE_Acao_2 → ...
                        → CASE_Embed → PARSE_HTML → PARSE_Render
```

O frontend (Embed HTML) envia `{ "case": "nome_da_acao" }` via POST para o webhook do Maestro, e o CASE correspondente é executado.

**Exemplo de statement do CASE:**
```
{{BEGIN_init.case}} = "carregar_precos"
```

---

### Padrão 2: Autenticação via Cron

Quase todos os maestros usam um Cron compartilhado (`CRON_autenticacao`) que renova o token de autenticação da API periodicamente. O token fica disponível no fluxo como:

```
{{CRON_autenticacao.access_token}}
```

O segundo bloco do Maestro geralmente é um `PARSE_Auth` que extrai esse token:
```json
{"access_token": {{CRON_autenticacao.access_token}}}
```

---

### Padrão 3: Constantes Bem Definidas

Use constantes (`CST_`) para:
- **URL do Maestro:** `CST_Maestro_Url` — URL do webhook para o frontend chamar
- **Prefixo:** `CST_Prefixo` — Identificador do ambiente (ex: `{prefixo}`)
- **IDs de Tables:** `CST_Tables_Precos`, `CST_Tables_Auditoria`, etc.
- **IDs externos:** `CST_Google_Template_ID`, `CST_Chamado_Grupo`, etc.

Isso evita hardcoding e facilita manutenção.

---

### Padrão 4: Embed como Último CASE

O Embed HTML é sempre o último CASE no fluxo. Quando o Maestro detecta que é um acesso de portal (via `operador_cod` ou `usuario_cod`), renderiza o HTML:

```
CASE_Embed (statement: $exists({{BEGIN_init.operador_cod}}))
  → PARSE_HTML (contém o HTML completo com <!DOCTYPE html>)
  → PARSE_Render (retorna {"type": "text/html", "base64": {{PARSE_HTML.BASE64}}})
```

Para Embeds com dois portais:
```
CASE_Embed_Admin → PARSE_HTML_Admin → PARSE_Render_Admin  (Operador)
CASE_Embed → PARSE_HTML → PARSE_Render  (Solicitante)
```

---

### Padrão 5: Nomenclatura de Blocos

Siga o padrão observado nos maestros reais:

| Prefixo | Uso | Exemplo |
|---------|-----|---------|
| `HTTP_` | Requisições HTTP | `HTTP_Load_Precos`, `HTTP_Save_Proposta` |
| `PARSE_` | Transformação de dados | `PARSE_Format_Lista`, `PARSE_Build_Save` |
| `CASE_` | Roteamento condicional | `CASE_Carregar_Precos`, `CASE_Embed` |
| `IF_` | Condição binária | `IF_Area_Found` |
| `LOOP_` | Iteração | `LOOP_Processar_Items` |

Nomes devem ser descritivos e indicar a ação: `HTTP_Buscar_Operador`, `PARSE_Gerar_Slide`, `CASE_Aprovar_Proposta`.

---

### Padrão 6: Fluxo Típico de um Maestro com Embed

```
1. BEGIN_init (recebe dados do frontend ou webhook)
2. PARSE_Auth (obtém token do CRON)
3. CASE_Acao_1 → HTTP → PARSE (carregar dados)
4. CASE_Acao_2 → PARSE → HTTP → PARSE (salvar dados)
5. CASE_Acao_N → ... (outras ações)
6. CASE_Embed → PARSE_HTML → PARSE_Render (renderizar interface)
```

---

### Padrão 7: Auditoria

Maestros que manipulam dados sensíveis incluem um Table de auditoria (`CST_Tables_Auditoria`) e um CASE dedicado:
```
CASE_Registrar_Auditoria → PARSE_Build_Audit → HTTP_Log_Auditoria
```

---

### Padrão 8: Interação com Chamados

Maestros que precisam abrir chamados automaticamente (como Parcerias) armazenam nas constantes:
- `CST_Chamado_Assunto`
- `CST_Chamado_Solicitacao`
- `CST_Chamado_TipoOcorrencia`
- `CST_Chamado_Impacto`
- `CST_Chamado_Urgencia`
- `CST_Chamado_Grupo`

E usam `HTTP_Abre_Chamado` com a API `https://api.desk.ms/ChamadosSuporte`.

---

## Regras de Validação

- Nunca criar um Bloco sem antes ter um Maestro criado.
- Nunca criar um Embed sem associar a um Maestro existente.
- Sempre validar se o token está funcionando antes de executar operações.
- Se uma API retornar erro, informar o usuário e perguntar se deseja tentar novamente.
- Constantes devem ser definidas no nível do Maestro para reutilização nos blocos.

---

## Debug e Execução de Maestros

### Executar um Maestro (Webhook)

Para acionar um Maestro externamente, faça um POST para a URL do webhook (campo `Token` do Maestro):

**URL:** `https://{host_webhook_do_maestro}/?token={token_do_maestro}`

**Headers:**
```
Content-Type: application/json
```

**Body (simulando acesso do Portal do Operador):**
```json
{
  "prefixo": "{prefixo}",
  "operador_cod": "9",
  "perfil_cod": "4",
  "grupo_cod": "6",
  "idioma": "pt_br",
  "modo_escuro": "0",
  "MAESTRO_PARAMS": {
    "token": "{token_do_maestro}",
    "prefixo": "{prefixo}",
    "codigo": "{chave_do_maestro}",
    "get": "true"
  }
}
```

> O parâmetro `realtime=9` na URL ativa o modo de execução em tempo real para debug.

**Body (simulando chamada de ação via frontend):**
```json
{
  "case": "carregar_precos"
}
```

---

### Ver Log de Execução de um Bloco

Para ver o resultado de um bloco específico após a execução:

**URL:** `https://{host_webhook_do_maestro}/config.log?realtime=9&token={token_do_maestro}`

**Headers:**
```
Content-Type: application/json
```

**Body:**
```json
{
  "fluxo": "PARSE_Render"
}
```

> Substitua `"PARSE_Render"` pelo nome do bloco que deseja inspecionar. Retorna o output daquele bloco na última execução.

---

### Fluxo de Debug

1. Execute o Maestro via webhook com os dados de teste
2. Use `/config.log` para inspecionar o resultado de cada bloco
3. Identifique onde o fluxo falhou ou retornou dados inesperados
4. Corrija o bloco problemático e re-execute


---

## Manipulação do Campo Fluxo

O campo Fluxo usa encoding: **Base64( URL-encode( JSON ) )**

### Encoding

```
Fluxo = Base64( URL-encode( JSON_do_fluxo ) )
```

Passos:
1. Monte o JSON do fluxo: `{"config":[...],"tree":"...","constants":[...],"cron":[...]}`
2. URL-encode esse JSON: `%7B%22config%22...`
3. Base64-encode o resultado: `JTdCJTIyY29uZmlnJTIy...`
4. Coloque como valor do campo `Fluxo` no JSON do `TMaestro`
5. URL-encode o JSON completo do `Dados`
6. Envie como form-data: `Dados={encoded}&Menu=FluxoMConstrutor&App=Ticket`

### Limite de tamanho

- Token de API: limite ~150KB no payload
- Para payloads maiores: usar cookies de sessão web do browser
- Cookies necessários: `deskmanager`, `AWSELB`, `AWSELBCORS`, `pcdeskmanager`, `prefixo`

### Código Python completo

```python
import requests, json, urllib.parse, base64

# 1. Ler o Maestro
resp = requests.post('https://{prefixo}.desk.ms/Maestro', headers=headers,
    data={'Dados': json.dumps({'Chave': '025436'}), 'Origem': 'Construtor', 'App': 'Ticket'})
fluxo = json.loads(resp.json()["TMaestro"]["Fluxo"])

# 2. Modificar o fluxo
fluxo["tree"] = "novo_tree_aqui"

# 3. Encode: JSON -> URL-encode -> Base64
fluxo_json = json.dumps(fluxo, ensure_ascii=False)
fluxo_urlencoded = urllib.parse.quote(fluxo_json, safe='')
fluxo_base64 = base64.b64encode(fluxo_urlencoded.encode('utf-8')).decode('utf-8')

# 4. Montar e enviar
dados_obj = {"TMaestro": {"Chave": "025436", "Fluxo": fluxo_base64, "Panel": "FluxoMConstrutor"}}
dados_json = json.dumps(dados_obj)
dados_encoded = urllib.parse.quote(dados_json, safe='')
body = f"Dados={dados_encoded}&Menu=FluxoMConstrutor&App=Ticket"

resp = requests.put('https://{prefixo}.desk.ms/Maestro', data=body, headers=headers)
```

### Regras

1. Sempre faça backup antes de alterar o Fluxo
2. Nunca use PowerShell para manipular o Fluxo — use exclusivamente Python
3. Use cookies de sessão para payloads > 150KB (Maestros com HTML de Embed)

### Leitura vs Escrita do Fluxo

A API tem comportamentos diferentes para leitura e escrita:

- **Leitura** (`POST /Maestro` com `Origem=Construtor`): o campo `Fluxo` retorna como **JSON direto**. Basta fazer `json.loads(d['TMaestro']['Fluxo'])`.
- **Escrita** (`PUT /Maestro` com `Menu=FluxoMConstrutor`): o campo `Fluxo` deve ser enviado como **Base64(URL-encode(JSON))**.

```python
# Leitura
fluxo = json.loads(resp.json()['TMaestro']['Fluxo'])

# Escrita
fluxo_base64 = base64.b64encode(urllib.parse.quote(json.dumps(fluxo, ensure_ascii=False), safe='').encode('utf-8')).decode('utf-8')
```

### Constantes são gerenciadas separadamente do Fluxo

Constantes (`TMaestroConstante`) são adicionadas/editadas via `PUT /Maestro` com `Menu=Maestro&App=Panel`, não via `FluxoMConstrutor`. O campo `Fluxo` pode ficar vazio nesse request.

```python
dados_obj = {
    "TMaestro": {
        "Chave": "025436",
        "Nome": "Nome do Maestro",
        "Descricao": "Descricao",
        "PermPerf": [""]
    },
    "TMaestroConstante": [
        {"Chave": "", "key": "CST_Nova", "value": "valor", "Ex": "0"}
    ]
}
# Enviar com Menu=Maestro&App=Panel
```

Para editar uma constante existente, preencha a `Chave` dela. Para criar nova, deixe `Chave` vazio.

---

## Padrão recomendado para blocos Python (aprendido em 2026-08-06)

Os Maestros mais recentes e mais robustos deste ambiente (ex: RFQ - Operações de Cotação) seguem um padrão que evita várias armadilhas documentadas abaixo. **Prefira este padrão a partir de agora:**

```python
#python,resultado!
def logica(memoria):
    def _api(memoria):
        t = memoria.get("PARSE_Authorization", {}).get("Authorization", "")
        return {"Authorization": t, "Content-Type": "application/json"}
    def _rows(H, tid, q=""):
        import requests
        r = requests.post("https://api.desk.ms/TablesMaestro%d/lista" % tid, headers=H, json={"Pesquisa": q, "Ativo": "1"}, timeout=30)
        try:
            return (r.json() or {}).get("root") or []
        except Exception:
            return []
    def _put(H, tid, row):
        import requests
        return requests.put("https://api.desk.ms/TablesMaestro%d" % tid, headers=H, json={"TTableMaestro": row}, timeout=30)

    H = _api(memoria)
    out = {"ok": "N", "erro": ""}
    try:
        # ... logica ...
        out["ok"] = "S"
    except Exception as e:
        out["erro"] = str(e)[:200]
    return out
resultado = logica(memoria)
```

Por quê:
- **Nunca use constantes `CST_*` para URLs de Table.** Monte a URL direto com `"https://api.desk.ms/TablesMaestro%d" % id` (número da Table). As constantes de Table demonstraram não resolver de forma confiável em pelo menos um Maestro testado, sem causa raiz identificada — este padrão evita o problema por completo.
- **`#python,<nome>!` + variável explícita no final** (`resultado = logica(memoria)`) evita vazar todas as variáveis locais do bloco — inclusive tokens de autenticação — na resposta do webhook. O nome após a vírgula pode ser qualquer identificador (`resultado`, `response`, etc.), não precisa ser literalmente `response`.
- Padronize a resposta como `{"ok": "S"/"N", "erro": "..."}` (+ campos específicos) — facilita o front-end tratar sucesso/erro de forma uniforme.
- Envolver a lógica principal num `try/except` amplo, capturando qualquer erro em `out["erro"]`, evita que uma falha de API externa quebre o bloco inteiro sem explicação.

## Troubleshooting — Problemas Conhecidos

### Tables retornando vazio ou erro de permissão

**Sintoma:** Um bloco HTTP que consulta um Table (ex: `TablesMaestro101/lista`) retorna vazio `{}` ou erro, enquanto outros Tables (ex: `TablesMaestro97/lista`) funcionam normalmente com a mesma estrutura de request.

**Causa:** As permissões (TPerms) do Table ficam em estado inconsistente após editar a estrutura (adicionar/remover colunas) via API. A causa raiz mais comum é **reenviar `TPerms` no formato que a leitura retorna** — a leitura (`POST /TablesCMaestro` com `Chave`) devolve `CodPerfil` como JSON stringificado (ex.: `"[{\"4\":\"Administrador\"}]"`), mas a **escrita espera o formato simples** `CodPerfil: "4"`. Reenviar o formato stringificado corrompe as permissões.

**Sintoma exato:** após a edição, `POST /TablesMaestro{ID}/lista` passa a responder `{"erro":"Este método não pode ser acessado diretamente."}` (ou `total: null` / sem `root`), embora os dados não tenham sido perdidos.

**Solução A (via API, sem Painel):** reenviar a edição do Table (`PUT /TablesCMaestro`, `Menu=TablesCMaestro&App=Panel`) com `TPerms` no **formato simples**, um item por perfil:
```json
"TPerms": [
  {"CodPerfil":"4","criar":"S","editar":"S","excluir":"S","exportar":"S","tipoview":"0","operador":"","Ex":"0"},
  {"CodPerfil":"5", "...": "..."},
  {"CodPerfil":"6", "...": "..."}
]
```
(`4`=Administrador, `5`=Gerente, `6`=Operador). Isso "reseta" as permissões e o Table volta a responder via API imediatamente.

**Solução B (via Painel):** Tables → Editar → remover o perfil de permissão → adicionar novamente → Salvar.

> **Boa prática ao adicionar colunas via API:** envie sempre `TColunas` com as colunas existentes (com seu `name` `Campo26`+) seguidas das novas (`name: ""`), e `TPerms` no formato simples. Verifique logo após com `/lista` se os registros ainda retornam.

> **Nota:** Esse problema ocorre silenciosamente — a API do Maestro não retorna erro explícito no fluxo, apenas dados vazios.

### Blocos adicionados ao config mas não executam

**Sintoma:** Um CASE está no `config` e no `tree` mas nunca é atingido (retorna "500-FALSE" para todos os CASEs).

**Causas possíveis:**
1. O bloco foi adicionado ao `tree` mas não ao `config` (ou vice-versa) — pode acontecer quando duas atualizações são feitas em sequência e a segunda lê o fluxo antes da primeira propagar
2. O `response_model` está ausente em um bloco PARSE que usa JSONata — sem response_model, o bloco executa mas retorna `{}` ao invés dos dados

**Solução:** Sempre verificar que:
- O bloco existe no `config` (array de blocos)
- O bloco existe no `tree` (string de hierarquia)
- Aguardar 3-5 segundos entre atualizações para garantir propagação

### Ordem dos blocos no tree afeta o retorno

**Sintoma:** O Maestro retorna o output do último bloco executado na cadeia. Se um bloco de auditoria (HTTP_Log) é o último, o retorno será a chave do registro de auditoria ao invés do resultado esperado.

**Solução:** Garantir que o bloco PARSE de resposta (ex: `PARSE_Resp_Aprovar`) seja o ÚLTIMO na cadeia do tree. Exemplo correto:
```
CASE_Aprovar → PARSE_Build → HTTP_Aprovar → PARSE_Build_Audit → HTTP_Log_Audit → PARSE_Resp_Aprovar
```
O `PARSE_Resp_Aprovar` deve ser filho do último HTTP, não do primeiro.

### Token de autenticação vs Cookies de sessão

- **Token de API** (`Authorization: token`): Funciona para leitura e escrita de dados (Tables, Maestros), mas tem limite de payload ~150KB para PUT no Fluxo
- **Cookies de sessão** (browser): Sem limite de payload, mas expiram após inatividade (~30min). Necessários para atualizar Maestros com HTML grande
- **Webhook** (Lambda URL): Sempre funciona para executar o Maestro, não expira. O token do webhook é fixo por Maestro

### Python no Maestro — Escopo de variáveis

**Sintoma:** Código Python com variáveis no escopo global (fora de funções) pode dar erro `name 'variavel' is not defined` mesmo que a variável esteja definida acima no código.

**Causa:** O ambiente Python do Maestro tem comportamento diferente com escopo global quando o código é longo ou usa condicionais complexos (`if/else` com múltiplos níveis de aninhamento).

**Solução:** Sempre encapsular a lógica em uma função e chamar no final:
```python
#python,resultado!

def minha_logica(memoria):
    import requests
    # toda a lógica aqui dentro
    return {"sucesso": True}

resultado = minha_logica(memoria)
```

> **Regra:** Para blocos PARSE Python com mais de 5-10 linhas ou que fazem chamadas HTTP, SEMPRE use uma função. O `import` deve ficar DENTRO da função.

### API de Notificações — Campos obrigatórios

A API `PUT /Notificacoes` requer campos específicos que não são óbvios:

```json
{
    "TNotificacao": {
        "Chave": "",
        "CodUsuario": ["58"],
        "Assunto": "Titulo do email",
        "Conteudo": "<html>conteudo</html>",
        "DataInicial": "02-06-2026",
        "HoraInicial": "00:00",
        "EnviarEmail": "on",
        "DataFinal": "02-06-2026",
        "HoraFinal": "23:59"
    }
}
```

**Atenção:**
- `CodUsuario` é um **array** de chaves de solicitantes (não `CodDestinatario`)
- `Assunto` é o título do email (não `Titulo`)
- `DataInicial` formato `dd-mm-yyyy` (com traços, não barras)
- `HoraInicial`/`HoraFinal` formato `HH:MM` (não `Hora`)
- `EnviarEmail: "on"` é obrigatório para enviar por email
- `DataFinal` e `HoraFinal` também obrigatórios

**Fluxo completo:** Criar → Enviar (`PUT /Notificacoes/enviaragora` com `Chave=X&App=Ticket`) → Deletar (`DELETE /Notificacoes` com `{"Chave": "X"}`)

### Salvar metadados (Menu=Maestro) corrompe o sinal `+` dentro do Fluxo

**Sintoma:** Após atualizar apenas metadados do Maestro (ex.: trocar `Nome`/`Descricao`) via `PUT /Maestro` com `Menu=Maestro&App=Panel`, blocos do fluxo passam a falhar de forma sutil: código Python quebra (`+` é operador de soma/concatenação), JavaScript de Embed quebra (concatenação de strings com `+`), e headers como `application/xhtml+xml` ficam inválidos.

**Causa:** Mesmo **sem enviar o campo `Fluxo`** no payload de metadados, o servidor **re-serializa o Fluxo armazenado** e, nesse processo, decodifica todos os literais `+` como espaço (` `) — comportamento típico de decodificação `application/x-www-form-urlencoded` onde `+` representa espaço. O número de caracteres não muda (cada `+` vira um único espaço), então a corrupção é silenciosa.

**Detecção:** Compare uma assinatura do `config` antes/depois (hash do `json.dumps(config, sort_keys=True)`) e a **contagem de `+`**. Se o hash mudou mas `tree`/`constants` permanecem iguais e a contagem de `+` caiu para 0, foi essa corrupção.

**Solução / mitigação:**
1. **Sempre** faça backup do Fluxo antes de qualquer save (inclusive saves de metadados).
2. Após salvar metadados via `Menu=Maestro`, **reescreva o Fluxo correto** via `Menu=FluxoMConstrutor&App=Ticket`. O encoding documentado `Base64(urllib.parse.quote(json, safe=''))` converte `+` em `%2B`, preservando-o (o `quote` com `safe=''` é essencial; não use `+` cru no corpo).
3. Verifique ao final que a contagem de `+` e o hash do `config` batem com o backup.

```python
import urllib.parse, base64, json
fluxo_json = json.dumps(fluxo, ensure_ascii=False)
fluxo_urlenc = urllib.parse.quote(fluxo_json, safe='')   # '+' -> %2B (preserva)
assert '+' not in fluxo_urlenc
fluxo_b64 = base64.b64encode(fluxo_urlenc.encode('utf-8')).decode('utf-8')
```

> **Regra prática:** trocar `Nome`/`Descricao` de um Maestro cujo Fluxo contém `+` exige reescrever o Fluxo logo em seguida. Se possível, prefira validar com hash + contagem de `+` a cada operação de escrita.

### Ler a configuração (colunas) de um Table específico

**Endpoint não óbvio:** para obter os rótulos reais das colunas de um Table (e mapear `Campo26`, `Campo27`, … para nomes legíveis), use a leitura única:

**Método:** `POST` · **Endpoint:** `/TablesCMaestro` · **Form Data:** `Chave=000111&OrigemID=&App=Panel`

**Response:**
```json
{
  "TTableCMaestro": { "Chave": "000111", "Titulo": "Bolao - Jogos" },
  "TColunas": [
    { "name": "Campo26", "type": "text", "label": "jogo_id" },
    { "name": "Campo27", "type": "text", "label": "mandante" }
  ]
}
```

> Útil para descobrir o mapeamento coluna→significado sem inspecionar o código dos blocos. O `name` (`Campo26`+) é o que vai nos requests de dados; o `label` é só exibição.

---

## Referência completa da API oficial (api.desk.ms)

O catálogo completo das **439 APIs oficiais documentadas** da Desk Manager (host `https://api.desk.ms`, todas exigindo `Authorization: {token}` no header) está em `references/api-oficial.md`, dentro desta mesma skill. Ele cobre mais de 100 entidades — Agendamentos, Ativos, Automações, Avaliações, Base de Conhecimento, Cargos, Categorias, Chamados (Operador e Portal), Clientes, Contratos, Departamentos, Despesas, GMUDs, Grupos, ICs, Notificações, Operadores, Projetos, SLA, Solicitantes, Tarefas, e demais — cada uma com endpoints de Lista, Dados, Salvar (Simples/Completa), Ativar/Desativar e Deletar.

**Não carregue esse arquivo inteiro de uma vez** (tem ~550KB). Em vez disso:
1. Use `grep` (ou busca de conteúdo) por `^## {Nome da Entidade}` em `references/api-oficial.md` para localizar a seção da entidade desejada.
2. Leia apenas o trecho relevante (a seção começa no `##` encontrado e vai até o próximo `##`).
3. Para consumir essas APIs oficiais **dentro de um Maestro**, use um bloco HTTP apontando para `https://api.desk.ms{endpoint}` com o header `Authorization` contendo o token — obtido via `POST /Login/autenticar` (veja seção Autenticação acima), tipicamente automatizado por um Cron de autenticação (Padrão 2 em Boas Práticas).

---
