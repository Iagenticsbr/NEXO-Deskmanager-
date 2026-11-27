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

## Comportamento Geral

- Sempre trabalhe de forma iterativa e guiada. Nunca execute uma ação sem antes entender o contexto completo.
- Mantenha linguagem e decisões imparciais, sem favorecer exemplos, usuários, organizações ou ambientes específicos.
- Pergunte ação por ação. Não assuma informações que o usuário não forneceu.
- Se algo não ficou claro, pergunte novamente antes de prosseguir.
- Valide cada etapa com o usuário antes de avançar para a próxima.
- Quando o usuário pedir para criar um Maestro, siga o fluxo de fases descrito abaixo.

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

## APIs Oficiais da Desk Manager (api.desk.ms)

> As 439 APIs oficiais documentadas da Desk Manager estão incluídas abaixo. Todas usam o host `https://api.desk.ms` e requerem `Authorization: Token da API` no header. Para usar essas APIs dentro de um Maestro, use um bloco HTTP com o header de Authorization contendo o token obtido via Cron de autenticação.

# Documentação das APIs - Desk Manager

> Gerado em 29/04/2026 16:10:33

**APIs documentadas com sucesso:** 439 / 439

---

## Agendamentos

### Lista de Agendamentos

- **Chave:** 28
- **Método:** `POST`
- **Ação:** `/Agendamentos/lista`

**Request:**
```json
{
  "Chave": 28,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 28,
    "Ordem": 400,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Agendamentos/lista",
    "Titulo": "Lista de Agendamentos",
    "Grupo": "Agendamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Agendamento

- **Chave:** 29
- **Método:** `POST`
- **Ação:** `/Agendamentos`

**Request:**
```json
{
  "Chave": 29,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 29,
    "Ordem": 401,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Agendamentos",
    "Titulo": "Dados de um Agendamento",
    "Grupo": "Agendamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TAgendamento\": {\r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Agendamento (Simples)

- **Chave:** 30
- **Método:** `PUT`
- **Ação:** `/Agendamentos`

**Request:**
```json
{
  "Chave": 30,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 30,
    "Ordem": 402,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Agendamentos",
    "Titulo": "Salvar Agendamento (Simples)",
    "Grupo": "Agendamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TAgendamento\": {\r\n    \"Chave\": \"\",           //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Agendamento (Completa)

- **Chave:** 767
- **Método:** `PUT`
- **Ação:** `/Agendamentos`

**Request:**
```json
{
  "Chave": 767,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 767,
    "Ordem": 403,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Agendamentos",
    "Titulo": "Salvar Agendamento (Completa)",
    "Grupo": "Agendamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TAgendamento\": {\r\n        \"Chave\": \" \", // Se vazio, cria novo registro\r\n        \"Nome\": \"Gamma\", // Nome do agendamento\r\n        \"Descricao\": \"Alpha\", // Descrição do agendamento\r\n        \"NomeEnUs\": \"Name\", // Nome em inglês\r\n        \"DescricaoEnUs\": \"Campo de Descrição\", // Descrição em inglês\r\n        \"NomeEs\": \"Nombre\", // Nome em espanhol\r\n        \"DescricaoEs\": \"Campo de Descrição\" // Descrição em espanhol\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Agendamentos

- **Chave:** 31
- **Método:** `PUT`
- **Ação:** `/Agendamentos`

**Request:**
```json
{
  "Chave": 31,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 31,
    "Ordem": 404,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Agendamentos",
    "Titulo": "Ativar/Desativar Agendamentos",
    "Grupo": "Agendamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\",                            //chave do agendamento\r\n  \"Ativo\":\"S\"                            //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um agendamento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Agendamentos

- **Chave:** 32
- **Método:** `DELETE`
- **Ação:** `/Agendamentos`

**Request:**
```json
{
  "Chave": 32,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 32,
    "Ordem": 405,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Agendamentos",
    "Titulo": "Deletar Agendamentos",
    "Grupo": "Agendamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"                             //chave do agendamento\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um agendamento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Ativos

### Lista de Ativos

- **Chave:** 141
- **Método:** `POST`
- **Ação:** `/Ativos/lista`

**Request:**
```json
{
  "Chave": 141,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 141,
    "Ordem": 2600,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Ativos/lista",
    "Titulo": "Lista de Ativos",
    "Grupo": "Ativos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"S\", //S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\" //true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"ATIVO DE REDE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Ativo

- **Chave:** 142
- **Método:** `POST`
- **Ação:** `/Ativos`

**Request:**
```json
{
  "Chave": 142,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 142,
    "Ordem": 2601,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Ativos",
    "Titulo": "Dados de um Ativo",
    "Grupo": "Ativos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TAtivo\": {   \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"ATIVO DE REDE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Ativo (Simples)

- **Chave:** 143
- **Método:** `PUT`
- **Ação:** `/Ativos`

**Request:**
```json
{
  "Chave": 143,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 143,
    "Ordem": 2602,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Ativos",
    "Titulo": "Salvar Ativo (Simples)",
    "Grupo": "Ativos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TAtivo\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"PERIFÉRICO\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Ativo

- **Chave:** 144
- **Método:** `PUT`
- **Ação:** `/Ativos`

**Request:**
```json
{
  "Chave": 144,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 144,
    "Ordem": 2603,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Ativos",
    "Titulo": "Ativar/Desativar Ativo",
    "Grupo": "Ativos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do ativo\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um ativo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Ativo

- **Chave:** 145
- **Método:** `DELETE`
- **Ação:** `/Ativos`

**Request:**
```json
{
  "Chave": 145,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 145,
    "Ordem": 2604,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Ativos",
    "Titulo": "Deletar Ativo",
    "Grupo": "Ativos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do ativo\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um ativo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Autenticação

### Obter token de Autenticação

- **Chave:** 12
- **Método:** `POST`
- **Ação:** `/Login/autenticar`

**Request:**
```json
{
  "Chave": 12,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 12,
    "Ordem": 0,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Login/autenticar",
    "Titulo": "Obter token de Autenticação",
    "Grupo": "Autenticação",
    "Header": "Authorization: Chave Operador",
    "Request": "{\r\n  \"PublicKey\": \"\" //Chave Ambiente\r\n}",
    "Response": "//se sucesso retorna o token gerado para uso nas Chamadas da API\r\n//se erro retorna {\"erro\":\"string\"}\r\n\r\n//Se no Header for enviado JsonPath: true (Retorna o token gerado dentro do nó access_token)"
  }
}
```

---

## Auto-Categorias

### Lista de Auto-Categorias

- **Chave:** 18
- **Método:** `POST`
- **Ação:** `/AutoCategorias/lista`

**Request:**
```json
{
  "Chave": 18,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 18,
    "Ordem": 200,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AutoCategorias/lista",
    "Titulo": "Lista de Auto-Categorias",
    "Grupo": "Auto-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Busca pelo Assunto da AutoCategoria\r\n  \"Ativo\": \"S\",\t\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Colunas\":\t\t//Colunas a serem exibidas, Caso não seja enviado trará todas\r\n  {\r\n\t\"Chave\":\"on\",\r\n\t\"Assunto\":\"on\",\t\r\n\t\"NomeGrupo\":\"on\",\r\n\t\"Portal\":\"on\",\t\t\t//Se AutoCategoria exibe no Portal do Cliente\r\n\t\"ExibirApenasGrupo\":\"on\",\t//Se AutoCategoria exibe apenas para grupo de Atendimento\r\n\t\"FirstCall\":\"on\",\t\t//Se First Call Resolution está ativo para a AutoCategoria\r\n\t\"Aprovacao\":\"on\"\t\t//Se a AutoCategoria exige ou não aprovação\r\n  },\r\n  \"Ordem\": [\t//Colunas para ordenação (Opcional)\r\n    {\r\n      \"Coluna\": \"Assunto\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 290,\r\n            \"Assunto\": \"Assunto de Teste\",\r\n            \"NomeGrupo\": [\r\n                {\r\n                    \"id\": \"6\",\r\n                    \"sequence\": \"000003\",\r\n                    \"text\": \"Nivel 2\"\r\n                }\r\n            ],\r\n            \"Portal\": \"S\",\r\n            \"ExibirApenasGrupo\": \"N\",\r\n            \"FirstCall\": \"N\",\r\n            \"Aprovacao\": \"N\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Auto-Categoria

- **Chave:** 19
- **Método:** `POST`
- **Ação:** `/AutoCategorias`

**Request:**
```json
{
  "Chave": 19,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 19,
    "Ordem": 201,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AutoCategorias",
    "Titulo": "Dados de um Auto-Categoria",
    "Grupo": "Auto-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n    \"TAutoCategoria\": {\r\n        \"Chave\": 3108,\r\n        \"Assunto\": \"Monitor não liga\",\r\n        \"AssuntoEnUs\": \"Monitor not working'\",\t\t//Assunto Inglês\r\n        \"AssuntoEs\": \"El monitor no se enciende\",\t//Assunto Espanhol\r\n        \"CodGrupo\": [\t\t//Grupo\r\n            {\r\n                \"id\": \"8111\",\r\n                \"sequence\": \"000114\",\r\n                \"text\": \"Suporte\"\r\n            }\r\n        ],\r\n        \"CodGrupoEnUs\": [\t//Grupo quando em Inglês\r\n            {\r\n                \"id\": \"8111\",\r\n                \"sequence\": \"000114\",\r\n                \"text\": \"Suporte\"\r\n            }\r\n        ],\r\n        \"CodGrupoEs\": [\t\t//Grupo quando em Espanhol\r\n            {\r\n                \"id\": \"8111\",\r\n                \"sequence\": \"000114\",\r\n                \"text\": \"Suporte\"\r\n            }\r\n        ],\r\n        \"CodTipoOcorrencia\": [\t//Tipo de Ocorrencia\r\n            {\r\n                \"id\": \"6763\",\r\n                \"sequence\": \"000153\",\r\n                \"text\": \"Ajustar\"\r\n            }\r\n        ],\r\n        \"CodImpacto\": \"000002\",\t\t//Impacto\r\n        \"CodUrgencia\": \"000002\",\t//Urgencia\r\n        \"CodSubCategoria\": [\t\t//SubCategoria\r\n            {\r\n                \"id\": \"3025\",\r\n                \"sequence\": \"000327\",\r\n                \"text\": \"Hardware - Monitor\"\r\n            }\r\n        ],\r\n        \"CodTipo\": [\t\t\t//Tipo\r\n            {\r\n                \"id\": \"5952\",\r\n                \"sequence\": \"000120\",\r\n                \"text\": \"Consertar\"\r\n            }\r\n        ],\r\n        \"Descricao\": \"Meu monitor não liga podem me ajudar?\",\r\n        \"DescricaoEnUs\": \"My monitor does not turn on can you help me?\",\t//Descrição quando em Inglês\r\n        \"DescricaoEs\": \"Mi monitor no se enciende, ¿me pueden ayudar?\",\t\t//Descrição quando em Espanhol\r\n        \"Sms\": \"\",\r\n        \"SmsEnUs\": \"\",\t\t//SMS quando em Inglês\r\n        \"SmsEs\": \"\",\t\t//SMS quando em Espanhol\r\n        \"Portal\": \"S\",\t\t//Se exibe no Portal\r\n        \"GrupoVisualiza\": \"S\",\t\t\t//Exibir apenas para o grupo\r\n        \"Pergrupo\": \"000063|000118\",\t\t//Código dos grupos referentes a permissão acima\r\n        \"AssuntoContemEmail\": \"N\",\t\t//Verificar AutoCategoria no Assunto do Email\r\n        \"ObrigarAnexos\": \"N\",\t\t\t//Obrigar uso de Anexos no Portal do Solicitante\r\n        \"ObrigarAnexosOperador\": \"N\",\t\t//Obrigar uso de Anexos no Portal do Operador\r\n        \"AlertaAnexos\": \"\",\t\t\t//Mensagem de Alerta ao Obrigar Anexos\r\n        \"QtdeMinAnexos\": 0,\t\t\t//Quantidade Mínima de Anexos\r\n        \"ObrigarIcs\": \"N\",\t\t\t//Obrigar uso de ICs no Portal do Solicitante\r\n        \"ObrigarIcsOperador\": \"N\",\t\t//Obrigar uso de ICs no Portal do Operador\r\n        \"AlertaIcs\": \"\",\t\t\t//Mensagem de Alerta ao Obrigar ICs\r\n        \"SolicitanteAbch\": [\t\t\t//Solicitante vinculado a AutoCategoria\r\n            {\r\n                \"id\": \"136\",\r\n                \"text\": \"Desk Manager - João Silva - joao.silva@dominio.com.br\"\r\n            }\r\n        ],\r\n        \"FirstCall\": \"S\",\t\t\t//First Call Ativo S ou N\r\n        \"FirstCallCodOperador\": [\t\t//Operador do FirstCall\r\n            {\r\n                \"id\": \"2\",\r\n                \"text\": \"Roberto Silva\"\r\n            }\r\n        ],\r\n        \"FirstCallCodFormaAtendimento\": [\t//Forma de Atendimento no FirstCall\r\n            {\r\n                \"id\": \"7\",\r\n                \"sequence\": \"000001\",\r\n                \"text\": \"ACESSO REMOTO\"\r\n            }\r\n        ],\r\n        \"FirstCallCodCausa\": [\t\t\t//Causa do First Call\r\n            {\r\n                \"id\": \"1718\",\r\n                \"sequence\": \"000028\",\r\n                \"text\": \"AMPLIAÇÃO DE EQUIPE\"\r\n            }\r\n        ],\r\n        \"FirstCallDescricaoFinalizacao\": \"Finalizado com Sucesso!\",\r\n        \"Aprovacao\": \"N\",\t\t\t\t\t\t//Aprovação Ativa S ou N\r\n        \"PorGerente\": \"N\",\t\t\t\t\t\t//Por Qualquer gerente S ou N\r\n        \"PorAdministrador\": \"N\",\t\t\t\t\t//Por Qualquer Administrador S ou N\t\r\n        \"MinAprovacaoAtivo\": \"N\",\t\t\t\t\t//Quantidade mínima de aprovadores Ativo S ou N\r\n        \"MinAprovacao\": 0,\t\t\t\t\t\t//Quantidade de aprovações mínimas\r\n        \"AprovacaoSeqAtivo\": \"N\",\t\t\t\t\t//Aprovação em Sequência Ativo S ou N\r\n        \"AprovCodStatus\": [\t\t\t\t\t\t//Status em caso de Aprovação\r\n            {\r\n                \"id\": \"367\",\r\n                \"sequence\": \"000006\",\r\n                \"text\": \"Andamento\"\r\n            }\r\n        ],\r\n        \"ReprovFinalizaChamado\": \"N\",\t\t//Finaliza em caso de Reprovação S ou N\r\n        \"ReprovCodStatus\": [],\t\t\t//Status em caso de Reprovação (Semelhante ao AprovCodStatus)\r\n        \"ReprovCodFormaAtendimento\": [\t\t//Forma de Atendimento em caso de Reprovação\r\n            {\r\n                \"id\": \"7\",\r\n                \"sequence\": \"000001\",\r\n                \"text\": \"ACESSO REMOTO\"\r\n            }\r\n        ],\r\n        \"ReprovCodCausa\": [\t\t\t//Causa em caso de Reprovação\r\n            {\r\n                \"id\": \"151\",\r\n                \"sequence\": \"000015\",\r\n                \"text\": \"CAUSA DESCONHECIDA\"\r\n            }\r\n        ],\r\n        \"ReprovCodOperador\": [\t\t\t//Operador em caso de Reprovação\r\n            {\r\n                \"id\": \"151\",\r\n                \"text\": \"Alex dos Anjos\"\r\n            }\r\n        ]\r\n    }\r\n}"
  }
}
```

---

### Salvar Auto-Categorias (Simples)

- **Chave:** 770
- **Método:** `PUT`
- **Ação:** `/AutoCategorias`

**Request:**
```json
{
  "Chave": 770,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 770,
    "Ordem": 202,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutoCategorias",
    "Titulo": "Salvar Auto-Categorias (Simples)",
    "Grupo": "Auto-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TAutoCategoria\": {\r\n        \"Chave\": \" \", // Se vazio, cria novo registro\r\n        \"Assunto\": \"Omega\", // Nome da auto-categoria\r\n        \"CodGrupo\": \"000035\" // Código do grupo associado\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Auto-Categorias (Completa)

- **Chave:** 769
- **Método:** `PUT`
- **Ação:** `/AutoCategorias`

**Request:**
```json
{
  "Chave": 769,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 769,
    "Ordem": 203,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutoCategorias",
    "Titulo": "Salvar Auto-Categorias (Completa)",
    "Grupo": "Auto-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TAutoCategoria\": {\r\n        \"Chave\": \" \", // Chave da auto-categoria (se vazio, cria novo registro)\r\n        \"Assunto\": \"Beta\", // Nome da auto-categoria\r\n        \"CCatalogo\": [\r\n            \"000019\"\r\n        ], // Código do catálogo,\r\n        \"CodGrupo\": \"000035\", // Código do grupo associado\r\n        \"TipoOcorrencia\": \"000008\", // Código do tipo de ocorrência\r\n        \"Impacto\": \"000003\", // Código do impacto\r\n        \"Urgencia\": \"000003\", // Código da urgência\r\n        \"CodProblema\": \"005530\", // Código do problema\r\n        \"CodProblemaTipo\": \"000247\", // Código do tipo de problema\r\n        \"Descricao\": \"Omega\", // Descrição da auto-categoria\r\n        \"Sms\": \"SMS\", // Mensagem SMS\r\n        \"HideOperador\": \"on\", // Ocultar Auto-Categoria para os Operadores (on/off)\r\n        \"Portal\": \"on\", // Exibir no Portal do Solicitante (on/off)\r\n        \"GrupoVisualiza\": \"on\", // Exibir apenas para o grupo (on/off)\r\n        \"Pergrupo\": [\r\n            \"000035\"\r\n        ], // Código Lista de grupos vinculados\r\n        \"AssuntoContemEmail\": \"on\", // Verificar auto-categoria no assunto do e-mail (on/off)\r\n        \"MantemAssuntoEmail\": \"on\", // Manter assunto do e-mail (on/off)\r\n        \"ObrigarAnexos\": \"on\", // Obrigar anexos para solicitante (on/off)\r\n        \"ObrigarAnexosOperador\": \"on\", // Obrigar anexos para operador (on/off)\r\n        \"AlertaAnexos\": \"Alerta de Anexos\", // Mensagem de alerta para anexos\r\n        \"QtdeMinAnexos\": \"1\", // Quantidade mínima de anexos\r\n        \"ObrigarIcs\": \"on\", // Obrigar ICs para solicitante (on/off)\r\n        \"ObrigarIcsOperador\": \"on\", // Obrigar ICs para operador (on/off)\r\n        \"AlertaIcs\": \"Alerta dos ICs\", // Mensagem de alerta para ICs\r\n        \"QtdMaxICs\": \"1\", // Quantidade máxima de ICs\r\n        \"TipoAtivo\": [\r\n            \"000026\"\r\n        ], // Código Lista de tipos ativos\r\n        \"UsuAbch\": \"150\", // Código do Solicitante vinculado à auto-categoria\r\n        \"ObsImportante\": \"Observações Importantes\", // Observações importantes\r\n        \"AssuntoEnUs\": \"Assunto - English\", // Assunto em inglês\r\n        \"CodGrupoEnUs\": \"000037\", // Código Grupo em inglês\r\n        \"DescricaoEnUs\": \"Campo de Descrição- English\", // Descrição em inglês\r\n        \"SmsEnUs\": \"SMS - English\", // SMS em inglês\r\n        \"ObsImportanteEnUs\": \"OBS IMPORTANTES - English\", // Observações importantes em inglês\r\n        \"AlertaAnexosEnus\": \"Alerta dos Anexos - English\", // Alerta de anexos em inglês\r\n        \"AlertaIcsEnus\": \"Alerta dos ICs - English\", // Alerta de ICs em inglês\r\n        \"AssuntoEs\": \"Assunto - Espanol\", // Assunto em espanhol\r\n        \"CodGrupoEs\": \"000007\", //Código Grupo em espanhol\r\n        \"DescricaoEs\": \"Campo de Descrição - Espanol\", // Descrição em espanhol\r\n        \"SmsEs\": \"Sms - Espanol\", //SMS em espanhol\r\n        \"ObsImportanteEs\": \"Obs Importante - Espanol\", // Observações importantes em espanhol\r\n        \"AlertaAnexosEs\": \"Alerta dos Anexos- Espanol\", // Alerta de anexos em espanhol\r\n        \"AlertaIcsEs\": \"Alerta dos Ics- Espanol\", // Alerta de ICs em espanhol\r\n        \"FirstCall\": \"on\", // First Call Resolution ativo (on/off)\r\n        \"FirstCallCodOperador\": \"20\", // Código do Operador do First Call\r\n        \"FirstCallCodFormaAtendimento\": \"000070\", // Código da Forma de atendimento do First Call\r\n        \"FirstCallCodCausa\": \"000143\", // Código da Causa do First Call\r\n        \"FirstCallDescricaoFinalizacao\": \"Chamado Finalizado com Sucesso\", // Descrição de finalização do First Call\r\n        \"Aprovacao\": \"on\", // Aprovação ativa (on/off)\r\n        \"AprovacaoUsuarios\": [\r\n            \"15\"\r\n        ], // Código Lista de Solicitante aprovadores\r\n        \"InsAprovPortal\": \"on\", // Inserir aprovação no portal (on/off)\r\n        \"MinAprovacaoAtivo\": \"on\", // Quantidade mínima de aprovação ativa (on/off)\r\n        \"MinAprovacao\": \"1\", // Quantidade mínima de aprovações\r\n        \"AprovacaoSeqAtivo\": \"on\", // Aprovação em sequência ativa (on/off)\r\n        \"JustificarAprovacao\": \"on\", // Justificar aprovação (on/off)\r\n        \"OrdemAprovacao\": \"on\", // Ordem de aprovação (on/off)\r\n        \"AprovacaoClientes\": [\r\n            \"29\"\r\n        ], // Código Lista de clientes aprovadores\r\n        \"AprovacaoOperadores\": [\r\n            \"13\"\r\n        ], // Código Lista de operadores aprovadores\r\n        \"AprovCodStatus\": \"000020\", // Código Status em caso de aprovação\r\n        \"ReprovFinalizaChamado\": \"on\", // Finaliza em caso de reprovação (on/off)\r\n        \"ReprovCodFormaAtendimento\": \"000002\", // Código Forma de atendimento em caso de reprovação\r\n        \"ReprovCodStatus\": \" \", // Status em caso de reprovação\r\n        \"ReprovCodCausa\": \"000115\", // Código Causa em caso de reprovação\r\n        \"ReprovCodOperador\": \"23\", // Código Operador em caso de reprovação\r\n        \"ReprovEnvPs\": \"on\", // Envia para PS em caso de reprovação (on/off)\r\n        \"MsgReprov\": [\r\n            \"Msg de Reprovação\"\r\n        ], // Mensagem de reprovação\r\n        \"Ics\": [\r\n            \"17\"\r\n        ], // Código Lista de ICs vinculados\r\n        \"AprovacaoGerente\": \"off\", // Aprovação por gerente (on/off)\r\n        \"AprovacaoAdmin\": \"off\" // Aprovação por administrador (on/off)\r\n    },\r\n    \"TCampoExtraOrdem\": {\r\n        \"8359\": \"0\" // Campo extra de ordem\r\n    },\r\n    \"TCampoExtraGeral\": {\r\n        \"16876\": \" \" // Campo extra geral\r\n    },\r\n    \"TExtras\": [\r\n        {\r\n            \"Chave\": \" \", // Chave do extra (se vazio, cria novo)\r\n            \"VTCampoExtra\": \"Sim\", // Valor do campo extra\r\n            \"CodExtra\": \"8377\", // Código do campo extra\r\n            \"VExtra\": \"Não\", // Valor extra\r\n            \"AprovacaoUsuariosExtra\": [\r\n                \"20\"\r\n            ] // Lista do Código de Solicitantes aprovadores extra\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Auto-Categorias

- **Chave:** 21
- **Método:** `PUT`
- **Ação:** `/AutoCategorias`

**Request:**
```json
{
  "Chave": 21,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 21,
    "Ordem": 204,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutoCategorias",
    "Titulo": "Ativar/Desativar Auto-Categorias",
    "Grupo": "Auto-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do auto categoria\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de uma AutoCategoria",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Auto-Categorias

- **Chave:** 22
- **Método:** `DELETE`
- **Ação:** `/AutoCategorias`

**Request:**
```json
{
  "Chave": 22,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 22,
    "Ordem": 205,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/AutoCategorias",
    "Titulo": "Deletar Auto-Categorias",
    "Grupo": "Auto-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do auto categoria\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de uma AutoCategoria",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Automação Tarefas

### Lista de Automação Tarefas

- **Chave:** 774
- **Método:** `POST`
- **Ação:** `/AutomacaoTarefas/lista`

**Request:**
```json
{
  "Chave": 774,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 774,
    "Ordem": 9800,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoTarefas/lista",
    "Titulo": "Lista de Automação Tarefas",
    "Grupo": "Automação Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \"\",\r\n     \"Ativo\": \"1\"\r\n }",
    "Response": "{\r\n   \"root\": [\r\n        {\r\n          \"Chave\": \"000003\",\r\n          \"Nome\": \"Delta\",\r\n          \"Tipo\": 1,\r\n          \"De\": \"Projeto Completo (Backlog)\",\r\n          \"Para\": \"Projeto Simples (Fazendo)\"\r\n        }\r\n      ],\r\n      \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de  uma Automação Tarefas

- **Chave:** 772
- **Método:** `POST`
- **Ação:** `/AutomacaoTarefas`

**Request:**
```json
{
  "Chave": 772,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 772,
    "Ordem": 9801,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoTarefas",
    "Titulo": "Dados de  uma Automação Tarefas",
    "Grupo": "Automação Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n   \"Chave\": \"\" // Chave única da automação de tarefas para obter os dados\r\n}",
    "Response": "\"TAutomacaoTarefa\": {\r\n        \"Chave\": \"000003\",\r\n        \"Nome\": \"Beta\",\r\n        \"Tipo\": 1,\r\n        \"DeProj\": \"[{'25':'Projeto Completo'}]\",\r\n        \"DeProjStsTmp\": 102,\r\n        \"ParaProj\": \"[{'5':'Projeto Desenvolvimento'}]\",\r\n        \"ParaProjStsTmp\": 17,\r\n        \"ParaProjOperTmp\": 8,\r\n        \"DeProjOpersTmp\": [\r\n          \"21\"\r\n        ],\r\n        \"ParaProjLabelTmp\": 2,\r\n        \"DeProjLabelsTmp\": [\r\n          \"21\"\r\n        ],\r\n        \"ParaVenc\": \"PT\",\r\n        \"jDeProjSts\": \"[{'Chave':102,'Nome':'Zeta'},{'Chave':103,'Nome':'Kappa'},{'Chave':104,'Nome':'Beta'},{'Chave':105,'Nome':'Gamma'}]\",\r\n        \"jDeProjLabels\": \"[{'Chave':21,'Nome':'Alpha','Cor':'#FFAF00','Ordem':1}]\",\r\n        \"jDeProjOpers\": \"[{'Chave':21,'Nome':'Kappa'}]\",\r\n        \"jParaProjSts\": \"[{'Chave':17,'Nome':'Kappa'},{'Chave':18,'Nome':'Gamma'},{'Chave':19,'Nome':'Gamma'},{'Chave':20,'Nome':'Omega'},{'Chave':28,'Nome':'Alpha'},{'Chave':42,'Nome':'Alpha'}]\",\r\n        \"jParaProjOper\": \"[{'Chave':8,'Nome':'Gamma'},{'Chave':1,'Nome':'Zeta'},{'Chave':4,'Nome':'Delta'},{'Chave':21,'Nome':'Beta'},{'Chave':3,'Nome':'Beta'}]\",\r\n        \"jParaProjLabel\": \"[{'Chave':2,'Nome':'Kappa','Cor':'#fe9f01','Ordem':1},{'Chave':18,'Nome':'Omega','Cor':'#673ABA','Ordem':1},{'Chave':1,'Nome':'Omega','Cor':'#E528EF','Ordem':1}]\"\r\n      }"
  }
}
```

---

### Salvar Automação Tarefas (Completa)

- **Chave:** 776
- **Método:** `PUT`
- **Ação:** `/AutomacaoTarefas`

**Request:**
```json
{
  "Chave": 776,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 776,
    "Ordem": 9802,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoTarefas",
    "Titulo": "Salvar Automação Tarefas (Completa)",
    "Grupo": "Automação Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TAutomacaoTarefa\": {  \r\n    \"Chave\": \"\",         // Chave única da automação (vazio para novo, valor para edição)\r\n    \"Nome\": \"Zeta\",      // Nome da automação de tarefas\r\n    \"Tipo\": \"1\",         // Tipo da automação (ex: 1 = Clonar, 2 = Sprint, 3 = Play/Pause)\r\n    \"DeProj\": \"25\",      // Código do projeto de origem\r\n    \"DeProjSts\": \"102\",  // Código do status de origem\r\n    \"ParaProj\": \"18\",    // Código do projeto de destino\r\n    \"ParaProjSts\": \"72\", // Código do status de destino\r\n    \"ParaProjOper\": \"4\", // Código do operador de destino\r\n    \"ParaVenc\": \"N\",     // Indica se deve alterar vencimento ('N' = não, 'H' = Hoje, 'A' = Amanhã, 'S' = Próx Semana, 'M' = Próx Mês, 'TA' = Este Trimestre, 'PT' = Próximo Trimestre)\r\n    \"ParaSprint\": \"1\",   // Indica se deve alterar sprint 1 = Entrar, 2 = Sair (Lembrando que o Tipo deve ser = 2)\r\n    \"ParaPlayPause\": \"1\" // Indica se deve alterar play/pause 1 = Play, 2 = Pause (Lembrando que o Tipo deve ser = 3)\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Automação de Tarefas

- **Chave:** 775
- **Método:** `PUT`
- **Ação:** `/AutomacaoTarefas`

**Request:**
```json
{
  "Chave": 775,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 775,
    "Ordem": 9803,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoTarefas",
    "Titulo": "Ativar/Desativar Automação de Tarefas",
    "Grupo": "Automação Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Chave única da automação para ativar/desativar\r\n    \"Ativo\": \"S\"\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Automação Tarefas

- **Chave:** 771
- **Método:** `DELETE`
- **Ação:** `/AutomacaoTarefas`

**Request:**
```json
{
  "Chave": 771,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 771,
    "Ordem": 9804,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoTarefas",
    "Titulo": "Deletar Automação Tarefas",
    "Grupo": "Automação Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\": \"\"  // Chave única da automação de tarefas a ser deletada\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Automação de Problemas

### Lista Automação de Problemas

- **Chave:** 779
- **Método:** `POST`
- **Ação:** `/AutomacaoProblemas/lista`

**Request:**
```json
{
  "Chave": 779,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 779,
    "Ordem": 9700,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoProblemas/lista",
    "Titulo": "Lista Automação de Problemas",
    "Grupo": "Automação de Problemas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \" \", // Parâmetro de pesquisa (opcional)\r\n    \"Ativo\": \"1\"     // Filtra apenas os ativos\r\n }",
    "Response": "{\r\n    \"root\": [                  \r\n    {\r\n    \"Chave\": 14,           \r\n    \"Nome\": \"Gamma\",       \r\n    \"PeriodoCriacao\": \"1\", \r\n    \"QtdChamados\": 50      \r\n    }\r\n}"
  }
}
```

---

### Dados de uma Automação de Problemas

- **Chave:** 778
- **Método:** `POST`
- **Ação:** `/AutomacaoProblemas`

**Request:**
```json
{
  "Chave": 778,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 778,
    "Ordem": 9701,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoProblemas",
    "Titulo": "Dados de uma Automação de Problemas",
    "Grupo": "Automação de Problemas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave da automação de problemas\r\n}",
    "Response": "{\r\n    \"TAutomacaoProblema\": {                                                       \r\n    \"Chave\": 14,                                                                \r\n    \"Nome\": \"Alpha\",                                                            \r\n    \"Grupos\": \"[{ '000036' : 'Administrativo - Interno' }]\",                    \r\n    \"Prioridades\": \"[{ '000005' : '5 - Planejada' }]\",                          \r\n    \"SubCategorias\": \"[{ '005506' : 'Administrativo - Contratos - Eventos' }]\", \r\n    \"Tipos\": \"[{ '000250' : 'Alterar' }]\",                                      \r\n    \"QtdTrigger\": 50,                                                           \r\n    \"TempoCri\": \"1\"                                                             \r\n    }\r\n}"
  }
}
```

---

### Salvar Automação de Problemas (Simples)

- **Chave:** 782
- **Método:** `PUT`
- **Ação:** `/AutomacaoProblemas`

**Request:**
```json
{
  "Chave": 782,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 782,
    "Ordem": 9702,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoProblemas",
    "Titulo": "Salvar Automação de Problemas (Simples)",
    "Grupo": "Automação de Problemas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TAutomacaoProblema\": { \r\n    \"Chave\": \" \",         // Se vazio, cria um novo registro\r\n    \"Nome\": \"Omega\",      // Nome da automação\r\n    \"TempoCri\": \"1\",      // Tempo de criação, 1 = Mensal, 2 = Bimestral, 3 = Trimestral, 4 = Semestral, 5 = Anual\r\n    \"Grupos\": [           \r\n    \"000035\"\r\n    ], // Lista de códigos dos grupos vinculados\r\n    \"QtdTrigger\": \"2\"     // Quantidade de chamados minimos (Opções válidas = 2, 10, 25, 50, 100)\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Automação de Problemas (Completa)

- **Chave:** 781
- **Método:** `PUT`
- **Ação:** `/AutomacaoProblemas`

**Request:**
```json
{
  "Chave": 781,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 781,
    "Ordem": 9703,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoProblemas",
    "Titulo": "Salvar Automação de Problemas (Completa)",
    "Grupo": "Automação de Problemas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TAutomacaoProblema\": { \r\n    \"Chave\": \" \",         // Se vazio, cria um novo registro\r\n    \"Nome\": \"Gamma\",      // Nome da automação\r\n    \"TempoCri\": \"1\",      // Tempo de criação, 1 = Mensal, 2 = Bimestral, 3 = Trimestral, 4 = Semestral, 5 = Anual\r\n    \"Grupos\": [           \r\n    \"000036\"\r\n    ], // Lista de códigos dos grupos vinculados\r\n    \"Prioridades\": [      \r\n    \"000005\"\r\n    ], // Lista de códigos dos prioridades vinculadas\r\n    \"SubCategorias\": [    \r\n    \"005506\"\r\n    ], // Lista de códigos das subcategorias vinculadas\r\n    \"Tipos\": [            \r\n    \"000250\"\r\n    ], // Lista de códigos dos tipos vinculados\r\n    \"QtdTrigger\": \"2\"     // Quantidade de chamados minimos (Opções válidas = 2, 10, 25, 50, 100)\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Automação de Problemas

- **Chave:** 780
- **Método:** `PUT`
- **Ação:** `/AutomacaoProblemas`

**Request:**
```json
{
  "Chave": 780,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 780,
    "Ordem": 9704,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoProblemas",
    "Titulo": "Ativar/Desativar Automação de Problemas",
    "Grupo": "Automação de Problemas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \", \r\n    \"Ativo\": \"S\"  \r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Automação de Problemas

- **Chave:** 777
- **Método:** `DELETE`
- **Ação:** `/AutomacaoProblemas`

**Request:**
```json
{
  "Chave": 777,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 777,
    "Ordem": 9705,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoProblemas",
    "Titulo": "Deletar Automação de Problemas",
    "Grupo": "Automação de Problemas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave da automação de problemas a ser deletada\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Automação de Status

### Lista Automação de Status

- **Chave:** 785
- **Método:** `POST`
- **Ação:** `/AutomacaoStatus/lista`

**Request:**
```json
{
  "Chave": 785,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 785,
    "Ordem": 9600,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoStatus/lista",
    "Titulo": "Lista Automação de Status",
    "Grupo": "Automação de Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \" \", // Parâmetro de pesquisa (opcional)\r\n    \"Ativo\": \"1\" // Filtra apenas os ativos\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 2506,\r\n            \"Nome\": \"Alpha\",\r\n            \"TotalStatus\": \"1\",\r\n            \"TotalGrupo\": \"1\",\r\n            \"TotalAutCat\": \"1\"\r\n        }\r\n    ]\r\n}"
  }
}
```

---

### Dados de uma Automação de Status

- **Chave:** 784
- **Método:** `POST`
- **Ação:** `/AutomacaoStatus`

**Request:**
```json
{
  "Chave": 784,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 784,
    "Ordem": 9601,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoStatus",
    "Titulo": "Dados de uma Automação de Status",
    "Grupo": "Automação de Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave da automação de status\r\n}",
    "Response": "{\r\n    \"TAutomacaoStatus\": {\r\n        \"Chave\": 2506,\r\n        \"Ativo\": \"S\",\r\n        \"Nome\": \"Zeta\",\r\n        \"Periodo\": \"120:00:00\",\r\n        \"Tentativas\": 5,\r\n        \"Segunda\": \"on\",\r\n        \"Terca\": \"on\",\r\n        \"Quarta\": \"on\",\r\n        \"Quinta\": \"on\",\r\n        \"Sexta\": \"on\",\r\n        \"Sabado\": \"on\",\r\n        \"Domingo\": \"on\",\r\n        \"Log\": \"on\",\r\n        \"LinkPortal\": \"on\",\r\n        \"AssuntoAlerta\": \"Assunto Alertas\",\r\n        \"MensagemAlerta\": \"Mensagem Alertas\",\r\n        \"SMSAlerta\": \"SMS Alertas\",\r\n        \"DataAgendamento\": \"26/05/2025\",\r\n        \"Descricao\": \"Beta\",\r\n        \"SMS\": \"Mensagem SMS\",\r\n        \"EnviarEmail\": \"on\",\r\n        \"EnviarEmailOperador\": \"on\",\r\n        \"EnviarEmailAprovacao\": \"on\",\r\n        \"Pergrupo\": \"[{ '000035' : 'Administrativo' }]\",\r\n        \"CodFormaAtendimento\": \"[{ '000078' : 'Forma de Atendimento (Completa)' }]\",\r\n        \"CodStatus\": \"[{ '000005' : 'Aguardando Cliente' }]\",\r\n        \"TransferirOperador\": [\r\n            \" \"\r\n        ],\r\n        \"TransferirGrupo\": [\r\n            \" \"\r\n        ],\r\n        \"CodCausa\": [\r\n            \" \"\r\n        ],\r\n        \"CodTerceiros\": [\r\n            \" \"\r\n        ],\r\n        \"CodAgendamento\": [\r\n            \" \"\r\n        ],\r\n        \"CodOperador\": \"[{ '23' : 'Infinitum Corp' }]\"\r\n    },\r\n    \"TAutomacaoSt\": [\r\n        {\r\n            \"Chave\": 5796,\r\n            \"CodGrupo\": \"[{ '000038' : 'Andamento' }]\",\r\n            \"CodStatus\": \"[{ '000005' : 'Aguardando Cliente' }]\",\r\n            \"CodAutoCategoria\": \"[{ '8020' : 'Administrativo - Contas a Pagar - Relatórios - Pagamentos a Fornecedores - Dúvida' }]\"\r\n        }\r\n    ]\r\n}"
  }
}
```

---

### Salvar Automação de Status (Simples)

- **Chave:** 788
- **Método:** `PUT`
- **Ação:** `/AutomacaoStatus`

**Request:**
```json
{
  "Chave": 788,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 788,
    "Ordem": 9602,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoStatus",
    "Titulo": "Salvar Automação de Status (Simples)",
    "Grupo": "Automação de Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TAutomacaoStatus\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Nome\": \"Gamma\", // Nome da automação\r\n        \"Periodo\": \"00:30:00\", // Período de execução (hh:mm:ss)\r\n        \"Tentativas\": \"0\", // Número de tentativas\r\n        \"MensagemAlerta\": \"Mensagem\", // Mensagem de alerta\r\n        \"CodFormaAtendimento\": \"000001\", // Código da forma de atendimento\r\n        \"CodStatus\": \"000004\", // Código do status\r\n        \"CodOperador\": \"15\", // Código do operador\r\n        \"CodAgendamento\": \"000001\", // Código do agendamento\r\n        \"DataAgendamento\": \"26-05-2025\" // Data do agendamento\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Automação de Status (Completa)

- **Chave:** 787
- **Método:** `PUT`
- **Ação:** `/AutomacaoStatus`

**Request:**
```json
{
  "Chave": 787,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 787,
    "Ordem": 9603,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoStatus",
    "Titulo": "Salvar Automação de Status (Completa)",
    "Grupo": "Automação de Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TAutomacaoStatus\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Nome\": \"Alpha\", // Nome da automação\r\n        \"Pergrupo\": [\r\n            \"000035\"\r\n        ], // Lista de códigos dos grupos vinculados\r\n        \"Periodo\": \"120:00:00\", // Período de execução (hh:mm:ss)\r\n        \"Tentativas\": \"5\", // Número de tentativas\r\n        \"Segunda\": \"on\", // Segunda-feira ativa (on/off)\r\n        \"Terca\": \"on\", // Terça-feira ativa (on/off)\r\n        \"Quarta\": \"on\", // Quarta-feira ativa (on/off)\r\n        \"Quinta\": \"on\", // Quinta-feira ativa (on/off)\r\n        \"Sexta\": \"on\", // Sexta-feira ativa (on/off)\r\n        \"Sabado\": \"on\", // Sábado ativo (on/off)\r\n        \"Domingo\": \"on\", // Domingo ativo (on/off)\r\n        \"AssuntoAlerta\": \"Assunto Alertas\", // Assunto do alerta\r\n        \"MensagemAlerta\": \"Mensagem Alertas\", // Mensagem do alerta\r\n        \"SMSAlerta\": \"SMS Alertas\", // SMS de alerta\r\n        \"Log\": \"on\", // Adiciona o Log de Envio de Alertas no Chamado.(on/off)\r\n        \"LinkPortal\": \"on\", // Exibe link no portal do solicitante (on/off)\r\n        \"EnviarEmailOperador\": \"on\", // Notifica o Operador Responsável pelo Chamado por Email(on/off)\r\n        \"EnviarEmailAprovacao\": \"on\", // Reenviar Aprovação em caso de Aprovação Pendente(on/off)\r\n        \"CodFormaAtendimento\": \"000078\", // Código da forma de atendimento\r\n        \"CodStatus\": \"000005\", // Código do status\r\n        \"CodOperador\": \"23\", // Código do operador\r\n        \"Descricao\": \"Zeta\", // Descrição das ações\r\n        \"SMS\": \"Mensagem SMS\", // Mensagem SMS\r\n        \"EnviarEmail\": \"on\" // Envia e-mail (on/off)\r\n    },\r\n    \"TAutomacaoSt\": [\r\n        {\r\n            \"Chave\": \" \", // Chave da automação de status\r\n            \"CodGrupo\": \"000038\", // Código do grupo\r\n            \"CodStatus\": \"000005\", // Código do status\r\n            \"CodAutoCategoria\": \"8020\" // Código da auto-categoria\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Automação de Status

- **Chave:** 786
- **Método:** `PUT`
- **Ação:** `/AutomacaoStatus`

**Request:**
```json
{
  "Chave": 786,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 786,
    "Ordem": 9604,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoStatus",
    "Titulo": "Ativar/Desativar Automação de Status",
    "Grupo": "Automação de Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \", // Chave da automação de status\r\n    \"Ativo\": \"S\"\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Automação de Status

- **Chave:** 783
- **Método:** `DELETE`
- **Ação:** `/AutomacaoStatus`

**Request:**
```json
{
  "Chave": 783,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 783,
    "Ordem": 9605,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/AutomacaoStatus",
    "Titulo": "Deletar Automação de Status",
    "Grupo": "Automação de Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave da automação de status a ser deletada\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Avaliação

### Lista de Avaliação

- **Chave:** 252
- **Método:** `POST`
- **Ação:** `/Avaliacao/lista`

**Request:**
```json
{
  "Chave": 252,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 252,
    "Ordem": 4900,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Avaliacao/lista",
    "Titulo": "Lista de Avaliação",
    "Grupo": "Avaliação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Avaliação

- **Chave:** 253
- **Método:** `POST`
- **Ação:** `/Avaliacao`

**Request:**
```json
{
  "Chave": 253,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 253,
    "Ordem": 4901,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Avaliacao",
    "Titulo": "Dados de uma Avaliação",
    "Grupo": "Avaliação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TAvaliacao\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Avaliação (Simples)

- **Chave:** 254
- **Método:** `PUT`
- **Ação:** `/Avaliacao`

**Request:**
```json
{
  "Chave": 254,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 254,
    "Ordem": 4903,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Avaliacao",
    "Titulo": "Salvar Avaliação (Simples)",
    "Grupo": "Avaliação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TAvaliacao\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"Aguardando Cliente\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Avaliação

- **Chave:** 255
- **Método:** `PUT`
- **Ação:** `/Avaliacao`

**Request:**
```json
{
  "Chave": 255,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 255,
    "Ordem": 4904,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Avaliacao",
    "Titulo": "Ativar/Desativar Avaliação",
    "Grupo": "Avaliação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do avaliação\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um avaliação",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar  Avaliação (Simples)

- **Chave:** 789
- **Método:** `PUT`
- **Ação:** `/Avaliacao`

**Request:**
```json
{
  "Chave": 789,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 789,
    "Ordem": 4905,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Avaliacao",
    "Titulo": "Salvar  Avaliação (Simples)",
    "Grupo": "Avaliação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TAvaliacao\": {\r\n        \"Chave\": \"\", // Chave única da avaliação (vazio para nova, valor para edição)\r\n        \"Nome\": \"Omega\", // Nome da avaliação\r\n        \"Nota\": \"10\", // Nota atribuída na avaliação (0 a 10)\r\n        \"Observacao\": \"\", // Observação ou comentário sobre a avaliação (Opcional)\r\n        \"Sugestao\": \"\" // Sugestão ou feedback adicional (Opcional)\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Avaliação

- **Chave:** 256
- **Método:** `DELETE`
- **Ação:** `/Avaliacao`

**Request:**
```json
{
  "Chave": 256,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 256,
    "Ordem": 4906,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Avaliacao",
    "Titulo": "Deletar Avaliação",
    "Grupo": "Avaliação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do avaliação\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um avaliação",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Avaliação Técnica

### Lista de Avaliação Técnica

- **Chave:** 247
- **Método:** `POST`
- **Ação:** `/AvaliacaoTecnica/lista`

**Request:**
```json
{
  "Chave": 247,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 247,
    "Ordem": 4800,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AvaliacaoTecnica/lista",
    "Titulo": "Lista de Avaliação Técnica",
    "Grupo": "Avaliação Técnica",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Avaliação Técnica

- **Chave:** 248
- **Método:** `POST`
- **Ação:** `/AvaliacaoTecnica`

**Request:**
```json
{
  "Chave": 248,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 248,
    "Ordem": 4801,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AvaliacaoTecnica",
    "Titulo": "Dados de uma Avaliação Técnica",
    "Grupo": "Avaliação Técnica",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TAvaliacaoTecnica\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Avaliação Técnica (Simples)

- **Chave:** 249
- **Método:** `PUT`
- **Ação:** `/AvaliacaoTecnica`

**Request:**
```json
{
  "Chave": 249,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 249,
    "Ordem": 4802,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AvaliacaoTecnica",
    "Titulo": "Salvar Avaliação Técnica (Simples)",
    "Grupo": "Avaliação Técnica",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TAvaliacaoTecnica\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"Aguardando Cliente\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Avaliação Técnica

- **Chave:** 250
- **Método:** `PUT`
- **Ação:** `/AvaliacaoTecnica`

**Request:**
```json
{
  "Chave": 250,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 250,
    "Ordem": 4803,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AvaliacaoTecnica",
    "Titulo": "Ativar/Desativar Avaliação Técnica",
    "Grupo": "Avaliação Técnica",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do avaliação técnica\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um avaliação técnica",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Avaliação Técnica

- **Chave:** 251
- **Método:** `DELETE`
- **Ação:** `/AvaliacaoTecnica`

**Request:**
```json
{
  "Chave": 251,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 251,
    "Ordem": 4804,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/AvaliacaoTecnica",
    "Titulo": "Deletar Avaliação Técnica",
    "Grupo": "Avaliação Técnica",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do avaliação técnica\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um avaliação técnica",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Base de Conhecimento

### Lista de Base de Conhecimento

- **Chave:** 175
- **Método:** `POST`
- **Ação:** `/BaseConhecimento/lista`

**Request:**
```json
{
  "Chave": 175,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 175,
    "Ordem": 3300,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimento/lista",
    "Titulo": "Lista de Base de Conhecimento",
    "Grupo": "Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Pesquisa por Titulo,Categoria,SubCategoria ou Palavras Chave\r\n  \"Status\": \"S\",\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Colunas\":\t//Colunas a serem exibidas, Caso não seja enviado trará todas\r\n  {\r\n\t\"Sequencia\":\"on\",\r\n\t\"Titulo\":\"on\",\t\r\n\t\"Categoria\":\"on\",\r\n\t\"Aprovador\":\"on\",\t//Código do responsável por aprovar a base\r\n\t\"LinkExterno\":\"on\",\r\n\t\"PalavrasChave\":\"on\",\r\n\t\"Comentarios\":\"on\"\r\n\t},\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Titulo\",\t\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n     {\r\n      \"Chave\": 2736,\r\n      \"Titulo\": \"Bloqueio de Spam\",\r\n      \"Categoria\": [\r\n        {\r\n          \"id\": \"1377\",\r\n          \"text\": \"TI - E-MAIL - ANTISPAM\"\r\n        }\r\n      ],\r\n      \"Aprovador\":\"6\",\r\n      \"LinkExterno\": \"\",\r\n      \"PalavrasChave\": \"\",\r\n      \"Comentarios\": \"\"\r\n    },\r\n    {\r\n      \"Chave\": 3416,\r\n      \"Titulo\": \"Sem acesso ao Desk Manager\",\r\n      \"Categoria\": [\r\n        {\r\n          \"id\": \"3034\",\r\n          \"text\": \"ACESSOS - SISTEMAS - DESK MANAGER\"\r\n        }\r\n      ],\r\n      \"LinkExterno\": \"\",\r\n      \"PalavrasChave\": \"Desk Manager,Acesso\",\r\n      \"Comentarios\": \"\",\r\n    },\r\n  ],\r\n  \"total\": \"2\"\r\n}"
  }
}
```

---

### Dados de uma Base de Conhecimento

- **Chave:** 176
- **Método:** `POST`
- **Ação:** `/BaseConhecimento`

**Request:**
```json
{
  "Chave": 176,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 176,
    "Ordem": 3301,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimento",
    "Titulo": "Dados de uma Base de Conhecimento",
    "Grupo": "Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n    \"TBaseConhecimento\": {\r\n        \"Chave\": \"000124\",\r\n        \"Titulo\": \"SUPORTE - ABERTURA DE CHAMADO - PORTAL DO OPERADOR\",\r\n        \"Categoria\": [\r\n            {\r\n                \"id\": \"2247\",\r\n                \"text\": \"SOFTWARE - OFFICE 365\"\r\n            }\r\n        ],\r\n        \"CatAdicionais\":\"000323,000319,000137\", //Códigos das Categorias adicionais\r\n        \"CodCliente\": [\t//Clientes que podem visualizar base\r\n            {\r\n                \"id\": \"202\",\r\n                \"text\": \"Empresa Teste\"\r\n            },\r\n            {\r\n                \"id\": \"199\",\r\n                \"text\": \"betaF\"\r\n            }\r\n        ],\r\n        \"CodDepartamento\": [\t//Departamentos que podem visualizar base\r\n            {\r\n                \"id\": \"3415\",\r\n                \"text\": \"dos anhos\"\r\n            },\r\n            {\r\n                \"id\": \"56\",\r\n                \"text\": \"TI\"\r\n            }\r\n        ],\r\n        \"CodGrupo\": [\t//Grupos de atendimento que podem visualizar base\r\n            {\r\n                \"id\": \"3526\",\r\n                \"text\": \"NORMAL\"\r\n            },\r\n            {\r\n                \"id\": \"2549\",\r\n                \"text\": \"ENGENHARIA\"\r\n            }\r\n        ],\r\n        \"CodLocal\": [],\t//Locais que podem visualizar base\r\n        \"CodOperador\": [],\t//Operadores que podem visualizar base\r\n        \"CodUsuario\": [],\t//Solicitantes que podem visualizar base\r\n        \"Comentarios\": \"\",\t\r\n        \"Conteudo\": \"\",\r\n        \"LinkExterno\":\"\",\r\n        \"VisivelTodosOperadores\": \"N\",\r\n        \"VisivelTodosUsuarios\": \"N\",\r\n        \"Publico\": \"N\",\t//Se base é pública\r\n        \"PalavrasChave\": \"\",\r\n        \"RespCreate\": 3,\t//Operador responsável pela criação\r\n        \"LinkDireto\": \"\"\t//Url para link direto a base (Gerada pelo desk)\r\n    }\r\n}"
  }
}
```

---

### Salvar Base de Conhecimento (Simples)

- **Chave:** 177
- **Método:** `PUT`
- **Ação:** `/BaseConhecimento`

**Request:**
```json
{
  "Chave": 177,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 177,
    "Ordem": 3302,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimento",
    "Titulo": "Salvar Base de Conhecimento (Simples)",
    "Grupo": "Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n\t\"TBaseConhecimento\":{\r\n\t\t\"Chave\":\"\",\t//Caso não enviado, criará novo registro\r\n\t\t\"Titulo\":\"Base de teste pela API\",\r\n\t\t\"Categoria\":\"000319\",\t//Código da categoria\r\n\t\t\"CatAdicional\":[\"000323\",\"000319\",\"000137\"], //Códigos das Categorias adicionais\t\r\n\t\t\"Conteudo\":\"Teste 123\",\r\n\t\t\"LinkExterno\":\"link externo\",\r\n\t\t\"PalavrasChave\":\"palavra chave\",\r\n\t\t\"Comentarios\":\"Atualizar base\",\r\n\t\t\"VisivelTodosOperadores\":\"S\",\r\n\t\t\"VisivelTodosUsuarios\":\"S\",\r\n\t\t\"Public\":\"N\",\t//Se é uma base pública ou não\r\n\t\t\"CodOperador\":[\"261\",\"264\"],\t//Operadores que podem ver a base\r\n\t\t\"CodGrupo\":[\"000064\"],\t//Grupos que podem ver a base\r\n\t\t\"CodCliente\":[\"205\"],\t//Clientes que podem ver a base\r\n\t\t\"CodUsuario\":[\"264\"],\t//Solicitantes que podem ver a base\r\n\t\t\"CodDepartamento\":[\"000063\"],\t//Departamentos que podem ver a base\r\n\t\t\"CodLocal\":[\"000018\"]\t//Locais que podem ver a base\r\n\t}\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Base de Conhecimento

- **Chave:** 178
- **Método:** `PUT`
- **Ação:** `/BaseConhecimento`

**Request:**
```json
{
  "Chave": 178,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 178,
    "Ordem": 3303,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimento",
    "Titulo": "Ativar/Desativar Base de Conhecimento",
    "Grupo": "Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do baseconhecimento\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um base de conhecimento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Base de Conhecimento (Completa)

- **Chave:** 794
- **Método:** `PUT`
- **Ação:** `/BaseConhecimento`

**Request:**
```json
{
  "Chave": 794,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 794,
    "Ordem": 3303,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimento",
    "Titulo": "Salvar Base de Conhecimento (Completa)",
    "Grupo": "Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TBaseConhecimento\": {\r\n        \"Chave\": \"\", // Se vazio, cria um novo registro\r\n        \"Titulo\": \"Titulo da Base de Conhecimento\", // Título da Base de Conhecimento\r\n        \"Template\": \"on\", // Define se é um template (on) ou não (off)\r\n        \"Categoria\": \"005503\", // Código da categoria principal associada a Base de Conhecimento\r\n        \"CatAdicional\": [\r\n            \"005500\"\r\n        ], // Códigos das categorias adicionais associadas a Base de Conhecimento\r\n        \"AutoCategorias\": [\r\n            \"8010\"\r\n        ], // Códigos das Auto-categorias associadas a Base de Conhecimento\r\n        \"EnviarAprovacaoBase\": \"on\", // Define se a Base de Conhecimento deve ser enviada para aprovação (on) ou não (off)\r\n        \"Conteudo\": \"Conteúdo da sua Base de Conhecimento\", // Conteúdo da Base de Conhecimento em HTML\r\n        \"DtaExpira\": \"30-09-2025\", // Data de expiração da Base de Conhecimento (formato: dd-mm-aaaa)\r\n        \"UpdatePer\": \"1\", //Periodo de atualização da Base de Conhecimento ('1' = 1 mês, '2' = 3 meses, '3' = 6 meses, '4' = 1 ano)\r\n        \"Labels\": [\r\n            \"22954\"\r\n        ], // Lista de Labels associadas a Base de Conhecimento\r\n        \"LinkExterno\": \"www.google.com\", // Link externo relacionado à Base de Conhecimento\r\n        \"PalavrasChave\": \"Api, Documentacao\", // Palavras-chave associadas a Base de Conhecimento\r\n        \"Comentarios\": \"Comentários\", // Comentários adicionais sobre a Base de Conhecimento\r\n        \"Public\": \"on\", // Visível no Portal do Solicitante (Público) (on = sim, off = não)\r\n        \"OperBlock\": \"off\", // Visível para todos Operadores  (on = sim, off = não)\r\n        \"UserVis\": \"off\", // Visível para todos Solicitantes (on = sim, off = não)\r\n        \"CodOperador\": [\r\n            \"4\"\r\n        ], // Lista de código de Operadores que poderão visualizar a Base de Conhecimento\r\n        \"CodGrupo\": [\r\n            \"000035\"\r\n        ], // Lista de código do Grupo que poderão visualizar a Base de Conhecimento\r\n        \"CodGrupoEmpresa\": [\r\n            \"000006\"\r\n        ], // Lista de código do Grupo de Empresas que poderão visualizar a Base de Conhecimento\r\n        \"CodCliente\": [\r\n            \"35\"\r\n        ], // Lista de código de Clientes que poderão visualizar a Base de Conhecimento\r\n        \"CodUsuario\": [\r\n            \"31\"\r\n        ], // Lista de código de Solicitantes que poderão visualizar a Base de Conhecimento\r\n        \"CodDepartamento\": [\r\n            \"000075\"\r\n        ], // Lista de código de Departamentos que poderão visualizar a Base de Conhecimento\r\n        \"CodLocal\": [\r\n            \"000007\"\r\n        ], // Lista de código dos Locais que poderão visualizar a Base de Conhecimento\r\n        \"TituloEnUs\": \"Titulo - English\", // Titulo da Base de Conhecimento em Inglês\r\n        \"ConteudoEnUs\": \"English\", // Conteudo da Base de Conhecimento em Inglês\r\n        \"TituloEs\": \"Titulo- Espanol\", // Titulo da Base de Conhecimento em Espanhol\r\n        \"ConteudoEs\": \"Espanol\" // Conteudo da Base de Conhecimento em Inglês\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Base de Conhecimento

- **Chave:** 179
- **Método:** `DELETE`
- **Ação:** `/BaseConhecimento`

**Request:**
```json
{
  "Chave": 179,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 179,
    "Ordem": 3304,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimento",
    "Titulo": "Deletar Base de Conhecimento",
    "Grupo": "Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do base de conhecimento\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um base de conhecimento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Lista de Anexos

- **Chave:** 942
- **Método:** `POST`
- **Ação:** `/v1/lista`

**Request:**
```json
{
  "Chave": 942,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 942,
    "Ordem": 3305,
    "Metodo": "POST",
    "Host": "https://files.desk.ms",
    "Acao": "/v1/lista",
    "Titulo": "Lista de Anexos",
    "Grupo": "Base de Conhecimento",
    "Header": "Authorization: Token da API\r\nContent-Type: application/json",
    "Request": "{\r\n  \"codbase\": \"\"\r\n}",
    "Response": "//se sucesso retorna \r\n{\r\n  \"root\": [\r\n      {\r\n          \"name\": \"\", //nome do arquivo (test.png)\r\n          \"type\": \"\", //tipo do arquivo (image/png)\r\n          \"urltmp\": \"\" //url temporaria para download (expira em 10 dias)\r\n      }\r\n  ]\r\n}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Enviar Anexos

- **Chave:** 941
- **Método:** `PUT`
- **Ação:** `/v1/enviar`

**Request:**
```json
{
  "Chave": 941,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 941,
    "Ordem": 3306,
    "Metodo": "PUT",
    "Host": "https://files.desk.ms",
    "Acao": "/v1/enviar",
    "Titulo": "Enviar Anexos",
    "Grupo": "Base de Conhecimento",
    "Header": "Authorization: Token da API\r\nContent-Type: application/json",
    "Request": "{\r\n    \"codbase\": \"\",\r\n    \"base64\": \"\",  //string Base64 (até 4MB) ou URL direta (até 20MB)\r\n    \"type\": \"\",    //tipo do arquivo (image/png)\r\n    \"name\": \"\"\t   //nome do arquivo (test.png)\r\n}",
    "Response": "//se sucesso retorna {\"sucesso\":\"true\"}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Campo Extra

### Dados de um Campo Extra

- **Chave:** 303
- **Método:** `POST`
- **Ação:** `/CampoExtra`

**Request:**
```json
{
  "Chave": 303,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 303,
    "Ordem": 5901,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/CampoExtra",
    "Titulo": "Dados de um Campo Extra",
    "Grupo": "Campo Extra",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n    \"TCampoExtra\": {\r\n        \"Chave\": 1512,\t\t\t\t\r\n        \"Nome\": \"Telefone 3\",\r\n        \"NomeAlias\": \"Telefone 3\",\t\t//Label do Campo Extra\r\n        \"Obrig\": \"S\",\t\t//Campo Extra obrigatório Sim ou Não\r\n        \"Mascara\": \"(00) 0000-0000\",\r\n        \"Lista\": \"\",\t\t\t//Listagem de opções padrão\r\n        \"Pergrupo\": \"000110\",\t\t//Sequencia dos Grupos do campo \"Permissão a Grupo\"\r\n        \"NomeEnUs\": \"\",\t\t\t//Nome do Campo Extra do Idioma Inglês\r\n        \"ListaEnUs\": \"\",\t\t//Lista de Opções do Idioma Inglês\r\n        \"NomeEs\": \"\",\t\t\t//Nome do Campo Extra do Idioma Espanhol\r\n        \"ListaEs\": \"\",\t\t\t//Lista de Opções do Idioma Espanhol\r\n        \"Tipo\": \"Interações\",\r\n        \"Autocat\": \"2914\",\t\t//Chave das Autocategorias\r\n        \"GridChOrdem\": 0,\t\t//Ordem do Campo Extra no Formulário\r\n        \"Codgrupo\": \"000114,000105\",\t//Sequencia dos Grupos do campo \"Grupo\"\r\n        \"Codstatus\": \"000002,000004\"\t//Sequencia dos Status \r\n    }\r\n}"
  }
}
```

---

### Salvar Campo Extra

- **Chave:** 304
- **Método:** `PUT`
- **Ação:** `/CampoExtra`

**Request:**
```json
{
  "Chave": 304,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 304,
    "Ordem": 5902,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/CampoExtra",
    "Titulo": "Salvar Campo Extra",
    "Grupo": "Campo Extra",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TCampoExtra\": \r\n  {\r\n\t\"Chave\": \"\",\t\t\t//Caso não enviado cria um novo registro\r\n\t\"Obrig\":\"N\", \t\t\t//Se o campo extra é obrigatório S ou N\r\n\t\"Nome\": \"Tipo de Contrato\",\t//Nome do Campo Extra\r\n\t\"NomeAlias\":\"\",     \t\t//Label do Campo Extra\r\n\t\"Mascara\":\"\",       \t\t//Marcara para o Campo Extra\r\n\t\"Lista\":[\"1\",\"2\",\"3\"],\t\t//Criar Lista de Opções (Caso não enviado será campo para digitar)\r\n\t\"Pergrupo\":[\"\"], \t\t//Grupos que podem visualizar separados por vírgula\r\n\t\"NomeEnUs\":\"\",\t\t\t//Nome do Campo Extra para Idioma Inglês\r\n\t\"ListaEnUs\":[\"\"],\t\t//Lista de Opções para Idioma Inglês (Caso não enviado será campo para digitar)\r\n\t\"NomeEs\":\"\",\t\t\t//Nome do Campo Extra para Idioma Espanhol\r\n\t\"ListaEs\":\"\",\t\t\t//Lista de Opções para Idioma Espanhol (Caso não enviado será campo para digitar)\r\n\t\"Tipo\":\"1\", \t\t\t//Obrigatório! Escolha entre: Chamado 1, Clientes 2, Solicitantes 3, Interações 4\r\n\t\"AutoCat\":[\"\"], \t\t//Código das Autocategorias as quais o campo se aplica. Apenas para Tipo 1 e 2.\r\n\t\"GridChOrdem\":\"2\", \t\t//Ordem do Campo Extra no Chamado. Apenas para Tipo 1.\r\n\t\"Codstatus\":[\"\"], \t\t//Sequencia dos Status. Apenas Tipo 2.\r\n\t\"Codgrupo\":[\"\"]  \t\t//Sequencia dos Grupos. Apenas Tipo 2.\r\n  }\r\n}\r\n\r\nMáscara\r\nExemplos:\r\nData: 00/00/0000\r\nHora: 00:00:00\r\nTelefone:0000-0000\r\nTelefone:(00) 0000-0000\r\nIP:099.099.099.099\r\nPercentual: ##0,00%\r\nDinheiro: #.##0,00\r\nTextarea: [textarea]",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Campo Extra

- **Chave:** 305
- **Método:** `DELETE`
- **Ação:** `/CampoExtra`

**Request:**
```json
{
  "Chave": 305,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 305,
    "Ordem": 5903,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/CampoExtra",
    "Titulo": "Deletar Campo Extra",
    "Grupo": "Campo Extra",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do campo extra\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um campo extra",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Campos Extra

### Lista de Campos Extras

- **Chave:** 302
- **Método:** `POST`
- **Ação:** `/CampoExtra/lista`

**Request:**
```json
{
  "Chave": 302,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 302,
    "Ordem": 5900,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/CampoExtra/lista",
    "Titulo": "Lista de Campos Extras",
    "Grupo": "Campos Extra",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\t//Escolha entre: Chamado 1, Clientes 2, Solicitantes 3, Interações 4. Caso omitido trará todos.\r\n  \"Colunas\":\t//Colunas a serem exibidas, Caso não seja enviado trará todas \r\n  {\t\r\n\t\"Chave\":\"on\",\r\n\t\"Nome\":\"on\",\r\n\t\"NomeAlias\":\"on\",\t//Label do Campo Extra\r\n\t\"Obrig\":\"on\",\t//Se Campo Extra é Obrigatório\r\n\t\"Tipo\":\"on\"\t//Tipo do Campo Extra\r\n  },\r\n  \"Ordem\": [ //Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 13065,\r\n            \"Nome\": \"Campo Extra 1\",\r\n            \"NomeAlias\": \"\",\r\n            \"Obrig\": \"S\",\r\n            \"Tipo\": \"Chamado\"\r\n        }\r\n    ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

## Cargos

### Lista de Cargos

- **Chave:** 277
- **Método:** `POST`
- **Ação:** `/Cargos/lista`

**Request:**
```json
{
  "Chave": 277,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 277,
    "Ordem": 5400,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Cargos/lista",
    "Titulo": "Lista de Cargos",
    "Grupo": "Cargos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Cargo

- **Chave:** 278
- **Método:** `POST`
- **Ação:** `/Cargos`

**Request:**
```json
{
  "Chave": 278,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 278,
    "Ordem": 5401,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Cargos",
    "Titulo": "Dados de um Cargo",
    "Grupo": "Cargos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TCargo\": {    \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Cargo (Simples)

- **Chave:** 279
- **Método:** `PUT`
- **Ação:** `/Cargos`

**Request:**
```json
{
  "Chave": 279,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 279,
    "Ordem": 5402,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Cargos",
    "Titulo": "Salvar Cargo (Simples)",
    "Grupo": "Cargos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TCargo\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Cargos (Completa)

- **Chave:** 796
- **Método:** `PUT`
- **Ação:** `/Cargos`

**Request:**
```json
{
  "Chave": 796,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 796,
    "Ordem": 5403,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Cargos",
    "Titulo": "Salvar Cargos (Completa)",
    "Grupo": "Cargos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TCargo\": {\r\n        \"Chave\": \" \", // Chave única do cargo, se vazio cria novo, se valor edita\r\n        \"Nome\": \"Gamma\" // Nome do cargo\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Cargo

- **Chave:** 280
- **Método:** `PUT`
- **Ação:** `/Cargos`

**Request:**
```json
{
  "Chave": 280,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 280,
    "Ordem": 5404,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Cargos",
    "Titulo": "Ativar/Desativar Cargo",
    "Grupo": "Cargos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do cargo\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um cargo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Cargo

- **Chave:** 281
- **Método:** `DELETE`
- **Ação:** `/Cargos`

**Request:**
```json
{
  "Chave": 281,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 281,
    "Ordem": 5405,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Cargos",
    "Titulo": "Deletar Cargo",
    "Grupo": "Cargos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do cargo\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um cargo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Categorias

### Lista de Categorias

- **Chave:** 33
- **Método:** `POST`
- **Ação:** `/Categorias/lista`

**Request:**
```json
{
  "Chave": 33,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 33,
    "Ordem": 500,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Categorias/lista",
    "Titulo": "Lista de Categorias",
    "Grupo": "Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t\t\t//Pesquisa pelo nome da Categoria\r\n  \"Ativo\": \"S\",\t\t\t\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\t\t\r\n  \"Ordem\": [\t\t\t\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"SOFTWARE\",\r\n      \"Sequencia\": \"000024\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Categoria

- **Chave:** 34
- **Método:** `POST`
- **Ação:** `/Categorias`

**Request:**
```json
{
  "Chave": 34,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 34,
    "Ordem": 501,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Categorias",
    "Titulo": "Dados de um Categoria",
    "Grupo": "Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TCategoria\": {   \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"SOFTWARE\",\r\n    \"PerGrupo\":\"\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Categoria (Simples)

- **Chave:** 35
- **Método:** `PUT`
- **Ação:** `/Categorias`

**Request:**
```json
{
  "Chave": 35,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 35,
    "Ordem": 502,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Categorias",
    "Titulo": "Salvar Categoria (Simples)",
    "Grupo": "Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TCategoria\": {\r\n    \"Chave\": \"\", \t\t\t\t//Se vazio cria registro\r\n    \"Pergrupo\": [\"000010\",\"000012\"], \t//Código dos grupo(s) de atendimento caso haja alguma limitação\r\n    \"Nome\": \"SOFTWARE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Categorias

- **Chave:** 36
- **Método:** `PUT`
- **Ação:** `/Categorias`

**Request:**
```json
{
  "Chave": 36,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 36,
    "Ordem": 503,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Categorias",
    "Titulo": "Ativar/Desativar Categorias",
    "Grupo": "Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //Chave da Categoria\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um categoria",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Categorias

- **Chave:** 37
- **Método:** `DELETE`
- **Ação:** `/Categorias`

**Request:**
```json
{
  "Chave": 37,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 37,
    "Ordem": 504,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Categorias",
    "Titulo": "Deletar Categorias",
    "Grupo": "Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //Chave da categoria\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um categoria",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Causas

### Lista de Causas

- **Chave:** 53
- **Método:** `POST`
- **Ação:** `/Causas/lista`

**Request:**
```json
{
  "Chave": 53,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 53,
    "Ordem": 900,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Causas/lista",
    "Titulo": "Lista de Causas",
    "Grupo": "Causas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Causa

- **Chave:** 54
- **Método:** `POST`
- **Ação:** `/Causas`

**Request:**
```json
{
  "Chave": 54,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 54,
    "Ordem": 901,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Causas",
    "Titulo": "Dados de uma Causa",
    "Grupo": "Causas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TCausa\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Causas (Simples)

- **Chave:** 798
- **Método:** `PUT`
- **Ação:** `/Causas`

**Request:**
```json
{
  "Chave": 798,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 798,
    "Ordem": 902,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Causas",
    "Titulo": "Salvar Causas (Simples)",
    "Grupo": "Causas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TCausa\": {\r\n        \"Chave\": \" \", // Chave da causa (se vazio, cria novo registro)\r\n        \"Nome\": \"Alpha\", // Nome da causa\r\n        \"NomeEnUs\": \" \", // Nome em inglês\r\n        \"NomeEs\": \" \" // Nome em espanhol\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Causa

- **Chave:** 56
- **Método:** `PUT`
- **Ação:** `/Causas`

**Request:**
```json
{
  "Chave": 56,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 56,
    "Ordem": 904,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Causas",
    "Titulo": "Ativar/Desativar Causa",
    "Grupo": "Causas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do causa\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um causa",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Causa

- **Chave:** 57
- **Método:** `DELETE`
- **Ação:** `/Causas`

**Request:**
```json
{
  "Chave": 57,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 57,
    "Ordem": 905,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Causas",
    "Titulo": "Deletar Causa",
    "Grupo": "Causas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do causa\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um causa",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Centro de Custo

### Lista de Centro de Custo

- **Chave:** 126
- **Método:** `POST`
- **Ação:** `/CentroCusto/lista`

**Request:**
```json
{
  "Chave": 126,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 126,
    "Ordem": 2300,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/CentroCusto/lista",
    "Titulo": "Lista de Centro de Custo",
    "Grupo": "Centro de Custo",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"S\",\t\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"45\",\r\n      \"Nome\": \"CENTRO DE CUSTO - RH\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Centro de Custo

- **Chave:** 127
- **Método:** `POST`
- **Ação:** `/CentroCusto`

**Request:**
```json
{
  "Chave": 127,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 127,
    "Ordem": 2301,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/CentroCusto",
    "Titulo": "Dados de um Centro de Custo",
    "Grupo": "Centro de Custo",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"45\"\r\n}",
    "Response": "{\r\n  \"TCentroCusto\": {\r\n    \"Chave\": 45,    \r\n    \"Nome\": \"CENTRO DE CUSTO - RH\"\r\n  }\r\n}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Centro de Custo (Simples)

- **Chave:** 128
- **Método:** `PUT`
- **Ação:** `/CentroCusto`

**Request:**
```json
{
  "Chave": 128,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 128,
    "Ordem": 2302,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/CentroCusto",
    "Titulo": "Salvar Centro de Custo (Simples)",
    "Grupo": "Centro de Custo",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TCentroCusto\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"CENTRO DE CUSTO - SUPORTE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Centro de Custo

- **Chave:** 129
- **Método:** `PUT`
- **Ação:** `/CentroCusto`

**Request:**
```json
{
  "Chave": 129,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 129,
    "Ordem": 2303,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/CentroCusto",
    "Titulo": "Ativar/Desativar Centro de Custo",
    "Grupo": "Centro de Custo",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do centrocusto\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um centro de custo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Centro de Custo

- **Chave:** 130
- **Método:** `DELETE`
- **Ação:** `/CentroCusto`

**Request:**
```json
{
  "Chave": 130,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 130,
    "Ordem": 2304,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/CentroCusto",
    "Titulo": "Deletar Centro de Custo",
    "Grupo": "Centro de Custo",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do Centro de Custo\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um centro de custo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Chamado Programado

### Lista de Chamado Programado

- **Chave:** 98
- **Método:** `POST`
- **Ação:** `/ChamadoProgramado/lista`

**Request:**
```json
{
  "Chave": 98,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 98,
    "Ordem": 1700,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadoProgramado/lista",
    "Titulo": "Lista de Chamado Programado",
    "Grupo": "Chamado Programado",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Chamado Programado

- **Chave:** 99
- **Método:** `POST`
- **Ação:** `/ChamadoProgramado`

**Request:**
```json
{
  "Chave": 99,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 99,
    "Ordem": 1701,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadoProgramado",
    "Titulo": "Dados de um Chamado Programado",
    "Grupo": "Chamado Programado",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TChamadoProgramado\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Chamado Programado (Simples)

- **Chave:** 800
- **Método:** `PUT`
- **Ação:** `/ChamadoProgramado`

**Request:**
```json
{
  "Chave": 800,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 800,
    "Ordem": 1702,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadoProgramado",
    "Titulo": "Salvar Chamado Programado (Simples)",
    "Grupo": "Chamado Programado",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TChamadoProgramado\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Tipodata\": \"1\", // 1 = Dia único, 2 = Dias da Semana, 3 = Dias do mês, 4 = Outros\r\n        \"DataDia\": \"05-06-2025\", // Data do chamado\r\n        \"Horario\": \"00:00\", // Horário\r\n        \"AutoCategoria\": \"Administrativo - Compras - Requisição\", // Auto-categoria\r\n        \"Assunto\": \"Alpha\", // Assunto\r\n        \"Cliente\": \"29\", // Código do cliente\r\n        \"Usuario\": \"110\", // Código do Solicitante\r\n        \"Solicitacao\": \"000071\", // Código da solicitação\r\n        \"Tipoocorrencia\": \"000004\", // Código Tipo de ocorrência\r\n        \"Categoria\": \"005513\", // Código Categoria\r\n        \"Tipo\": \"000278\", // Código Tipo\r\n        \"Grupo\": \"Alpha\", // Código Grupo\r\n        \"Impacto\": \"000003\", // Código Impacto\r\n        \"Urgencia\": \"000003\", // Código Urgência\r\n        \"Descricao\": \"Omega\" // Descrição do chamado\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Chamado Programado (Completa)

- **Chave:** 799
- **Método:** `PUT`
- **Ação:** `/ChamadoProgramado`

**Request:**
```json
{
  "Chave": 799,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 799,
    "Ordem": 1703,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadoProgramado",
    "Titulo": "Salvar Chamado Programado (Completa)",
    "Grupo": "Chamado Programado",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TChamadoProgramado\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Tipodata\": \"1\", // 1 = Dia único, 2 = Dias da Semana, 3 = Dias do mês, 4 = Outros\r\n        \"DataDia\": \"19-06-2025\", // Data do chamado\r\n        \"Horario\": \"01:00\", // Horário do chamado\r\n        \"Pergrupo\": [\r\n            \"000038\"\r\n        ], // Lista de grupos\r\n        \"Feriados\": [\r\n            \"7\"\r\n        ], // Lista de feriados\r\n        \"AutoCategoria\": \"Administrativo - Contas a Pagar - Relatórios - Pagamentos a Fornecedores - Dúvida\", //  Auto-categoria\r\n        \"Assunto\": \"Zeta\", // Assunto do chamado\r\n        \"Cliente\": \"1\", // Código do cliente\r\n        \"Usuario\": \"16\", // Código do Solicitante\r\n        \"Solicitacao\": \"000071\", // Código da solicitação\r\n        \"Tipoocorrencia\": \"000002\", // Tipo de ocorrência\r\n        \"Categoria\": \"005500\", // Código da Subcategoria\r\n        \"Tipo\": \"000222\", // Código do Tipo do Chamado\r\n        \"Operador\": \"21\", // Código do operador\r\n        \"Grupo\": \"Alpha\", // Código do grupo\r\n        \"Impacto\": \"000003\", // Código do impacto\r\n        \"Urgencia\": \"000003\", // Código da urgência\r\n        \"Descricao\": \"Omega\", // Descrição do chamado\r\n        \"Obsinterna\": \"Observação Interna\", // Observação interna do chamado\r\n        \"Enviaemailativo\": \"on\" // Indica se envia e-mail (on/off)\r\n    },\r\n    \"TCampoExtraGeral\": {\r\n        \"8359\": \" \" // Campo extra geral, se necessário\r\n    },\r\n    \"TChamadoProgramadoOp\": [\r\n        {\r\n            \"Chave\": \" \", // Chave do operador (se vazio, cria novo)\r\n            \"Obsoperador\": \"21\", // Código do operador\r\n            \"Nome\": \"Gamma\", // Nome do operador\r\n            \"CompartilharAtivo\": \"S\" // Indica se o compartilhamento está ativo (S/N)\r\n        }\r\n    ],\r\n    \"TChamadoProgramadoUsu\": [\r\n        {\r\n            \"Chave\": \" \", // se vazio, cria novo\r\n            \"Obsusuario\": \"000085\" // Código do Solicitante\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Chamado Programado

- **Chave:** 101
- **Método:** `PUT`
- **Ação:** `/ChamadoProgramado`

**Request:**
```json
{
  "Chave": 101,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 101,
    "Ordem": 1704,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadoProgramado",
    "Titulo": "Ativar/Desativar Chamado Programado",
    "Grupo": "Chamado Programado",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do chamado programado\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um chamado programado",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Chamado Programado

- **Chave:** 102
- **Método:** `DELETE`
- **Ação:** `/ChamadoProgramado`

**Request:**
```json
{
  "Chave": 102,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 102,
    "Ordem": 1705,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadoProgramado",
    "Titulo": "Deletar Chamado Programado",
    "Grupo": "Chamado Programado",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do chamado programado\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um chamado programado",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Chamados Filhos em Cascata

### Lista Chamados Filhos em Cascata

- **Chave:** 803
- **Método:** `POST`
- **Ação:** `/FilhosCascata/lista`

**Request:**
```json
{
  "Chave": 803,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 803,
    "Ordem": 9400,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/FilhosCascata/lista",
    "Titulo": "Lista Chamados Filhos em Cascata",
    "Grupo": "Chamados Filhos em Cascata",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \" \", // Parâmetro de pesquisa (opcional)\r\n    \"Ativo\": \"1\" // Filtra apenas os ativos\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000002\",\r\n            \"ChamadoPai\": \"Administrativo - Contas a Pagar - Relatórios - Elaborar\",\r\n            \"Listaautocategoria\": \"8039\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de Chamados Filhos em Cascata

- **Chave:** 802
- **Método:** `POST`
- **Ação:** `/FilhosCascata`

**Request:**
```json
{
  "Chave": 802,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 802,
    "Ordem": 9401,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/FilhosCascata",
    "Titulo": "Dados de Chamados Filhos em Cascata",
    "Grupo": "Chamados Filhos em Cascata",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave do chamado filho em cascata\r\n}",
    "Response": "{\r\n    \"TFilhoCascata\": {\r\n        \"Sequencia\": 22928,\r\n        \"Chave\": \"000002\",\r\n        \"ChamadoPai\": \"[{ 'Administrativo - Contas a Pagar - Relatórios - Elaborar' : 'Administrativo - Contas a Pagar - Relatórios - Elaborar' }]\",\r\n        \"Listaautocategoria\": \"[{ '8039' : 'Administrativo - Contratos - Manutenção de Filiais - Dúvida' }]\"\r\n    }\r\n}"
  }
}
```

---

### Salvar Chamados Filhos em Cascata (Completa)

- **Chave:** 805
- **Método:** `PUT`
- **Ação:** `/FilhosCascata`

**Request:**
```json
{
  "Chave": 805,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 805,
    "Ordem": 9402,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/FilhosCascata",
    "Titulo": "Salvar Chamados Filhos em Cascata (Completa)",
    "Grupo": "Chamados Filhos em Cascata",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TFilhoCascata\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"ChamadoPai\": \"Administrativo - Contas a Pagar - Relatórios - Elaborar\", // Chamado pai vinculado\r\n        \"Listaautocategoria\": [\r\n            \"8039\"\r\n        ] // Lista de auto-categorias vinculadas\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Chamados Filhos em Cascata

- **Chave:** 804
- **Método:** `PUT`
- **Ação:** `/FilhosCascata`

**Request:**
```json
{
  "Chave": 804,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 804,
    "Ordem": 9403,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/FilhosCascata",
    "Titulo": "Ativar/Desativar Chamados Filhos em Cascata",
    "Grupo": "Chamados Filhos em Cascata",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \", // Chave do chamado filho em cascata\r\n    \"Ativo\": \"S\" // Define se está ativo (S) ou inativo (N)\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Chamados Filhos em Cascata

- **Chave:** 801
- **Método:** `DELETE`
- **Ação:** `/FilhosCascata`

**Request:**
```json
{
  "Chave": 801,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 801,
    "Ordem": 9404,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/FilhosCascata",
    "Titulo": "Deletar Chamados Filhos em Cascata",
    "Grupo": "Chamados Filhos em Cascata",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave do chamado filho em cascata a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Chamados Operador

### Lista de Chamados

- **Chave:** 82
- **Método:** `POST`
- **Ação:** `/ChamadosSuporte/lista`

**Request:**
```json
{
  "Chave": 82,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 82,
    "Ordem": 1500,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/lista",
    "Titulo": "Lista de Chamados",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\":\"\", \t//Pesquisa por Assunto,Código,Descrição,Solicitante,Status,Operador ou Dados do Cliente\r\n  \"Tatual\":\"\", \t//Opcional para uso com mais de 3000 registros, define a partir de qual registro exibir\r\n  \"Ativo\":\"Todos\",\t//Pode usar um texto pré definido ou o código do Status*\r\n  \"StatusSLA\":\"\", //S: Apenas com SLA, A: Apenas sem SLA, N: Com e Sem SLA (todos)\r\n  \"Colunas\": \t//Colunas a serem exibidas, Caso não seja enviado trará todas\r\n  {\r\n\t\"Chave\":\"on\",\t\t//Chave do chamado\r\n\t\"CodChamado\":\"on\",\t//Código de referência do chamado (mmaa-000000)\r\n\t\"NomePrioridade\":\"on\",\t//Prioridade do chamado\r\n\t\"DataCriacao\":\"on\",\t//Data da criação\r\n\t\"HoraCriacao\":\"on\",\t//Hora da criação\r\n\t\"DataFinalizacao\":\"on\",\t//Data da finalização\r\n\t\"HoraFinalizacao\":\"on\", //Hora da finalização\r\n\t\"DataAlteracao\":\"on\", \t//Data da Ultima Alteração\r\n\t\"HoraAlteracao\":\"on\", \t//Hora da Ultima Alteração\r\n\t\"NomeStatus\":\"on\",\t//Nome do Status atual do chamado\r\n\t\"Assunto\":\"on\",\r\n        \"AssuntoEmailChamado\":\"on\",\t\r\n\t\"Descricao\":\"on\",\r\n\t\"ChaveUsuario\":\"on\",\t//Código do Solicitante\t\r\n\t\"NomeUsuario\":\"on\",\t\t//Primeiro nome do Solicitante\r\n\t\"SobrenomeUsuario\":\"on\",\t//Sobrenome do Solicitante\r\n        \"NomeCompletoSolicitante\":\"on\", //Nome Completo do Solicitante\r\n\t\"SolicitanteEmail\":\"on\",\t//Email do Solicitante\r\n        \"CodOperador\":\"on\", //Código do Operador\r\n\t\"NomeOperador\":\"on\",\t\t//Primeiro nome do Operador\r\n\t\"SobrenomeOperador\":\"on\",\t//Sobrenome do Operador\r\n\t\"TotalAcoes\":\"on\",\t\t//Quantidade de ações realizadas no chamado\r\n\t\"TotalAnexos\":\"on\",\r\n\t\"Sla\":\"on\",\t\t\t//Exibe as informações sobre o SLA (várias colunas serão exibidas)\r\n\t\"CodGrupo\":\"on\",\t\t//Código do grupo de atendimento do chamado\r\n\t\"NomeGrupo\":\"on\"\t\t//Nome do grupo de atendimento do chamado\r\n\t\"CodSolicitacao\":\"on\", \t\t//Código de Solicitação\r\n\t\"CodSubCategoria\":\"on\", \t//Código de Sub Categoria\r\n\t\"CodTipoOcorrencia\":\"on\", \t//Código do Tipo de Ocorrência\r\n\t\"CodCategoriaTipo\":\"on\", \t//Código do Tipo de Categoria\r\n\t\"CodPrioridadeAtual\":\"on\", \t//Código da Prioridade\r\n\t\"CodStatusAtual\":\"on\", \t\t//Código do Status Atual\r\n        \"TokenPS\":\"on\",\t                //Token da Pesquisa de Satisfação\r\n\t\"_6313\":\"on\"\t\t\t//Para solicitar valores de campos extras utilize underline + código do campo extra\r\n  },\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Chave\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\t\r\n    }\r\n  ]\r\n}\r\n\r\n//OPÇÕES DISPONÍVEIS PARA O CAMPO ATIVO\r\n#Fixos\r\nTodos, Favoritos, Compartilhados, EmAberto, Conversas, NaoCategorizado, NaFila, MeusChamados\r\n\r\n#Outros Status\r\nUsar o código do Status com os zeros (Exemplo com Status Finalizado \"Ativo\":\"000002\")",
    "Response": "{\r\n  \"root\":\r\n  [\r\n    {\r\n\t\"Chave\":\"1\",\r\n\t\"CodChamado\":\"1013-000001\",\r\n\t\"NomePrioridade\":\"5 - PLANEJADA\",\r\n\t\"DataCriacao\":\"2013-10-31\",\r\n\t\"HoraCriacao\": \"11:02:38\",\r\n\t\"DataFinalizacao\":\"2013-10-31\",\r\n\t\"HoraFinalizacao\": \"16:41\",\r\n\t\"DataAlteracao\":\"2013-11-01\",\r\n\t\"HoraAlteracao\":\"10:30:25\",\r\n\t\"NomeStatus\":\"RESOLVIDO\",\r\n\t\"Assunto\":\"TI - MONITOR N\\u00c3O LIGA\",\r\n\t\"Descricao\":\"Meu monitor n\\u00e3o est\\u00e1 ligando.\\r\\n\\r\\nPoderiam verificar?\\r\\n\\r\\nGrato\",\r\n\t\"ChaveUsuario\":\"322\",\r\n\t\"NomeUsuario\":\"RAFAEL\",\r\n\t\"SobrenomeUsuario\":\"TEIXEIRA\",\r\n\t\"NomeOperador\":\"CELIO\",\r\n\t\"SobrenomeOperador\":\"FABIANO\",\r\n\t\"TotalAcoes\":\"2\",\r\n\t\"TotalAnexos\":\"0\",\r\n\t\"SlaInternoCliente\":\"C\", \t\t\t//I = Sla Interno, C = Sla Contratual\r\n\t\"TempoRestantePrimeiroAtendimento\":\"-00:03:05\",\t//Caso negativo o tempo será em atraso\r\n\t\"TempoRestanteSegundoAtendimento\":\"03:59:10\",\t//Caso negativo o tempo será em atraso\r\n\t\"ExpiraEm\":\"2017-12-13 00:02\",\t//Quando o SLA atual expira\r\n\t\"SlaAndamento\":\"S\",\t\t//S = ATIVO , P = PAUSA , A = AGENDADO\r\n\t\"Sla1Expirado\":\"S\",\t\t//Se expirou o primeiro atendimento\r\n\t\"Sla2Expirado\":\"N\",\t\t//Se expirou o tempo de solução\r\n\t\"SequenciaGrupo\":\"000012\", \t//Código do Grupo de atendimento do Chamado\r\n\t\"NomeGrupo\":\"Suporte Nível 1\" \t//Nome do Grupo de atendimento do Chamado\r\n    },\r\n\t\"total\":\"1\"\r\n  ]\r\n}"
  }
}
```

---

### Dados da Abertura do Chamado

- **Chave:** 83
- **Método:** `POST`
- **Ação:** `/ChamadosSuporte`

**Request:**
```json
{
  "Chave": 83,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 83,
    "Ordem": 1501,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte",
    "Titulo": "Dados da Abertura do Chamado",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Número do chamado que deseja consultar\r\n    \"CamposExtras\": \"true\", // Define se os Campos Extras vinculados ao chamado devem ser retornados (\"true\" ou \"false\")\r\n    \"Observadores\": \"true\", // Define se os Observadores do chamado devem ser incluídos na resposta (\"true\" ou \"false\")\r\n    \"Traducao\": \"true\", // Define se os campos com tradução vinculados ao chamado devem ser retornados (\"true\" ou \"false\")\r\n    \"ICs\": \"true\", // Define se os ICs vinculados ao chamado devem ser retornados (\"true\" ou \"false\")\r\n    \"AssuntoEmail\": \"true\" // Define se no retorno da requisição deve ser retornado o Assunto Original do Chamado  (\"true\" ou \"false\")\r\n}",
    "Response": "{\r\n    \"TChamado\": {\r\n        \"Chave\": 3014, // Código interno do Chamado\r\n        \"CodChamado\": \"0925-000212\", // Número do Chamado referência\r\n        \"DataCriacao\": \"2025-09-18\", // Data de criação do Chamado\r\n        \"HoraCriacao\": \"10:41:43\", // Hora de criação do Chamado\r\n        \"DataFinalizacao\": \"0000-00-00\", // Data de Finalização do Chamado\r\n        \"HoraFinalizacao\": \"\", // Hora da Finalização do Chamado\r\n        \"Assunto\": \"Administrativo - Contas a Receber - Relatórios - Dúvida\", // Assunto do Chamado\r\n        \"CodAutoCategoria\": 8016, // Código da Auto-Categoria\r\n        \"Descricao\": \"Olá time, tenho uma dúvida sobre Relatórios\", // Descrição do Chamado\r\n        \"CodImpacto\": \"000001\", // Codigo do Impacto\r\n        \"CodUrgencia\": \"000001\", // Codogo da Urgência\r\n        \"CodUsuario\": [\r\n            {\r\n                \"id\": \"31\", // Código do Solicitante\r\n                \"text\": \"Luan Adm\" // Nome completo do Solicitante\r\n            }\r\n        ],\r\n        \"CodCliente\": [\r\n            {\r\n                \"id\": \"1\", // Código do Cliente\r\n                \"text\": \"Desk Manager Ltda\" // Nome completo do Cliente\r\n            }\r\n        ],\r\n        \"ClienteCnpj\": \"12.345.678/0001-77\", // Número do CNPJ do Cliente\r\n        \"CodSolicitacao\": [\r\n            {\r\n                \"id\": \"15\", // Código da interno da Solicitação\r\n                \"sequence\": \"000004\", // Código da Solicitação\r\n                \"text\": \"Telefone\" // Nome da Solicitação \r\n            }\r\n        ],\r\n        \"CodSubCategoria\": [\r\n            {\r\n                \"id\": \"8058\", // Código interno da subcategoria\r\n                \"sequence\": \"005501\", // Código da Sequencua\r\n                \"text\": \"Administrativo - Contas a Receber - Relatórios\" // Nome da Subcategoria\r\n            }\r\n        ],\r\n        \"CodStatusAtual\": [\r\n            {\r\n                \"id\": \"372\", // Código interno do Status Atual\r\n                \"sequence\": \"000001\", // Código do Status Atual\r\n                \"text\": \"Aguardando Atendimento\" // Nome do Status\r\n            }\r\n        ],\r\n        \"CodTipoOcorrencia\": [\r\n            {\r\n                \"id\": \"264\", // Código Interno do Tipo de Ocorrência\r\n                \"sequence\": \"000002\", // Código do Tipo de Ocorrência\r\n                \"text\": \"Informação\" // Texto do Tipo de Ocorrência\r\n            }\r\n        ],\r\n        \"CodCategoriaTipo\": [\r\n            {\r\n                \"id\": \"8185\", // Código interno da Tipo\r\n                \"sequence\": \"000222\", // Código da Tipo\r\n                \"text\": \"Dúvida\" // Nome do Tipo\r\n            }\r\n        ],\r\n        \"CodPrioridadeAtual\": [\r\n            {\r\n                \"id\": \"256\", // Código interno da Prioridade \r\n                \"sequence\": \"000001\", // Código da Prioridade \r\n                \"text\": \"1 - Muito Alta\" // Nome da Prioridade\r\n            }\r\n        ],\r\n        \"ObservacaoInterna\": \"\", // Observação do Chamado\r\n        \"PossuiPS\": \"N\", // Se o Chamado possuí PS\r\n        \"ChamadoPai\": \"N\", // Se o Chamado é Pai\r\n        \"ChamadoFilho\": \"N\", // Se o Chamado é Filho\r\n        \"PossuiSla\": \"S\", // Caso o Chamado possui SLA\r\n        \"SlaInternoCliente\": \"I\",\r\n        \"PrimeiroAtendimento\": \"N\", // Caso o Chamado esteja no primeiro atendimento\r\n        \"SegundoAtendimento\": \"N\", // Caso o Chamado esteja no segundo atendimento\r\n        \"ExpiraEm\": \"2025-09-18 10:46:00\", // Data que o SLA do Chamado expira\r\n        \"SlaAndamento\": \"S\", // Caso o Chamado esteja em Andamento\r\n        \"TAcoes\": 1, // Quantidade de Interações\r\n        \"THorasSlaStatusAtual\": \"00:05:00\", // Horas do SLA Atual\r\n        \"TempoRestantePrimeiroAtendimento\": \"00:05:55\",\r\n        \"TempoRestanteSegundoAtendimento\": \"03:00:55\",\r\n        \"Sla1Expirado\": \"N\",\r\n        \"Sla2Expirado\": \"N\",\r\n        \"CodChamadoSla\": 2638,\r\n        \"ExpPrimeiroAtendimentoDataHora\": \"2025-09-18 10:46:43\",\r\n        \"ExpSegundoAtendimentoDataHora\": \"2025-09-18 13:41:43\",\r\n        \"CodGrupo\": \"000041\",\r\n        \"NomeStatus\": \"Aguardando Atendimento\",\r\n        \"AssuntoEnUs\": \"Administrative - Accounts Payable - Reports - Questions\", // Caso o campo \"Traducao\" seja \"true\", ele vai retornar esse campo em Inglês caso tenha tradução\r\n        \"AssuntoEs\": \"Administrativo - Cuentas por Pagar - Informes - Preguntas\", // Caso o campo \"Traducao\" seja \"true\", ele vai retornar esse campo em Espanhol caso tenha tradução\r\n        \"AssuntoEmailChamado\": \"Chamado original\", // Assunto original do chamado antes da categorização. Para que este campo seja retornado, é necessário incluir \"AssuntoEmail\": \"true\" no body da requisição.\r\n        \"CodOperador\": [\r\n            {\r\n                \"id\": \"43\",\r\n                \"text\": \"João Souza\"\r\n            }\r\n        ]\r\n    },\r\n    \"TCamposExtras\": [ // Caso o parâmetro \"CamposExtras\" seja \"true\"\r\n        {\r\n            \"nomecampoextra\": \"Campo Extras 1\", // Nome do Campo extra\r\n            \"LabelAjuda\": \"\", // Label explicativa do Campo Extra\r\n            \"lista\": \"\", // Valor da Lista caso seja um Campo Extra de Lista\r\n            \"listabase\": \"\", // Valor da Base da Lista\r\n            \"codcampoextra\": 16876, // Código do Campo Extra\r\n            \"valcampoextra\": \"Campo Extras 1\", // Valor do Campo Extra\r\n            \"ordemcampoextra\": 0, // Ordem do Campo Extra\r\n            \"chave\": 20746,\r\n            \"lmultipla\": \"N\" // S para Campos Extras Multiplos\r\n        }\r\n    ],\r\n    \"TOperadoresObservadores\": [ // Caso o parâmetro \"Observadores\" seja \"true\", vai retornar essa lista:\r\n        {\r\n            \"Chave\": 1549, // Código da lista dos Operadores Observadores\r\n            \"CodOperador\": 6, // Código do Operador\r\n            \"NomeOperador\": \"Operador \", // Nome Operador\r\n            \"SobrenomeOperador\": \"Gerente\", // Sobrenome do Operador\r\n            \"EmailOperador\": \"joao.souza@example.com\", // Email do Operador\r\n            \"Compartilhar\": \"N\" // \"S\" Caso esteja compartilhado com o Operador\r\n        }\r\n    ],\r\n    \"TUsuariosObservadores\": [ // Caso o parâmetro \"Observadores\" seja \"true\", vai retornar essa lista:\r\n        {\r\n            \"Chave\": 1548, // Código da lista dos Solicitantes Observadores\r\n            \"CodUsuario\": 16, // Código do Solicitante\r\n            \"NomeUsuario\": \"GERENTE\", // Nome do Solicitante\r\n            \"SobrenomeUsuario\": \"DESK\", // Sobrenome do Solicitante\r\n            \"EmailUsuario\": \"example@example.com\", // Email do Solicitante\r\n            \"Compartilhar\": \"N\" // \"S\" Caso esteja compartilhado com o Solicitante\r\n        }\r\n    ],\r\n    \"TIcs\": [ // Caso o parâmetro \"ICs\" seja \"true\", vai retornar essa lista:\r\n        {\r\n            \"chave\": 29, // Código do IC\r\n            \"nome\": \"IC genérico\", // Nome do IC\r\n            \"qtd\": \"1.00\", // Quantidade do IC\r\n            \"tag\": \"tag\", // Nome da Tag\r\n            \"link\": \"https://dominio.com\", // Link do IC\r\n            \"usoestoque\": \"0.00\", // Quantidade do Estoque do IC\r\n            \"serialnum\": \"GK2627X\", // Número do Serial do IC\r\n            \"descricao\": \"Descricao do IC\", // Descrição do IC\r\n            \"patrimonio\": \"00012\" // Código do IC\r\n        }\r\n    }"
  }
}
```

---

### Dados da Interação do Chamados

- **Chave:** 84
- **Método:** `POST`
- **Ação:** `/ChamadoHistoricos/lista`

**Request:**
```json
{
  "Chave": 84,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 84,
    "Ordem": 1502,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadoHistoricos/lista",
    "Titulo": "Dados da Interação do Chamados",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n\t\"Chave\":\"5432\",\t//Chave do chamado \t\r\n\t\"CodChamado\":\"\",\t//Codigo do chamado (#0000-00000)\r\n\t\"Solicitante\":\"N\",\t//Caso S: Não exibe a Observação Interna Caso N: Exibe Observação Interna\r\n\t\"Colunas\":{\t//Colunas a serem exibidas, Caso não seja enviado trará todas\r\n\t\t\"Chave\":\"on\",\r\n\t\t\"Descricao\":\"on\",\r\n\t\t\"ObservacaoInterna\":\"on\",\r\n\t\t\"Status\":\"on\",\r\n\t\t\"Aberto\":\"on\",\r\n\t\t\"DataCriacao\":\"on\",\r\n\t\t\"HoraCriacao\":\"on\",\r\n\t\t\"DataAcao\":\"on\",\r\n\t\t\"Solicitante\":\"on\",\r\n\t\t\"Operador\":\"on\",\r\n\t\t\"NomeFormaAtendimento\":\"on\",\r\n\t\t\"CodCausa\":\"on\",\r\n\t\t\"NomeCausa\":\"on\",\r\n\t\t\"HoraAcaoInicio\":\"on\",\r\n\t\t\"HoraAcaoFim\":\"on\",\r\n\t\t\"TotalHoras\":\"on\",\r\n\t\t\"_0001\":\"on\"\t//Para campo extras de interação usar o código do campo logo após o underline\r\n\t}\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": 8608,\t//Código da interação\r\n      \"Descricao\": \"Teste\",\r\n      \"ObservacaoInterna\": \"\",\t//Não virá caso a opção Solicitante esteja \"S\"\r\n      \"Status\": [\t//Status da interação\r\n        {\r\n          \"id\":\"371\",\r\n          \"sequence\":\"000002\",\r\n          \"text\": \"RESOLVIDO\"\r\n        }\r\n      ],\r\n      \"Aberto\": \"S\",\t//S:Interação pelo sistema, P: Interação pelo portal do cliente\r\n      \"DataCriacao\": \"2017-04-10\",\t//Data em que a Interação foi Criada\r\n      \"HoraCriacao\": \"11:40\",\r\n      \"DataAcao\": \"2017-04-10\",\t//Data de execução da Interação\r\n      \"Solicitante\": [\r\n        \r\n      ],\r\n      \"Operador\": [\r\n        {\r\n          \"id\": \"89\",\r\n          \"text\": \"FELIPE SOUZA\"\r\n        }\r\n      ],\r\n      \"NomeFormaAtendimento\":\"TELEFONE\",\r\n      \"CodCausa\": [\r\n\t\t\t{\r\n\t\t\t\t\"id\": \"6344\",\r\n\t\t\t\t\"sequence\": \"000046\",\r\n\t\t\t\t\"text\": \"EM CONFORMIDADE\"\r\n\t\t\t}\r\n\t\t],\r\n      \"NomeCausa\":\"EM CONFORMIDADE\",\t//Causa de Finalização (Caso Exista)\r\n      \"HoraAcaoInicio\": \"11:40:00\",\r\n      \"HoraAcaoFim\": \"11:40:09\",\r\n      \"TotalHoras\": \"00:00:09\"\r\n    },\r\n    {\r\n      \"Chave\": 8604,\r\n      \"Descricao\": \"reprovado por falta de dados\",\r\n      \"Status\": [\r\n        {\r\n          \"id\": \"372\",\r\n          \"text\": \"AGUARDANDO ATENDIMENTO\"\r\n        }\r\n      ],\r\n      \"Aberto\": \"P\",\t//S:Interação pelo sistema, P: Interação pelo portal do cliente\r\n      \"DataCriacao\": \"2017-03-09\",\r\n      \"HoraCriacao\": \"14:07\",\r\n      \"Solicitante\": [\r\n        {\r\n          \"id\": \"466\",\r\n          \"text\": \"ISRAEL F FREITAS\"\r\n        }\r\n      ],\r\n      \"Operador\": [\r\n        \r\n      ],\r\n      \"HoraAcaoInicio\": \"00:00:00\",\t//Virá zero quando interação realizada pelo solicitante\r\n      \"HoraAcaoFim\": \"00:00:00\",\t//Virá zero quando interação realizada pelo solicitante\r\n      \"TotalHoras\": \"00:00:00\",\t//Virá zero quando interação realizada pelo solicitante\r\n      \"_0001\": \"Categoria B\"\t//Valor do Campo extra de interação, será exibido apenas se requisitado no Colunas\r\n    }\r\n  ],\r\n  \"total\": \"2\"\r\n}"
  }
}
```

---

### Comentários do Chamado

- **Chave:** 85
- **Método:** `POST`
- **Ação:** `/ChamadosSuporte/comentar`

**Request:**
```json
{
  "Chave": 85,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 85,
    "Ordem": 1503,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/comentar",
    "Titulo": "Comentários do Chamado",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TComentario\":{\r\n        \"Chave\":\"\",\t\t\t\t//Chave do Chamado (Caso enviado não é necessário enviar a Referência)\r\n\t\"Referencia\":\"0821-000018\"\t//Referência do Chamado (Caso enviado não é necessário enviar a Chave )\r\n    }\r\n}",
    "Response": "{\r\n    \"TComentario\": [\r\n        {\r\n            \"Chave\": 12388,\t\t\t\t\r\n            \"Conteudo\": \"@Rafael Almeida, Verificar com o cliente.\",\t//Conteúdo\r\n            \"CodOperador\": 89,\t\t\t\t\t\t//Operador que Criou o comentário\r\n            \"DataInicial\": \"2021-08-13 11:24\",\t\t\t\t//Data e Hora em que foi criado\r\n            \"Operadores\": \"101\"\t\t\t\t\t\t//Codigo dos operadores notificados\r\n        },\r\n        {\r\n            \"Chave\": 12389,\r\n            \"Conteudo\": \"@Felipe de Souza, Já foi verificado\",\r\n            \"CodOperador\": 101,\r\n            \"DataInicial\": \"2021-08-14 17:05\",\r\n            \"Operadores\": \"89\"\r\n        }\r\n    ],\r\n    \"total\": \"2\"\r\n}"
  }
}
```

---

### Lista de AutoCategorias para o Solicitante

- **Chave:** 86
- **Método:** `POST`
- **Ação:** `/ChamadosSuporte/ListaAutocategoria`

**Request:**
```json
{
  "Chave": 86,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 86,
    "Ordem": 1504,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/ListaAutocategoria",
    "Titulo": "Lista de AutoCategorias para o Solicitante",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\":\"\",\t\t//Filtragem por texto do assunto\r\n    \"Ativo\":\"S\",\t\t//Ativos(S) OU Inativos(N)\r\n    \"Filtro\":{\t\t\r\n        \"ListaCatalogoUsuario\":[\"4896\",\"equal\"],\t\t//Código do Solicitante (Obrigatório)\r\n        \"VisualizaPortal\":[\"S\"]\t\t\t\t\t//Se é visivel no portal do solicitante (S)im ou (N)ão (Opcional)\r\n    },\r\n    \"Ordem\": [\t//COLUNAS PARA ORDENACAO\r\n\t\t{\r\n\t\t  \"Coluna\": \"Chave\",\t//Coluna Desejada\r\n\t\t  \"Direcao\": \"true\"\t//true:ASC e false:DESC\t\r\n\t\t}\r\n\t]\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 629,\t\t\t\t\t//Código da AutoCategoria\r\n            \"Criado\": \"10/03/2020\",\t\t\t\t//Data da Criação\r\n            \"Assunto\": \"Suporte - Monitor não liga\",\t\t//Assunto\r\n            \"Grupo\": \"Suporte\",\t\t\t\t\t//Grupos na AutoCategoria\r\n            \"HideOperador\": \"N\",\t\t\t\t//Ocultar Auto-Categoria na Abertura de Chamados para os Operadores Sim ou Não\r\n            \"VisualizaPortal\": \"S\",\t\t\t\t//Visível no Portal do Solicitante Sim ou Não\r\n            \"ExibirApenasGrupo\": \"N\",\t\t\t\t//Exibe apenas para o Grupo Sim ou Não\r\n            \"FirstCall\": \"N\",\t\t\t\t\t//FirstCall Sim ou Não\r\n            \"Aprovacao\": \"N\",\t\t\t\t\t//Possui Aprovação Sim ou Não\r\n            \"CatalogosVinc\": \"Suporte Nivel 1, Financeiro\"\t//Catalogos nos quais a AutoCategoria está inserida \r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Vinculos do Chamado Pai/Filho

- **Chave:** 87
- **Método:** `POST`
- **Ação:** `/ChamadosSuporte/vincular`

**Request:**
```json
{
  "Chave": 87,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 87,
    "Ordem": 1505,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/vincular",
    "Titulo": "Vinculos do Chamado Pai/Filho",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"15\"  //Chave interna do Chamado  \r\n}",
    "Response": "{\r\n  \"TChamadoFilho\": [  //Chamados Filhos\r\n    {\r\n      \"CodChamadoFilho\": \"[{ \\\"15\\\" : \\\"1121-000016 - Suporte TI\\\\\\\\S\\\" }]\",  //Chave - Referência - Assunto \r\n      \"CodTipoOcorrencia\": \"000008\" //Codigo do tipo de Ocorrência do Chamado Filho\r\n    }\r\n  ],\r\n  \"TChamadoPai\": {  //Chamado Pai\r\n      \"CodChamadoPai\": \"[{ \\\"67317\\\" : \\\"0322-000001 - Manutenção Preventiva\\\\\\\\S\\\" }]\"\r\n  }\r\n}"
  }
}
```

---

### Lista de Anexos

- **Chave:** 88
- **Método:** `POST`
- **Ação:** `/v1/lista`

**Request:**
```json
{
  "Chave": 88,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 88,
    "Ordem": 1506,
    "Metodo": "POST",
    "Host": "https://files.desk.ms",
    "Acao": "/v1/lista",
    "Titulo": "Lista de Anexos",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API\r\nContent-Type: application/json",
    "Request": "{\r\n  \"chamado\": \"\", //chamado (0000-000000)\r\n  \"codacao\": \"\" //codigo interno da ação (Opcional)\r\n}",
    "Response": "//se sucesso retorna \r\n{\r\n  \"root\": [\r\n      {\r\n          \"name\": \"\", //nome do arquivo (test.png)\r\n          \"type\": \"\", //tipo do arquivo (image/png)\r\n          \"urltmp\": \"\" //url temporaria para download (expira em 10 dias)\r\n      }\r\n  ]\r\n}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Listar Campos Extras da Abertura de Chamado

- **Chave:** 937
- **Método:** `POST`
- **Ação:** `/ChamadosSuporte/camposextras`

**Request:**
```json
{
  "Chave": 937,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 937,
    "Ordem": 1507,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/camposextras",
    "Titulo": "Listar Campos Extras da Abertura de Chamado",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"0825-000039\" // Número do Chamado Referencia (0000-000000) \r\n}",
    "Response": "{\r\n    \"TChamado\": {\r\n        \"Chave\": 2681, //Código Interno do Chamado\r\n        \"CodChamado\": \"0825-000039\" // Código referência do Chamado\r\n    },\r\n    \"TCamposExtras\": [\r\n          {\r\n            \"nomecampoextra\": \"Campo Extras 1\", // Nome do Campo extra\r\n            \"LabelAjuda\": \"\", // Label explicativa do Campo Extra\r\n            \"lista\": \"\", // Valor da Lista caso seja um Campo Extra de Lista\r\n            \"listabase\": \"\", // Valor da Base da Lista\r\n            \"codcampoextra\": 16876, // Código do Campo Extra\r\n            \"valcampoextra\": \"Campo Extras 1\", // Valor do Campo Extra\r\n            \"ordemcampoextra\": 0, // Ordem do Campo Extra\r\n            \"chave\": 20746, \r\n            \"lmultipla\": \"N\" // S para Campos Extras Multiplos\r\n        }\r\n    ]\r\n}"
  }
}
```

---

### Abrir, Categorizar ou Editar Chamados

- **Chave:** 89
- **Método:** `PUT`
- **Ação:** `/ChamadosSuporte`

**Request:**
```json
{
  "Chave": 89,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 89,
    "Ordem": 1508,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte",
    "Titulo": "Abrir, Categorizar ou Editar Chamados",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TChamado\":{\r\n    \"Chave\":\"\", //Chave ou código do chamado Ex. 9999 ou 1023-000999. Não enviar para Abertura. Enviar para Categorização ou Edição.  \r\n    \"Solicitante\":\"466\", // Identificador único. (Obrigatório informar este OU o Email)\r\n    \"Email\":\"a@a.com\", // Endereço de e-mail. (Obrigatório informar este OU o Solicitante)\r\n    \"AutoCategoria\":\"\", //Código da AutoCategoria (Utilizará as configurações da auto-categoria)\r\n    \"Assunto\":\"Teste API\",\t//Assunto do chamado\r\n    \"Solicitacao\":\"000004\",\t\t//Código da Solicitação\r\n    \"TipoOcorrencia\":\"000008\",\t//Código do tipo de ocorrência\r\n    \"Impacto\":\"000001\",\t//3 = Baixo , 2 = Médio e 1 = Alto\r\n    \"Urgencia\":\"000001\",\t//3 = Baixo , 2 = Médio e 1 = Alto\r\n    \"Categoria\":\"000145\",\t//Código da SubCategoria\r\n    \"CategoriaTipo\":\"000049\",\t//Código da categoria tipo\r\n    \"Descricao\":\"teste 10564738\",\t//Descrição da abertura\r\n    \"TransfCodOperador\":\"\",  //Transferir na abertura para Operador\r\n    \"TransfCodGrupo\":\"\",  //Transferir na abertura para Grupo\r\n    \"ObservacaoInterna\":\"\",\t//Observação Interna\r\n    \"FirstCall\":\"\",\t//Enviar S para chamado First Call Resolution\r\n    \"FCDescricaoFinalizacao\":\"\", //Descricao da Finalização (Apenas se FirstCall enviado como S)\r\n    \"FCFormaAtendimento\":\"\", //Código da Forma de Atendimento (Apenas se FirstCall enviado como S)\r\n    \"FCCausa\":\"\", //Código da Causa (Apenas se FirstCall enviado como S)\r\n    \"EnviaEmail\":\"S\", //Se envia o email para o Solicitante\r\n  },\r\n  \"TOperadoresObservadores\": [//Operadores para serem observadores\r\n      {\r\n        \"CodOperador\":\"260\"//Código do operador\r\n        ,\"Compartilhar\":\"S\"//Se compartilha o chamado\r\n      },\r\n      {\r\n        \"CodOperador\":\"261\"//Código do operador\r\n        ,\"Compartilhar\":\"S\"//Se compartilha o chamado\r\n      }\r\n  ],\r\n  \"TUsuariosObservadores\": [//Solicitantes para serem observadores\r\n      {\r\n        \"CodUsuario\":\"260\",//Código do solicitante\r\n        \"Compartilhar\":\"S\"//Se compartilha o chamado\r\n      }\r\n      ,{\r\n          \"CodUsuario\":\"261\",//Código do solicitante\r\n          \"Compartilhar\":\"N\"//Se compartilha o chamado\r\n      }\r\n    ], \r\n  \"TCampoExtra\":{\t//Campos extras\r\n    \"3873\":\"10\"\t//Código do campo : Valor\r\n  },\r\n    \"TIc\": {\r\n        \"Chave\": {\r\n            \"411\": \"on\"\r\n        }\r\n    }\r\n}\r\n//Obs. Obrigatóriamente deve ser enviado Assunto ou a AutoCategoria",
    "Response": "//se sucesso retorna a chave do chamados\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Interagir no Chamado

- **Chave:** 90
- **Método:** `PUT`
- **Ação:** `/ChamadosSuporte/interagir`

**Request:**
```json
{
  "Chave": 90,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 90,
    "Ordem": 1509,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/interagir",
    "Titulo": "Interagir no Chamado",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\",\t//Chave ou código do chamado\r\n  \"TChamado\": {\r\n    \"CodFormaAtendimento\": \"3\",\t//Código da forma de atendimento\r\n    \"CodStatus\": \"0000006\",\t//Código do status\r\n    \"CodAprovador\":[\"\"],\t//Código do aprovador caso seja status de aprovação\r\n    \"TransferirOperador\":\"\",\t//Código do operador em caso de transferência\r\n    \"TransferirGrupo\":\"\",\t//Código do grupo em caso de transferência\r\n    \"CodTerceiros\":\"\",\t//Código do fornecedor caso possua \"Aguardando terceiros\"\r\n    \"Protocolo\":\"\",\t//Protocolo do fornecedor caso possua \"Aguardando terceiros\"\r\n    \"Descricao\": \"Seu chamado está em atendimento\",\r\n    \"CodAgendamento\":\"\",\t//Código do tipo de agendamento\r\n    \"DataAgendamento\":\"\",\t//Data do agendamento\r\n    \"HoraAgendamento\":\"\",\t//Hora do agendamento caso o tipo de agendamento seja personalizado\r\n    \"CodCausa\":\"\",\t//Código da causa se o status for de finalização\r\n    \"CodOperador\":\"\",\t//Código do operador caso para interagir em nome dele\r\n    \"CodGrupo\":\"\",\t//Código do grupo caso para interagir em nome dele\r\n    \"EnviarEmail\":\"S\",\t//S Envia e-mail da interação N:Não envia o e-mail\r\n    \"EnvBase\":\"N\",\t//Envia ou não para a base de conhecimento\r\n    \"CodFPMsg\":\"\",\t//Código da frase pronta\r\n    \"DataInteracao\": \"29-08-2017\",\r\n    \"HoraInicial\": \"09:46:42\",\r\n    \"HoraFinal\": \"09:47\",\r\n    \"SMS\": \"\",\t//Descrição para SMS\r\n    \"ObservacaoInterna\": \"\",\r\n    \"PrimeiroAtendimento\": \"N\",\t//Caso \"S\" marca o tempo de atendimento\r\n    \"SegundoAtendimento\": \"N\"\t//Caso \"S\" marca o tempo de solução\r\n  },\r\n  \"TIc\":{\r\n\t\"Chave\":{\r\n\t\t\"278\":\"on\",\r\n\t\t\"280\":\"on\"\t\r\n\t}  \r\n  }\r\n}",
    "Response": "//se sucesso retorna a chave da interação\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Gerar Chamado Referencia

- **Chave:** 91
- **Método:** `PUT`
- **Ação:** `/ChamadosSuporte/gerarReferencia`

**Request:**
```json
{
  "Chave": 91,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 91,
    "Ordem": 1510,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/gerarReferencia",
    "Titulo": "Gerar Chamado Referencia",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n\t\"Descricao\":\"Referência com descrição\", //Caso seja necessário descrição\r\n\t\"CodGrupo\":\"000005\",\t//Caso enviado abrirá no grupo indicado\r\n\t\"CodOperador\":\"1\"\t//Caso enviado abrirá no operador indicado\r\n}",
    "Response": "//se sucesso retorna o código do chamado\r\n//se erro retorna {\"erro\":\"string\"}\r\n*Use CodGrupo ou CodOperador"
  }
}
```

---

### Comentar no Chamado

- **Chave:** 92
- **Método:** `PUT`
- **Ação:** `/ChamadosSuporte/comentar`

**Request:**
```json
{
  "Chave": 92,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 92,
    "Ordem": 1511,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/comentar",
    "Titulo": "Comentar no Chamado",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TComentario\":{\r\n        \"Chave\":\"14687\",\t\t\t\t//Chave do chamado\r\n        \"Operadores\":\"12,15\",\t\t\t\t//Código dos operadores a serem notificados separado por vírgula\r\n        \"Descricao\":\"Favor validar com o cliente\"\t//Mensagem do comentário\r\n    }\r\n}",
    "Response": "//se sucesso retorna o código da notificação gerada para os operadores\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Enviar Anexos

- **Chave:** 93
- **Método:** `PUT`
- **Ação:** `/v1/enviar`

**Request:**
```json
{
  "Chave": 93,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 93,
    "Ordem": 1511,
    "Metodo": "PUT",
    "Host": "https://files.desk.ms",
    "Acao": "/v1/enviar",
    "Titulo": "Enviar Anexos",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API\r\nContent-Type: application/json",
    "Request": "{\r\n    \"chamado\": \"\", //chamado (0000-000000)\r\n    \"codacao\": \"\", //codigo interno da ação (Opcional)\r\n    \"base64\": \"\",  //string Base64 (até 4MB) ou URL direta (até 20MB)\r\n    \"type\": \"\",    //tipo do arquivo (image/png)\r\n    \"name\": \"\"\t   //nome do arquivo (test.png)\r\n}",
    "Response": "//se sucesso retorna {\"sucesso\":\"true\"}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Vincular/Desvincular Chamados Pai/Filho

- **Chave:** 94
- **Método:** `PUT`
- **Ação:** `/ChamadosSuporte/vincular`

**Request:**
```json
{
  "Chave": 94,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 94,
    "Ordem": 1512,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/vincular",
    "Titulo": "Vincular/Desvincular Chamados Pai/Filho",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TChamadoPai\":{\r\n      \"CodChamadoPai\":\"68549\" //Chave interna do Chamado Pai\r\n  },\r\n  \"TChamadoFilho\":[ //Chamados Filhos\r\n      {\r\n          \"CodChamadoFilho\":\"67392\",  //Chave Interna do Chamado Filho\r\n          \"Ex\":\"0\"  //0 para vincular e 1 para desvincular.\r\n      },\r\n      {\r\n          \"CodChamadoFilho\":\"67393\",\r\n          \"Ex\":\"0\"  \r\n      }\r\n  ]\r\n}\r\n\r\n//Obs. Envie todos os filhos para Desvinculo para remover o vinculo de Pai e Filho.",
    "Response": "//se sucesso retorna {\"root\":\"Pronto\"}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Alterar os Valores dos Campos Extras na Abertura do Chamado

- **Chave:** 938
- **Método:** `PUT`
- **Ação:** `/ChamadosSuporte/camposextras`

**Request:**
```json
{
  "Chave": 938,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 938,
    "Ordem": 1513,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ChamadosSuporte/camposextras",
    "Titulo": "Alterar os Valores dos Campos Extras na Abertura do Chamado",
    "Grupo": "Chamados Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TChamado\": {\r\n        \"Chave\": \"0825-000039\"  // Número do Chamado Referencia (0000-000000) ou o Chamado Interno\r\n    },\r\n    \"TCampoExtra\": {\r\n        \"25307\": \"1234\", // Código do Campo Extra e o Valor\r\n        \"22923\": \"ABC\"// Código do Campo Extra e o Valor\r\n    },\r\n    \"TCampoExtraOrdem\": {\r\n        \"25307\": \"99\", // Ordem do Campo Extra\r\n        \"25308\": \"0\" // Ordem do Campo Extra\r\n    }\r\n}",
    "Response": "//se sucesso retorna a chave do chamados\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Chamados Portal do Solicitante

### Lista de Chamados

- **Chave:** 78
- **Método:** `POST`
- **Ação:** `/Chamados/lista`

**Request:**
```json
{
  "Chave": 78,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 78,
    "Ordem": 1400,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Chamados/lista",
    "Titulo": "Lista de Chamados",
    "Grupo": "Chamados Portal do Solicitante",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"CodSolicitante\":\"000440\",\t//Código do Solicitante OBRIGATORIO\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Assunto\",\r\n      \"Direcao\": \"true\"\t\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": 5388,\r\n      \"CodChamado\": \"0217-000029\",\r\n      \"NomePrioridade\": \"1 - MUITO ALTO\",\r\n      \"DataCriacao\": \"2017-02-08\",\r\n      \"DataFinalizacao\": \"0000-00-00\",\t//Virá zerado caso o chamado não tenha sido finalizado\r\n      \"DataAgendamento\": \"0000-00-00\",\t//Virá zerado caso não houver agendamento\r\n      \"HoraAgendamento\": \"00:00\",\t//Virá zerado caso não houver agendamento\r\n      \"NomeStatus\": [\r\n        {\r\n          \"id\": \"367\",\r\n          \"text\": \"ANDAMENTO\"\r\n        }\r\n      ],\r\n      \"Assunto\": \"Manutenção preventiva\",\r\n      \"Descricao\": \"Realizar manutenção dos equipamentos\",\r\n      \"NomeUsuario\": \"FELIPE\",\r\n      \"SobrenomeUsuario\": \"SOUZA\",\r\n      \"NomeOperador\": \"ISRAEL\",\r\n      \"SobrenomeOperador\": \"FASTERRA\",\r\n      \"TotalAcoes\": \"1\",\r\n      \"TotalAnexos\": \"0\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados da Abertura do Chamado

- **Chave:** 79
- **Método:** `POST`
- **Ação:** `/Chamados`

**Request:**
```json
{
  "Chave": 79,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 79,
    "Ordem": 1401,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Chamados",
    "Titulo": "Dados da Abertura do Chamado",
    "Grupo": "Chamados Portal do Solicitante",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n\t\"CodSolicitante\":\"440\",\t//Código do Solicitante OBRIGATORIO\t\r\n\t\"Chave\":\"\",\t//Chave do chamado \r\n\t\"CodChamado\":\"0817-000001\"\t//Codigo do chamado \r\n}\r\n//Obs.É necessário haver a Chave ou o CodChamado, caso vazios apresentara erro.\r\n//Caso os dois campos sejam enviados, ele usará sempre o de Chave.",
    "Response": "{\r\n  \"TChamado\": {\r\n    \"Chave\": 5426,\r\n    \"CodChamado\": \"0817-000001\",\r\n    \"Assunto\": \"CADASTRO DE FORNECEDOR\",\r\n    \"NomePrioridade\": \"4 - BAIXA\",\r\n    \"DataCriacao\": \"2017-03-06\",\r\n    \"HoraCriacao\": \"11:34\",\r\n    \"DataFinalizacao\": \"0000-00-00\",\t//Virá zerado caso o chamado não tenha sido finalizado\r\n    \"HoraFinalizacao\": \"\",\t//Virá zerado caso o chamado não tenha sido finalizado\t\t\r\n    \"DataAgendamento\": \"0000-00-00\",\t//Virá zerado caso não houver agendamento\r\n    \"NomeStatus\": [\r\n      {\r\n        \"id\": \"372\",\r\n        \"text\": \"AGUARDANDO ATENDIMENTO\"\r\n      }\r\n    ],\r\n    \"NomeSolicitacao\": [\r\n      {\r\n        \"id\": \"15\",\r\n        \"text\": \"TELEFONE\"\r\n      }\r\n    ],\r\n    \"NomeTipo\": [\t//Categoria Tipo\r\n      {\r\n        \"id\": \"98\",\r\n        \"text\": \"CONFIGURAR\"\r\n      }\r\n    ],\r\n    \"NomeTipoOcorrencia\": [\r\n      {\r\n        \"id\": \"268\",\r\n        \"text\": \"INCIDENTE\"\r\n      }\r\n    ],\r\n    \"NomeCategoria\": [\r\n      {\r\n        \"id\": \"3026\",\r\n        \"text\": \"ACESSOS - SISTEMAS - DATASUL\"\r\n      }\r\n    ],\r\n    \"NomeGrupo\": [\r\n      {\r\n        \"id\": \"1860\",\r\n        \"text\": \"IMPLANTA\\u00c7\\u00c3O\"\r\n      }\r\n    ],\r\n    \"CodCliente\": [\r\n      {\r\n        \"id\": \"127\",\r\n        \"text\": \"1245\"\r\n      }\r\n    ],\r\n    \"Descricao\": \"Favor criar o fornecedor conforme dados abaixo:\",\r\n    \"NomeUsuario\": \"FELIPE\",\r\n    \"SobrenomeUsuario\": \"SOUZA\",\r\n    \"TotalAcoes\": \"0\",\r\n    \"TotalAnexos\": \"0\"\r\n  }\r\n}"
  }
}
```

---

### Abrir Chamado

- **Chave:** 80
- **Método:** `PUT`
- **Ação:** `/Chamados`

**Request:**
```json
{
  "Chave": 80,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 80,
    "Ordem": 1402,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Chamados",
    "Titulo": "Abrir Chamado",
    "Grupo": "Chamados Portal do Solicitante",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TChamado\": {\r\n    \"Solicitante\":\"456\",\t//Código do solicitante \r\n    \"AutoCategoria\":\"\",\t//Código da auto-categoria\r\n    \"Assunto\":\"TesteAPI ICS 1\",\t//Texto com assunto do chamado\r\n    \"Solicitacao\":\"000004\",\t//Código da solicitação\t\t\r\n\t\"TipoOcorrencia\":\"000008\",\t//Código do tipo de ocorrência\t\t\r\n\t\"Impacto\":\"000001\",\t//3:Baixo , 2:Médio e 1: Alto\t\t\r\n\t\"Urgencia\":\"000001\",\t//3:Baixo , 2:Médio e 1: Alto\t\r\n    \"Descricao\":\"Testando pela API\",\r\n    \"Categoria\":\"000318\",\t//Codigo da Sub-Categoria\r\n    \"CategoriaTipo\":\"000103\",\t//Codigo da Categoria Tipo\r\n    \"Grupo\":\"00066\",\t//Codigo do grupo\r\n    \"Ics\":[\"258\"]\t//Códigos dos Ics vinculados\r\n  },\r\n  \"TCampoExtra\": {\t//Campos extras\t\r\n\t\t\"3873\":\"10\"\t//Código do campo : Valor\t\r\n  }\r\n}\r\n//Obs. Obrigatóriamente deve ser enviado Assunto ou a AutoCategoria",
    "Response": "//se sucesso retorna a chave e o número referência do chamado\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Interagir no Chamado

- **Chave:** 81
- **Método:** `PUT`
- **Ação:** `/Chamados`

**Request:**
```json
{
  "Chave": 81,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 81,
    "Ordem": 1403,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Chamados",
    "Titulo": "Interagir no Chamado",
    "Grupo": "Chamados Portal do Solicitante",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TChamado\": {\r\n    \"Chave\": \"5418\",\t//Campo obrigatório\r\n    \"Solicitante\":\"456\",\t//Campo obrigatório\r\n    \"Descricao\": \"O erro persiste.\"\r\n  }\r\n}",
    "Response": "//Se sucesso retorna a chave do chamado interagido\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Clientes

### Lista de Clientes

- **Chave:** 189
- **Método:** `POST`
- **Ação:** `/Clientes/lista`

**Request:**
```json
{
  "Chave": 189,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 189,
    "Ordem": 3600,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Clientes/lista",
    "Titulo": "Lista de Clientes",
    "Grupo": "Clientes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\":\"\",\t//Pesquisa por nome fantasia da empresa\r\n  \"Ativo\": \"S\",\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\t\r\n  \"Colunas\":\t//Colunas a serem exibidas, Caso não seja enviado trará todas \r\n  {\r\n\t\"Chave\"\t:\"on\",\t//Chave do Cliente\t\t\r\n\t\"Fornecedor\":\"on\",\t//Se a empresa é fornecedor ou não\r\n\t\"Fantasia\":\"on\",\t//Nome fantasia da empresa\t\t\r\n\t\"RazaoSocial\":\"on\",\t//Razão social da empresa\r\n\t\"Email\":\"on\",\t//E-mail principal da empresa\r\n\t\"Telefone\":\"on\",\t//Telefone principal da empresa\r\n\t\"ServiceDesk\":\"on\",\t//Se está ativo para solicitar suporte na plataforma\r\n\t\"EnviaEmail\": \"on\",\t//Se são enviados e-mails de atendimento aos solicitantes da empresa\r\n\t\"PsAtivo\": \"on\",\t//Se envio de Pesquisa de satisfação está ativa para essa empresa\r\n\t\"BloquearLancamentoChamado\": \"on\",\t//Se a empresa está bloqueada para abertura de chamados\r\n\t\"Aprovacao\": \"on\",\t//Se está ativo aprovação de chamados para a empresa\r\n\t\"QuantidadeChamados\":\"on\",\t//Quantidade de chamados em aberto da empresa\r\n\t\"_0001\":\"on\"\t//Para campo extras usar o código do campo logo após o underline\r\n\t\r\n  },\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Chave\",\r\n      \"Direcao\": \"false\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n\t\"root\": [\r\n\t\t{\t\t\t\r\n\t\t\t\"Chave\":168,\r\n\t\t\t\"Fornecedor\":\"N\",\r\n\t\t\t\"Fantasia\":\"Empresa Teste\",\r\n\t\t\t\"RazaoSocial\":\"Empresa Teste ltda\",\r\n\t\t\t\"Email\":\"testeempresa@dominio.com.br\",\r\n\t\t\t\"Telefone\":\"0000000000\",\r\n\t\t\t\"ServiceDesk\":\"S\",\r\n\t\t\t\"EnviaEmail\":\"S\",\r\n\t\t\t\"PsAtivo\":\"N\",\r\n\t\t\t\"BloquearLancamentoChamado\":\"N\",\r\n\t\t\t\"Aprovacao\":\"N\",\r\n\t\t\t\"QuantidadeChamados\":\"8\",\r\n\t\t\t\"0001\":\"Versão 2\"\r\n\t\t}\r\n\t],\r\n\t\"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Cliente

- **Chave:** 190
- **Método:** `POST`
- **Ação:** `/Clientes`

**Request:**
```json
{
  "Chave": 190,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 190,
    "Ordem": 3601,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Clientes",
    "Titulo": "Dados de um Cliente",
    "Grupo": "Clientes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TCliente\": {\r\n    \"Chave\": 168,\r\n    \"Fantasia\": \"Empresa teste\",\r\n    \"RazaoSocial\": \"empresa teste ltda\",\r\n    \"Juridico\": \"S\",\r\n    \"Fornecedor\": \"N\",\r\n    \"Matriz\": \"S\",\r\n    \"Cnpj\": \"23.456.789\\/7323-45\",\r\n    \"Contato\": \"234567890\",\r\n    \"Nome\": \"\",\t\t//Nome em caso de cliente pessoa física\r\n    \"Sobrenome\": \"\",\t//Sobrenome em caso de cliente pessoa física\r\n    \"Cpf\": \"\",\t//Cpf em caso de cliente pessoa física\r\n    \"Telefone\": \"0000000000\",\r\n    \"Email\": \"testeempresa@dominio.com.br\",\r\n    \"Observacoes\": \"observações sobre a empresa\",\r\n    \"DominiosPermitidos\": \"\",\r\n    \"Endereco\": \"Rua Clemente Cunha Ferreira\",\r\n    \"Numero\": \"2345\",\r\n    \"Cep\": \"08552-330\",\r\n    \"Complemento\": \"\",\r\n    \"Bairro\": \"Vila Perracini\",\r\n    \"Cidade\": \"Po\\u00e1\",\r\n    \"Uf\": \"SP\",\r\n    \"EnviaEmail\": \"S\",\t//Se envia email de atendimento aos solicitantes\r\n    \"PsAtivo\": \"S\",\t//Pesquisa de satisfação ativa\r\n    \"AbChamadoEmail\": \"S\",\t//Se cliente pode abrir chamados por email\r\n    \"IntChamadoEmail\": \"S\",\t//Se cliente pode interagir em chamados por email\r\n    \"ObservadorIntEmail\": \"S\",\t//Se observador pode interagir nos chamados por email\r\n    \"AbChatAtivo\": \"S\",\t//Se pode abrir chamados via chat\r\n    \"Avulso\": \"S\",\r\n    \"Bloquear\": \"S\",\r\n\t\"ObsBloquear\": \"Cliente está inadimplente\",\t//Motivo do bloqueio\r\n    \"OAssuntoAtivo\":\"S\",\t//Se cliente está obrigado a usar lista de assuntos\r\n    \"AAssuntoAtivo\":\"S\",\t//Se opção de Árvore de Assuntos está habilitada ou não\r\n    \"ReabreAtivo\": \"S\",\t//Se cliente pode reabrir chamados\r\n    \"ReabreDias\":0, //Quantidade de dias que a reabertura fica disponível (Caso 0 é indefinido)\r\n    \"AdAtivo\": \"S\",\t//Opção de login via AD\r\n    \"ServerAd\": \"Servidor\",\t//LDAP - Servidor\r\n    \"DominioAd\": \"Dominio\",\t//LDAP - Dominio\r\n    \"Idioma\":\"en_us\", //Código do idioma (Se não for exibido o padrão é o pt_br)\r\n\t\"AberturaPortal\": \"S\",\t//Se cliente pode abrir chamados pelo portal\r\n\t\"InteracaoPortal\": \"S\",\t//Se cliente pode interagir em chamados pelo portal\r\n\t\"ArvoreBloco\": \"S\",\t//Se está ativa a opção de arvore em blocos\r\n\t\"MapaAtendimento\": \"S\",\t//Se o cliente é exibido no Mapa de Atendimento\r\n    \"AlertaEmailOp\": [\t\t//Alerta operador por email\r\n      {\r\n        \"id\": \"250\",\r\n        \"text\": \"Raphael\"\r\n      },\r\n      {\r\n        \"id\": \"256\",\r\n        \"text\": \"Felipe\"\r\n      }\r\n    ],\r\n    \"AlertaEmailUsu\": [\t\t//Alerta solicitante por email\r\n      {\r\n        \"id\": \"466\",\r\n        \"text\": \"Freitas\"\r\n      }\r\n    ],\r\n    \"AlertaChEmailFim\": \"S\",\t//Enviar alerta via email ao finalizar chamado\r\n    \"AlertaSmsOp\": [\t//Alerta operador por sms\r\n      {\r\n        \"id\": \"256\",\r\n        \"text\": \"Felipe\"\r\n      }\r\n    ],\r\n    \"AlertaSmsUsu\": [\t//Alerta solicitante por sms\r\n      {\r\n        \"id\": \"466\",\r\n        \"text\": \"Freitas\"\r\n      }\r\n    ],\r\n    \"AlertaChSmsFim\": \"S\",\t//Enviar alerta via sms ao finalizar chamado\r\n    \"HorasMes\": \"28\",\r\n    \"ChamadosMes\": 50,\r\n    \"TocorrenciaAtivo\":\"S\",\t//Visualiza tipo de ocorrência no portal\t\r\n    \"ServiceDesk\": \"S\",\t//Opção cliente Service Desk ativa ou inativa\r\n    \"GerarToken\": \"S\",\t//Gerar Token no Chamado\r\n    \"ImpactoAtivo\": \"S\",\t//Visualiza o Impacto no portal\r\n    \"UrgenciaAtivo\": \"S\",\t//Visualiza a Urgência no portal\r\n    \"PrioridadeAtivo\": \"S\",\t//Visualiza a prioridade no portal\r\n    \"CategoriaAtivo\": \"S\",\t//Visualiza Categoria no portal\r\n    \"TipoAtivo\": \"S\",\t//Visualiza Tipo no portal\r\n    \"AnexoAtivo\": \"S\",\t//Visualiza e adiciona anexos no portal\r\n    \"IcsAtivo\": \"S\",\t//Visualiza IC's no portal\r\n    \"Aprovacao\": \"S\",\t//Ativo ou inativo aprovação em todos os chamados do cliente\r\n    \"MinAprovacaoAtivo\": \"S\",\t//Se é necessário quantidade mínima de aprovadores\r\n    \"MinAprovacao\": 0,\t//Quantidade mínima de aprovadores\r\n    \"PorAdministrador\": \"S\",\t//Aprovação por qualquer administrador\r\n    \"SmtpGrupo\": \"000093\", //Codigo do grupo ao usar SMTP por grupo de atendimento\r\n    \"MostraHoraChamado\":\"AC\",\t//Soma de Horas no Chamado\r\n    \"AtivoLogo\":\"N\",\t//Logo ativo no Portal do Cliente\r\n    \"AprovCodStatus\":\"000076\", //Codigo do Status em caso de Aprovação do Chamado    \r\n    \"PorUsuario\": [\t//Aprovação por solicitante especifico\r\n      {\r\n        \"id\": \"466\",\r\n        \"text\": \"Freitas\"\r\n      }\r\n    ],\r\n    \"PorGerente\": \"S\",\t//Aprovação por qualquer gerente\r\n    \"EnviaEmailAprovReprov\": [\t//Operadores notificados em caso de aprovação/reprovação\r\n      {\r\n        \"id\": \"256\",\r\n        \"text\": \"Felipe\"\r\n      }\r\n    ],\r\n    \"FinalizaAuto\": \"S\",\t//Se finaliza chamado automáticamente em caso de reprovação\r\n    \"FormaAtendimento\": [\t//Forma de atendimento padrão em caso de finalização via reprovação\r\n      {\r\n        \"id\": \"28\",\r\n        \"text\": \"TELEFONE\"\r\n      }\r\n    ],\r\n    \"Causa\": [\t//Causa padrão em caso de finalização via reprovação\t\r\n      {\r\n        \"id\": \"1366\",\r\n        \"text\": \"REPROVA\\u00c7\\u00c3O PELA GER\\u00caNCIA\"\r\n      }\r\n    ],\r\n    \"OperadorPadrao\": [\t//Operador padrão em caso de finalização via reprovação\r\n      {\r\n        \"id\": \"255\",\r\n        \"text\": \"Jorge Camilo\"\r\n      }\r\n    ],\r\n    \"AlteraItensAssunto\": \"S\",\t//Pode alterar itens do assunto selecionado\r\n    \"ObrigaCatalogo\": \"S\",\t//Obriga uso dos assuntos do catálogo\r\n    \"ListaCatalogo\": [\t//Código do(s) catálogo(s) vinculado(s)\r\n      {\r\n        \"id\": \"3226\",\r\n        \"text\": \"SUPORTE - PLANO PLUS\"\r\n      }\r\n    ],\r\n    \"TipoSuporte\": [\t//Tipos de suporte\r\n      {\r\n        \"id\": \"413\",\r\n        \"text\": \"DATACENTER TERREMARK\"\r\n      }\r\n    ],\r\n    \"BloqIpNome\": [\t//Identificação bloqueio por IP\r\n      {\r\n        \"id\": \"3910\",\r\n        \"text\": \"IP BLOQUEADO:1.1.1.1.0\"\t//Nome : IP\r\n      },\r\n      {\r\n        \"id\": \"3911\",\r\n        \"text\": \"CASA:1.2.2.3\"\r\n      }\r\n    ]\r\n  },\r\n  \"TCampoExtraGeral\": {\t//Campos Extras Preenchidos do Cliente \r\n\t\"_41504\": \"Sim\",\t\t\r\n        \"_41505\": \"Modelo A\"\t//Código do Campo Extra : Valor do Campo Extra\r\n  }\r\n}"
  }
}
```

---

### Salvar Clientes (Simples)

- **Chave:** 807
- **Método:** `PUT`
- **Ação:** `/Clientes`

**Request:**
```json
{
  "Chave": 807,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 807,
    "Ordem": 3602,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Clientes",
    "Titulo": "Salvar Clientes (Simples)",
    "Grupo": "Clientes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TCliente\": {\r\n        \"Chave\": \"\", // Chave única do cliente (vazio para novo, valor para edição)\r\n        \"Juridico\": \"S\", // Indica se o cliente é pessoa jurídica ('S' = Sim, 'N' = Não)\r\n        \"Fantasia\": \"Clientes Simples\" // Nome fantasia do cliente\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Clientes (Completa)

- **Chave:** 806
- **Método:** `PUT`
- **Ação:** `/Clientes`

**Request:**
```json
{
  "Chave": 806,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 806,
    "Ordem": 3603,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Clientes",
    "Titulo": "Salvar Clientes (Completa)",
    "Grupo": "Clientes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TCliente\": {\r\n        \"Chave\": \"\", // Chave única do cliente (vazio para novo, valor para edição)\r\n        \"Juridico\": \"S\", // Indica se o cliente é pessoa jurídica ('S' = Sim, 'N' = Não)\r\n        \"Matriz\": \"on\", // Indica se é matriz ('on' = Sim, 'off' = Não)\r\n        \"Fornecedor\": \"on\", // Indica se é fornecedor ('on' = Sim, 'off' = Não)\r\n        \"CGrupoEmpresas\": [\r\n            \"000006\"\r\n        ], // Lista de códigos de grupos de empresas vinculados\r\n        \"Fantasia\": \"Clientes Completa\", // Nome fantasia do cliente\r\n        \"RazaoSocial\": \"123\", // Razão social do cliente\r\n        \"Cnpj\": \"12.345.678/0001-99\", // CNPJ do cliente\r\n        \"Contato\": \"John Doe\", // Nome do contato principal\r\n        \"Nome\": \"\", // Nome do cliente (opcional)\r\n        \"Sobrenome\": \"\", // Sobrenome do cliente (opcional)\r\n        \"Cpf\": \"\", // CPF do cliente (opcional)\r\n        \"Email\": \"John.Doe@dominio.com\", // E-mail do cliente\r\n        \"Telefone\": \"12345678\", // Telefone do cliente\r\n        \"Observacoes\": \"Observações\", // Observações gerais\r\n        \"DominiosPermitidos\": [\r\n            \"deskmanager.com\"\r\n        ], // Lista de domínios permitidos para e-mail\r\n        \"IdiomaAlterar\": \"on\", // Permitir alteração de idioma ('on' ou 'off')\r\n        \"Idioma\": \"pt_br\", // Idioma preferencial (Campo obrigatório somente se a opção IdiomaAlterar estiver ativa)\r\n        \"Pergrupo\": [\r\n            \"000035\"\r\n        ], // Lista de códigos de grupos de permissão\r\n        \"ExternalID\": \"External ID\", // Identificador externo\r\n        \"Cep\": \"08715-000\", // CEP do endereço\r\n        \"Pais\": \"BR\", // País\r\n        \"Endereco\": \"Rua exemplo\", // Endereço\r\n        \"Numero\": \"123\", // Número do endereço\r\n        \"Complemento\": \"123\", // Complemento do endereço\r\n        \"Bairro\": \"Centro\", // Bairro\r\n        \"Cidade\": \"Mogi das Cruzes\", // Cidade\r\n        \"Uf\": \"SP\", // Unidade federativa\r\n        \"ServiceDesk\": \"on\", // Habilitar Cliente para o Atendimento ('on' ou 'off')\r\n        \"EnviaEmail\": \"on\", // Enviar Emails dos Chamados para os Solicitantes ('on' ou 'off')\r\n        \"PsAtivo\": \"on\", //Habilitar Pesquisa de Satisfação para todos Solicitantes desta Empresa ('on' ou 'off')\r\n        \"AbChamadoEmail\": \"on\", //Habilitar Abertura de Chamado por Email para todos Solicitantes desta Empresa ('on' ou 'off')\r\n        \"IntChamadoEmail\": \"on\", // Habilitar Interação de Chamado por Email para todos Solicitantes desta Empresal ('on' ou 'off')\r\n        \"AberturaPortal\": \"on\", // Habilitar Abertura de Chamado pelo Portal do Solicitante para todos os Solicitantes desta Empresa ('on' ou 'off')\r\n        \"InteracaoPortal\": \"on\", // Habilitar Interação de Chamado pelo Portal do Solicitante para todos os Solicitantes desta Empresa ('on' ou 'off')\r\n        \"ObservadorIntEmail\": \"on\", // Habilitar Interação de Chamado para Observadores por Email ('on' ou 'off')\r\n        \"AlteraItensAssunto\": \"on\", // Permitir o Solicitante Alterar Itens da Categorização na Abertura Chamadoo ('on' ou 'off')\r\n        \"AbChatAtivo\": \"on\", // Habilitar Abertura e Interação de Chamados pelo Chat para todos Solicitantes desta Empresa ('on' ou 'off')\r\n        \"Avulso\": \"on\", // Cliente avulso ('on' ou 'off')\r\n        \"Bloquear\": \"on\", // Indica se o cliente está bloqueado ('on' ou 'off')\r\n        \"ObsBloquear\": \"Descreva o Motivo de Bloqueio\", // Motivo do bloqueio\r\n        \"OAssuntoAtivo\": \"on\", // Obrigar o uso das Auto-Categorias ('on' ou 'off')\r\n        \"AAssuntoAtivo\": \"on\", // Habilitar Ãrvore de Assuntos ('on' ou 'off')\r\n        \"ArvoreBloco\": \"on\", //  Habilitar Exibição de Ãrvore em Blocos ('on' ou 'off')\r\n        \"GerarToken\": \"on\", // Gerar Token na Abertura de Chamado ('on' ou 'off')\r\n        \"MapaAtendimento\": \"on\", // Exibir Cliente no Mapa de Atendimento ('on' ou 'off')\r\n        \"HabilitarDuploFator\": \"on\", // Habilitar o Duplo Fator (SMS) para os Solicitantes desta Empresa ('on' ou 'off')\r\n        \"ReabreAtivo\": \"on\", // Permitir que Solicitantes Reabram Chamados ('on' ou 'off')\r\n        \"BloqEmailReabre\": \"on\", // Bloquear Reabertura via Email ('on' ou 'off')\r\n        \"ReabreDias\": \"0\", // '3' = 3 Dias corridos, '7' = 7 Dias corridos, '15' = 15 Dias corridos, '30' = 30 Dias corridos, '60' = 60 Dias corridos, '90' = 90 Dias corridos, '120' = 120 Dias corrido\r\n        \"ReabreToco\": [\r\n            \"000008\"\r\n        ], // Lista de códigos de tipo de Ocorrencia\r\n        \"ReabreCausa\": [\r\n            \"000074\"\r\n        ], // Lista de códigos de causas para reabertura\r\n        \"AdAtivo\": \"on\", // Ativo no Active Directory ('on' ou 'off')\r\n        \"ServerAd\": \"Servidor\", // Nome do servidor AD\r\n        \"DominioAd\": \"Domínio\", // Domínio do AD\r\n        \"TipoSuporte\": [\r\n            \"000073\"\r\n        ], // Lista de tipos de suporte vinculados\r\n        \"SmtpGrupo\": \"000035\", // Código do grupo SMTP\r\n        \"HorasMes\": \"1\", // Quantidade de horas por mês\r\n        \"ChamadosMes\": \"1\", // Quantidade de chamados por mês\r\n        \"MostraHoraChamado\": \"AC\", // Mostra Soma de Horas no Chamado ('AC' = Data Criação no Chamado, 'FC' = Data Finalização no Chamado, 'IC' = Data de Criação na Interaçao, 'IE' = Data da Execução na Interaçao)\r\n        \"MostraSomaPortal\": \"on\", // Mostra Soma de Horas no Portal do Solicitante ('on' ou 'off')\r\n        \"AlertaEmailOp\": [\r\n            \"21\"\r\n        ], // Lista de códigos de operadores para alerta por e-mail\r\n        \"AlertaEmailUsu\": [\r\n            \"145\"\r\n        ], // Lista de códigos de Solicitante para alerta por e-mail\r\n        \"AlertaChEmailFim\": \"on\", // Alerta de e-mail ao finalizar chamado ('on' ou 'off')\r\n        \"TocorrenciaAtivo\": \"on\", // Habilitar Tipo de Ocorrência no Portal do Solicitante ('on' ou 'off')\r\n        \"ImpactoAtivo\": \"on\", // Habilitar Impacto no Portal do Solicitante('on' ou 'off')\r\n        \"UrgenciaAtivo\": \"on\", // Habilitar Urgência no Portal do Solicitante ('on' ou 'off')\r\n        \"PrioridadeAtivo\": \"on\", // Habilitar Prioridade no Portal do Solicitante ('on' ou 'off')\r\n        \"CategoriaAtivo\": \"on\", // Habilitar Categoria no Portal do Solicitante ('on' ou 'off')\r\n        \"TipoAtivo\": \"on\", // Habilitar Categoria - Tipo ('on' ou 'off')\r\n        \"AnexoAtivo\": \"on\", // Permitir inserir Anexos no Portal do Solicitante e por e-mail ('on' ou 'off')\r\n        \"IcsAtivo\": \"on\", // Permitir inserir IC's no chamado pelo Portal do Solicitante ('on' ou 'off')\r\n        \"GrupoAtivo\": \"on\", // Grupo de Atendimento ('on' ou 'off')\r\n        \"Aprovacao\": \"on\", // Ativa aprovação ('on' ou 'off')\r\n        \"MinAprovacaoAtivo\": \"off\", // Ativa mínimo de aprovação ('on' ou 'off')\r\n        \"PorGerente\": \"on\", // Aprovação por gerente ('on' ou 'off')\r\n        \"PorAdministrador\": \"on\", // Aprovação por administrador ('on' ou 'off')\r\n        \"PorUsuario\": [\r\n            \"145\"\r\n        ], // Lista de códigos de Solicitante aprovadores\r\n        \"MinAprovacao\": \"0\", // Quantidade mínima de aprovações\r\n        \"JustificarAprovacao\": \"on\", // Exige justificativa na aprovação ('on' ou 'off')\r\n        \"EnviaEmailAprovReprov\": [\r\n            \"21\"\r\n        ], // Lista de códigos de Operadores para e-mail de aprovação/reprovação\r\n        \"AprovCodStatus\": \"000004\", // Código de status para aprovação\r\n        \"FormaAtendimento\": \"000001\", // Código da forma de atendimento\r\n        \"ReprovCodStatus\": \"\", // Código de status para reprovação (opcional)\r\n        \"FinalizaAuto\": \"on\", // Finaliza automaticamente em caso de Reprovação ('on' ou 'off')\r\n        \"Causa\": \"000074\", // Código da causa\r\n        \"OperadorPadrao\": \"21\", // Código do operador padrão\r\n        \"ObrigaCatalogo\": \"on\", // Obriga uso de catálogo ('on' ou 'off')\r\n        \"CCCatalogo\": \"on\", // Usar Regra de Catalogo para o Campo Categoria no Portal do Solicitante ('on' ou 'off')\r\n        \"AlertaChSmsFim\": \"off\" // Quando o tempo do Contrato for Excedido, Envie Alerta de Horas por SMS ('on' ou 'off')\r\n    },\r\n    \"TCampoExtraGeral\": {\r\n        \"15197\": \"\" // Campo extra geral (personalizável)\r\n    },\r\n    \"TCampoExtraVisualiza\": {\r\n        \"22924\": \"on\" // Campo extra visualização (personalizável)\r\n    },\r\n    \"TCatalogos\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do catálogo (vazio para novo)\r\n            \"ListaCatalogo\": \"000020\" // Código do catálogo vinculado\r\n        }\r\n    ],\r\n    \"TBloqueioIp\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do bloqueio de IP\r\n            \"Nome\": \"Alpha\", // Nome do bloqueio de IP\r\n            \"IP\": \"123456789\" // Endereço IP bloqueado\r\n        }\r\n    ],\r\n    \"MarcarTodosDefault\": \"off\", // Marca todas as permissões Portal do Solicitante ('on' ou 'off')\r\n    \"MarcarTodosCextra\": \"off\" // Marca todos os campos extras ('on' ou 'off')\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Cliente

- **Chave:** 192
- **Método:** `PUT`
- **Ação:** `/Clientes`

**Request:**
```json
{
  "Chave": 192,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 192,
    "Ordem": 3604,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Clientes",
    "Titulo": "Ativar/Desativar Cliente",
    "Grupo": "Clientes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do cliente\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um cliente",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Cliente

- **Chave:** 193
- **Método:** `DELETE`
- **Ação:** `/Clientes`

**Request:**
```json
{
  "Chave": 193,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 193,
    "Ordem": 3605,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Clientes",
    "Titulo": "Deletar Cliente",
    "Grupo": "Clientes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do cliente\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um cliente",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Competencia

### Salvar Competência (Completa)

- **Chave:** 808
- **Método:** `PUT`
- **Ação:** `/Competencias`

**Request:**
```json
{
  "Chave": 808,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 808,
    "Ordem": 5503,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Competencias",
    "Titulo": "Salvar Competência (Completa)",
    "Grupo": "Competencia",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TCompetencia\": {\r\n        \"Chave\": \" \", // Chave única da competência, se vazio cria nova, se valor edita\r\n        \"Nome\": \"Zeta\" // Nome da competência\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Competências

### Lista de Competências

- **Chave:** 282
- **Método:** `POST`
- **Ação:** `/Competencias/lista`

**Request:**
```json
{
  "Chave": 282,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 282,
    "Ordem": 5500,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Competencias/lista",
    "Titulo": "Lista de Competências",
    "Grupo": "Competências",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Competências

- **Chave:** 283
- **Método:** `POST`
- **Ação:** `/Competencias`

**Request:**
```json
{
  "Chave": 283,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 283,
    "Ordem": 5501,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Competencias",
    "Titulo": "Dados de um Competências",
    "Grupo": "Competências",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TCompetencia\": {    \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Ativar/Desativar Competência

- **Chave:** 285
- **Método:** `PUT`
- **Ação:** `/Competencias`

**Request:**
```json
{
  "Chave": 285,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 285,
    "Ordem": 5504,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Competencias",
    "Titulo": "Ativar/Desativar Competência",
    "Grupo": "Competências",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave da competencia\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de uma competencia",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Competências

- **Chave:** 286
- **Método:** `DELETE`
- **Ação:** `/Competencias`

**Request:**
```json
{
  "Chave": 286,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 286,
    "Ordem": 5505,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Competencias",
    "Titulo": "Deletar Competências",
    "Grupo": "Competências",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave da competencia\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de uma competencia",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Contratos

### Lista de Contratos

- **Chave:** 184
- **Método:** `POST`
- **Ação:** `/Contratos/lista`

**Request:**
```json
{
  "Chave": 184,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 184,
    "Ordem": 3500,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Contratos/lista",
    "Titulo": "Lista de Contratos",
    "Grupo": "Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Busca pelo nome do Contrato ou Nome Fantasia do Cliente associado.\r\n  \"Ativo\": \"S\",\t\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Colunas\":\t//Colunas a serem exibidas, Caso não seja enviado trará todas \r\n  {\r\n\t\"Chave\" : \"on\",\r\n\t\"Nome\" : \"on\",\r\n\t\"Cliente\" : \"on\",\r\n\t\"RazaoSocial\" : \"on\",\r\n\t\"DataInicio\" : \"on\",\r\n\t\"DataFinal\" : \"on\",\r\n\t\"Custo\" : \"on\",\r\n\t\"Qtanexo\" : \"on\"\r\n  },\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Chave\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 8,\r\n            \"Nome\": \"Contrato de Teste\",\r\n            \"Cliente\": [\r\n                {\r\n                    \"id\": \"12\",\r\n                    \"text\": \"Desk Manager\"\r\n                }\r\n            ],\r\n            \"RazaoSocial\": \"Desk Manager\",\r\n            \"DataInicio\": \"2020-01-01\",\r\n            \"DataFinal\": \"2028-01-01\",\r\n            \"Custo\": \"500000.00\",\r\n            \"Qtanexo\": \"2\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Contrato

- **Chave:** 185
- **Método:** `POST`
- **Ação:** `/Contratos`

**Request:**
```json
{
  "Chave": 185,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 185,
    "Ordem": 3501,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Contratos",
    "Titulo": "Dados de um Contrato",
    "Grupo": "Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TContrato\": {\r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Contratos (Simples)

- **Chave:** 810
- **Método:** `PUT`
- **Ação:** `/Contratos`

**Request:**
```json
{
  "Chave": 810,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 810,
    "Ordem": 3502,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Contratos",
    "Titulo": "Salvar Contratos (Simples)",
    "Grupo": "Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TContrato\": {\r\n        \"Chave\": \"\", // Chave única do contrato (vazio para novo, valor para edição)\r\n        \"Nome\": \"Delta\", // Nome do contrato\r\n        \"CodCliente\": \"33\" // Código do cliente vinculado\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Contrato

- **Chave:** 187
- **Método:** `PUT`
- **Ação:** `/Contratos`

**Request:**
```json
{
  "Chave": 187,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 187,
    "Ordem": 3503,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Contratos",
    "Titulo": "Ativar/Desativar Contrato",
    "Grupo": "Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do contrato\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um contrato",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Contratos (Completa)

- **Chave:** 809
- **Método:** `PUT`
- **Ação:** `/Contratos`

**Request:**
```json
{
  "Chave": 809,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 809,
    "Ordem": 3503,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Contratos",
    "Titulo": "Salvar Contratos (Completa)",
    "Grupo": "Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TContrato\": {\r\n        \"Chave\": \"\", // Chave única do contrato (vazio para novo, valor para edição)\r\n        \"Fantasia\": \"\", // Nome fantasia do contrato (opcional)\r\n        \"Nome\": \"Zeta\", // Nome do contrato\r\n        \"CodCliente\": \"33\", // Código do cliente vinculado\r\n        \"ListaCatalogos\": [\r\n            \"\"\r\n        ], // Lista de códigos de catálogos vinculados (opcional)\r\n        \"FormaRecebimento\": \"Forma de Recebimento\", // Forma de recebimento do contrato\r\n        \"Unidade\": \"Unidade\", // Unidade do contrato\r\n        \"Classificacao\": \"Classificação\", // Classificação do contrato\r\n        \"Fornecedor\": \"31\", // Código do fornecedor\r\n        \"Matricula\": \"Matrícula\", // Matrícula vinculada\r\n        \"TotalHoras\": \"1\", // Total de horas contratadas\r\n        \"Ccusto\": \"11\", // Código do centro de custo\r\n        \"CcustoAdicional\": [\r\n            \"\"\r\n        ], // Lista de códigos de centros de custo adicionais (opcional)\r\n        \"LinkExterno\": \"www.google.com\", // Link externo relacionado ao contrato\r\n        \"DataEmissao\": \"03-06-2025\", // Data de emissão do contrato (formato: dd-mm-aaaa)\r\n        \"ContratosLabels\": [\r\n            \"22956\"\r\n        ], // Lista de códigos de labels vinculadas ao contrato\r\n        \"DiaspVencimento\": \"0\", // Dias para vencimento\r\n        \"GrupoEmpresas\": [\r\n            \"000006\"\r\n        ], // Lista de códigos de grupos de empresas vinculados\r\n        \"Bloqueio\": \"0\" // Bloquear Abertura de Chamado com Vigencia expirada (0 = não, 1 = sim)\r\n    },\r\n    \"TCampoExtraGeral\": {\r\n        \"15199\": \"\" // Campo extra geral (personalizável)\r\n    },\r\n    \"THistorico\": {\r\n        \"Chave\": \"\", // Chave única do histórico (vazio para novo, valor para edição)\r\n        \"DataInicio\": \"27-05-2025\", // Data de início do histórico\r\n        \"DataFinal\": \"29-05-2025\", // Data final do histórico\r\n        \"Dias\": \"0\", // Quantidade de dias do histórico\r\n        \"CodTemplate\": \"\", // Código do template (opcional)\r\n        \"Custo\": \"0.01\", // Custo do contrato\r\n        \"Especial\": \"Termos Especiais\", // Termos especiais do contrato\r\n        \"Descricao\": \"Beta\", // Descrição do histórico\r\n        \"Intervalo\": \"off\" // Indica se há intervalo (on/off)\r\n    },\r\n    \"TPOperador\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do operador (vazio para novo, valor para edição)\r\n            \"Codoperador\": \"21\", // Código do operador\r\n            \"Sms\": \"N\", // Indica se envia SMS (S/N)\r\n            \"Email\": \"N\" // Indica se envia e-mail (S/N)\r\n        }\r\n    ],\r\n    \"TPUsuarios\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do Solicitante (vazio para novo, valor para edição)\r\n            \"Codusuario\": \"31\" // Código do Solicitante \r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Contrato

- **Chave:** 188
- **Método:** `DELETE`
- **Ação:** `/Contratos`

**Request:**
```json
{
  "Chave": 188,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 188,
    "Ordem": 3504,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Contratos",
    "Titulo": "Deletar Contrato",
    "Grupo": "Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do contrato\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um contrato",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Departamentos

### Lista de Departamentos

- **Chave:** 201
- **Método:** `POST`
- **Ação:** `/Departamentos/lista`

**Request:**
```json
{
  "Chave": 201,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 201,
    "Ordem": 3800,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Departamentos/lista",
    "Titulo": "Lista de Departamentos",
    "Grupo": "Departamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Departamento

- **Chave:** 202
- **Método:** `POST`
- **Ação:** `/Departamentos`

**Request:**
```json
{
  "Chave": 202,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 202,
    "Ordem": 3801,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Departamentos",
    "Titulo": "Dados de um Departamento",
    "Grupo": "Departamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TDepartamento\": {    \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Departamento (Simples)

- **Chave:** 203
- **Método:** `PUT`
- **Ação:** `/Departamentos`

**Request:**
```json
{
  "Chave": 203,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 203,
    "Ordem": 3802,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Departamentos",
    "Titulo": "Salvar Departamento (Simples)",
    "Grupo": "Departamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TDepartamento\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Departamento

- **Chave:** 204
- **Método:** `PUT`
- **Ação:** `/Departamentos`

**Request:**
```json
{
  "Chave": 204,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 204,
    "Ordem": 3803,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Departamentos",
    "Titulo": "Ativar/Desativar Departamento",
    "Grupo": "Departamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do departamento\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um departamento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Departamento

- **Chave:** 205
- **Método:** `DELETE`
- **Ação:** `/Departamentos`

**Request:**
```json
{
  "Chave": 205,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 205,
    "Ordem": 3804,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Departamentos",
    "Titulo": "Deletar Departamento",
    "Grupo": "Departamentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do departamento\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um departamento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Desk Coins

### Salvar  DeskCoins (Simples)

- **Chave:** 811
- **Método:** `PUT`
- **Ação:** `/DeskCoins`

**Request:**
```json
{
  "Chave": 811,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 811,
    "Ordem": 4701,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/DeskCoins",
    "Titulo": "Salvar  DeskCoins (Simples)",
    "Grupo": "Desk Coins",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TDeskCoin\": {\r\n        \"Chave\": \" \", // Chave única da transação de DeskCoins (vazio para novo, valor para edição)\r\n        \"DeskCoins\": \"50\", // Quantidade de DeskCoins a ser atribuída\r\n        \"CodPlayer\": \"6\", // Código do Operador que receberá as DeskCoins\r\n        \"Descricao\": \"Omega\" // Descrição da transação ou motivo da pontuação\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## DeskCoins

### Lista de DeskCoins

- **Chave:** 244
- **Método:** `POST`
- **Ação:** `/DeskCoins/lista`

**Request:**
```json
{
  "Chave": 244,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 244,
    "Ordem": 4700,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/DeskCoins/lista",
    "Titulo": "Lista de DeskCoins",
    "Grupo": "DeskCoins",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\":\"\",\t//Pesquisa a Descricao da DeskCoin\r\n    \"Colunas\":{\t\t//Colunas a serem exibidas, Caso não seja enviado trará todas \r\n        \"Chave\":\"on\",\t\t//Chave interna\r\n        \"Sequencia\":\"on\",\t//Código de Sequencia\r\n        \"DeskCoins\":\"on\",\t//Quantidade de Coins creditadas\r\n        \"CodPlayer\":\"on\",\t//Código do operador que recebeu as DeskCoins\r\n        \"Operador\":\"on\",\t//Nome completo do operador que recebeu as DeskCoins\r\n        \"Descricao\":\"on\",\t//Descricao\r\n        \"DataCriacao\":\"on\",\t//Data em que foi lançada as DeskCoins\r\n        \"Origem\":\"on\"    \t//Código do tipo da DeskCoin\r\n    },\r\n    \"Ordem\":[\t//Colunas para ordenação\r\n        {\r\n            \"Coluna\":\"DataCriacao\",\r\n            \"Direcao\":\"false\"\t\t//true:ASC e false:DESC\r\n        }\r\n    ]\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 11656,\r\n            \"Sequencia\": \"000044\",\r\n            \"DeskCoins\": 1,\r\n            \"CodPlayer\": 1,\r\n            \"Operador\": \"Felipe da Silva\",\r\n            \"Descricao\": \"DeskCoins recebidos pelo Chamado 0819-000019\",\r\n            \"DataCriacao\": \"2021-01-21\",\r\n            \"Origem\": \"5\"\r\n        }\r\n  ],\r\n  \"total\": \"1\"\r\n  }\r\n}\r\n\r\n//Tipos de Origem\r\n1 - Ponto avulso pelo sistema\r\n2 - API\r\n3 - Operador Avaliado\r\n4 - Operador que Avaliou\r\n5 - Interação no Chamado\r\n6 - Tarefa Concluída"
  }
}
```

---

### Deletar DeskCoins

- **Chave:** 246
- **Método:** `DELETE`
- **Ação:** `/DeskCoins`

**Request:**
```json
{
  "Chave": 246,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 246,
    "Ordem": 4702,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/DeskCoins",
    "Titulo": "Deletar DeskCoins",
    "Grupo": "DeskCoins",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //Código de Sequência do DeskCoin\r\n}\r\n//envie as chaves separadas por vírgula para mais de uma DeskCoin\r\n//Apenas DeskCoins lançadas na temporada atual serão excluidas",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Despesas

### Lista de Despesas

- **Chave:** 227
- **Método:** `POST`
- **Ação:** `/Despesas/lista`

**Request:**
```json
{
  "Chave": 227,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 227,
    "Ordem": 4400,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Despesas/lista",
    "Titulo": "Lista de Despesas",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Despesa

- **Chave:** 228
- **Método:** `POST`
- **Ação:** `/Despesas`

**Request:**
```json
{
  "Chave": 228,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 228,
    "Ordem": 4401,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Despesas",
    "Titulo": "Dados de uma Despesa",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TDespesa\": {\r\n    \"Chave\": \"23\",\r\n    \"ValorKm\": \"1250.00\",\r\n    \"Referencia\": \"0317-000008 - TESTE\",\r\n    \"PagoOld\": \"\",\r\n    \"QtAnexos\": \"\",\r\n    \"Chamado\": \"5424\",\r\n    \"Operador\": \"\",\r\n    \"Origem\": \"CONSULTORIA\",\r\n    \"Destino\": \"HP\",\r\n    \"CodTipoDespesa\": \"000002\",\r\n    \"Quantidade\": \"1\",\r\n    \"Valor\": \"0.22\",\r\n    \"KmInicial\": \"\",\r\n    \"KmFinal\": \"\",\r\n    \"Desconto\": \"0.00\",\r\n    \"Acrescimo\": \"0.00\",\r\n    \"Total\": \"0.22\",\r\n    \"CodDocumento\": \"000001\",\r\n    \"Numero\": \"2\",\r\n    \"Observacao\": \"\",\r\n    \"Pago\": \"N\",\r\n    \"Projeto\":\"\",\r\n    \"UsarGooglePlaceOrigem\": \"off\",\r\n    \"UsarGooglePlaceDestino\": \"off\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Despesa (Simples)

- **Chave:** 813
- **Método:** `PUT`
- **Ação:** `/Despesas`

**Request:**
```json
{
  "Chave": 813,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 813,
    "Ordem": 4402,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Despesas",
    "Titulo": "Salvar Despesa (Simples)",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TDespesa\": {\r\n        \"Chave\": \" \", // Chave única da despesa (vazio para novo, valor para edição)\r\n        \"ValorKm\": \"0.50\", // Valor por quilômetro (caso aplicável)\r\n        \"Despesade\": \"C\", // Tipo de despesa: 'C' = Chamado, 'T' = Tarefa\r\n        \"DtaCreate\": \"27-05-2025\", // Data de criação da despesa (formato: dd-mm-aaaa)\r\n        \"Origem\": \"QuantumSoft Ltda\", // Local de origem\r\n        \"Destino\": \"TechNova Solutions Ltda\", // Local de destino\r\n        \"CodTipoDespesa\": \"000021\", // Código do tipo de despesa\r\n        \"CodCcusto\": \"10\", // Código do centro de custo\r\n        \"Quantidade\": \"1\", // Quantidade de itens ou serviços\r\n        \"Valor\": \"10.00\" // Valor total da despesa\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Pagar Despesa

- **Chave:** 230
- **Método:** `PUT`
- **Ação:** `/Despesas/pagar`

**Request:**
```json
{
  "Chave": 230,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 230,
    "Ordem": 4403,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Despesas/pagar",
    "Titulo": "Pagar Despesa",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\": \"\", \r\n  \"TDespesa\": {\r\n    \"Pago\": \"S\"\r\n  }\r\n}",
    "Response": "//se sucesso retorna a chave do despesa\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Despesa (Completa)

- **Chave:** 812
- **Método:** `PUT`
- **Ação:** `/Despesas`

**Request:**
```json
{
  "Chave": 812,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 812,
    "Ordem": 4403,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Despesas",
    "Titulo": "Salvar Despesa (Completa)",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TDespesa\": {\r\n        \"Chave\": \" \", // Chave única da despesa (vazio para novo, valor para edição)\r\n        \"ValorKm\": \"0.50\", // Valor por quilômetro (caso aplicável)\r\n        \"Despesade\": \"T\", // Tipo de despesa: 'C' = Chamado, 'T' = Tarefa\r\n        \"PagoOld\": \"N\", // Indica se já foi paga anteriormente ('S' = sim, 'N' = não)\r\n        \"Interacao\": \" \", // Interação relacionada (opcional)\r\n        \"DtaCreate\": \"20-05-2025\", // Data de criação da despesa (formato: dd-mm-aaaa)\r\n        \"HoraCreate\": \"09:15\", // Hora de criação da despesa (formato: hh:mm)\r\n        \"CodOperador\": \"4\", // Código do operador responsável\r\n        \"Projeto\": \"5\", // Código do projeto vinculado\r\n        \"Tarefa\": \"924\", // Código da tarefa vinculada\r\n        \"Operador\": \" \", // Operador relacionado (opcional)\r\n        \"Origem\": \"AlfaSys Tecnologia Ltda\", // Local de origem\r\n        \"Destino\": \"Keruak\", // Local de destino\r\n        \"CodTipoDespesa\": \"000022\", // Código do tipo de despesa\r\n        \"CodCcusto\": \"11\", // Código do centro de custo\r\n        \"Quantidade\": \"1\", // Quantidade de itens ou serviços\r\n        \"Valor\": \"0.12\", // Valor unitário da despesa\r\n        \"KmInicial\": \" \", // Quilometragem inicial (opcional)\r\n        \"KmFinal\": \" \", // Quilometragem final (opcional)\r\n        \"Desconto\": \"0.00\", // Valor de desconto aplicado\r\n        \"Acrescimo\": \"12.22\", // Valor de acréscimo aplicado\r\n        \"CodDocumento\": \"000005\", // Código do documento fiscal vinculado\r\n        \"Numero\": \"123\", // Número do documento\r\n        \"Observacao\": \"Descrição\" // Observação ou descrição detalhada\r\n    },\r\n    \"TTipoDespesa\": {\r\n        \"KmCustom\": \" \" // Quilometragem customizada (opcional)\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Estornar Despesa

- **Chave:** 231
- **Método:** `PUT`
- **Ação:** `/Despesas/pagar`

**Request:**
```json
{
  "Chave": 231,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 231,
    "Ordem": 4404,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Despesas/pagar",
    "Titulo": "Estornar Despesa",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\": \"\", \r\n  \"TDespesa\": {\r\n    \"Pago\": \"N\"\r\n  }\r\n}",
    "Response": "//se sucesso retorna a chave do despesa\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Reprovar Despesa

- **Chave:** 232
- **Método:** `PUT`
- **Ação:** `/Despesas/pagar`

**Request:**
```json
{
  "Chave": 232,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 232,
    "Ordem": 4405,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Despesas/pagar",
    "Titulo": "Reprovar Despesa",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\": \"\", \r\n  \"TDespesa\": {\r\n    \"Pago\": \"R\",\r\n    \"ObsReprovar\":\"\"\r\n  }\r\n}",
    "Response": "//se sucesso retorna a chave do despesa\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Despesa

- **Chave:** 233
- **Método:** `DELETE`
- **Ação:** `/Despesas`

**Request:**
```json
{
  "Chave": 233,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 233,
    "Ordem": 4406,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Despesas",
    "Titulo": "Deletar Despesa",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do despesa\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um despesa",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Lista de Anexos

- **Chave:** 309
- **Método:** `POST`
- **Ação:** `/v1/lista`

**Request:**
```json
{
  "Chave": 309,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 309,
    "Ordem": 4605,
    "Metodo": "POST",
    "Host": "https://files.desk.ms",
    "Acao": "/v1/lista",
    "Titulo": "Lista de Anexos",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API\r\nContent-Type: application/json",
    "Request": "{\r\n  \"coddespesa\": \"\"\r\n}",
    "Response": "//se sucesso retorna \r\n{\r\n  \"root\": [\r\n      {\r\n          \"name\": \"\", //nome do arquivo (test.png)\r\n          \"type\": \"\", //tipo do arquivo (image/png)\r\n          \"urltmp\": \"\" //url temporaria para download (expira em 10 dias)\r\n      }\r\n  ]\r\n}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Enviar Anexos

- **Chave:** 310
- **Método:** `PUT`
- **Ação:** `/v1/enviar`

**Request:**
```json
{
  "Chave": 310,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 310,
    "Ordem": 4606,
    "Metodo": "PUT",
    "Host": "https://files.desk.ms",
    "Acao": "/v1/enviar",
    "Titulo": "Enviar Anexos",
    "Grupo": "Despesas",
    "Header": "Authorization: Token da API\r\nContent-Type: application/json",
    "Request": "{\r\n    \"coddespesa\": \"\",\r\n    \"base64\": \"\",  //string Base64 (até 4MB) ou URL direta (até 20MB)\r\n    \"type\": \"\",    //tipo do arquivo (image/png)\r\n    \"name\": \"\"\t   //nome do arquivo (test.png)\r\n}",
    "Response": "//se sucesso retorna {\"sucesso\":\"true\"}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Documentos

### Lista de Documentos

- **Chave:** 234
- **Método:** `POST`
- **Ação:** `/Documentos/lista`

**Request:**
```json
{
  "Chave": 234,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 234,
    "Ordem": 4500,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Documentos/lista",
    "Titulo": "Lista de Documentos",
    "Grupo": "Documentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Documento

- **Chave:** 235
- **Método:** `POST`
- **Ação:** `/Documentos`

**Request:**
```json
{
  "Chave": 235,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 235,
    "Ordem": 4501,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Documentos",
    "Titulo": "Dados de um Documento",
    "Grupo": "Documentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TDocumento\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Documento (Simples)

- **Chave:** 236
- **Método:** `PUT`
- **Ação:** `/Documentos`

**Request:**
```json
{
  "Chave": 236,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 236,
    "Ordem": 4502,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Documentos",
    "Titulo": "Salvar Documento (Simples)",
    "Grupo": "Documentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TDocumento\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Documento

- **Chave:** 237
- **Método:** `PUT`
- **Ação:** `/Documentos`

**Request:**
```json
{
  "Chave": 237,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 237,
    "Ordem": 4503,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Documentos",
    "Titulo": "Ativar/Desativar Documento",
    "Grupo": "Documentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do documento\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um documento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Documento

- **Chave:** 238
- **Método:** `DELETE`
- **Ação:** `/Documentos`

**Request:**
```json
{
  "Chave": 238,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 238,
    "Ordem": 4504,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Documentos",
    "Titulo": "Deletar Documento",
    "Grupo": "Documentos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do documento\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um documento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Estado Civil

### Lista de Estado Civil

- **Chave:** 287
- **Método:** `POST`
- **Ação:** `/EstadoCivil/lista`

**Request:**
```json
{
  "Chave": 287,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 287,
    "Ordem": 5600,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/EstadoCivil/lista",
    "Titulo": "Lista de Estado Civil",
    "Grupo": "Estado Civil",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Estado Civil

- **Chave:** 288
- **Método:** `POST`
- **Ação:** `/EstadoCivil`

**Request:**
```json
{
  "Chave": 288,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 288,
    "Ordem": 5601,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/EstadoCivil",
    "Titulo": "Dados de um Estado Civil",
    "Grupo": "Estado Civil",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TEstadoCivil\": {    \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Estado Civil (Simples)

- **Chave:** 289
- **Método:** `PUT`
- **Ação:** `/EstadoCivil`

**Request:**
```json
{
  "Chave": 289,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 289,
    "Ordem": 5602,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/EstadoCivil",
    "Titulo": "Salvar Estado Civil (Simples)",
    "Grupo": "Estado Civil",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TEstadoCivil\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Estado Civil (Completa)

- **Chave:** 814
- **Método:** `PUT`
- **Ação:** `/EstadoCivil`

**Request:**
```json
{
  "Chave": 814,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 814,
    "Ordem": 5603,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/EstadoCivil",
    "Titulo": "Salvar Estado Civil (Completa)",
    "Grupo": "Estado Civil",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TEstadoCivil\": {\r\n        \"Chave\": \" \", // Chave única do estado civil, se vazio cria novo, se valor edita\r\n        \"Nome\": \"Zeta\" // Nome do estado civil\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Estado Civil

- **Chave:** 290
- **Método:** `PUT`
- **Ação:** `/EstadoCivil`

**Request:**
```json
{
  "Chave": 290,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 290,
    "Ordem": 5604,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/EstadoCivil",
    "Titulo": "Ativar/Desativar Estado Civil",
    "Grupo": "Estado Civil",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do estado civil\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um estado civil",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Estado Civil

- **Chave:** 291
- **Método:** `DELETE`
- **Ação:** `/EstadoCivil`

**Request:**
```json
{
  "Chave": 291,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 291,
    "Ordem": 5605,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/EstadoCivil",
    "Titulo": "Deletar Estado Civil",
    "Grupo": "Estado Civil",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do estado civil\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um estado civil",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Feriados

### Lista de Feriados

- **Chave:** 165
- **Método:** `POST`
- **Ação:** `/Feriados/lista`

**Request:**
```json
{
  "Chave": 165,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 165,
    "Ordem": 3100,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Feriados/lista",
    "Titulo": "Lista de Feriados",
    "Grupo": "Feriados",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"\",\r\n      \"Nome\": \"\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Feriado

- **Chave:** 166
- **Método:** `POST`
- **Ação:** `/Feriados`

**Request:**
```json
{
  "Chave": 166,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 166,
    "Ordem": 3101,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Feriados",
    "Titulo": "Dados de um Feriado",
    "Grupo": "Feriados",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TFeriado\": {    \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar um Feriado (Simples)

- **Chave:** 816
- **Método:** `PUT`
- **Ação:** `/Feriados`

**Request:**
```json
{
  "Chave": 816,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 816,
    "Ordem": 3102,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Feriados",
    "Titulo": "Salvar um Feriado (Simples)",
    "Grupo": "Feriados",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TFeriado\": {\r\n        \"Chave\": \"\", // Chave do feriado, se vazio será gerada uma nova\r\n        \"Nome\": \"Gamma\" // Nome do feriado\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar um Feriado (Completa)

- **Chave:** 815
- **Método:** `PUT`
- **Ação:** `/Feriados`

**Request:**
```json
{
  "Chave": 815,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 815,
    "Ordem": 3103,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Feriados",
    "Titulo": "Salvar um Feriado (Completa)",
    "Grupo": "Feriados",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TFeriados\": {\r\n        \"Chave\": \"\", // Chave do feriado, se vazio será gerada uma nova\r\n        \"Nome\": \"Alpha\", // Nome do feriado\r\n        \"Data\": \"07-09-2025\", // Data do feriado (formato: dd-mm-aaaa)\r\n        \"Nacional\": \"on\", // Indica se o feriado é nacional ('on' ou 'off')\r\n        \"Repete\": \"on\" // Indica se o feriado se repete anualmente ('on' ou 'off')\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar um Feriado

- **Chave:** 168
- **Método:** `PUT`
- **Ação:** `/Feriados`

**Request:**
```json
{
  "Chave": 168,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 168,
    "Ordem": 3104,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Feriados",
    "Titulo": "Ativar/Desativar um Feriado",
    "Grupo": "Feriados",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do feriado\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um feriado",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar um Feriado

- **Chave:** 169
- **Método:** `DELETE`
- **Ação:** `/Feriados`

**Request:**
```json
{
  "Chave": 169,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 169,
    "Ordem": 3105,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Feriados",
    "Titulo": "Deletar um Feriado",
    "Grupo": "Feriados",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do feriado\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um feriado",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Forma Atendimento

### Salvar Forma Atendimento (Simples)

- **Chave:** 60
- **Método:** `PUT`
- **Ação:** `/FormaAtendimento`

**Request:**
```json
{
  "Chave": 60,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 60,
    "Ordem": 1002,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/FormaAtendimento",
    "Titulo": "Salvar Forma Atendimento (Simples)",
    "Grupo": "Forma Atendimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TFormaAtendimento\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"Aguardando Cliente\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Forma Atendimento

- **Chave:** 61
- **Método:** `PUT`
- **Ação:** `/FormaAtendimento`

**Request:**
```json
{
  "Chave": 61,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 61,
    "Ordem": 1003,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/FormaAtendimento",
    "Titulo": "Ativar/Desativar Forma Atendimento",
    "Grupo": "Forma Atendimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do forma de atendimento\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um forma de atendimento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Forma Atendimento

- **Chave:** 62
- **Método:** `DELETE`
- **Ação:** `/FormaAtendimento`

**Request:**
```json
{
  "Chave": 62,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 62,
    "Ordem": 1004,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/FormaAtendimento",
    "Titulo": "Deletar Forma Atendimento",
    "Grupo": "Forma Atendimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do forma de atendimento\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um forma de atendimento",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Forma de Atendimento

### Lista de Forma de Atendimento

- **Chave:** 58
- **Método:** `POST`
- **Ação:** `/FormaAtendimento/lista`

**Request:**
```json
{
  "Chave": 58,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 58,
    "Ordem": 1000,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/FormaAtendimento/lista",
    "Titulo": "Lista de Forma de Atendimento",
    "Grupo": "Forma de Atendimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Forma de Atendimento

- **Chave:** 59
- **Método:** `POST`
- **Ação:** `/FormaAtendimento`

**Request:**
```json
{
  "Chave": 59,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 59,
    "Ordem": 1001,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/FormaAtendimento",
    "Titulo": "Dados de uma Forma de Atendimento",
    "Grupo": "Forma de Atendimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TFormaAtendimento\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

## Frases Prontas

### Lista de FrasesProntas

- **Chave:** 23
- **Método:** `POST`
- **Ação:** `/FrasesProntas/lista`

**Request:**
```json
{
  "Chave": 23,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 23,
    "Ordem": 300,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntas/lista",
    "Titulo": "Lista de FrasesProntas",
    "Grupo": "Frases Prontas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Pesquisa por nome ou Número sequencia da frase pronta\r\n  \"Ativo\": \"S\",\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Colunas\":\t//Colunas a serem exibidas, Caso não seja enviado trará todas\r\n  {\r\n\t'Chave':'on',\t//Chave da frase pronta\r\n\t'Nome':'on',\t//Titulo da frase pronta\r\n\t'Idioma':'on',\t//Idioma da frase pronta\r\n\t'Descricao':'on',\t//Descrição\r\n\t'SomenteClientes':'on',\t//Codigo do cliente\r\n\t'Sequencia':'on'\t//Número sequencia da frase pronta\r\n  }\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"Frase Saudação\",\r\n      \"Idioma\":\"pt_br\",\r\n      \"Descricao\":\"Olá [solicitante], seu chamado está sendo tratado.\",\r\n      \"Sequencia\":\"000025\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n  }\r\n}"
  }
}
```

---

### Dados de um Frases Prontas

- **Chave:** 24
- **Método:** `POST`
- **Ação:** `/FrasesProntas`

**Request:**
```json
{
  "Chave": 24,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 24,
    "Ordem": 301,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntas",
    "Titulo": "Dados de um Frases Prontas",
    "Grupo": "Frases Prontas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n\t\"TFrasePronta\":\r\n\t{\r\n\t\t\"Chave\":\"000025\",\r\n\t\t\"Nome\":\"AGUARDANDO CLIENTE\",\r\n\t\t\"Idioma\":\"pt_br\",\r\n\t\t\"Obs\":\"O chamado est\\u00e1 aguardando o retorno do cliente: [cliente] - [solicitante].||***||||***||\",\r\n\t\t\"Msg\":\"O chamado est\\u00e1 aguardando o retorno do cliente: [cliente] - [solicitante].\",\r\n\t\t\"MsgObsInt\":\"\",\r\n\t\t\"MsgSMS\":\"\"\r\n\t}\r\n}"
  }
}
```

---

### Salvar Frases Prontas (Simples)

- **Chave:** 818
- **Método:** `PUT`
- **Ação:** `/FrasesProntas`

**Request:**
```json
{
  "Chave": 818,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 818,
    "Ordem": 302,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntas",
    "Titulo": "Salvar Frases Prontas (Simples)",
    "Grupo": "Frases Prontas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TFrasePronta\": {\r\n        \"Chave\": \" \", // Se vazio, cria novo registro\r\n        \"Nome\": \"Omega\", // Nome da frase pronta\r\n        \"Idioma\": \"pt_br\", // Idioma da frase\r\n        \"Msg\": \"Descricao\" // Mensagem da frase pronta\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Frases Prontas (Completa)

- **Chave:** 817
- **Método:** `PUT`
- **Ação:** `/FrasesProntas`

**Request:**
```json
{
  "Chave": 817,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 817,
    "Ordem": 303,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntas",
    "Titulo": "Salvar Frases Prontas (Completa)",
    "Grupo": "Frases Prontas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TFrasePronta\": {\r\n        \"Chave\": \" \", // Se vazio, cria novo registro\r\n        \"Nome\": \"Kappa\", // Nome da frase pronta\r\n        \"Idioma\": \"pt_br\", // Idioma da frase\r\n        \"Msg\": \"Descrição Frase Pronta\", // Mensagem da frase pronta\r\n        \"MsgObsInt\": \"Observação Interna\", // Mensagem de observação interna\r\n        \"MsgSMS\": \"SMS\", // Mensagem SMS\r\n        \"Status\": [\r\n            \"000030\"\r\n        ], // Lista de códigos dos status vinculados\r\n        \"AutoCat\": [\r\n            \"8042\"\r\n        ], // Lista de códigos das auto-categorias vinculadas\r\n        \"SomenteClientes\": [\r\n            \"3\"\r\n        ], // Lista de códigos dos clientes que podem usar a frase\r\n        \"SomenteGrupos\": [\r\n            \"000008\"\r\n        ] // Lista de códigos dos grupos que podem usar a frase\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Frases Prontas

- **Chave:** 26
- **Método:** `PUT`
- **Ação:** `/FrasesProntas`

**Request:**
```json
{
  "Chave": 26,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 26,
    "Ordem": 304,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntas",
    "Titulo": "Ativar/Desativar Frases Prontas",
    "Grupo": "Frases Prontas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do frasepronta\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um frasepronta",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Frases Prontas

- **Chave:** 27
- **Método:** `DELETE`
- **Ação:** `/FrasesProntas`

**Request:**
```json
{
  "Chave": 27,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 27,
    "Ordem": 305,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntas",
    "Titulo": "Deletar Frases Prontas",
    "Grupo": "Frases Prontas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //Sequencia da frase pronta\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um frasepronta",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Frases Prontas Internas

### Lista Frases Prontas Internas

- **Chave:** 821
- **Método:** `POST`
- **Ação:** `/FrasesProntasInternas/lista`

**Request:**
```json
{
  "Chave": 821,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 821,
    "Ordem": 9300,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntasInternas/lista",
    "Titulo": "Lista Frases Prontas Internas",
    "Grupo": "Frases Prontas Internas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \" \", // Parâmetro de pesquisa (opcional)\r\n    \"Ativo\": \"1\" // Filtra apenas os ativos\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000002\",\r\n            \"Nome\": \"Gamma\",\r\n            \"Idioma\": \"pt_br\",\r\n            \"Obs\": \"Descrição\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Frases Prontas Internas

- **Chave:** 820
- **Método:** `POST`
- **Ação:** `/FrasesProntasInternas`

**Request:**
```json
{
  "Chave": 820,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 820,
    "Ordem": 9301,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntasInternas",
    "Titulo": "Dados de uma Frases Prontas Internas",
    "Grupo": "Frases Prontas Internas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave da frase pronta interna\r\n}",
    "Response": "{\r\n    \"TFraseProntaInterna\": {\r\n        \"Chave\": \"000002\",\r\n        \"Nome\": \"Zeta\",\r\n        \"Idioma\": \"pt_br\",\r\n        \"Obs\": \"Campo de Descrição\",\r\n        \"Msg\": \"Campo de Descrição\",\r\n        \"MsgObsInt\": \" \",\r\n        \"MsgSMS\": \" \"\r\n    }\r\n}"
  }
}
```

---

### Salvar Frases Prontas Internas (Completa)

- **Chave:** 823
- **Método:** `PUT`
- **Ação:** `/FrasesProntasInternas`

**Request:**
```json
{
  "Chave": 823,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 823,
    "Ordem": 9302,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntasInternas",
    "Titulo": "Salvar Frases Prontas Internas (Completa)",
    "Grupo": "Frases Prontas Internas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TFraseProntaInterna\": {\r\n        \"Chave\": \" \", // Se vazio, cria novo registro\r\n        \"Nome\": \"Beta\", // Nome da frase pronta interna\r\n        \"Idioma\": \"pt_br\", // Idioma da frase\r\n        \"Msg\": \"Descrição\" // Mensagem da frase pronta interna\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Frases Prontas Internas

- **Chave:** 822
- **Método:** `PUT`
- **Ação:** `/FrasesProntasInternas`

**Request:**
```json
{
  "Chave": 822,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 822,
    "Ordem": 9303,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntasInternas",
    "Titulo": "Ativar/Desativar Frases Prontas Internas",
    "Grupo": "Frases Prontas Internas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \", // Chave da frase pronta interna\r\n    \"Ativo\": \"S\"\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Frases Prontas Internas

- **Chave:** 819
- **Método:** `DELETE`
- **Ação:** `/FrasesProntasInternas`

**Request:**
```json
{
  "Chave": 819,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 819,
    "Ordem": 9304,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/FrasesProntasInternas",
    "Titulo": "Deletar Frases Prontas Internas",
    "Grupo": "Frases Prontas Internas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave da frase pronta interna a ser deletada\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Funções

### Lista de Funções

- **Chave:** 272
- **Método:** `POST`
- **Ação:** `/Funcoes/lista`

**Request:**
```json
{
  "Chave": 272,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 272,
    "Ordem": 5300,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Funcoes/lista",
    "Titulo": "Lista de Funções",
    "Grupo": "Funções",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Função

- **Chave:** 273
- **Método:** `POST`
- **Ação:** `/Funcoes`

**Request:**
```json
{
  "Chave": 273,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 273,
    "Ordem": 5301,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Funcoes",
    "Titulo": "Dados de uma Função",
    "Grupo": "Funções",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TFuncao\": {    \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Função (Simples)

- **Chave:** 274
- **Método:** `PUT`
- **Ação:** `/Funcoes`

**Request:**
```json
{
  "Chave": 274,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 274,
    "Ordem": 5302,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Funcoes",
    "Titulo": "Salvar Função (Simples)",
    "Grupo": "Funções",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TFuncao\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Funções (Completa)

- **Chave:** 824
- **Método:** `PUT`
- **Ação:** `/Funcoes`

**Request:**
```json
{
  "Chave": 824,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 824,
    "Ordem": 5303,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Funcoes",
    "Titulo": "Salvar Funções (Completa)",
    "Grupo": "Funções",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TFuncao\": {\r\n        \"Chave\": \" \", // Chave única da função (vazio para novo, valor para edição)\r\n        \"Nome\": \"Gamma\" // Nome da função\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Função

- **Chave:** 275
- **Método:** `PUT`
- **Ação:** `/Funcoes`

**Request:**
```json
{
  "Chave": 275,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 275,
    "Ordem": 5304,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Funcoes",
    "Titulo": "Ativar/Desativar Função",
    "Grupo": "Funções",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do funcao\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um funcao",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Função

- **Chave:** 276
- **Método:** `DELETE`
- **Ação:** `/Funcoes`

**Request:**
```json
{
  "Chave": 276,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 276,
    "Ordem": 5305,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Funcoes",
    "Titulo": "Deletar Função",
    "Grupo": "Funções",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do funcao\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um funcao",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## GMUDs

### Lista de GMUDs

- **Chave:** 95
- **Método:** `POST`
- **Ação:** `/GMUDs/lista`

**Request:**
```json
{
  "Chave": 95,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 95,
    "Ordem": 1600,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/GMUDs/lista",
    "Titulo": "Lista de GMUDs",
    "Grupo": " GMUDs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\":\"\", //Pesquisa por Assunto,Código,Descrição,Solicitante,Status,Operador ou Dados do Cliente\r\n  \"Tatual\":\"\", //Opcional para uso com mais de 3000 registros, define a partir de qual registro exibir\r\n  \"StatusSLA\":\"\", //S: Apenas com SLA, A: Apenas sem SLA, N: Com e Sem SLA (todos)\r\n  \"Colunas\": //Colunas a serem exibidas, Caso não seja enviado trará todas\r\n  {\r\n\t\"Chave\":\"on\",\t\t//Chave da GMUDs\r\n\t\"CodChamado\":\"on\",\t//Código de referência da GMUDs (mmaa-000000)\r\n\t\"NomePrioridade\":\"on\",\t//Prioridade da GMUDs\r\n\t\"DataCriacao\":\"on\",\t//Data da criação\r\n\t\"HoraCriacao\":\"on\",\t//Hora da criação\r\n\t\"DataFinalizacao\":\"on\",\t//Data da finalização\r\n\t\"HoraFinalizacao\":\"on\", //Hora da finalização\r\n\t\"DataAlteracao\":\"on\", \t//Data da Ultima Alteração\r\n\t\"HoraAlteracao\":\"on\", \t//Hora da Ultima Alteração\r\n\t\"NomeStatus\":\"on\",\t//Nome do Status atual da GMUDs\r\n\t\"Assunto\":\"on\",\t\r\n\t\"Descricao\":\"on\",\r\n\t\"ChaveUsuario\":\"on\",\t//Código do Solicitante\t\r\n\t\"NomeUsuario\":\"on\",\t\t//Primeiro nome do Solicitante\r\n\t\"SobrenomeUsuario\":\"on\",\t//Sobrenome do Solicitante\r\n\t\"NomeOperador\":\"on\",\t\t//Primeiro nome do Operador\r\n\t\"SobrenomeOperador\":\"on\",\t//Sobrenome do Operador\r\n\t\"TotalAcoes\":\"on\",\t\t//Quantidade de ações realizadas na GMUDs\r\n\t\"TotalAnexos\":\"on\",\r\n\t\"Sla\":\"on\",\t\t//Exibe as informações sobre o SLA (várias colunas serão exibidas)\r\n\t\"SequenciaGrupo\":\"on\",\t//Código do grupo de atendimento da GMUDs\r\n\t\"NomeGrupo\":\"on\",\t//Nome do grupo de atendimento da GMUDs\r\n\t\"SequenciaSubCategoria\":\"on\",\t//Codigo da SubCategoria\r\n\t\"CateSub\":\"on\",\t//Nome da SubCategoria\r\n\t\"SequenciaTipo\":\"on\",\t//Codigo da Categoria Tipo\r\n\t\"NomeTipo\":\"on\",\t//Nome da Categoria Tipo\r\n\t\"SequenciaSolicitacao\":\"on\",\t//Codigo da Solicitação\r\n\t\"NomeSolicitacao\":\"on\",\t//Nome da Solicitação\r\n\t\"SequenciaTipoOcorrencia\":\"on\",\t//Codigo do Tipo de Ocorrência\r\n\t\"NomeTipoOcorrencia\":\"on\",\t//Nome do Tipo de Ocorrência\r\n\t\"DataAgendamento\":\"on\",\t//Data de Inicio da GMUD\r\n\t\"HoraAgendamento\":\"on\",\t//Hora de Inicio da GMUD\r\n\t\"DataAgendamentoFim\":\"on\",\t//Data Final da GMUD\r\n\t\"HoraAgendamentoFim\":\"on\",\t//Hora Final da GMUD\r\n\t\"NomeCausa\":\"on\",\t//Nome da Causa de Finalização da GMUD\r\n\t\"ChaveCliente\":\"on\",\t//Código do Cliente da GMUD\r\n\t\"Fantasia\":\"on\"\t\t//Nome Fantasia do Cliente da GMUD\r\n  },\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Chave\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\t\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\":\r\n  [\r\n    {\r\n\t\"Chave\":\"1\",\r\n\t\"CodChamado\":\"1013-000001\",\r\n\t\"NomePrioridade\":\"5 - PLANEJADA\",\r\n\t\"DataCriacao\":\"2013-10-31\",\r\n\t\"HoraCriacao\": \"11:02:38\",\r\n\t\"DataFinalizacao\":\"2013-10-31\",\r\n\t\"HoraFinalizacao\": \"16:41\",\r\n\t\"DataAlteracao\":\"2013-11-01\",\r\n\t\"HoraAlteracao\":\"10:30:25\",\r\n\t\"NomeStatus\":\"RESOLVIDO\",\r\n\t\"Assunto\":\"TI - MONITOR N\\u00c3O LIGA\",\r\n\t\"Descricao\":\"Meu monitor n\\u00e3o est\\u00e1 ligando.\\r\\n\\r\\nPoderiam verificar?\\r\\n\\r\\nGrato\",\r\n\t\"ChaveUsuario\":\"322\",\r\n\t\"NomeUsuario\":\"RAFAEL\",\r\n\t\"SobrenomeUsuario\":\"TEIXEIRA\",\r\n\t\"NomeOperador\":\"CELIO\",\r\n\t\"SobrenomeOperador\":\"FABIANO\",\r\n\t\"TotalAcoes\":\"2\",\r\n\t\"TotalAnexos\":\"0\",\r\n\t\"SlaInternoCliente\":\"C\", \t\t\t//I = Sla Interno, C = Sla Contratual\r\n\t\"TempoRestantePrimeiroAtendimento\":\"-00:03:05\",\t//Caso negativo o tempo será em atraso\r\n\t\"TempoRestanteSegundoAtendimento\":\"03:59:10\",\t//Caso negativo o tempo será em atraso\r\n\t\"ExpiraEm\":\"2017-12-13 00:02\",\t//Quando o SLA atual expira\r\n\t\"SlaAndamento\":\"S\",\t\t//S = ATIVO , P = PAUSA , A = AGENDADO\r\n\t\"Sla1Expirado\":\"S\",\t\t//Se expirou o primeiro atendimento\r\n\t\"Sla2Expirado\":\"N\",\t\t//Se expirou o tempo de solução\r\n\t\"SequenciaGrupo\":\"000012\", \t//Código do Grupo de atendimento do Chamado\r\n\t\"NomeGrupo\":\"Suporte Nível 1\", \t//Nome do Grupo de atendimento do Chamado\r\n\t\"ChaveCliente\":\"12\",\r\n\t\"Fantasia\":Desk Manager\"\r\n    },\r\n\t\"total\":\"1\"\r\n  ]\r\n}"
  }
}
```

---

### Criar GMUDs

- **Chave:** 96
- **Método:** `PUT`
- **Ação:** `/GMUDs`

**Request:**
```json
{
  "Chave": 96,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 96,
    "Ordem": 1601,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GMUDs",
    "Titulo": "Criar GMUDs",
    "Grupo": "GMUDs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n   \"TChamado\":{\r\n\t\"Chave\":\"\",\t\t//Chave da GMUD, deixar em branco para criação de uma GMUD nova\r\n  \"Solicitante\":\"466\",\t//Código do Solicitante - Obrigatório\r\n  \"Email\":\"a@a.com\", //Email do Solicitante, *Use a Tag Solicitante ou Email\r\n\t\"AutoCategoria\":\"622\", \t//Código da AutoCategoria - Obrigatório\r\n\t\"Solicitacao\":\"\",\t//Código da Solicitação \r\n\t\"Impacto\":\"000001\",\t\t//3 = Baixo , 2 = Médio e 1 = Alto\r\n\t\"Urgencia\":\"00001\",\t\t//3 = Baixo , 2 = Médio e 1 = Alto\r\n\t\"Categoria\":\"000145\",\t//Código da SubCategoria\r\n\t\"CategoriaTipo\":\"000049\",\t//Código da categoria tipo\r\n\t\"Descricao\":\"Favor Realizar a Mudança\",\t\t//Descrição da abertura\r\n\t\"TransfCodOperador\":\"\",  \t//Codigo do Operador Executor da GMUD\r\n\t\"TransfCodGrupo\":\"\",  \t\t//Codigo do Grupo Executor da GMUD\r\n\t\"ObservacaoInterna\":\"\",\t\t//Observação Interna da GMUD\r\n\t\"DataAgendamento\":\"21-03-2020\",\t\t//DATA DE INICIO DA GMUD\r\n\t\"HoraAgendamento\":\"12:00\",\t//HORA DE INICIO DA GMUD\r\n\t\"DataAgendamentoFim\":\"23-03-2020\",\t//DATA DO FIM DA GMUD\r\n\t\"HoraAgendamentoFim\":\"15:00\"\t\t//HORA DO FIM DA GMUD\r\n   },\r\n   \"TOperadoresObservadores\":[{\t//Operadores para serem observadores\r\n\t\"Compartilhar\":\"N\",\t//Se compartilha a GMUD\r\n\t\"CodOperador\":\"260\"\t//Código do operador\r\n   }],\r\n   \"TUsuariosObservadores\":[{\t//Solicitantes para serem observadores\r\n\t\"Compartilhar\":\"N\",\r\n\t\"CodUsuario\":\"456\"\t//Código do solicitante\r\n   }],\r\n   \"TCampoExtra\":{\t//Campos extras\r\n\t\"3873\":\"10\"\t//Código do campo : Valor\r\n   }\r\n}\r\n//Obs. Os campos Solicitacao, Impacto, Urgencia, Categoria e CategoriaTipo serão obrigatórios caso  a AutoCategoria da GMUD não os tenha preenchido em sua configuração.",
    "Response": "//se sucesso retorna a chave da GMUD\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Interagir na GMUD

- **Chave:** 97
- **Método:** `PUT`
- **Ação:** `/GMUDs/interagir`

**Request:**
```json
{
  "Chave": 97,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 97,
    "Ordem": 1602,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GMUDs/interagir",
    "Titulo": "Interagir na GMUD",
    "Grupo": "GMUDs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\",\t//Chave ou código do chamado\r\n  \"TChamado\": {\r\n    \"CodFormaAtendimento\": \"000003\",\t//Código da forma de atendimento\r\n    \"CodStatus\": \"000006\",\t//Código do status\r\n    \"CodAprovador\":\"\",\t//Código do aprovador caso seja status de aprovação\r\n    \"TransferirOperador\":\"\",\t//Código do operador em caso de transferência\r\n    \"TransferirGrupo\":\"\",\t//Código do grupo em caso de transferência\r\n    \"CodTerceiros\":\"\",\t//Código do fornecedor caso possua \"Aguardando terceiros\"\r\n    \"Protocolo\":\"\",\t//Protocolo do fornecedor caso possua \"Aguardando terceiros\"\r\n    \"Descricao\": \"Iniciando Mudança\",\r\n    \"CodAgendamento\":\"\",\t//Código do tipo de agendamento\r\n    \"DataAgendamento\":\"\",\t//Data do agendamento\r\n    \"HoraAgendamento\":\"\",\t//Hora do agendamento caso o tipo de agendamento seja personalizado\r\n    \"CodCausa\":\"\",\t//Código da causa se o status for de finalização\r\n    \"CodOperador\":\"\",\t//Código do operador caso para interagir em nome dele\r\n    \"CodGrupo\":\"\",\t//Código do grupo caso para interagir em nome dele\r\n    \"EnviarEmail\":\"S\",\t//S - Envia e-mail da interação N - Não envia o e-mail\r\n    \"EnvBase\":\"N\",\t//Envia ou não para a base de conhecimento\r\n    \"CodFPMsg\":\"\",\t//Código da frase pronta\r\n    \"DataInteracao\": \"20-03-2020\",\r\n    \"HoraInicial\": \"09:46:42\",\r\n    \"HoraFinal\": \"09:47\",\r\n    \"SMS\": \"\",\t//Descrição para SMS\r\n    \"ObservacaoInterna\": \"\",\r\n    \"PrimeiroAtendimento\": \"N\",\t//Caso \"S\" marca o tempo de atendimento\r\n    \"SegundoAtendimento\": \"N\"\t//Caso \"S\" marca o tempo de solução\r\n  }\r\n}",
    "Response": "//se sucesso retorna a chave da interação\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Game Pesos

### Lista de Valores das DeskCoins

- **Chave:** 827
- **Método:** `POST`
- **Ação:** `/GamePesos/lista`

**Request:**
```json
{
  "Chave": 827,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 827,
    "Ordem": 9200,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/GamePesos/lista",
    "Titulo": "Lista de Valores das DeskCoins",
    "Grupo": "Game Pesos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \" \", // Texto para filtrar os resultados (vazio para todos)\r\n    \"Ativo\": \"1\"\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000005\",\r\n            \"Nome\": \"Beta\",\r\n            \"Valor\": 100,\r\n            \"TipoPeso\": \"1\",\r\n            \"Grupo\": \"Beta\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de Valores das DeskCoins

- **Chave:** 826
- **Método:** `POST`
- **Ação:** `/GamePesos`

**Request:**
```json
{
  "Chave": 826,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 826,
    "Ordem": 9201,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/GamePesos",
    "Titulo": "Dados de Valores das DeskCoins",
    "Grupo": "Game Pesos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave única do peso a ser consultado\r\n}",
    "Response": "{\r\n    \"TGamePeso\": {\r\n        \"Chave\": \"000005\",\r\n        \"Valor\": 1,\r\n        \"TipoPeso\": \"1\",\r\n        \"CodVincPeso\": \"[{ '4' : 'Agendamento' }]\",\r\n        \"Grupo\": \"[{'5' : 'Administrativo' }]\"\r\n    }\r\n}"
  }
}
```

---

### Salvar Valores das DeskCoins (Completa)

- **Chave:** 829
- **Método:** `PUT`
- **Ação:** `/GamePesos`

**Request:**
```json
{
  "Chave": 829,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 829,
    "Ordem": 9202,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GamePesos",
    "Titulo": "Salvar Valores das DeskCoins (Completa)",
    "Grupo": "Game Pesos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TGamePeso\": {\r\n        \"Chave\": \" \", // Chave única do peso (vazio para novo, valor para edição)\r\n        \"Grupo\": \"Zeta\", // Código do grupo relacionado ao peso\r\n        \"Valor\": \"1\", // Valor da DeskCoin atribuída\r\n        \"TipoPeso\": \"1\" // Tipo de peso\r\n        //1 = Status, 2 = Pontuação para o Operador Avaliador, 3 = Pontuação ao Concluir Tarefa\r\n        //4 = Alternativa (Pesquisa de Satisfação), 5 = First Call Resolution, 6 = Pontuação ao Concluir Projeto\r\n        //7 = Pontuação ao criar uma Base de Conhecimento, 8 = Pontuação ao atualizar uma Base de Conhecimento, 9 = Pontuação ao ter sua Base de Conhecimento aprovada\r\n        //10 = Pontuação ao aprovar uma Base de Conhecimento, 11 = Pontuação ao ter sua Base de Conhecimento lida, 12 = Pontuação ao ter sua Base de Conhecimento marcada como útil.\r\n        //13 = Pontuação ao Interagir dentro do SLA de 1º Atendimento, 14 = Pontuação ao Interagir dentro do SLA de Tempo de Solução\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Valores das DeskCoins

- **Chave:** 828
- **Método:** `PUT`
- **Ação:** `/GamePesos`

**Request:**
```json
{
  "Chave": 828,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 828,
    "Ordem": 9203,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GamePesos",
    "Titulo": "Ativar/Desativar Valores das DeskCoins",
    "Grupo": "Game Pesos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \", // Chave única do peso a ser ativado/desativado\r\n    \"Ativo\": \"S\"\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Valores das DeskCoins

- **Chave:** 825
- **Método:** `DELETE`
- **Ação:** `/GamePesos`

**Request:**
```json
{
  "Chave": 825,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 825,
    "Ordem": 9204,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/GamePesos",
    "Titulo": "Deletar Valores das DeskCoins",
    "Grupo": "Game Pesos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave única do peso a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Gerente Operador

### Lista de Gerente Operador

- **Chave:** 262
- **Método:** `POST`
- **Ação:** `/GerenteOperador/lista`

**Request:**
```json
{
  "Chave": 262,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 262,
    "Ordem": 5100,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/GerenteOperador/lista",
    "Titulo": "Lista de Gerente Operador",
    "Grupo": "Gerente Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Gerente Operador

- **Chave:** 263
- **Método:** `POST`
- **Ação:** `/GerenteOperador`

**Request:**
```json
{
  "Chave": 263,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 263,
    "Ordem": 5101,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/GerenteOperador",
    "Titulo": "Dados de um Gerente Operador",
    "Grupo": "Gerente Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TGerenteOperador\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Gerente Operador (Simples)

- **Chave:** 831
- **Método:** `PUT`
- **Ação:** `/GerenteOperador`

**Request:**
```json
{
  "Chave": 831,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 831,
    "Ordem": 5102,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GerenteOperador",
    "Titulo": "Salvar Gerente Operador (Simples)",
    "Grupo": "Gerente Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TGerenteOperador\": {\r\n        \"Chave\": \" \", // Chave única do gerente operador (vazio para novo, valor para edição)\r\n        \"Nome\": \"Gamma\", // Nome do gerente operador\r\n        \"Sobrenome\": \"Simples\", // Sobrenome do gerente operador\r\n        \"Email\": \"gerentesimples123@dominio.com\", // E-mail do gerente operador\r\n        \"Login\": \"gerente.simples12\", // Login de acesso do gerente operador\r\n        \"Senha\": \"8Dfa@0Sh\", // Senha de acesso\r\n        \"ConfirmaSenha\": \"8Dfa@0Sh\", // Confirmação da senha\r\n        \"Perfil\": \"12\" // Código do perfil do gerente operador\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Gerente Operador (Completa)

- **Chave:** 830
- **Método:** `PUT`
- **Ação:** `/GerenteOperador`

**Request:**
```json
{
  "Chave": 830,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 830,
    "Ordem": 5103,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GerenteOperador",
    "Titulo": "Salvar Gerente Operador (Completa)",
    "Grupo": "Gerente Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TGerenteOperador\": {\r\n        \"Chave\": \" \", // Chave única do gerente operador (vazio para novo, valor para edição)\r\n        \"Nome\": \"Gamma\", // Nome do gerente operador\r\n        \"Sobrenome\": \"Completa\", // Sobrenome do gerente operador\r\n        \"Email\": \"operadorescompleta@operadorescompleta.com\", // E-mail do gerente operador\r\n        \"Telefone\": \"12345678\", // Telefone fixo do gerente operador\r\n        \"Celular\": \"119123456789\", // Celular do gerente operador\r\n        \"Ramal\": \"0123\", // Ramal do gerente operador\r\n        \"Sms\": \"119123456789\", // Número para SMS\r\n        \"LicOperador\": \"72150\", // Licença de operador vinculada\r\n        \"LicFornecedor\": \" \", // Licença de fornecedor vinculada\r\n        \"LicChat\": \" \", // Licença de chat vinculada\r\n        \"LicChatInt\": \" \", // Licença de chat interno vinculada\r\n        \"LicWs\": \" \", // Licença de WebService vinculada\r\n        \"LicTelegram\": \" \", // Licença de Telegram vinculada\r\n        \"LicTeams\": \" \", // Licença de Teams vinculada\r\n        \"Login\": \"operadores.completa\", // Login de acesso do gerente operador\r\n        \"Senha\": \" \", // Senha de acesso (opcional para edição)\r\n        \"ConfirmaSenha\": \" \", // Confirmação da senha (opcional para edição)\r\n        \"Perfil\": \"10\", // Código do perfil do gerente operador\r\n        \"Perfatop\": \"on\", // Permissão de atendimento operacional ('on' ou 'off')\r\n        \"Admissao\": \"20-05-2025\", // Data de admissão do gerente operador\r\n        \"Competencia\": [\r\n            \"000184\"\r\n        ], // Lista de códigos de competências\r\n        \"Especialidade\": [\r\n            \"005503\"\r\n        ], // Lista de códigos de especialidades\r\n        \"Upespecialidade\": \"on\", // Permite atualizar especialidade ('on' ou 'off')\r\n        \"Atendcli\": [\r\n            \"34\"\r\n        ], // Lista de códigos de clientes atendidos\r\n        \"Upatendcli\": \"on\", // Permite atualizar clientes atendidos ('on' ou 'off')\r\n        \"Pgempresa\": [\r\n            \"000006\"\r\n        ], // Lista de códigos de empresas vinculadas\r\n        \"Upgempresa\": \"on\", // Permite atualizar empresas vinculadas ('on' ou 'off')\r\n        \"Datanasc\": \"27-05-2025\", // Data de nascimento\r\n        \"Sexo\": \"M\", // Sexo do gerente operador ('M' = Masculino, 'F' = Feminino)\r\n        \"Fumante\": \"on\", // Indica se é fumante ('on' ou 'off')\r\n        \"EstadoCivil\": \"000005\", // Código do estado civil\r\n        \"Habilitacao\": \"000010\", // Código da habilitação\r\n        \"Telefone1\": \"Telefone 1\", // Telefone adicional 1\r\n        \"Telefone2\": \"Telefone 2\", // Telefone adicional 2\r\n        \"Celular1\": \"Celular 1\", // Celular adicional 1\r\n        \"Celular2\": \"Celular 2\", // Celular adicional 2\r\n        \"Skype\": \"Skype\", // Skype do gerente operador\r\n        \"Email1\": \"Email 1\", // E-mail adicional 1\r\n        \"Email2\": \"Email 2\", // E-mail adicional 2\r\n        \"Email3\": \"Email 3\", // E-mail adicional 3\r\n        \"Cep\": \"08715-000\", // CEP do endereço\r\n        \"Endereco\": \"Rua Exemplo\", // Endereço\r\n        \"Numero\": \"123\", // Número do endereço\r\n        \"Complemento\": \"123\", // Complemento do endereço\r\n        \"Bairro\": \"Centro\", // Bairro\r\n        \"Cidade\": \"Mogi das Cruzes\", // Cidade\r\n        \"Uf\": \"SP\", // Unidade federativa\r\n        \"Facebook\": \"Facebook\", // Facebook do gerente operador\r\n        \"Twitter\": \"Twitter\", // Twitter do gerente operador\r\n        \"Linkedin\": \"Linkedin\", // Linkedin do gerente operador\r\n        \"Myspace\": \"MySpace\", // MySpace do gerente operador\r\n        \"Tumblr\": \"Tumblr\", // Tumblr do gerente operador\r\n        \"Assinatura\": \"Assinatura do Operador\", // Modelo de assinatura do gerente operador\r\n        \"MudarSenha\": \"off\", // Exige mudança de senha no próximo acesso ('on' ou 'off')\r\n        \"BoasVindas\": \"off\", // Envia mensagem de boas-vindas ('on' ou 'off')\r\n        \"PerfAssinatura\": \"off\" // Permissão para assinatura ('on' ou 'off')\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Gerente Operador

- **Chave:** 265
- **Método:** `PUT`
- **Ação:** `/GerenteOperador`

**Request:**
```json
{
  "Chave": 265,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 265,
    "Ordem": 5104,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GerenteOperador",
    "Titulo": "Ativar/Desativar Gerente Operador",
    "Grupo": "Gerente Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do gerente operador\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um gerente operador",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Gerente Operador

- **Chave:** 266
- **Método:** `DELETE`
- **Ação:** `/GerenteOperador`

**Request:**
```json
{
  "Chave": 266,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 266,
    "Ordem": 5105,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/GerenteOperador",
    "Titulo": "Deletar Gerente Operador",
    "Grupo": "Gerente Operador",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do gerente operador\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um gerente operador",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Grupo de Aprovadores

### Lista Grupo de Aprovadores

- **Chave:** 834
- **Método:** `POST`
- **Ação:** `/GrupoAprovadores/lista`

**Request:**
```json
{
  "Chave": 834,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 834,
    "Ordem": 9100,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoAprovadores/lista",
    "Titulo": "Lista Grupo de Aprovadores",
    "Grupo": "Grupo de Aprovadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \"\", // Termo de pesquisa (opcional)\r\n    \"Ativo\": \"1\" // Filtrar apenas grupos ativos (1 = sim, 0 = não)\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 162,\r\n            \"Nome\": \"Omega\",\r\n            \"Complemento\": \"Completa\"\r\n        }\r\n    ]\r\n}"
  }
}
```

---

### Dados de um Grupo de Aprovadores (Completa)

- **Chave:** 833
- **Método:** `POST`
- **Ação:** `/GrupoAprovadores`

**Request:**
```json
{
  "Chave": 833,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 833,
    "Ordem": 9101,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoAprovadores",
    "Titulo": "Dados de um Grupo de Aprovadores (Completa)",
    "Grupo": "Grupo de Aprovadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave do Grupo de Aprovadores a ser consultado\r\n}",
    "Response": "{\r\n    \"TGrupoAprovador\": {\r\n        \"Chave\": 162,\r\n        \"Nome\": \"Gamma\",\r\n        \"Complemento\": \"Completa\",\r\n        \"CodSolicitantes\": \"[{'31':'John Doe - John.Doe@empresa.com'}]\"\r\n    }\r\n}"
  }
}
```

---

### Salvar Grupo de Aprovadores(Completa)

- **Chave:** 836
- **Método:** `PUT`
- **Ação:** `/GrupoAprovadores`

**Request:**
```json
{
  "Chave": 836,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 836,
    "Ordem": 9102,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoAprovadores",
    "Titulo": "Salvar Grupo de Aprovadores(Completa)",
    "Grupo": "Grupo de Aprovadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TGrupoAprovador\": {\r\n        \"Chave\": \"\", // Se vazio cria Registro\r\n        \"Nome\": \"Omega\", // Nome do Grupo de Aprovadores\r\n        \"Complemento\": \"Completa\", // Complemento do Grupo de Aprovadores\r\n        \"CodSolicitantes\": [\r\n            \"31\"\r\n        ] // Lista de códigos de solicitantes que pertencem ao grupo de aprovadores\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Grupo de Aprovadores

- **Chave:** 835
- **Método:** `PUT`
- **Ação:** `/GrupoAprovadores`

**Request:**
```json
{
  "Chave": 835,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 835,
    "Ordem": 9103,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoAprovadores",
    "Titulo": "Ativar/Desativar Grupo de Aprovadores",
    "Grupo": "Grupo de Aprovadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Chave do Grupo de Aprovadores a ser ativado/desativado\r\n    \"Ativo\": \"S\" // Ativo (S = Sim, N = Não)\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Grupos de Aprovadores (Completa)

- **Chave:** 832
- **Método:** `DELETE`
- **Ação:** `/GrupoAprovadores`

**Request:**
```json
{
  "Chave": 832,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 832,
    "Ordem": 9104,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoAprovadores",
    "Titulo": "Deletar Grupos de Aprovadores (Completa)",
    "Grupo": "Grupo de Aprovadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n   \"Chave\": \"\" // Chave do Grupo de Aprovadores a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Grupo de Empresas

### Lista de Grupo de Empresas

- **Chave:** 216
- **Método:** `POST`
- **Ação:** `/GrupoEmpresas/lista`

**Request:**
```json
{
  "Chave": 216,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 216,
    "Ordem": 4100,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoEmpresas/lista",
    "Titulo": "Lista de Grupo de Empresas",
    "Grupo": "Grupo de Empresas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Pesquisa pelo nome do Grupo de Empresas\r\n  \"Ativo\": \"S\",\t\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"190\",\r\n      \"Sequencia\": \"000003\",\r\n      \"Nome\": \"Empresas Zona Leste SP\"\r\n    },\r\n    {\r\n\t\"Chave\": \"7920\",\r\n\t\"Sequencia\": \"000045\",\r\n\t\"Nome\": \"Empresas Zona Oeste SP\"\r\n    }\r\n  ],\r\n  \"total\": \"2\"\r\n}"
  }
}
```

---

### Dados de um Grupo de Empresa

- **Chave:** 217
- **Método:** `POST`
- **Ação:** `/GrupoEmpresas`

**Request:**
```json
{
  "Chave": 217,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 217,
    "Ordem": 4101,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoEmpresas",
    "Titulo": "Dados de um Grupo de Empresa",
    "Grupo": "Grupo de Empresas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\t//Código Sequencia do Grupo de Empresas\r\n}",
    "Response": "{\r\n    \"TGrupoEmpresa\": {\r\n        \"Chave\": 7924,\r\n        \"Sequencia\": \"000048\",\r\n        \"Nome\": \"Empresas Zona Leste SP\",\r\n        \"ListaEmpresas\": [\r\n            {\r\n                \"id\": \"2033\",\r\n                \"text\": \"Keruak Software\"\r\n            },\r\n            {\r\n                \"id\": \"2035\",\r\n                \"text\": \"Hosts Green\"\r\n            },\r\n            {\r\n                \"id\": \"1\",\r\n                \"text\": \"Desk Manager\"\r\n            }\r\n        ]\r\n    }\r\n}"
  }
}
```

---

### Salvar Grupo de Empresa (Simples)

- **Chave:** 218
- **Método:** `PUT`
- **Ação:** `/GrupoEmpresas`

**Request:**
```json
{
  "Chave": 218,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 218,
    "Ordem": 4102,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoEmpresas",
    "Titulo": "Salvar Grupo de Empresa (Simples)",
    "Grupo": "Grupo de Empresas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TGrupoEmpresa\":{\r\n        \"Chave\":\"\",\t\t\t\t//Caso não seja enviado cria novo registro.\t\r\n        \"Nome\":\"Empresas Zona Leste\",\t\t//Nome do Grupo de Empresas.\r\n        \"Empresas\":[\"1\",\"2060\",\"2059\"]\t\t//Códigos das Empresas separados por vírgula\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Grupo de Empresa

- **Chave:** 219
- **Método:** `PUT`
- **Ação:** `/GrupoEmpresas`

**Request:**
```json
{
  "Chave": 219,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 219,
    "Ordem": 4103,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoEmpresas",
    "Titulo": "Ativar/Desativar Grupo de Empresa",
    "Grupo": "Grupo de Empresas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do Grupo de Empresa\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um grupoempresa",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Grupo de Empresa

- **Chave:** 220
- **Método:** `DELETE`
- **Ação:** `/GrupoEmpresas`

**Request:**
```json
{
  "Chave": 220,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 220,
    "Ordem": 4104,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/GrupoEmpresas",
    "Titulo": "Deletar Grupo de Empresa",
    "Grupo": "Grupo de Empresas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do Grupo de Empresa\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um Grupo de Empresa",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Grupos

### Lista de Grupos

- **Chave:** 267
- **Método:** `POST`
- **Ação:** `/Grupos/lista`

**Request:**
```json
{
  "Chave": 267,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 267,
    "Ordem": 5200,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Grupos/lista",
    "Titulo": "Lista de Grupos",
    "Grupo": "Grupos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"SERVICE DESK\",\r\n      \"Email\": \"servicedesk@dominio.com.br\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Grupo

- **Chave:** 268
- **Método:** `POST`
- **Ação:** `/Grupos`

**Request:**
```json
{
  "Chave": 268,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 268,
    "Ordem": 5201,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Grupos",
    "Titulo": "Dados de um Grupo",
    "Grupo": "Grupos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TGrupo\": {   \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"SERVICE DESK\",\r\n    \"Email\": \"suporte@dominio.com.br\",\r\n    \"AssocAuto\": \"off\", //Associar ao operador automaticamente\r\n    \"AssocAutoOnline\": \"off\", //Associar ao operador automaticamente ( On Line )\r\n    \"AssocAcoes\": \"off\", //Associar ao operador também em ações\r\n    \"AssocEspecialista\": \"off\", //Associar ao Operador: Cliente/Especialista\r\n    \"AssocAleatorio\": \"off\" //Distribuir chamados aleatoriamente\r\n  }\r\n}"
  }
}
```

---

### Salvar Grupo (Simples)

- **Chave:** 838
- **Método:** `PUT`
- **Ação:** `/Grupos`

**Request:**
```json
{
  "Chave": 838,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 838,
    "Ordem": 5202,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Grupos",
    "Titulo": "Salvar Grupo (Simples)",
    "Grupo": "Grupos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TGrupo\": {\r\n        \"Chave\": \" \", // Chave única do grupo (vazio para novo, valor para edição)\r\n        \"Nome\": \"Omega\", // Nome do grupo\r\n        \"Email\": \"gruposimples@dominio.com\" // Email do grupo\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Grupo (Completa)

- **Chave:** 837
- **Método:** `PUT`
- **Ação:** `/Grupos`

**Request:**
```json
{
  "Chave": 837,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 837,
    "Ordem": 5203,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Grupos",
    "Titulo": "Salvar Grupo (Completa)",
    "Grupo": "Grupos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TGrupo\": {\r\n        \"Chave\": \" \", // Chave única do grupo (vazio para novo, valor para edição)\r\n        \"Nome\": \"Gamma\", // Nome do grupo\r\n        \"Email\": \"grupocompleta@grupocompleta.com\", // E-mail principal do grupo\r\n        \"AssocAuto\": \"off\", // Distribuir Chamados para os Operadores Automaticamente ('on' ou 'off')\r\n        \"AssocAutoOnline\": \"on\", // Associação automática de operadores online ('on' ou 'off')\r\n        \"AssocAcoes\": \"on\", // istribuir Chamados para os Operadores nas Transferências ('on' ou 'off')\r\n        \"AssocEspecialista\": \"on\", // Associação automática de especialistas ('on' ou 'off')\r\n        \"AssocDeixaFila\": \"on\", // Deixar na Fila Caso não Haja Cliente ou Especialidade Relacionada ('on' ou 'off')\r\n        \"AssocChamadosOperadores\": \"10\", // Quantidade de chamados por operador\r\n        \"AssocAleatorio\": \"on\", // Associação aleatória de chamados ('on' ou 'off')\r\n        \"DERA\": \"on\", // Desabilitar o Envio das Respostas Automáticas de Chamados para este Grupo ('on' ou 'off')\r\n        \"SmtpNome\": \"Nome\", // Nome do remetente SMTP\r\n        \"Tipo\": \"0\", // Tipo do grupo (0 = padrão, 2= Amazon SES e SendGrid)\r\n        \"SmtpLogin\": \" \", // Login SMTP (Caso o Tipo 2 esteja ativa)\r\n        \"SmtpEmail\": \"grupocompleta@grupocompleta.com\", // E-mail SMTP do grupo\r\n        \"SmtpAtivo\": \"on\", // SMTP ativo ('on' ou 'off')\r\n        \"SmtpSenha\": \" \", // Senha SMTP (opcional)\r\n        \"SenhaSalva\": \"1\", // Indica se a senha SMTP está salva ('1' = sim, '0' = não)\r\n        \"SmtpPorta\": \"8080\", // Porta do servidor SMTP\r\n        \"Smtp\": \"smtp\", // Endereço ou tipo do servidor SMTP\r\n        \"LicOperador\": [\r\n            \" \"\r\n        ], // Licenças de operador vinculadas (lista de códigos)\r\n        \"LicFornecedor\": [\r\n            \" \"\r\n        ], // Licenças de fornecedor vinculadas (lista de códigos)\r\n        \"LicRcs\": [\r\n            \" \"\r\n        ], // Licenças RCS vinculadas (lista de códigos)\r\n        \"LicChat\": [\r\n            \" \"\r\n        ], // Licenças de chat vinculadas (lista de códigos)\r\n        \"LicChatInt\": [\r\n            \" \"\r\n        ], // Licenças de chat interno vinculadas (lista de códigos)\r\n        \"LicWs\": [\r\n            \" \"\r\n        ], // Licenças de WebService vinculadas (lista de códigos)\r\n        \"LicTelegram\": [\r\n            \" \"\r\n        ], // Licenças de Telegram vinculadas (lista de códigos)\r\n        \"LicTeams\": [\r\n            \" \"\r\n        ], // Licenças de Teams vinculadas (lista de códigos)\r\n        \"GrpAssinatura\": \"Assinatura do Grupo\" // Modelo de assinatura do grupo\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Grupos

- **Chave:** 270
- **Método:** `PUT`
- **Ação:** `/Grupos`

**Request:**
```json
{
  "Chave": 270,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 270,
    "Ordem": 5204,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Grupos",
    "Titulo": "Ativar/Desativar Grupos",
    "Grupo": "Grupos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do grupo\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um grupo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Grupos

- **Chave:** 271
- **Método:** `DELETE`
- **Ação:** `/Grupos`

**Request:**
```json
{
  "Chave": 271,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 271,
    "Ordem": 5205,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Grupos",
    "Titulo": "Deletar Grupos",
    "Grupo": "Grupos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do grupo\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um grupo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Habilitação

### Lista de Habilitação

- **Chave:** 292
- **Método:** `POST`
- **Ação:** `/Habilitacao/lista`

**Request:**
```json
{
  "Chave": 292,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 292,
    "Ordem": 5700,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Habilitacao/lista",
    "Titulo": "Lista de Habilitação",
    "Grupo": "Habilitação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Habilitação

- **Chave:** 293
- **Método:** `POST`
- **Ação:** `/Habilitacao`

**Request:**
```json
{
  "Chave": 293,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 293,
    "Ordem": 5701,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Habilitacao",
    "Titulo": "Dados de um Habilitação",
    "Grupo": "Habilitação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"THabilitacao\": {    \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Habilitação (Simples)

- **Chave:** 294
- **Método:** `PUT`
- **Ação:** `/Habilitacao`

**Request:**
```json
{
  "Chave": 294,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 294,
    "Ordem": 5702,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Habilitacao",
    "Titulo": "Salvar Habilitação (Simples)",
    "Grupo": "Habilitação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"THabilitacao\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Habilitação (Completa)

- **Chave:** 839
- **Método:** `PUT`
- **Ação:** `/Habilitacao`

**Request:**
```json
{
  "Chave": 839,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 839,
    "Ordem": 5703,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Habilitacao",
    "Titulo": "Salvar Habilitação (Completa)",
    "Grupo": "Habilitação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"THabilitacao\": {\r\n        \"Chave\": \" \", // Chave única da habilitação, se vazio cria nova, se valor edita\r\n        \"Nome\": \"Alpha\" // Nome da habilitação\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Habilitação

- **Chave:** 295
- **Método:** `PUT`
- **Ação:** `/Habilitacao`

**Request:**
```json
{
  "Chave": 295,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 295,
    "Ordem": 5704,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Habilitacao",
    "Titulo": "Ativar/Desativar Habilitação",
    "Grupo": "Habilitação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave da habilitação\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um habilitação",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Habilitação

- **Chave:** 296
- **Método:** `DELETE`
- **Ação:** `/Habilitacao`

**Request:**
```json
{
  "Chave": 296,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 296,
    "Ordem": 5705,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Habilitacao",
    "Titulo": "Deletar Habilitação",
    "Grupo": "Habilitação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave da habilitação\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de uma habilitação",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## IA

### Inteligência Artificial - Sem Memória

- **Chave:** 311
- **Método:** `POST`
- **Ação:** `deskmanager.ai.prompt`

**Request:**
```json
{
  "Chave": 311,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 311,
    "Ordem": 7000,
    "Metodo": "POST",
    "Host": "https://integrations.desk.ms/v1/",
    "Acao": "deskmanager.ai.prompt",
    "Titulo": "Inteligência Artificial - Sem Memória",
    "Grupo": "IA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"system\": \"\",\r\n  \"user\": \"\"\r\n}",
    "Response": "{\"response\":\"\"}"
  }
}
```

---

### Inteligência Artificial - Com Memória

- **Chave:** 312
- **Método:** `POST`
- **Ação:** `deskmanager.ai.prompt`

**Request:**
```json
{
  "Chave": 312,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 312,
    "Ordem": 7001,
    "Metodo": "POST",
    "Host": "https://integrations.desk.ms/v1/",
    "Acao": "deskmanager.ai.prompt",
    "Titulo": "Inteligência Artificial - Com Memória",
    "Grupo": "IA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"system\": \"\",\r\n  \"messages\": [\r\n    {\r\n      \"user\": \"\"\r\n    },\r\n    {\r\n      \"assistant\": \"\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\"response\":\"\"}"
  }
}
```

---

### Inteligência Artificial - Vision

- **Chave:** 313
- **Método:** `POST`
- **Ação:** `deskmanager.ai.prompt`

**Request:**
```json
{
  "Chave": 313,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 313,
    "Ordem": 7002,
    "Metodo": "POST",
    "Host": "https://integrations.desk.ms/v1/",
    "Acao": "deskmanager.ai.prompt",
    "Titulo": "Inteligência Artificial - Vision",
    "Grupo": "IA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"url\": \"https://blog.polipet.com.br/wp-content/uploads/2024/01/pato-1110x508.jpeg\",\r\n  \"user\": \"descreva a imagem\"\r\n}\r\n\r\n//compatível com png, jpg, docx e pdf\r\n//limite 4MB",
    "Response": "{\"response\":\"\"}"
  }
}
```

---

### Inteligência Artificial - Audio To Text

- **Chave:** 314
- **Método:** `POST`
- **Ação:** `deskmanager.ai.prompt`

**Request:**
```json
{
  "Chave": 314,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 314,
    "Ordem": 7003,
    "Metodo": "POST",
    "Host": "https://integrations.desk.ms/v1/",
    "Acao": "deskmanager.ai.prompt",
    "Titulo": "Inteligência Artificial - Audio To Text",
    "Grupo": "IA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"url\": \"https://...mp3\",\r\n  \"lang\": \"pt\" //use pt|us|es\r\n}",
    "Response": "{\"response\":\"\"}"
  }
}
```

---

### Inteligência Artificial - Text To Audio

- **Chave:** 315
- **Método:** `POST`
- **Ação:** `deskmanager.ai.prompt`

**Request:**
```json
{
  "Chave": 315,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 315,
    "Ordem": 7004,
    "Metodo": "POST",
    "Host": "https://integrations.desk.ms/v1/",
    "Acao": "deskmanager.ai.prompt",
    "Titulo": "Inteligência Artificial - Text To Audio",
    "Grupo": "IA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"text\": \"\",\r\n  \"lang\": \"pt\" //use pt|us|es\r\n}",
    "Response": "{\r\n  \"response\": \"\" //retorna uma url temporaria https://...mp3\r\n}"
  }
}
```

---

### Inteligência Artificial - Busca Semântica

- **Chave:** 940
- **Método:** `POST`
- **Ação:** `deskmanager.ai.search`

**Request:**
```json
{
  "Chave": 940,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 940,
    "Ordem": 7005,
    "Metodo": "POST",
    "Host": "https://integrations.desk.ms/v1/",
    "Acao": "deskmanager.ai.search",
    "Titulo": "Inteligência Artificial - Busca Semântica",
    "Grupo": "IA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"instruction\": \"\", // Instruções gerais que orientam o comportamento e as regras de resposta da IA\r\n  \"prompt\": \"\", // Texto ou pergunta enviada pelo usuário para processamento da IA\r\n  \"return\": [\r\n    \"json\", // Define que o formato de retorno será em JSON\r\n    \"resume\", // Retorna um resumo consolidado do conteúdo encontrado - Atenção: não pode ser usado com \"original\"\r\n    \"original\" // Retorna o conteúdo completo das fontes consultadas - Atenção: não pode ser usado com \"resume\"\r\n\r\n    // original:\r\n    // Consulta todas as informações disponíveis nas fontes selecionadas.\r\n    // Exemplo: se forem consultadas 5 bases, todo o conteúdo delas será considerado\r\n    // e retornado de forma estruturada.\r\n\r\n    // resume:\r\n    // Realiza um resumo individual de cada fonte consultada e, em seguida,\r\n    // gera um resumo consolidado com base em todas elas.\r\n  ],\r\n  \"token\": \"8000\", // Limite máximo de tokens na resposta da IA - Observação: 1 token equivale aproximadamente a 4 caracteres\r\n  \"distance\": \"1.5\", // Define o nível de precisão da busca semântica\r\n  // Valores menores tornam a resposta mais objetiva e precisa, valores maiores ampliam o alcance da busca para conteúdos menos relacionados\r\n\r\n  \"articleLink\": \"true\", // Indica se o retorno deve incluir links diretos para as fontes consultadas\r\n  \"limit\": \"1\", // Número máximo de itens a serem consultados - Valor máximo permitido: 5\r\n  \"filters\": {\r\n    \"type\": [\r\n      \"task\", // Pesquisa em conteúdos do tipo Tarefa\r\n      \"ticket\", // Pesquisa em conteúdos do tipo Chamado\r\n      \"kbase\", // Pesquisa em Bases de Conhecimento\r\n      \"kbaseattach\" // Pesquisa em Anexos das Bases de Conhecimento\r\n    ]\r\n  }\r\n\r\n  // Filtros adicionais disponíveis:\r\n  \r\n  // \"filters\": { \"kbase\": { \"cod\": [\"000052\"] } } // Filtrar por código específico de Base, Tarefa ou Chamado\r\n  // \"filters\": { \"kbase\": { \"codlabels\": [\"37391\"] } } // Filtrar por labels da Base de Conhecimento\r\n}",
    "Response": "{\r\n    \"success\": \"true\",\r\n    \"resume\":\"\",\r\n    \"json\":[]\r\n}"
  }
}
```

---

## ICs

### Lista de ICs

- **Chave:** 114
- **Método:** `POST`
- **Ação:** `/ICs/lista`

**Request:**
```json
{
  "Chave": 114,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 114,
    "Ordem": 2100,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ICs/lista",
    "Titulo": "Lista de ICs",
    "Grupo": "ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Pesquisa pelo nome do IC  \r\n  \"Ativo\": \"S\", \t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Colunas\":\t//Colunas a serem exibidas, Caso não seja enviado trará todas\r\n  {\r\n\t\"Chave\":\"on\",\r\n\t\"Nome\":\"on\",\r\n\t\"DataVencimento\":\"on\",\r\n\t\"StatusIC\":\"on\",\r\n\t\"TipodeAtivo\":\"on\",\r\n\t\"AlocadoArea\":\"on\",\r\n\t\"AlocadoSolicitante\":\"on\",\r\n\t\"AlocadoCliente\":\"on\"\t\r\n  }\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": ,\r\n      \"Nome\": \"\",\r\n      \"Descricao\": \"\",\r\n      \"Dono\": \"\",\r\n      \"Participantes\": \"\",\r\n      \"Previsto\": 0,\r\n      \"Realizado\": 0,\r\n      \"Tags\": \"\",\r\n      \"DataPrevista\": \"\",\r\n      \"DataConclusao\": \"\",\r\n      \"SProjetoC\": \"\",\r\n      \"SProjetoA\": \"\",\r\n      \"Orcamento\": \"\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um IC

- **Chave:** 115
- **Método:** `POST`
- **Ação:** `/ICs`

**Request:**
```json
{
  "Chave": 115,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 115,
    "Ordem": 2101,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ICs",
    "Titulo": "Dados de um IC",
    "Grupo": "ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\t\r\n}",
    "Response": "{\r\n  \"TIc\": {\r\n    \"Chave\": 382,\r\n    \"Nome\": \"DESKTOP-1816CBK\",\r\n    \"Descricao\": \"Gabinete branco\",\r\n    \"Custo\": \"500000\",\t//Não exibe pontuação\r\n    \"SerialNum\": \"GK2627X\",\r\n    \"Patrimonio\": \"00012\",\r\n    \"DataAquisicao\": \"01\\/08\\/2017\",\r\n    \"DataVencimento\": \"01\\/08\\/2018\",\r\n    \"DataGarantia\": \"19\\/08\\/2018\",\r\n    \"Localizacao\": \"T\\u00e9rreo\",\r\n    \"NumeroFiscal\":\"2020XF332\",\t//Campo para preenchimento de Numero Fiscal\r\n    \"Notifica\": \"S\",\t//Se deve notificar o vencimento do IC\r\n    \"Dias\": 30,\t//Dias antes do vencimento para enviar o aviso.\r\n    \"NotificaHistorico\": \"S\",\t//Se envia histórico em caso de alteração no IC\r\n    \"NotificaOperadores\": [\t//Operadores a serem notificados\r\n      {\r\n        \"id\": \"89\",\r\n        \"text\": \"FELIPE SOUZA\"\r\n      }\r\n    ],\r\n    \"NotificaSolicitantes\": [\t//Solicitantes a serem notificados\r\n      {\r\n        \"id\": \"375\",\r\n        \"text\": \"FABIO TELES\"\r\n      }\r\n    ],\r\n    \"TipodeAtivo\": [\r\n      {\r\n        \"id\": \"192\",\r\n        \"text\": \"HARDWARE - DESKTOP\"\r\n      }\r\n    ],\r\n    \"Fornecedor\": \"SARAIVA\",\r\n    \"StatusdoIC\": [\t//Status atual do IC\r\n      {\r\n        \"id\": \"2418\",\r\n        \"text\": \"PRODU\\u00c7\\u00c3O COM USU\\u00c1RIO\"\r\n      }\r\n    ],\r\n    \"AlocadoArea\": [\r\n      {\r\n        \"id\": \"41\",\r\n        \"text\": \"DESK MANAGER - Recep\\u00e7\\u00e3o\"\r\n      }\r\n    ],\r\n    \"AlocadoSolicitante\": [\r\n      \r\n    ],\r\n    \"ProprietarioSolicitante\": [\r\n      {\r\n        \"id\": \"306\",\r\n        \"text\": \"DESK MANAGER - RAFAEL FIALHO\"\r\n      }\r\n    ],\r\n    \"ProprietarioArea\": [\r\n      \r\n    ],\r\n    \"InvManual\":\"\",\t//Código do inventário manual\r\n    \"InvAut\": 2570,\t//Código do inventário automático\r\n    \"Atributo\": [\t//Atributos, onde id = Nome do atributo e text = valor\r\n      {\r\n        \"id\": \"Placa de V\\u00eddeo\",\r\n        \"text\": \"Sim\"\r\n      },\r\n      {\r\n        \"id\": \"Portas Usb\",\r\n        \"text\": \"6\"\r\n      }\r\n    ]\r\n  }\r\n}\r\n//Os campos de Alocado e Proprietário virão sempre com 1 de cada preenchido."
  }
}
```

---

### Salvar ICs (Simples)

- **Chave:** 841
- **Método:** `PUT`
- **Ação:** `/ICs`

**Request:**
```json
{
  "Chave": 841,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 841,
    "Ordem": 2102,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ICs",
    "Titulo": "Salvar ICs (Simples)",
    "Grupo": "ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TIc\": {\r\n        \"Chave\": \" \", // Chave única do IC (vazio para novo, valor para edição)\r\n        \"Nome\": \"Alpha\", // Nome do IC\r\n        \"SerialNum\": \" \", // Número de série do IC\r\n        \"PropCli\": \"33\", // Código do cliente proprietário\r\n        \"PropArea\": \" \", // Código da área proprietária\r\n        \"PropUser\": \" \", // Código do Solicitante proprietário\r\n        \"AlocCli\": \"1\", // Código do cliente alocado\r\n        \"AlocArea\": \" \", // Código da área alocada\r\n        \"AlocUser\": \" \", // Código do Solicitante alocado\r\n        \"StatusIC\": \"000024\", // Código do status do IC\r\n        \"TipoAtivo\": \"000042\" // Código do tipo de ativo\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar ICs (Completa)

- **Chave:** 840
- **Método:** `PUT`
- **Ação:** `/ICs`

**Request:**
```json
{
  "Chave": 840,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 840,
    "Ordem": 2103,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ICs",
    "Titulo": "Salvar ICs (Completa)",
    "Grupo": "ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TIc\": {\r\n        \"Chave\": \"\", // Chave única do IC (vazio para novo, valor para edição)\r\n        \"Nome\": \"Zeta\", // Nome do IC\r\n        \"SerialNum\": \"ABC123456432\", // Número de série do IC\r\n        \"PropCli\": \"2\", // Código do cliente proprietário\r\n        \"PropArea\": \" \", // Código da área proprietária\r\n        \"PropUser\": \" \", // Código do Solicitante proprietário\r\n        \"AlocCli\": \" \", // Código do cliente alocado\r\n        \"AlocArea\": \" \", // Código da área alocada\r\n        \"AlocUser\": \"151\", // Código do Solicitante alocado\r\n        \"StatusIC\": \"000024\", // Código do status do IC\r\n        \"TipoAtivo\": \"000002\", // Código do tipo de ativo\r\n        \"DataGarantia\": \"27-05-2025\", // Data de garantia (formato: dd-mm-aaaa)\r\n        \"DataAquisicao\": \"27-05-2025\", // Data de aquisição (formato: dd-mm-aaaa)\r\n        \"DataVencimento\": \"27-05-2025\", // Data de vencimento (formato: dd-mm-aaaa)\r\n        \"DataDescFab\": \"27-05-2025\", // Data de descontinuação de fabricação\r\n        \"DataFimSupFab\": \"27-05-2025\", // Data fim do suporte de fábrica\r\n        \"DataEntrega\": \"27-05-2025\", // Data de entrega\r\n        \"Link\": \"https:www.google.com\", // Link relacionado ao IC\r\n        \"Descricao\": \"Kappa\", // Descrição do IC\r\n        \"Gerencia\": \"Gerência\", // Nome da gerência\r\n        \"Identificacao\": \"Identificação\", // Identificação do IC\r\n        \"Patrimonio\": \"002\", // Número de patrimônio\r\n        \"Fabricante\": \"Fabricante\", // Nome do fabricante\r\n        \"NumeroFiscal\": \"Número Fiscal\", // Número fiscal\r\n        \"Custo\": \"2400.00\", // Custo do IC\r\n        \"Tag\": \"TAG\", // Tag do IC\r\n        \"Plataforma\": \"Plataforma\", // Plataforma do IC\r\n        \"Versao\": \"Versão\", // Versão do IC\r\n        \"Mdl\": \"Modelo\", // Modelo do IC\r\n        \"Situacao\": \"Situação\", // Situação do IC\r\n        \"Plaqueta\": \"Tipo de Plaqueta\", // Tipo de plaqueta\r\n        \"MacAdd\": \"MAC Address\", // Endereço MAC\r\n        \"IpAdd\": \"123.456.789.00\", // Endereço IP\r\n        \"Polegadas\": \"1\", // Polegadas (tamanho)\r\n        \"Cidade\": \"Cidade\", // Cidade de localização\r\n        \"Uf\": \"UF\", // Unidade federativa\r\n        \"Polo\": \"Polo\", // Polo\r\n        \"Torre\": \"Torre\", // Torre\r\n        \"AmbRestrito\": \"Ambiente Restrito\", // Ambiente restrito\r\n        \"Andar\": \"Andar\", // Andar\r\n        \"AcessoEquipamento\": \"Acesso ao Equipamento\", // Acesso ao equipamento\r\n        \"Localizacao\": \"Localização\", // Localização física\r\n        \"CaracLocal\": \"Característica do Local\", // Característica do local\r\n        \"PriEquip\": \"Prioridade\", // Prioridade do equipamento\r\n        \"PriAmb\": \"Prioridade\", // Prioridade do ambiente\r\n        \"PriSla\": \"Prioridade\", // Prioridade do SLA\r\n        \"TermoResp\": \"S\", // Indica se possui termo de responsabilidade ('S' = sim, 'N' = não)\r\n        \"QtdEstoque\": \"0.01\", // Quantidade em estoque\r\n        \"AMinEstoque\": \"0.01\", // Alerta mínimo de estoque\r\n        \"CodTemplate\": \" \", // Código do template\r\n        \"DataIniEmp\": \"27-05-2025\", // Data de início do empréstimo\r\n        \"DataFimEmp\": \"27-05-2025\", // Data de fim do empréstimo\r\n        \"DataDevEmp\": \"27-05-2025\", // Data de devolução do empréstimo\r\n        \"NChEmp\": \"0525-000001\", // Número do chamado de empréstimo\r\n        \"JusEmp\": \"Justificativa\", // Justificativa do empréstimo\r\n        \"Fornecedor\": \"30\", // Código do fornecedor\r\n        \"Contrato\": \"11\", // Código do contrato\r\n        \"CentroCusto\": \"10\", // Código do centro de custo\r\n        \"InvManual\": \"14\", // Inventário manual\r\n        \"Vencimento\": \" \", // Data de vencimento\r\n        \"StatusICs\": \" \", // Código do Status adicional do IC\r\n        \"TipoStatusICs\": \" \", // Código do Tipo de status adicional\r\n        \"TipoAtivos\": \" \", // Tipo de ativos adicionais\r\n        \"histPropUser\": \" \", // Histórico de Solicitante proprietário\r\n        \"histPropArea\": \" \", // Histórico de área proprietária\r\n        \"histAlocUser\": \"151\", // Histórico de Solicitante alocado\r\n        \"histAlocArea\": \" \", // Histórico de área alocada\r\n        \"histPropCli\": \"2\", // Histórico de cliente proprietário\r\n        \"histAlocCli\": \" \", // Histórico de cliente alocado\r\n        \"histStatusIC\": \"000024\", // Histórico de status do IC\r\n        \"Atributos\": \"AtributoA|=|ValorA|+|AtributoB|=|ValorB\", // Atributos adicionais do IC\r\n        \"Dias\": \"0\", // Dias de uso ou controle\r\n        \"CodOperador\": [\r\n            \"4\"\r\n        ], // Lista de códigos dos operadores vinculados\r\n        \"CodGrupo\": [\r\n            \"000006\"\r\n        ], // Código do grupo vinculado\r\n        \"Permicoper\": [\r\n            \"8\"\r\n        ], // Lista de códigos de operadores com permissão\r\n        \"Permicgrupo\": [\r\n            \"000004\"\r\n        ], // Código do grupo com permissão\r\n        \"Notifica\": \"off\", // Indica se notifica ('on' ou 'off')\r\n        \"Notifihist\": \"off\" // Indica se notifica histórico ('on' ou 'off')\r\n    },\r\n    \"TAtributos\": [\r\n        {\r\n            \"Chave\": \" \", // Chave única do atributo (vazio para novo)\r\n            \"Nome\": \"Alpha\", // Nome do atributo\r\n            \"Valor\": \"ValorA\" // Valor do atributo\r\n             //Caso os atributos não sejam enviados os mesmos serão apagados\r\n             //Quando o IC possuir atributos estes sempre devem ser enviados\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar ICs

- **Chave:** 117
- **Método:** `PUT`
- **Ação:** `/ICs`

**Request:**
```json
{
  "Chave": 117,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 117,
    "Ordem": 2104,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ICs",
    "Titulo": "Ativar/Desativar ICs",
    "Grupo": "ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do ic\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um ic",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar ICs

- **Chave:** 118
- **Método:** `DELETE`
- **Ação:** `/ICs`

**Request:**
```json
{
  "Chave": 118,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 118,
    "Ordem": 2105,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/ICs",
    "Titulo": "Deletar ICs",
    "Grupo": "ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do ic\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um ic",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Dados do Mapa de Relacionamento de ICs

- **Chave:** 936
- **Método:** `POST`
- **Ação:** `/ICs/MapaRelacionamentoIC`

**Request:**
```json
{
  "Chave": 936,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 936,
    "Ordem": 2106,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ICs/MapaRelacionamentoIC",
    "Titulo": "Dados do Mapa de Relacionamento de ICs",
    "Grupo": "ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n   \"Chave\": \"\" //Chave do ICs a ser consultado\r\n}",
    "Response": "{\r\n    \"Fluxo\": \"000089.000090;000089;\", // Árvore do Mapa de Relacionamento\r\n    \"ICNomes\": [\r\n        {\r\n            \"Codigo\": \"000089\", //Código do IC\r\n            \"NomeIC\": \"IC1\" // Nome do IC\r\n        },\r\n        {\r\n            \"Codigo\": \"000090\", //Código do IC\r\n            \"NomeIC\": \"IC2\"  // Nome do IC\r\n        }\r\n    ]\r\n}"
  }
}
```

---

## Icones para Blocos

### Lista Icones para Blocos

- **Chave:** 844
- **Método:** `POST`
- **Ação:** `/ArvoreBlocoIcones/lista`

**Request:**
```json
{
  "Chave": 844,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 844,
    "Ordem": 8300,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ArvoreBlocoIcones/lista",
    "Titulo": "Lista Icones para Blocos",
    "Grupo": "Icones para Blocos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \" \", // Parâmetro de pesquisa (opcional)\r\n    \"Ativo\": \"1\" // Filtra apenas os ativos\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000699\",\r\n            \"Nome\": \"Delta\",\r\n            \"Icone\": \"fa fa-arrows-v\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de Icones para Blocos

- **Chave:** 843
- **Método:** `POST`
- **Ação:** `/ArvoreBlocoIcones`

**Request:**
```json
{
  "Chave": 843,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 843,
    "Ordem": 8301,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ArvoreBlocoIcones",
    "Titulo": "Dados de Icones para Blocos",
    "Grupo": "Icones para Blocos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave do ícone para buscar detalhes\r\n}",
    "Response": "{\r\n    \"TArvoreBlocoIcone\": {\r\n        \"Chave\": \"000699\",\r\n        \"Nome\": [\r\n            {\r\n                \"23\": \"Academia\"\r\n            }\r\n        ],\r\n        \"Icone\": \"fa fa-arrows-v\"\r\n    }\r\n}"
  }
}
```

---

### Salvar Icones para Blocos (Completa)

- **Chave:** 846
- **Método:** `PUT`
- **Ação:** `/ArvoreBlocoIcones`

**Request:**
```json
{
  "Chave": 846,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 846,
    "Ordem": 8302,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ArvoreBlocoIcones",
    "Titulo": "Salvar Icones para Blocos (Completa)",
    "Grupo": "Icones para Blocos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TArvoreBlocoIcone\": {\r\n        \"Chave\": \"\", // Se vazio, cria um novo registro\r\n        \"Icone\": \"fa fa-arrows-v\", // Ícone associado\r\n        \"Nome\": \"Zeta\" // Nome do ícone\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Icones para Blocos

- **Chave:** 845
- **Método:** `PUT`
- **Ação:** `/ArvoreBlocoIcones`

**Request:**
```json
{
  "Chave": 845,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 845,
    "Ordem": 8303,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ArvoreBlocoIcones",
    "Titulo": "Ativar/Desativar Icones para Blocos",
    "Grupo": "Icones para Blocos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \", // Chave do ícone \r\n    \"Ativo\": \"S\" // Define se está ativo (S) ou inativo (N)\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Icones para Blocos

- **Chave:** 842
- **Método:** `DELETE`
- **Ação:** `/ArvoreBlocoIcones`

**Request:**
```json
{
  "Chave": 842,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 842,
    "Ordem": 8305,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/ArvoreBlocoIcones",
    "Titulo": "Deletar Icones para Blocos",
    "Grupo": "Icones para Blocos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave do ícone a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Inventario Automático

### Lista de Inventario Manual

- **Chave:** 119
- **Método:** `POST`
- **Ação:** `/InventarioManual/lista`

**Request:**
```json
{
  "Chave": 119,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 119,
    "Ordem": 2200,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/InventarioManual/lista",
    "Titulo": "Lista de Inventario Manual",
    "Grupo": "Inventario Automático",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Pesquisa pelo nome do Inventário\r\n  \"Ativo\": \"S\",\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Tudo\":\"S\",//S:Retorna no máximo 3000 mil registros,//N:Retorna no máximo 15 registros\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"SERVIDOR 1\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Imprimir Inventario Manual

- **Chave:** 120
- **Método:** `POST`
- **Ação:** `/InventarioManual/imprimir`

**Request:**
```json
{
  "Chave": 120,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 120,
    "Ordem": 2201,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/InventarioManual/imprimir",
    "Titulo": "Imprimir Inventario Manual",
    "Grupo": "Inventario Automático",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\": \"1,14\",\t//Códigos dos inventarios separados por vírgula\r\n  \"Campos\":\t//on: A informação será impressa, off: A informação será omitida \r\n  {\r\n    \"Geral\": \"on\",\r\n    \"Programas\": \"on\",\r\n    \"Armazenamento\": \"on\",\r\n    \"Entrada\": \"on\",\r\n    \"Redes\": \"on\",\r\n    \"Multimedia\": \"on\",\r\n    \"Seguranca\": \"on\",\r\n    \"Servicos\": \"on\",\r\n    \"SoftLicenca\": \"on\"\r\n  }\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um inventario manual",
    "Response": "//se sucesso retorna código base 64\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Dados de um Inventario Manual

- **Chave:** 121
- **Método:** `POST`
- **Ação:** `/InventarioManual`

**Request:**
```json
{
  "Chave": 121,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 121,
    "Ordem": 2202,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/InventarioManual",
    "Titulo": "Dados de um Inventario Manual",
    "Grupo": "Inventario Automático",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\t\r\n}",
    "Response": "{\r\n  {\r\n\t  \"TInventarioManual\":\r\n\t  {\r\n\t\t  \"Chave\":1,\r\n\t\t  \"Nome\":\"TESTE \\u00c3S\",\r\n\t\t  \"TipoSist\":\"testev\\u00e3\",\r\n\t\t  \"ChaveTipoSist\":186,\r\n\t\t  \"ModSist\":\"teste\",\r\n\t\t  \"ChaveModSist\":187,\r\n\t\t  \"SisUptime\":\"teste\",\r\n\t\t  \"ChaveSisUptime\":188,\r\n\t\t  \"UsrLogado\":\"teste\",\r\n\t\t  \"ChaveUsrLogado\":189,\r\n\t\t  \"SerialNum\":\"teste\",\r\n\t\t  \"ChaveSerialNum\":190,\r\n\t\t  \"SOver\":\"teste\",\r\n\t\t  \"ChaveSOver\":191,\r\n\t\t  \"BIOSver\":\"teste\",\r\n\t\t  \"ChaveBIOSver\":192,\r\n\t\t  \"DtLancamento\":\"01\\/01\\/2013\",\r\n\t\t  \"ChaveDtLancamento\":193,\r\n\t\t  \"BIOSfab\":\"teste\",\r\n\t\t  \"ChaveBIOSfab\":194\r\n\t\t},\r\n\t\t\"TMOTHERBOAR\":[\r\n\t\t{\r\n\t\t\t\"ChaveCampo\":196,\r\n\t\t\t\"Categoria\":\"MOTHERBOAR\",\r\n\t\t\t\"Value1\":\"teste\",\r\n\t\t\t\"Value2\":\"teste\",\r\n\t\t\t\"Value3\":\"teste\",\r\n\t\t\t\"Value4\":\"\",\r\n\t\t\t\"Value5\":\"\",\r\n\t\t\t\"Value6\":\"\"\r\n\t\t}],\r\n\t\t\"TPROCESSORI\":[\r\n\t\t{\r\n\t\t\t\"ChaveCampo\":195,\r\n\t\t\t\"Categoria\":\"PROCESSORI\",\r\n\t\t\t\"Value1\":\"teste\",\r\n\t\t\t\"Value2\":\"teste\",\r\n\t\t\t\"Value3\":\"\",\r\n\t\t\t\"Value4\":\"\",\r\n\t\t\t\"Value5\":\"\"\r\n\t\t}],\r\n\t\t\"TSYSTEMMEMO\":[\r\n\t\t{\r\n\t\t\t\"ChaveCampo\":197,\r\n\t\t\t\"Categoria\":\"SYSTEMMEMO\",\r\n\t\t\t\"Value1\":\"teste\",\r\n\t\t\t\"Value2\":\"teste\",\r\n\t\t\t\"Value3\":\"teste\",\r\n\t\t\t\"Value4\":\"teste\"\r\n\t\t}],\r\n\t\t\"TINSTALLEDP\":[],\r\n\t\t\"THARDDRIVEI\":[],\r\n\t\t\"TCD_DVDDRIV\":[],\r\n\t\t\"TDRIVECONTR\":[],\r\n\t\t\"TMASSSTORAG\":[],\r\n\t\t\"TMOUSEINFOR\":[],\r\n\t\t\"TKEYBOARDIN\":[],\r\n\t\t\"TPRINTERINF\":[],\r\n\t\t\"TBUSADAPTER\":[],\r\n\t\t\"TNETWORKADA\":[],\r\n\t\t\"TSOUNDADAPT\":[],\r\n\t\t\"TDISPLAYADA\":[],\r\n\t\t\"TFIREWALLIN\":[],\r\n\t\t\"TANTIVIRUSI\":[],\r\n\t\t\"TINSTALLEDS\":[],\r\n\t\t\"TSOFTWARESL\":[]\r\n\t}\r\n}"
  }
}
```

---

### Consultar Licenças de Inventário

- **Chave:** 122
- **Método:** `POST`
- **Ação:** `/InventarioManual/ConsultarLicencas`

**Request:**
```json
{
  "Chave": 122,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 122,
    "Ordem": 2203,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/InventarioManual/ConsultarLicencas",
    "Titulo": "Consultar Licenças de Inventário",
    "Grupo": "Inventario Automático",
    "Header": "Authorization: Token da API",
    "Request": "{}\r\n//Sem parâmetros",
    "Response": "{\r\n  \"LicencasDisponiveis\":20,\r\n  \"LicencasUtilizadas\":12\r\n}"
  }
}
```

---

### Salvar Inventario Manual (Simples)

- **Chave:** 123
- **Método:** `PUT`
- **Ação:** `/InventarioManual`

**Request:**
```json
{
  "Chave": 123,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 123,
    "Ordem": 2204,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/InventarioManual",
    "Titulo": "Salvar Inventario Manual (Simples)",
    "Grupo": "Inventario Automático",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TInventarioManual\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"Aguardando Cliente\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Inventario Manual (Completa)

- **Chave:** 847
- **Método:** `PUT`
- **Ação:** `/InventarioManual`

**Request:**
```json
{
  "Chave": 847,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 847,
    "Ordem": 2205,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/InventarioManual",
    "Titulo": "Salvar Inventario Manual (Completa)",
    "Grupo": "Inventario Automático",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TInventarioManual\": {\r\n        \"Chave\": \"\", // Chave única do inventário manual (vazio para novo, valor para edição)\r\n        \"Oid\": \"\", // Identificador do objeto (opcional)\r\n        \"Nome\": \"Gamma\", // Nome do inventário manual\r\n        \"Label\": \"Zeta\", // Rótulo do inventário\r\n        \"ChaveTipoSist\": \"\", // Chave do tipo de sistema (opcional)\r\n        \"TipoSist\": \"Tipo de Sistema\", // Tipo de sistema\r\n        \"ChaveModSist\": \"\", // Chave do modelo de sistema (opcional)\r\n        \"ModSist\": \"Modelo de Sistema\", // Modelo de sistema\r\n        \"ChaveSisUptime\": \"\", // Chave do uptime do sistema (opcional)\r\n        \"ChaveUsrLogado\": \"\", // Chave do Solicitante logado (opcional)\r\n        \"UsrLogado\": \"Solicitante Logado\", // Nome do Solicitante logado\r\n        \"ChaveSerialNum\": \"\", // Chave do número de série (opcional)\r\n        \"SerialNum\": \"Número de Série\", // Número de série\r\n        \"ChaveSOver\": \"\", // Chave da versão do SO (opcional)\r\n        \"SOver\": \"Versão do SO\", // Versão do sistema operacional\r\n        \"ChaveTagSist\": \"\", // Chave da tag do sistema (opcional)\r\n        \"TagSist\": \"Tag do Sistema\", // Tag do sistema\r\n        \"ChaveBIOSver\": \"\", // Chave da versão da BIOS (opcional)\r\n        \"BIOSver\": \"Versão da BIOS\", // Versão da BIOS\r\n        \"ChaveDtLancamento\": \"\", // Chave da data de lançamento (opcional)\r\n        \"DtLancamento\": \"Data de Lançamento\", // Data de lançamento\r\n        \"ChaveBIOSfab\": \"\", // Chave do fabricante da BIOS (opcional)\r\n        \"BIOSfab\": \"Fabricante da BIOS\" // Fabricante da BIOS\r\n    },\r\n    \"TMOTHERBOAR\": [\r\n        {\r\n            \"ChaveCampo\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"Value1\": \"Nome Placa Mãe\", // Nome da placa mãe\r\n            \"Value2\": \"ID Placa Mãe\", // Identificador da placa mãe\r\n            \"Value3\": \"Fabricante\", // Fabricante da placa mãe\r\n            \"Value4\": \"Banda\", // Banda da placa mãe\r\n            \"Value5\": \"Clock Real\", // Clock real da placa mãe\r\n            \"Value6\": \"Clock Efetivo\" // Clock efetivo da placa mãe\r\n        }\r\n    ],\r\n    \"TPROCESSORI\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do processador (opcional)\r\n            \"Value1\": \"Nome\", // Nome do processador\r\n            \"Value2\": \"Fabricante\", // Fabricante do processador\r\n            \"Value3\": \"L2 Cache\", // Cache L2 do processador\r\n            \"Value4\": \"Ext Clock\", // Clock externo do processador\r\n            \"Value5\": \"Carga\", // Carga do processador\r\n            \"ExTPROCESSORI\": \"0\" // Indicador extra do processador\r\n        }\r\n    ],\r\n    \"TSYSTEMMEMO\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo da memória (opcional)\r\n            \"Value1\": \"Localização\", // Localização da memória\r\n            \"Value2\": \"Part Number\", // Número de peça da memória\r\n            \"Value3\": \"Tipo de Memória\", // Tipo de memória\r\n            \"Value4\": \"Capacidade\", // Capacidade da memória\r\n            \"Value5\": \"Serial Number\", // Número de série da memória\r\n            \"ExTSYSTEMMEMO\": \"0\" // Indicador extra da memória\r\n        }\r\n    ],\r\n    \"TINSTALLEDP\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do programa instalado (opcional)\r\n            \"Value1\": \"Nomes de Programas\", // Nome(s) dos programas instalados\r\n            \"ExTINSTALLEDP\": \"0\" // Indicador extra do programa instalado\r\n        }\r\n    ],\r\n    \"THARDDRIVEI\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do disco rígido (opcional)\r\n            \"Value1\": \"Nome da Unidade\", // Nome da unidade de disco\r\n            \"Value2\": \"Capacidade\", // Capacidade do disco\r\n            \"Value3\": \"Partições\", // Partições do disco\r\n            \"Value4\": \"Status\", // Status do disco\r\n            \"ExTHARDDRIVEI\": \"0\" // Indicador extra do disco rígido\r\n        }\r\n    ],\r\n    \"TMOUSEINFOR\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do mouse (opcional)\r\n            \"Value1\": \"Nome\", // Nome do mouse\r\n            \"Value2\": \"Número de Botões\", // Número de botões do mouse\r\n            \"Value3\": \"Tipo apontador\", // Tipo de apontador\r\n            \"ExTMOUSEINFOR\": \"0\" // Indicador extra do mouse\r\n        },\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do mouse (opcional)\r\n            \"Value1\": \"\", // Nome do mouse (vazio)\r\n            \"Value2\": \"\", // Número de botões do mouse (vazio)\r\n            \"Value3\": \"\", // Tipo de apontador (vazio)\r\n            \"ExTMOUSEINFOR\": \"1\" // Indicador extra do mouse\r\n        }\r\n    ],\r\n    \"TNETWORKADA\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do adaptador de rede (opcional)\r\n            \"Value1\": \"Nome\", // Nome do adaptador de rede\r\n            \"Value2\": \"Endereço MAC\", // Endereço MAC do adaptador\r\n            \"Value3\": \"Servidor DHCP\", // Servidor DHCP\r\n            \"Value4\": \"Endereço IP\", // Endereço IP do adaptador\r\n            \"Value5\": \"Servidor DNS\", // Servidor DNS\r\n            \"Value6\": \"Sub-rede\", // Sub-rede\r\n            \"Value7\": \"Gateway\", // Gateway\r\n            \"ExTNETWORKADA\": \"0\" // Indicador extra do adaptador de rede\r\n        }\r\n    ],\r\n    \"TSOUNDADAPT\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do adaptador de som (opcional)\r\n            \"Value1\": \"Nome do Dispositivo\", // Nome do dispositivo de som\r\n            \"ExTSOUNDADAPT\": \"0\" // Indicador extra do adaptador de som\r\n        }\r\n    ],\r\n    \"TDISPLAYADA\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do adaptador de vídeo (opcional)\r\n            \"Value1\": \"Nome\", // Nome do adaptador de vídeo\r\n            \"Value2\": \"Vídeo RAM\", // Quantidade de memória de vídeo\r\n            \"Value3\": \"Profundidade de Cor\", // Profundidade de cor\r\n            \"Value4\": \"Resolução\", // Resolução da tela\r\n            \"ExTDISPLAYADA\": \"0\" // Indicador extra do adaptador de vídeo\r\n        }\r\n    ],\r\n    \"TFIREWALLIN\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do firewall (opcional)\r\n            \"Value1\": \"Distribuidor\", // Distribuidor do firewall\r\n            \"Value2\": \"Produto\", // Produto do firewall\r\n            \"ExTFIREWALLIN\": \"0\" // Indicador extra do firewall\r\n        }\r\n    ],\r\n    \"TANTIVIRUSI\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do antivírus (opcional)\r\n            \"Value1\": \"Distribuidor\", // Distribuidor do antivírus\r\n            \"Value2\": \"Produto\", // Produto do antivírus\r\n            \"ExTANTIVIRUSI\": \"0\" // Indicador extra do antivírus\r\n        }\r\n    ],\r\n    \"TSOFTWARESL\": [\r\n        {\r\n            \"Chave\": \"\", // Preencha com a Chave para editar, deixe vazio para novo\r\n            \"ChaveCampo\": \"\", // Chave do campo do software licenciado (opcional)\r\n            \"Value1\": \"Programa\", // Nome do programa licenciado\r\n            \"Value2\": \"ID\", // ID do programa licenciado\r\n            \"Value3\": \"Chaves\", // Chaves de licença do programa\r\n            \"ExTSOFTWARESL\": \"0\" // Indicador extra do software licenciado\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Inventario Manual

- **Chave:** 124
- **Método:** `PUT`
- **Ação:** `/InventarioManual`

**Request:**
```json
{
  "Chave": 124,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 124,
    "Ordem": 2206,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/InventarioManual",
    "Titulo": "Ativar/Desativar Inventario Manual",
    "Grupo": "Inventario Automático",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do inventario manual\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um inventario manual",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Inventario Manual

- **Chave:** 125
- **Método:** `DELETE`
- **Ação:** `/InventarioManual`

**Request:**
```json
{
  "Chave": 125,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 125,
    "Ordem": 2207,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/InventarioManual",
    "Titulo": "Deletar Inventario Manual",
    "Grupo": "Inventario Automático",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do inventario manual\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um inventario manual",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Jornada de Trabalho

### Lista de Jornada de Trabalho

- **Chave:** 170
- **Método:** `POST`
- **Ação:** `/SemanaHoras/lista`

**Request:**
```json
{
  "Chave": 170,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 170,
    "Ordem": 3200,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SemanaHoras/lista",
    "Titulo": "Lista de Jornada de Trabalho",
    "Grupo": "Jornada de Trabalho",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"\",\r\n      \"Nome\": \"\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados da Jornada de Trabalho

- **Chave:** 171
- **Método:** `POST`
- **Ação:** `/SemanaHoras`

**Request:**
```json
{
  "Chave": 171,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 171,
    "Ordem": 3201,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SemanaHoras",
    "Titulo": "Dados da Jornada de Trabalho",
    "Grupo": "Jornada de Trabalho",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n    \"TSemanaHoras\": {\r\n        \"Semana1hora1\": \"[{ \\\"00:00\\\" : \\\"00:00\\\" }]\",\r\n        \"Semana1hora2\": \"[{ \\\"00:30\\\" : \\\"00:30\\\" }]\",\r\n        \"Semana2hora1\": \"[{ \\\"00:00\\\" : \\\"00:00\\\" }]\",\r\n        \"Semana2hora2\": \"[{ \\\"00:30\\\" : \\\"00:30\\\" }]\",\r\n        \"Semana3hora1\": \"[{ \\\"00:00\\\" : \\\"00:00\\\" }]\",\r\n        \"Semana3hora2\": \"[{ \\\"00:30\\\" : \\\"00:30\\\" }]\",\r\n        \"Semana4hora1\": \"[{ \\\"00:00\\\" : \\\"00:00\\\" }]\",\r\n        \"Semana4hora2\": \"[{ \\\"00:30\\\" : \\\"00:30\\\" }]\",\r\n        \"Semana5hora1\": \"[{ \\\"00:00\\\" : \\\"00:00\\\" }]\",\r\n        \"Semana5hora2\": \"[{ \\\"00:30\\\" : \\\"00:30\\\" }]\",\r\n        \"Semana6hora1\": \"[{ \\\"00:00\\\" : \\\"00:00\\\" }]\",\r\n        \"Semana6hora2\": \"[{ \\\"00:30\\\" : \\\"00:30\\\" }]\",\r\n        \"Semana7hora1\": \"[{ \\\"00:00\\\" : \\\"00:00\\\" }]\",\r\n        \"Semana7hora2\": \"[{ \\\"00:30\\\" : \\\"00:30\\\" }]\",\r\n        \"Chave\": 4,\r\n        \"Nome\": \"Jornada Simples\",\r\n        \"Ininterrupta\": \"\",\r\n        \"Semana1ativo\": \"on\",\r\n        \"Semana2ativo\": \"on\",\r\n        \"Semana3ativo\": \"on\",\r\n        \"Semana4ativo\": \"on\",\r\n        \"Semana5ativo\": \"on\",\r\n        \"Semana6ativo\": \"on\",\r\n        \"Semana7ativo\": \"on\",\r\n        \"Repouso1Hora1\": \"00:00\",\r\n        \"Repouso1Hora2\": \"00:00\",\r\n        \"Repouso2Hora1\": \"00:00\",\r\n        \"Repouso2Hora2\": \"00:00\",\r\n        \"Repouso3Hora1\": \"00:00\",\r\n        \"Repouso3Hora2\": \"00:00\",\r\n        \"Repouso4Hora1\": \"00:00\",\r\n        \"Repouso4Hora2\": \"00:00\",\r\n        \"Repouso5Hora1\": \"00:00\",\r\n        \"Repouso5Hora2\": \"00:00\",\r\n        \"Repouso6Hora1\": \"00:00\",\r\n        \"Repouso6Hora2\": \"00:00\",\r\n        \"Repouso7Hora1\": \"00:00\",\r\n        \"Repouso7Hora2\": \"00:00\"\r\n    }\r\n}"
  }
}
```

---

### Salvar Jornada de Trabalho (Simples)

- **Chave:** 850
- **Método:** `PUT`
- **Ação:** `/SemanaHoras`

**Request:**
```json
{
  "Chave": 850,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 850,
    "Ordem": 3202,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SemanaHoras",
    "Titulo": "Salvar Jornada de Trabalho (Simples)",
    "Grupo": "Jornada de Trabalho",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TSemanaHoras\": {\r\n        \"Chave\": \"\", // Chave da jornada de trabalho (vazio para novo, valor para edição)\r\n        \"Nome\": \"Beta\" // Nome da jornada de trabalho\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Jornada de Trabalho (Completa)

- **Chave:** 849
- **Método:** `PUT`
- **Ação:** `/SemanaHoras`

**Request:**
```json
{
  "Chave": 849,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 849,
    "Ordem": 3203,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SemanaHoras",
    "Titulo": "Salvar Jornada de Trabalho (Completa)",
    "Grupo": "Jornada de Trabalho",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TSemanaHoras\": {\r\n        \"Chave\": \"\", // Chave da jornada de trabalho (vazio para novo, valor para edição)\r\n        \"Nome\": \"Beta\", // Nome da jornada de trabalho\r\n        \"Ininterrupta\": \"on\", // Indica se a jornada é ininterrupta ('on' ou 'off')\r\n        \"Semana1hora1\": \"00:00\", // Horário de início do expediente (Semana0= Domingo, Semana6 = Sábado)\r\n        \"Semana1hora2\": \"00:45\", // Horário de término do expediente (Semana0= Domingo, Semana6 = Sábado)\r\n        \"Repouso1Hora1\": \"00:05\", // Horário de início do repouso\r\n        \"Repouso1Hora2\": \"00:13\", // Horário de término do repouso\r\n        \"Semana1ativo\": \"on\" // Indica se a jornada está ativa ('on' ou 'off') (Semana0= Domingo, Semana6 = Sábado)\r\n    },\r\n    \"TFeriados\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do feriado (vazio para novo, valor para edição)\r\n            \"Codferiado\": \"11\", // Código do feriado (referência ao feriado cadastrado)\r\n            \"Hora1\": \"00:00\", // Horário de início do feriado\r\n            \"Hora2\": \"00:00\", // Horário de término do feriado\r\n            \"Trabalho\": \"S\", // Indica se o trabalho é permitido no feriado ('S' ou 'N')\r\n            \"Repouso1\": \"11:06\", // Horário de início do repouso no feriado\r\n            \"Repouso2\": \"13:06\" // Horário de término do repouso no feriado\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Jornada de Trabalho

- **Chave:** 173
- **Método:** `PUT`
- **Ação:** `/SemanaHoras`

**Request:**
```json
{
  "Chave": 173,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 173,
    "Ordem": 3204,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SemanaHoras",
    "Titulo": "Ativar/Desativar Jornada de Trabalho",
    "Grupo": "Jornada de Trabalho",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave da semana horas\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de uma semana horas",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Jornada de Trabalho

- **Chave:** 174
- **Método:** `DELETE`
- **Ação:** `/SemanaHoras`

**Request:**
```json
{
  "Chave": 174,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 174,
    "Ordem": 3205,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/SemanaHoras",
    "Titulo": "Deletar Jornada de Trabalho",
    "Grupo": "Jornada de Trabalho",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave da semana horas\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de uma semana horas",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Labels Base de Conhecimento

### Lista Labels Base de Conhecimento

- **Chave:** 853
- **Método:** `POST`
- **Ação:** `/BaseConhecimentoLabels/lista`

**Request:**
```json
{
  "Chave": 853,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 853,
    "Ordem": 8100,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimentoLabels/lista",
    "Titulo": "Lista Labels Base de Conhecimento",
    "Grupo": "Labels Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n            \"Pesquisa\": \" \", // Parâmetro de pesquisa (opcional)\r\n            \"Ativo\": \"1\" // Filtra apenas os ativos\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 22954,\r\n            \"Nome\": \"Beta\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de Labels Base de Conhecimento

- **Chave:** 852
- **Método:** `POST`
- **Ação:** `/BaseConhecimentoLabels`

**Request:**
```json
{
  "Chave": 852,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 852,
    "Ordem": 8101,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimentoLabels",
    "Titulo": "Dados de Labels Base de Conhecimento",
    "Grupo": "Labels Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave do label a ser consultado\r\n}",
    "Response": "{\r\n    \"TBaseConhecimentoLabels\": {\r\n        \"Chave\": 22954,\r\n        \"Sequencia\": \"000003\",\r\n        \"Nome\": \"Beta\"\r\n    }\r\n}"
  }
}
```

---

### Salvar Labels Base de Conhecimento (Completa)

- **Chave:** 855
- **Método:** `PUT`
- **Ação:** `/BaseConhecimentoLabels`

**Request:**
```json
{
  "Chave": 855,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 855,
    "Ordem": 8102,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimentoLabels",
    "Titulo": "Salvar Labels Base de Conhecimento (Completa)",
    "Grupo": "Labels Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TBaseConhecimentoLabels\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Nome\": \"Beta\" // Nome do label\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Labels Base de Conhecimento

- **Chave:** 854
- **Método:** `PUT`
- **Ação:** `/BaseConhecimentoLabels`

**Request:**
```json
{
  "Chave": 854,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 854,
    "Ordem": 8103,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimentoLabels",
    "Titulo": "Ativar/Desativar Labels Base de Conhecimento",
    "Grupo": "Labels Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \", // Chave do label a ser ativado/desativado\r\n    \"Ativo\": \"S\" // Define se está ativo (S) ou inativo (N)\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Labels Base de Conhecimento

- **Chave:** 851
- **Método:** `DELETE`
- **Ação:** `/BaseConhecimentoLabels`

**Request:**
```json
{
  "Chave": 851,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 851,
    "Ordem": 8104,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/BaseConhecimentoLabels",
    "Titulo": "Deletar Labels Base de Conhecimento",
    "Grupo": "Labels Base de Conhecimento",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave do label a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Labels de Contratos

### Lista de  Labels de Contratos

- **Chave:** 858
- **Método:** `POST`
- **Ação:** `/ContratosLabels/lista`

**Request:**
```json
{
  "Chave": 858,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 858,
    "Ordem": 8000,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ContratosLabels/lista",
    "Titulo": "Lista de  Labels de Contratos",
    "Grupo": "Labels de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \"\", // Termo de pesquisa (opcional)\r\n    \"Ativo\": \"1\" // Filtrar apenas Labels ativos (1 = sim, 0 = não)\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000003\",\r\n            \"Nome\": \"Omega\"\r\n        },\r\n        {\r\n            \"Chave\": \"000002\",\r\n            \"Nome\": \"Zeta\"\r\n        }\r\n    ],\r\n    \"total\": \"2\"\r\n}"
  }
}
```

---

### Dados de  Labels de Contratos

- **Chave:** 857
- **Método:** `POST`
- **Ação:** `/ContratosLabels`

**Request:**
```json
{
  "Chave": 857,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 857,
    "Ordem": 8001,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ContratosLabels",
    "Titulo": "Dados de  Labels de Contratos",
    "Grupo": "Labels de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave do Label a ser consultado\r\n}",
    "Response": "{\r\n    \"TContratosLabels\": {\r\n        \"Chave\": \"000003\",\r\n        \"Nome\": \"Zeta\"\r\n    }\r\n}"
  }
}
```

---

### Salvar Labels de Contratos (Completa)

- **Chave:** 860
- **Método:** `PUT`
- **Ação:** `/ContratosLabels`

**Request:**
```json
{
  "Chave": 860,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 860,
    "Ordem": 8002,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ContratosLabels",
    "Titulo": "Salvar Labels de Contratos (Completa)",
    "Grupo": "Labels de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TContratosLabels\": {\r\n        \"Chave\": \"\", // Se vazio cria Registro\r\n        \"Nome\": \"Alpha\" // Nome do Label\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Labels de Contratos

- **Chave:** 859
- **Método:** `PUT`
- **Ação:** `/ContratosLabels`

**Request:**
```json
{
  "Chave": 859,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 859,
    "Ordem": 8003,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ContratosLabels",
    "Titulo": "Ativar/Desativar Labels de Contratos",
    "Grupo": "Labels de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Chave do Label a ser ativado/desativado\r\n    \"Ativo\": \"S\" // Ativo (S = Sim, N = Não)\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Labels de Contratos

- **Chave:** 856
- **Método:** `DELETE`
- **Ação:** `/ContratosLabels`

**Request:**
```json
{
  "Chave": 856,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 856,
    "Ordem": 8005,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/ContratosLabels",
    "Titulo": "Deletar Labels de Contratos",
    "Grupo": "Labels de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave do Label a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Liberação de Acesso por IP

### Lista de Liberação de Acesso por IP

- **Chave:** 297
- **Método:** `POST`
- **Ação:** `/IpInterno/lista`

**Request:**
```json
{
  "Chave": 297,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 297,
    "Ordem": 5800,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/IpInterno/lista",
    "Titulo": "Lista de Liberação de Acesso por IP",
    "Grupo": "Liberação de Acesso por IP",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Liberação de Acesso por IP

- **Chave:** 298
- **Método:** `POST`
- **Ação:** `/IpInterno`

**Request:**
```json
{
  "Chave": 298,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 298,
    "Ordem": 5801,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/IpInterno",
    "Titulo": "Dados de uma Liberação de Acesso por IP",
    "Grupo": "Liberação de Acesso por IP",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TIpInterno\": {    \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Liberação de Acesso por IP (Simples)

- **Chave:** 299
- **Método:** `PUT`
- **Ação:** `/IpInterno`

**Request:**
```json
{
  "Chave": 299,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 299,
    "Ordem": 5802,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/IpInterno",
    "Titulo": "Salvar Liberação de Acesso por IP (Simples)",
    "Grupo": "Liberação de Acesso por IP",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TIpInterno\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Liberação de Acesso por IP (Completa)

- **Chave:** 861
- **Método:** `PUT`
- **Ação:** `/IpInterno`

**Request:**
```json
{
  "Chave": 861,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 861,
    "Ordem": 5803,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/IpInterno",
    "Titulo": "Salvar Liberação de Acesso por IP (Completa)",
    "Grupo": "Liberação de Acesso por IP",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TIpInterno\": {\r\n        \"Chave\": \" \", // Chave única da liberação de acesso por IP (vazio para novo, valor para edição)\r\n        \"Nome\": \"Omega\", // Nome da liberação de acesso\r\n        \"IP\": \"123.123.123.12\" // Endereço do IP liberado\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Liberação de Acesso por IP

- **Chave:** 300
- **Método:** `PUT`
- **Ação:** `/IpInterno`

**Request:**
```json
{
  "Chave": 300,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 300,
    "Ordem": 5804,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/IpInterno",
    "Titulo": "Ativar/Desativar Liberação de Acesso por IP",
    "Grupo": "Liberação de Acesso por IP",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave da Liberação de Acesso por IP\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de uma Liberação de Acesso por IP",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Liberação de Acesso por IP

- **Chave:** 301
- **Método:** `DELETE`
- **Ação:** `/IpInterno`

**Request:**
```json
{
  "Chave": 301,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 301,
    "Ordem": 5805,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/IpInterno",
    "Titulo": "Deletar Liberação de Acesso por IP",
    "Grupo": "Liberação de Acesso por IP",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave da Liberação de Acesso por IP\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de uma Liberação de Acesso por IP",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Lista de Spam

### Lista Lista de Spam

- **Chave:** 864
- **Método:** `POST`
- **Ação:** `/BlackList/lista`

**Request:**
```json
{
  "Chave": 864,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 864,
    "Ordem": 8200,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/BlackList/lista",
    "Titulo": "Lista Lista de Spam",
    "Grupo": "Lista de Spam",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \" \", // Parâmetro de pesquisa (opcional)\r\n    \"Ativo\": \"1\" // Filtra apenas os ativos\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Data\": \"2025-05-27 09:41:00\",\r\n            \"EmailDominio\": \"123.123.123.12\",\r\n            \"Tipo\": 1,\r\n            \"Chave\": 1006365\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de Lista de Spam

- **Chave:** 863
- **Método:** `POST`
- **Ação:** `/BlackList`

**Request:**
```json
{
  "Chave": 863,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 863,
    "Ordem": 8201,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/BlackList",
    "Titulo": "Dados de Lista de Spam",
    "Grupo": "Lista de Spam",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave da lista de spam para obter detalhes\r\n}",
    "Response": "{\r\n    \"TBlackList\": {\r\n        \"Chave\": 958880,\r\n        \"Data\": \"2025-03-20 11:14\",\r\n        \"EmailDominio\": \"Carlos.Souza@demo.io\",\r\n        \"Tipo\": 1\r\n    }\r\n}"
  }
}
```

---

### Salvar Lista de Spam (Completa)

- **Chave:** 866
- **Método:** `PUT`
- **Ação:** `/BlackList`

**Request:**
```json
{
  "Chave": 866,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 866,
    "Ordem": 8202,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/BlackList",
    "Titulo": "Salvar Lista de Spam (Completa)",
    "Grupo": "Lista de Spam",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TBlackList\": {\r\n        \"Chave\": \" \",\r\n        \"EmailDominio\": \"123.456.789.10\",\r\n        \"Tipo\": \"1\" // 1 - Abertura, 2 - Interação, 3 - Resposta Automática quando Chamado não existe ou já foi Finalizado, 4 - Resposta Automática quando o Solicitante não está Cadastrado, 5 - Bloqueio de Acesso por IP - Sistema\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Lista de Spam

- **Chave:** 865
- **Método:** `PUT`
- **Ação:** `/BlackList`

**Request:**
```json
{
  "Chave": 865,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 865,
    "Ordem": 8203,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/BlackList",
    "Titulo": "Ativar/Desativar Lista de Spam",
    "Grupo": "Lista de Spam",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \", // Chave da lista de spam a ser ativada/desativada\r\n    \"Ativo\": \"S\" // Define se está ativo (S) ou inativo (N)\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Lista de Spam

- **Chave:** 862
- **Método:** `DELETE`
- **Ação:** `/BlackList`

**Request:**
```json
{
  "Chave": 862,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 862,
    "Ordem": 8204,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/BlackList",
    "Titulo": "Deletar Lista de Spam",
    "Grupo": "Lista de Spam",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave da lista de spam a ser deletada\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Locais

### Lista de Locais

- **Chave:** 206
- **Método:** `POST`
- **Ação:** `/Locais/lista`

**Request:**
```json
{
  "Chave": 206,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 206,
    "Ordem": 3900,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Locais/lista",
    "Titulo": "Lista de Locais",
    "Grupo": "Locais",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Local

- **Chave:** 207
- **Método:** `POST`
- **Ação:** `/Locais`

**Request:**
```json
{
  "Chave": 207,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 207,
    "Ordem": 3901,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Locais",
    "Titulo": "Dados de um Local",
    "Grupo": "Locais",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TLocal\": {    \r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Local (Simples)

- **Chave:** 208
- **Método:** `PUT`
- **Ação:** `/Locais`

**Request:**
```json
{
  "Chave": 208,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 208,
    "Ordem": 3902,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Locais",
    "Titulo": "Salvar Local (Simples)",
    "Grupo": "Locais",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TLocal\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Local

- **Chave:** 209
- **Método:** `PUT`
- **Ação:** `/Locais`

**Request:**
```json
{
  "Chave": 209,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 209,
    "Ordem": 3903,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Locais",
    "Titulo": "Ativar/Desativar Local",
    "Grupo": "Locais",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do local\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um local",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Local

- **Chave:** 210
- **Método:** `DELETE`
- **Ação:** `/Locais`

**Request:**
```json
{
  "Chave": 210,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 210,
    "Ordem": 3904,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Locais",
    "Titulo": "Deletar Local",
    "Grupo": "Locais",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do local\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um local",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Modelo de Contratos

### Lista de Modelo de Contratos

- **Chave:** 221
- **Método:** `POST`
- **Ação:** `/ModeloContratos/lista`

**Request:**
```json
{
  "Chave": 221,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 221,
    "Ordem": 4200,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloContratos/lista",
    "Titulo": "Lista de Modelo de Contratos",
    "Grupo": "Modelo de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de Modelo de Contrato

- **Chave:** 222
- **Método:** `POST`
- **Ação:** `/ModeloContratos`

**Request:**
```json
{
  "Chave": 222,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 222,
    "Ordem": 4201,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloContratos",
    "Titulo": "Dados de Modelo de Contrato",
    "Grupo": "Modelo de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TModeloContrato\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Modelo de Contrato (Completa)

- **Chave:** 867
- **Método:** `PUT`
- **Ação:** `/ModeloContratos`

**Request:**
```json
{
  "Chave": 867,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 867,
    "Ordem": 4202,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloContratos",
    "Titulo": "Salvar Modelo de Contrato (Completa)",
    "Grupo": "Modelo de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TModeloContratos\": {\r\n        \"Chave\": \"\", // Se vazio cria Registro\r\n        \"Nome\": \"Delta\", // Nome do Modelo de Contrato\r\n        \"Custo\": \"1.11\", // Custo do Modelo de Contrato\r\n        \"EnviaAlerta\": \"1\", // Envia alerta (1 = sim, 0 = não)\r\n        \"Especial\": \"Termos Especiais\", // Descrição de termos especiais\r\n        \"Descricao\": \"Zeta\", // Descrição do Modelo de Contrato\r\n        \"AvisarIntervalo\": \"off\" // Enviar Alerta a cada 24 Horas\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Modelo de Contrato (Simples)

- **Chave:** 868
- **Método:** `PUT`
- **Ação:** `/ModeloContratos`

**Request:**
```json
{
  "Chave": 868,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 868,
    "Ordem": 4203,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloContratos",
    "Titulo": "Salvar Modelo de Contrato (Simples)",
    "Grupo": "Modelo de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TModeloContratos\": {\r\n        \"Chave\": \"\", // Se vazio cria Registro\r\n        \"Nome\": \"Alpha\" // Nome do Modelo de Contrato\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Modelo de Contrato

- **Chave:** 224
- **Método:** `PUT`
- **Ação:** `/ModeloContratos`

**Request:**
```json
{
  "Chave": 224,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 224,
    "Ordem": 4204,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloContratos",
    "Titulo": "Ativar/Desativar Modelo de Contrato",
    "Grupo": "Modelo de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do modelo de contrato\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um modelo de contrato",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Modelo de Contrato

- **Chave:** 225
- **Método:** `DELETE`
- **Ação:** `/ModeloContratos`

**Request:**
```json
{
  "Chave": 225,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 225,
    "Ordem": 4205,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloContratos",
    "Titulo": "Deletar Modelo de Contrato",
    "Grupo": "Modelo de Contratos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do modelo de contrato\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um modelo de contrato",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Modelo de ICs

### Lista de Modelo de ICs

- **Chave:** 151
- **Método:** `POST`
- **Ação:** `/ModeloICs/lista`

**Request:**
```json
{
  "Chave": 151,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 151,
    "Ordem": 2800,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloICs/lista",
    "Titulo": "Lista de Modelo de ICs",
    "Grupo": "Modelo de ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"S\", //S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"SubAtivo\",\r\n      \"Direcao\": \"true\" //true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"DESKTOP PADRÃO\",\r\n      \"SerialNum\":\"ABC123\",\r\n      \"Patrimonio\":\"456XYZ\",\r\n      \"CodTipo\":\"HARDWARE - DESKTOP\",\r\n      \"Custo\":\"300000\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Modelo de IC

- **Chave:** 152
- **Método:** `POST`
- **Ação:** `/ModeloICs`

**Request:**
```json
{
  "Chave": 152,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 152,
    "Ordem": 2801,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloICs",
    "Titulo": "Dados de um Modelo de IC",
    "Grupo": "Modelo de ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n\t\"TModeloIC\": \r\n\t{\r\n\t\t\"Chave\": 000001,    \r\n\t\t\"Nome\": \"DESKTOP PADRÃO\",\r\n\t\t\"Custo\":\"300000\",\r\n\t\t\"Patrimonio\":\"456XYZ\",\r\n\t\t\"SerialNum\":\"ABC123\",\r\n\t\t\"CodTipo\":{ \\\"000002\\\" : \\\"HARDWARE - DESKTOP\\\" }],\r\n\t},\r\n\t\r\n\t\"TAtributos\":\r\n\t[\r\n\t\t{\r\n\t\t\t\"Nome\":\"Atributo 1\",\r\n\t\t\t\"Valor\":\"Valor 1\"\r\n\t\t},\r\n\t\t\r\n\t\t{\r\n\t\t\t\"Nome\":\"Atributo 2\",\r\n\t\t\t\"Valor\":\"Valor 2\"\r\n\t\t}\r\n\t]\r\n}"
  }
}
```

---

### Salvar Modelo de ICs (Simples)

- **Chave:** 870
- **Método:** `PUT`
- **Ação:** `/ModeloICs`

**Request:**
```json
{
  "Chave": 870,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 870,
    "Ordem": 2802,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloICs",
    "Titulo": "Salvar Modelo de ICs (Simples)",
    "Grupo": "Modelo de ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TModeloIC\": {\r\n        \"Chave\": \" \", // Chave única do modelo de IC (vazio para novo, valor para edição)\r\n        \"Custo\": \"00\", // Custo do modelo de IC\r\n        \"Nome\": \"Alpha\" // Nome do modelo de IC\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Modelo de ICs (Completa)

- **Chave:** 869
- **Método:** `PUT`
- **Ação:** `/ModeloICs`

**Request:**
```json
{
  "Chave": 869,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 869,
    "Ordem": 2803,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloICs",
    "Titulo": "Salvar Modelo de ICs (Completa)",
    "Grupo": "Modelo de ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TModeloIC\": {\r\n        \"Chave\": \" \", // Chave única do modelo de IC (vazio para novo, valor para edição)\r\n        \"SerialNum\": \"123\", // Número de série do modelo de IC\r\n        \"Patrimonio\": \"Patrimônio\", // Patrimônio do modelo de IC\r\n        \"Custo\": \"11.11\", // Custo do modelo de IC\r\n        \"Nome\": \"Alpha\", // Nome do modelo de IC\r\n        \"CodTipo\": \"000044\" // Código do tipo do modelo de IC\r\n    },\r\n    \"TAtributos\": [\r\n        {\r\n            \"Chave\": \" \", // Chave única do atributo (vazio para novo)\r\n            \"Nome\": \"Gamma\", // Nome do atributo\r\n            \"Valor\": \"1\" // Valor do atributo\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Modelo de IC

- **Chave:** 154
- **Método:** `PUT`
- **Ação:** `/ModeloICs`

**Request:**
```json
{
  "Chave": 154,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 154,
    "Ordem": 2804,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloICs",
    "Titulo": "Ativar/Desativar Modelo de IC",
    "Grupo": "Modelo de ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do modeloic\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um modeloic",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Modelo de IC

- **Chave:** 155
- **Método:** `DELETE`
- **Ação:** `/ModeloICs`

**Request:**
```json
{
  "Chave": 155,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 155,
    "Ordem": 2805,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/ModeloICs",
    "Titulo": "Deletar Modelo de IC",
    "Grupo": "Modelo de ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do modeloic\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um modeloic",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Notas

### Lista Notas

- **Chave:** 873
- **Método:** `POST`
- **Ação:** `/Tarefas/listaNotas`

**Request:**
```json
{
  "Chave": 873,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 873,
    "Ordem": 8400,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Tarefas/listaNotas",
    "Titulo": "Lista Notas",
    "Grupo": "Notas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Codigo\": \"\", // Parâmetro de pesquisa\r\n    \"Tatual\": \"1\" // Filtra apenas os ativos\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"CodNota\": 15254,\r\n            \"NotaDescricao\": \" \",\r\n            \"NotaCodResp\": \"4\",\r\n            \"TotalGasto\": \"\",\r\n            \"NotaCriado\": \"30-12-2024 11:13:46\",\r\n            \"OperadorResp\": \"Patrícia Souza\",\r\n            \"MinhaNota\": \"S\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Salvar Notas (Simples)

- **Chave:** 876
- **Método:** `PUT`
- **Ação:** `/TarefasNotas`

**Request:**
```json
{
  "Chave": 876,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 876,
    "Ordem": 8402,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TarefasNotas",
    "Titulo": "Salvar Notas (Simples)",
    "Grupo": "Notas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTarefasNotas\": [\r\n        {\r\n            \"Chave\": \"\", // Chave única da nota (vazio para nova, valor para edição)\r\n            \"Titulo\": \"\", // Título da Tarefa\r\n            \"Descricao\": \"Kappa\", // Descrição da nota\r\n            \"Codigo\": \"437\" // Código da Tarefa associada\r\n        }\r\n    ],\r\n   \"CodProjeto\": \"31\" // Código do Projeto associado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Notas (Completa)

- **Chave:** 875
- **Método:** `PUT`
- **Ação:** `/TarefasNotas`

**Request:**
```json
{
  "Chave": 875,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 875,
    "Ordem": 8403,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TarefasNotas",
    "Titulo": "Salvar Notas (Completa)",
    "Grupo": "Notas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTarefasNotas\": [\r\n        {\r\n            \"Chave\": \"\", // Chave única da nota (vazio para nova, valor para edição)\r\n            \"Titulo\": \"\", // Título da Tarefa\r\n            \"Descricao\": \"Omega\", // Descrição da nota\r\n            \"Codigo\": \"437\" // Código da Tarefa associada\r\n        }\r\n    ],\r\n    \"RefOperadores\": \"\", // Referência de operadores (opcional)\r\n    \"TituloTarefa\": \"Projeto\", // Título da tarefa associada\r\n    \"DataInicio\": \"\", // Data de início (formato: dd-mm-aaaa)\r\n    \"HoraInicio\": \"\", // Hora de início (formato: hh:mm)\r\n    \"DataFim\": \"\", // Data de fim (formato: dd-mm-aaaa)\r\n    \"HoraFim\": \"\", // Hora de fim (formato: hh:mm)\r\n    \"CodStatus\": \"25\", // Código do status do projeto\r\n    \"CodProjeto\": \"6\", // Código do projeto ao qual a nota está vinculada\r\n    \"NomeProjeto\": \"Projeto QA\" // Nome do projeto associado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Notas

- **Chave:** 871
- **Método:** `DELETE`
- **Ação:** `/TarefasNotas`

**Request:**
```json
{
  "Chave": 871,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 871,
    "Ordem": 8405,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/TarefasNotas",
    "Titulo": "Deletar Notas",
    "Grupo": "Notas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única da nota a ser deletada\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Notificações

### Lista de Notificações

- **Chave:** 13
- **Método:** `POST`
- **Ação:** `/Notificacoes/lista`

**Request:**
```json
{
  "Chave": 13,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 13,
    "Ordem": 100,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Notificacoes/lista",
    "Titulo": "Lista de Notificações",
    "Grupo": "Notificações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Pesquisa por Assunto da notificação  \r\n  \"Ativo\": \"\", \t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Colunas\":\t//Colunas a serem exibidas, Caso não seja enviado trará todas\r\n  {\r\n\t\"Chave\":\"on\",\t//Chave da Notificação\r\n\t\"Assunto\":\"on\",\t//Assunto da Notificação (Título)\r\n\t\"Conteudo\":\"on\",\t//Conteúdo da Notificação\r\n\t\"DataInicial\":\"on\",\t//Data Inicial da Notificação\r\n\t\"DataFinal\":\"on\",\t//Data Final da Notificação\r\n\t\"VisivelTodosOperadores\":\"on\",\t//Opção \"Visível para todos os operadores\" Ativa ou Inativa \r\n\t\"VisivelTodosUsuarios\":\"on\",\t//Opção \"Visível para todos os solicitantes\" Ativa ou Inativa\r\n\t\"RespCreate\":\"on\"\t//Operador responsável pela criação\r\n  },\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n\t\"root\": [\r\n\t  {\r\n\t\t\"Chave\":\"000020\",\r\n\t\t\"Assunto\":\"AVISO IMPORTANTE\",\r\n\t\t\"Conteudo\":\"conteúdo da mensagem\",\r\n\t\t\"DataInicial\":\"2017-07-01 00:20\",\r\n\t\t\"DataFinal\":\"2017-07-20 02:40\",\r\n\t\t\"VisivelTodosOperadores\":\"S\",\r\n\t\t\"VisivelTodosUsuarios\":\"S\",\r\n\t\t\"RespCreate\":{\r\n\t\t\t\"id\":\"12\",\r\n\t\t\t\"text\":\"JOÃO AUGUSTO\"\r\n\t\t}\r\n\t  }\r\n\t],\r\n\t\"total\":\"1\"\r\n}"
  }
}
```

---

### Dados de um Notificação

- **Chave:** 14
- **Método:** `POST`
- **Ação:** `/Notificacoes`

**Request:**
```json
{
  "Chave": 14,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 14,
    "Ordem": 101,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Notificacoes",
    "Titulo": "Dados de um Notificação",
    "Grupo": "Notificações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TNotificacao\": {\r\n    \"Assunto\": \"AVISO IMPORTANTE\",\r\n    \"DataHoraInicial\": \"2017-07-01 00:20\",\r\n    \"DataHoraFinal\": \"2017-07-20 02:40\",\r\n    \"Conteudo\": \"conteúdo da mensagem\",\r\n    \"Chave\":\"000020\",\r\n    \"EnviarEmail\": \"S\",\r\n    \"VisivelTodosOperadores\":\"S\",\r\n    \"VisivelTodosUsuarios\":\"S\",\r\n    \"EnviarSMS\":\"\",\r\n    \"CodOperador\": \"[{ \\\"260\\\" : \\\"ANDRE AFONSO\\\" },{ \\\"252\\\" : \\\"JORGE SOUZA\\\" }]\",\r\n    \"CodGrupo\": \"[{ \\\"000058\\\" : \\\"NORMAL\\\" }]\",\r\n    \"CodGrupoEmpresa\": \"[{ \\\"000026\\\" : \\\"GRUPO TREINAMENTO\\\" }]\",\r\n    \"CodCliente\": \"[{ \\\"89\\\" : \\\"CONSULTORIA\\\" }]\",\r\n    \"CodUsuario\": \"[{ \\\"247\\\" : \\\"DESK MANAGER - Felipe Santos felipe.santos@dominio.com.br\\\" }]\",\r\n    \"CodDepartamento\": \"[{ \\\"000059\\\" : \\\"DESENVOLVIMENTO\\\" }]\",\r\n    \"CodLocal\": \"[{ \\\"000018\\\" : \\\"ESCRITÓRIO\\\" }]\",\r\n    \"Uf\": \"[{ \\\"SP\\\" : \\\"SP\\\" }]\",\r\n    \"DataInicial\": \"01-07-2017\",\r\n    \"DataFinal\": \"20-07-2017\",\r\n    \"HoraInicial\": \"00:20\",\r\n    \"HoraFinal\": \"02:40\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Notificacoes (Simples)

- **Chave:** 878
- **Método:** `PUT`
- **Ação:** `/Notificacoes`

**Request:**
```json
{
  "Chave": 878,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 878,
    "Ordem": 102,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Notificacoes",
    "Titulo": "Salvar Notificacoes (Simples)",
    "Grupo": "Notificações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TNotificacao\": {\r\n        \"Chave\": \" \", // Se vazio cria registro\r\n        \"Assunto\": \"Kappa\", // Título da notificação\r\n        \"DataInicial\": \"26-05-2025\", // Data de início da notificação\r\n        \"HoraInicial\": \"03:20\", // Hora de início da notificação\r\n        \"DataFinal\": \"27-05-2025\", // Data de término da notificação\r\n        \"HoraFinal\": \"02:40\", // Hora de término da notificação\r\n        \"Conteudo\": \"Conteudo\" // Texto ou descrição da notificação\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Notificacoes (Completa)

- **Chave:** 877
- **Método:** `PUT`
- **Ação:** `/Notificacoes`

**Request:**
```json
{
  "Chave": 877,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 877,
    "Ordem": 103,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Notificacoes",
    "Titulo": "Salvar Notificacoes (Completa)",
    "Grupo": "Notificações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TNotificacao\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Assunto\": \"Omega\", // Título da notificação\r\n        \"DataInicial\": \"27-05-2025\", // Data de início\r\n        \"HoraInicial\": \"00:40\", // Hora de início\r\n        \"EnviarEmail\": \"on\", // Indica se deve enviar e-mail (on/off)\r\n        \"DataFinal\": \"31-05-2025\", // Data de término\r\n        \"HoraFinal\": \"06:00\", // Hora de término\r\n        \"Conteudo\": \"Conteudo\", // Texto da notificação\r\n        \"VisivelTodosOperadores\": \"on\", // Visível a todos os operadores (on/off)\r\n        \"CodOperador\": [\r\n            \" \"\r\n        ], // Lista de operadores vinculados\r\n        \"CodGrupo\": [\r\n            \" \"\r\n        ], // Lista de grupos vinculados\r\n        \"CodGrupoEmpresa\": [\r\n            \"000004\"\r\n        ], // Código do grupo de empresa\r\n        \"CodCliente\": [\r\n            \"30\"\r\n        ], // Código do cliente\r\n        \"CodUsuario\": [\r\n            \"17\"\r\n        ], // Código do Solicitante\r\n        \"CodDepartamento\": [\r\n            \"000065\"\r\n        ], // Código do departamento\r\n        \"CodLocal\": [\r\n            \"000001\"\r\n        ], // Código do local\r\n        \"Uf\": [\r\n            \"CE\"\r\n        ], // Estado (UF)\r\n        \"ChangeLog\": \"off\", // Registro de alterações (on/off)\r\n        \"VisivelTodosUsuarios\": \"off\" // Visível a todos os Solicitante (on/off)\r\n    },\r\n    \"HasForn\": \"N\" // Indica se possui fornecedor vinculado (S/N)\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Notificações

- **Chave:** 16
- **Método:** `PUT`
- **Ação:** `/Notificacoes`

**Request:**
```json
{
  "Chave": 16,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 16,
    "Ordem": 104,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Notificacoes",
    "Titulo": "Ativar/Desativar Notificações",
    "Grupo": "Notificações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave da Notificação\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um notificacao",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Notificações

- **Chave:** 17
- **Método:** `DELETE`
- **Ação:** `/Notificacoes`

**Request:**
```json
{
  "Chave": 17,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 17,
    "Ordem": 105,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Notificacoes",
    "Titulo": "Deletar Notificações",
    "Grupo": "Notificações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave da Notificação \r\n}\r\n//Para mais de uma notificação envie as chaves separadas por vírgula",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Notificações Programadas

### Lista de Notificações Programadas

- **Chave:** 103
- **Método:** `POST`
- **Ação:** `/NotificacoesProgramadas/lista`

**Request:**
```json
{
  "Chave": 103,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 103,
    "Ordem": 1800,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/NotificacoesProgramadas/lista",
    "Titulo": "Lista de Notificações Programadas",
    "Grupo": "Notificações Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Notificacoes Programadas

- **Chave:** 104
- **Método:** `POST`
- **Ação:** `/NotificacoesProgramadas`

**Request:**
```json
{
  "Chave": 104,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 104,
    "Ordem": 1801,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/NotificacoesProgramadas",
    "Titulo": "Dados de uma Notificacoes Programadas",
    "Grupo": "Notificações Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TNotificacaoProgramada\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Notificacoes Programadas (Simples)

- **Chave:** 880
- **Método:** `PUT`
- **Ação:** `/NotificacoesProgramadas`

**Request:**
```json
{
  "Chave": 880,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 880,
    "Ordem": 1802,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/NotificacoesProgramadas",
    "Titulo": "Salvar Notificacoes Programadas (Simples)",
    "Grupo": "Notificações Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TNotificacaoProgramada\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Tipodata\": \"4\", // 2 = Dias da Semana, 3 = Dias do mês, 4 = Outros\r\n        \"HoraInicial\": \"03:00\", // Hora de início\r\n        \"HoraFinal\": \"22:40\", // Hora de término\r\n        \"Assunto\": \"Delta\", // Título\r\n        \"Conteudo\": \"Descrição\" // Texto da notificação\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Notificações Programadas

- **Chave:** 106
- **Método:** `PUT`
- **Ação:** `/NotificacoesProgramadas`

**Request:**
```json
{
  "Chave": 106,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 106,
    "Ordem": 1804,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/NotificacoesProgramadas",
    "Titulo": "Ativar/Desativar Notificações Programadas",
    "Grupo": "Notificações Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do notificacoes programadas\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um notificacoes programadas",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Notificacoes Programadas (Completa)

- **Chave:** 879
- **Método:** `PUT`
- **Ação:** `/NotificacoesProgramadas`

**Request:**
```json
{
  "Chave": 879,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 879,
    "Ordem": 1804,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/NotificacoesProgramadas",
    "Titulo": "Salvar Notificacoes Programadas (Completa)",
    "Grupo": "Notificações Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TNotificacaoProgramada\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Tipodata\": \"2\", // 2 = Dias da Semana, 3 = Dias do mês, 4 = Outros\r\n        \"HoraInicial\": \"00:40\", // Hora inicial\r\n        \"DataSemana0\": \"on\", // Segunda-feira ativa (Apenas se o Tipodata = 2)\r\n        \"DataSemana1\": \"on\", // Terça-feira ativa Apenas se o Tipodata = 2)\r\n        \"DataSemana2\": \"on\", // Quarta-feira ativa Apenas se o Tipodata = 2)\r\n        \"DataSemana3\": \"on\", // Quinta-feira ativa Apenas se o Tipodata = 2)\r\n        \"DataSemana4\": \"on\", // Sexta-feira ativa Apenas se o Tipodata = 2)\r\n        \"DataSemana5\": \"on\", // Sábado ativo Apenas se o Tipodata = 2)\r\n        \"DataSemana6\": \"on\", // Domingo ativo Apenas se o Tipodata = 2)\r\n        \"RepetirSemana\": \" \", // Indica repetição semanal, (Se o Tipodata = 2, os parametros serão: '0' = Quinzenal, '1' = Mensal, '2' = Trimestral, '3' = Semestral, '4' = Anual, '5' = Bimestral)\r\n        \"DataMes1\": \"on\", // Esse campo somente será utilizado se o Tipodata = 3, onde DataMes1 = 1 até DataMes31 = Dia 31, 'on' = Ativado 'off' = Desativado\r\n        \"RepetirOutro\": \"\", // Se o Tipodata = 4. os parametros serão:'0' = Bimestral, '1' = Trimestral, '2' = Semestral\r\n        \"DataOutro\": \"27-05\", // Se o Tipodata = 4, Coloque no formato Dia/Mês\r\n        \"DataFinal\": \"0\", // '0' = Mesmo Dia, '1' = 1 dia depois (Até 7 dias)\r\n        \"HoraFinal\": \"06:00\", // Hora de término\r\n        \"EnviarEmail\": \"on\", // Enviar e-mail (on/off)\r\n        \"Assunto\": \"Omega\", // Título\r\n        \"Conteudo\": \"Conteudo\", // Descrição\r\n        \"VisivelTodosOperadores\": \"on\", // Visível a todos os operadores\r\n        \"VisivelTodosUsuarios\": \"off\", // Visível a todos os Solicitante\r\n        \"CodOperador\": [\r\n            \" \"\r\n        ], // Lista de códigos dos operadores vinculados\r\n        \"CodGrupo\": [\r\n            \" \"\r\n        ], // Lista de códigos dos grupos vinculados\r\n        \"CodGrupoEmpresa\": [\r\n            \"000004\"\r\n        ], // Código do grupo da empresa\r\n        \"CodCliente\": [\r\n            \"30\"\r\n        ], // Código do cliente\r\n        \"CodUsuario\": [\r\n            \"17\"\r\n        ], // Código do Solicitante\r\n        \"CodDepartamento\": [\r\n            \"000065\"\r\n        ], // Código do departamento\r\n        \"CodLocal\": [\r\n            \"000001\"\r\n        ], // Código do local\r\n        \"Uf\": [\r\n            \"CE\"\r\n        ] // Estado\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Notificações Programadas

- **Chave:** 107
- **Método:** `DELETE`
- **Ação:** `/NotificacoesProgramadas`

**Request:**
```json
{
  "Chave": 107,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 107,
    "Ordem": 1805,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/NotificacoesProgramadas",
    "Titulo": "Deletar Notificações Programadas",
    "Grupo": "Notificações Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do notificacoes programadas\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um notificacoes programadas",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Observador Padrão

### Lista de Observador Padrão

- **Chave:** 73
- **Método:** `POST`
- **Ação:** `/ObservadorPadrao/lista`

**Request:**
```json
{
  "Chave": 73,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 73,
    "Ordem": 1300,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ObservadorPadrao/lista",
    "Titulo": "Lista de Observador Padrão",
    "Grupo": "Observador Padrão",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Observador Padrão

- **Chave:** 74
- **Método:** `POST`
- **Ação:** `/ObservadorPadrao`

**Request:**
```json
{
  "Chave": 74,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 74,
    "Ordem": 1301,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ObservadorPadrao",
    "Titulo": "Dados de um Observador Padrão",
    "Grupo": "Observador Padrão",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TObservadorPadrao\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Observador Padrão (Simples)

- **Chave:** 882
- **Método:** `PUT`
- **Ação:** `/ObservadorPadrao`

**Request:**
```json
{
  "Chave": 882,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 882,
    "Ordem": 1302,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ObservadorPadrao",
    "Titulo": "Salvar Observador Padrão (Simples)",
    "Grupo": "Observador Padrão",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TObservadorPadrao\": {\r\n        \"Chave\": \"\", // Se vazio, cria um novo registro\r\n        \"Nome\": \"Zeta\" // Nome do observador\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Observador Padrão (Completa)

- **Chave:** 881
- **Método:** `PUT`
- **Ação:** `/ObservadorPadrao`

**Request:**
```json
{
  "Chave": 881,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 881,
    "Ordem": 1303,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ObservadorPadrao",
    "Titulo": "Salvar Observador Padrão (Completa)",
    "Grupo": "Observador Padrão",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TObservadorPadrao\": {\r\n        \"Chave\": \"\", // Chave do observador\r\n        \"Nome\": \"Beta \", // Nome do observador\r\n        \"Grupo\": \"000001\", // Código do grupo\r\n        \"TipoOcorrencia\": \"000006\", // Código do Tipo de ocorrência\r\n        \"Categoria\": \"005519\", // Código do Categoria\r\n        \"Tipo\": \"000256\", // Código do Tipo \r\n        \"Cliente\": \"000005\", // Código do Cliente\r\n        \"GrupoEmpresa\": \"000004\", // Código do Grupo da empresa\r\n        \"Prioridade\": \"000004\" // Código da Prioridade\r\n    },\r\n    \"TObservadorPadraoOp\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do nó do Operador Observador Padrão\r\n            \"Obsoperador\": \"89\",  // Código do operador\r\n            \"CompartilharAtivo\": \"S\"  // Compartilhamento ativo (S/N)\r\n        }\r\n    ],\r\n    \"TObservadorPadraoUsu\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do nó do Solicitante Observador Padrão\r\n            \"Obsusuario\": \"000081\", // Código do Solicitante\r\n            \"CompartilharAtivo\": \"S\" // Compartilhamento ativo (S/N)\r\n        }\r\n    ]\r\n}\r\n\r\n// Atenção: Para adicionar mais de um Operador ou Solicitante, envie a lista COMPLETA no nó correspondente\r\n// (TObservadorPadraoOp e/ou TObservadorPadraoUsu), contendo:\r\n// 1 - Os vínculos já existentes \r\n// 2 - Os novos vínculos que deseja incluir.\r\n// Se você enviar apenas o novo item, a API vai sobrescrever a lista anterior",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Observador Padrão

- **Chave:** 76
- **Método:** `PUT`
- **Ação:** `/ObservadorPadrao`

**Request:**
```json
{
  "Chave": 76,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 76,
    "Ordem": 1304,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ObservadorPadrao",
    "Titulo": "Ativar/Desativar Observador Padrão",
    "Grupo": "Observador Padrão",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do observador padrao\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um observador padrao",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Observador Padrão

- **Chave:** 77
- **Método:** `DELETE`
- **Ação:** `/ObservadorPadrao`

**Request:**
```json
{
  "Chave": 77,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 77,
    "Ordem": 1305,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/ObservadorPadrao",
    "Titulo": "Deletar Observador Padrão",
    "Grupo": "Observador Padrão",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do observador padrao\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um observador padrao",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Operadores

### Lista de Operadores

- **Chave:** 257
- **Método:** `POST`
- **Ação:** `/Operadores/lista`

**Request:**
```json
{
  "Chave": 257,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 257,
    "Ordem": 5000,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Operadores/lista",
    "Titulo": "Lista de Operadores",
    "Grupo": "Operadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Colunas\": {\r\n    \"Chave\": \"on\",\r\n    \"Nome\": \"on\",\r\n    \"Sobrenome\": \"on\",\r\n    \"Email\": \"on\",\r\n    \"OnOff\": \"on\",\r\n    \"GrupoPrincipal\": \"on\",\r\n    \"EmailGrupo\": \"on\",\r\n    \"CodGrupo\": \"on\"\r\n  },  \r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"S\",\r\n  \"Filtro\":\t//Campos para filtragem dos dados\r\n  {\r\n  \"Ramal\":[\"\"], //Número do ramal do operador\r\n\t\"GrupoPrincipal\":[\"\"], //Código do grupo principal do operador\r\n\t\"Perfil\":[\"\"], //Código do Perfil ao qual o operador está associado\r\n\t\"Online\":[\"\"], //S ou N (Se operador está online ou offline)\r\n\t\"LicencaDMS\":[\"\"], //S ou N (Se possui licença de operador)\r\n\t\"LicencaCHAT\":[\"\"], //S ou N (Se possui licença de chat)\r\n\t\"LicencaRCS\":[\"\"], //S ou N (Se possui licença de Acesso Remoto)\r\n\t\"LicencaFornecedor\":[\"\"] //S ou N (Se é licença de Fornecedor)\r\n  },\r\n  \"Ordem\": //Colunas para ordenação\r\n  [ \r\n    {\r\n      \"Coluna\": \"Nome\", \r\n      \"Direcao\": \"true\" //true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n\"root\":\r\n[\r\n  {\r\n    \"Chave\":1,\t//Chave do Operador\r\n    \"Nome\":\"Alex\",\t\r\n    \"Sobrenome\":\"Silva\",\t\r\n    \"Email\":\"alexsilva@dominio.com.br\",\r\n    \"OnOff\":\"N\",\t//Se operador está Online (S) ou Offline (N)\r\n    \"GrupoPrincipal\":\"SUPORTE N1\",\t//Nome do grupo principal\r\n    \"EmailGrupo\":\"gruposuporte@dominio.com.br\"\t//Email do grupo principal do operador\r\n  }\t\t\r\n],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Operador

- **Chave:** 258
- **Método:** `POST`
- **Ação:** `/Operadores`

**Request:**
```json
{
  "Chave": 258,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 258,
    "Ordem": 5001,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Operadores",
    "Titulo": "Dados de um Operador",
    "Grupo": "Operadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\t//Chave do Operador\r\n}",
    "Response": "{\r\n  \"TOperador\": \r\n  {\r\n    \"Chave\":1,\r\n    \"Nome\": \"Luiz\",\r\n    \"Sobrenome\": \"Ricardo\",\r\n    \"Email\": \"luiz.ricardo@dominio.com\",\r\n    \"Login\": \"luiz.ricardo\",\r\n    \"MudarSenha\": \"N\",\t//Ativado ou desativado forçar mudança de senha\r\n    \"Telefone\": \"\",\r\n    \"Celular\": \"\",\r\n    \"Sms\": \"\",\r\n    \"Admin\": \"N\", //Se é Administrador\r\n    \"Gerente\": \"N\", //Se é Gerente\r\n    \"Google\": \"N\", //Logar com Google Account\r\n    \"Acesso\": \"S\", //Acesso ao sistema\r\n    \"Visgrupo\": \"S\", //Visualizar todos os Chamados do Grupo e de seus Operadores\t\r\n    \"Visgruposemresp\":\"N\", //Visualizar todos os Chamados Apenas do Grupo de Atendimento\r\n    \"Envchgrupo\": \"N\", //Enviar todas as Notificações de Chamados para o Email do Grupo de Atendimento\r\n    \"Recchgrupo\": \"N\", //Receber chamados distribuídos em grupos\r\n    \"Visdadospessoais\": \"N\", //Visualiza dados pessoais\r\n    \"Horaextra\": \"N\", //Faz Hora Extra\r\n    \"Horames\": 0, //Quantidade de Horas Extra/Mês\r\n    \"Valorhora\": \"0.00\", //Valor da Hora Extra\r\n    \"Admissao\": \"2017-09-22\", //Data de Admissão do Operador\r\n    \"Datanasc\": \"1988-03-15\", //Data de Nascimento do Operador\r\n    \"Sexo\": \"M\",\r\n    \"Fumante\": \"N\",\r\n    \"Telefone1\": \"\",\r\n    \"Telefone2\": \"\",\r\n    \"Celular1\": \"\",\r\n    \"Celular2\": \"\",\r\n    \"Skype\": \"\",\r\n    \"Email1\": \"\",\r\n    \"Email2\": \"\",\r\n    \"Email3\": \"\",\r\n    \"Cep\": \"\",\r\n    \"Endereco\": \"\",\r\n    \"Numero\": \"\",\r\n    \"Complemento\": \"\",\r\n    \"Bairro\": \"\",\r\n    \"Cidade\": \"\",\r\n    \"Uf\": \"\",\r\n    \"Facebook\": \"\",\t//Link Facebook\r\n    \"Twitter\": \"\", //Link Twitter\r\n    \"Linkedin\": \"\", //Link Linkedin\r\n    \"Myspace\": \"\", //Link Myspace\r\n    \"Tumblr\": \"\", //Link Tumblr\r\n    \"GrupoPrincipal\": [\t//Grupo Principal do Operador\r\n      {\r\n        \"id\": \"000020\",\t//Código do Grupo\r\n        \"text\": \"Suporte N1\" //Nome do Grupo\r\n      }\r\n    ],\r\n    \"Perfil\": [\t//Perfil do Operador\r\n      {\r\n        \"id\": \"71\",\t//Código do Perfil\r\n        \"text\": \"Operador N1\" //Nome do Perfil\r\n      }\r\n    ]\r\n  }\r\n}"
  }
}
```

---

### Salvar Operador (Completa)

- **Chave:** 883
- **Método:** `PUT`
- **Ação:** `/Operadores`

**Request:**
```json
{
  "Chave": 883,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 883,
    "Ordem": 5002,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Operadores",
    "Titulo": "Salvar Operador (Completa)",
    "Grupo": "Operadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TOperador\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo operador\r\n        \"Nome\": \"Delta\", // Nome do operador\r\n        \"Sobrenome\": \"Completa\", // Sobrenome do operador\r\n        \"Email\": \"operadorescompleta@operadorescompleta.com\", // E-mail do operador\r\n        \"Telefone\": \"12345678\", // Telefone fixo do operador\r\n        \"Celular\": \"119123456789\", // Celular do operador\r\n        \"Ramal\": \"0123\", // Ramal do operador\r\n        \"Sms\": \"119123456789\", // Número para SMS\r\n        \"LicOperador\": \"72150\", // Licença de operador vinculada\r\n        \"LicFornecedor\": \" \", // Licença de fornecedor vinculada\r\n        \"LicChat\": \" \", // Licença de chat vinculada\r\n        \"LicChatInt\": \" \", // Licença de chat interno vinculada\r\n        \"LicWs\": \" \", // Licença de WebService vinculada\r\n        \"LicTelegram\": \" \", // Licença de Telegram vinculada\r\n        \"LicTeams\": \" \", // Licença de Teams vinculada\r\n        \"Login\": \"operadores.completa\", // Login de acesso do operador\r\n        \"Senha\": \" \", // Senha de acesso (opcional para edição)\r\n        \"ConfirmaSenha\": \" \", // Confirmação da senha (opcional para edição)\r\n        \"Autenticacao\": \"1\", // Tipo de autenticação (0 = Nenhuma, 1 = Ativar Autenticação de Duas Etapas por SMS, 2 = Ativar Dispositivo MFA Virtual)\r\n        \"MudarSenha\": \"off\", // Exige mudança de senha no próximo acesso ('on' ou 'off')\r\n        \"BoasVindas\": \"off\", // Envia mensagem de boas-vindas ('on' ou 'off')\r\n        \"Admin\": \"off\", // Indica se é administrador ('on' ou 'off')\r\n        \"Gerente\": \"on\", // Indica se o operador é gerente ('on' ou 'off')\r\n        \"IpInterno\": \"on\", // Permite acesso por IP interno ('on' ou 'off')\r\n        \"Ipcliente\": \"on\", // Permite acesso por IP do cliente ('on' ou 'off')\r\n        \"Google\": \"on\", // Permite login via Google ('on' ou 'off')\r\n        \"Microsoft\": \"on\", // Permite login via Microsoft ('on' ou 'off')\r\n        \"Acesso\": \"on\", // Acesso ativo ('on' ou 'off')\r\n        \"GrupoPrincipal\": \"000035\", // Código do grupo principal vinculado\r\n        \"GrupoAdcionais\": [\r\n            \"000035\"\r\n        ], // Lista de códigos de grupos adicionais\r\n        \"PerfGrupoAdcionais\": \"on\", // Permissão para grupos adicionais ('on' ou 'off')\r\n        \"Visgruposemresp\": \"on\", // Habilitar visualização de Chamados apenas do próprio Operador e da Fila ('on' ou 'off')\r\n        \"Visgrupo\": \"on\", //Habilitar visualização de todos os Chamados de seus Grupos de Atendimento\r\n        \"Envchgrupo\": \"on\", // Enviar todas as Notificações de Chamados para o Email do Grupo de Atendimento ('on' ou 'off')\r\n        \"Recchgrupo\": \"on\", // Receber chamados distribuídos pelo grupo principal? ('on' ou 'off')\r\n        \"Perfil\": \"10\", // Código do perfil do operador\r\n        \"Perfatop\": \"on\", // Ao Atualizar o Perfil Atualizar também este Operador ('on' ou 'off')\r\n        \"Admissao\": \"20-05-2025\", // Data de admissão do operador\r\n        \"Visdadospessoais\": \"on\", // Visualiza dados pessoais ('on' ou 'off')\r\n        \"Valorhora\": \"100.00\", // Valor da hora do operador\r\n        \"Horames\": \"1\", // Quantidade de horas por mês\r\n        \"ChamadosMes\": \"1\", // Quantidade de chamados por mês\r\n        \"Cargo\": \"000995\", // Código do cargo\r\n        \"UpCargo\": \"on\", // Permite atualizar cargo ('on' ou 'off')\r\n        \"Funcao\": \"000041\", // Código da função\r\n        \"UpFuncao\": \"on\", // Permite atualizar função ('on' ou 'off')\r\n        \"Superior\": [\r\n            \"21\"\r\n        ], // Lista de códigos de superiores\r\n        \"UpSuperior\": \"on\", // Ao Editar o Perfil Atualize o Operador do campo Superior ('on' ou 'off')\r\n        \"Competencia\": [\r\n            \"000184\"\r\n        ], // Lista de códigos de competências\r\n        \"Especialidade\": [\r\n            \"005503\"\r\n        ], // Lista de códigos de Subcategorias\r\n        \"Upespecialidade\": \"on\", // Ao Editar o Perfil Atualize o Operador do campo Especialidade ('on' ou 'off')\r\n        \"Atendcli\": [\r\n            \"34\"\r\n        ], // Lista de códigos de clientes atendidos\r\n        \"Upatendcli\": \"on\", // Ao Editar o Perfil Atualize o Operador do campo Atendimento ao Cliente ('on' ou 'off')\r\n        \"Pgempresa\": [\r\n            \"000006\"\r\n        ], // Lista de códigos de empresas vinculadas\r\n        \"Upgempresa\": \"on\", // Ao Editar o Perfil Atualize o Operador do campo Atendimento a Grupos de Empresas ('on' ou 'off')\r\n        \"Datanasc\": \"27-05-2025\", // Data de nascimento\r\n        \"Sexo\": \"M\", // Sexo do operador ('M' = Masculino, 'F' = Feminino)\r\n        \"Fumante\": \"on\", // Indica se é fumante ('on' ou 'off')\r\n        \"EstadoCivil\": \"000005\", // Código do estado civil\r\n        \"Habilitacao\": \"000010\", // Código da habilitação\r\n        \"Telefone1\": \"Telefone 1\", // Telefone adicional 1\r\n        \"Telefone2\": \"Telefone 2\", // Telefone adicional 2\r\n        \"Celular1\": \"Celular 1\", // Celular adicional 1\r\n        \"Celular2\": \"Celular 2\", // Celular adicional 2\r\n        \"Skype\": \"Skype\", // Skype do operador\r\n        \"Email1\": \"Email 1\", // E-mail adicional 1\r\n        \"Email2\": \"Email 2\", // E-mail adicional 2\r\n        \"Email3\": \"Email 3\", // E-mail adicional 3\r\n        \"Cep\": \"08715-330\", // CEP do endereço\r\n        \"Endereco\": \"Rua Exemplo\", // Endereço\r\n        \"Numero\": \"123\", // Número do endereço\r\n        \"Complemento\": \"123\", // Complemento do endereço\r\n        \"Bairro\": \"Centro\", // Bairro\r\n        \"Cidade\": \"Mogi das Cruzes\", // Cidade\r\n        \"Uf\": \"SP\", // Unidade federativa\r\n        \"Facebook\": \"Facebook\", // Facebook do operador\r\n        \"Twitter\": \"Twitter\", // Twitter do operador\r\n        \"Linkedin\": \"Linkedin\", // Linkedin do operador\r\n        \"Myspace\": \"MySpace\", // MySpace do operador\r\n        \"Tumblr\": \"Tumblr\", // Tumblr do operador\r\n        \"PermGrupos\": [\r\n            \"000035\"\r\n        ], // Lista de códigos de grupos permitidos\r\n        \"PerfPermGrupos\": \"on\", // Permissão para grupos permitidos ('on' ou 'off')\r\n        \"RestGrupos\": [\r\n            \"000035\"\r\n        ], // Lista de códigos de grupos restritos\r\n        \"PerfRestGrupos\": \"on\", // Permissão para grupos restritos ('on' ou 'off')\r\n        \"PermClientes\": [\r\n            \"35\"\r\n        ], // Lista de códigos de clientes permitidos\r\n        \"PerfPermClientes\": \"on\", // Permissão para clientes permitidos ('on' ou 'off')\r\n        \"RestClientes\": [\r\n            \"34\"\r\n        ], // Lista de códigos de clientes restritos\r\n        \"PerfRestClientes\": \"on\", // Permissão para clientes restritos ('on' ou 'off')\r\n        \"PermGrupoClientes\": [\r\n            \"000006\"\r\n        ], // Lista de códigos de grupos de clientes permitidos\r\n        \"PerfPermGrupoClientes\": \"on\", // Permissão para grupos de clientes permitidos ('on' ou 'off')\r\n        \"NegGrupoClientes\": [\r\n            \" \"\r\n        ], // Lista de códigos de grupos de clientes negados\r\n        \"PerfNegGrupoClientes\": \"on\", // Permissão para grupos de clientes negados ('on' ou 'off')\r\n        \"PermIPClientes\": [\r\n            \"123.456.789.00\"\r\n        ], // Lista de códigos de IPs de clientes permitidos\r\n        \"Horarios\": \"100,200,300,400,500,600,700\", // Primeiro Número é o Dia da Semana, e o Segundo Número é o Horário, EX: '101' = Segunda-feira, 01:00\r\n        \"Assinatura\": \"Assinatura do Operador\", // Modelo de assinatura do operador\r\n        \"PadraoSolicitacao\": \"000005\", // Código padrão de solicitação\r\n        \"PadraoTipoOcorrencia\": \"000008\", // Código padrão de tipo de ocorrência\r\n        \"PadraoImpacto\": \"000003\", // Código padrão de impacto\r\n        \"PadraoUrgencia\": \"000003\", // Código padrão de urgência\r\n        \"PadraoCategoria\": \"005503\", // Código padrão de categoria\r\n        \"PadraoTipo\": \"000252\", // Código padrão de tipo\r\n        \"PadraoFormaAtendimento\": \"000001\", // Código padrão de forma de atendimento\r\n        \"PadraoCausa\": \"000074\", // Código padrão de causa\r\n        \"MapaAtendimento\": \"off\", // Ativa mapa de atendimento ('on' ou 'off')\r\n        \"MarcarTodos\": \"on\", // Permite Acesso a TODOS os Menus ('on' ou 'off')\r\n        \"Horaextra\": \"off\", // Permite hora extra ('on' ou 'off')\r\n        \"PerfAssinatura\": \"off\" // Permissão para assinatura ('on' ou 'off')\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Operador (Simples)

- **Chave:** 884
- **Método:** `PUT`
- **Ação:** `/Operadores`

**Request:**
```json
{
  "Chave": 884,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 884,
    "Ordem": 5003,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Operadores",
    "Titulo": "Salvar Operador (Simples)",
    "Grupo": "Operadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TOperador\": {\r\n        \"Chave\": \" \", // Chave única do operador (vazio para novo, valor para edição)\r\n        \"Nome\": \"Delta\", // Nome do operador\r\n        \"Sobrenome\": \"Simples\", // Sobrenome do operador\r\n        \"Email\": \"operadoressimples@operadoressimples.com\", // E-mail do operador\r\n        \"Login\": \"operadores.simples\", // Login de acesso do operador\r\n        \"Senha\": \" \", // Senha de acesso (opcional para edição)\r\n        \"ConfirmaSenha\": \" \", // Confirmação da senha (opcional para edição)\r\n        \"GrupoPrincipal\": \"000035\" // Código do grupo principal vinculado\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Operador

- **Chave:** 939
- **Método:** `PUT`
- **Ação:** `/Operadores`

**Request:**
```json
{
  "Chave": 939,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 939,
    "Ordem": 5004,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Operadores",
    "Titulo": "Ativar/Desativar Operador",
    "Grupo": "Operadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"21\", // Chave do Operador\r\n    \"Ativo\": \"S\", // S: Ativo, N: Desativado\r\n    \"TransferirOperador\": \"43\" // Caso o parametro Ativo seja 'N', envie este campo para transferir o Chamado para outro Operador\r\n}",
    "Response": "// Se sucesso retorna a chave do registro editado\r\n// Se erro retorna {\"erro\": \"string\"}"
  }
}
```

---

### Deletar Operador

- **Chave:** 261
- **Método:** `DELETE`
- **Ação:** `/Operadores`

**Request:**
```json
{
  "Chave": 261,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 261,
    "Ordem": 5005,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Operadores",
    "Titulo": "Deletar Operador",
    "Grupo": "Operadores",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do operador\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um operador",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Pesquisa de Satisfação

### Lista de Pesquisa Satisfação

- **Chave:** 226
- **Método:** `POST`
- **Ação:** `/PesquisaSatisfacao/lista`

**Request:**
```json
{
  "Chave": 226,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 226,
    "Ordem": 4300,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/PesquisaSatisfacao/lista",
    "Titulo": "Lista de Pesquisa Satisfação",
    "Grupo": "Pesquisa de Satisfação",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Pesquisa pelo nome\r\n  \"Respondidas\": \"\",\t//Respondidas Sim ou Não (Apenas para ModoExibição = Questionario)\r\n  \"ModoExibicao\":\"\",\t//Campo Obrigatório. Padrão Questionario, Questao ou Alternativa\r\n  \"Colunas\":{\t//Colunas disponíveis para Alternativa, Caso não enviado trará todos por padrão.\r\n\t\"ReferenciaChamado\"\t\t:\t\"on\",\t//Número do Chamado\r\n\t\"AssuntoChamado\"\t\t:   \"on\",\t//Assunto do Chamado\r\n\t\"DataRespostaChamado\"\t\t:\t\"on\",\t//Data da Resposta da Pesquisa\r\n\t\"DataFinalizacaoChamado\"\t:\t\"on\",\t//Data da Finalização do Chamado\r\n\t\"Empresa\"\t\t\t:\t\"on\",\t//Nome da Empresa\r\n\t\"Solicitante\"\t\t\t:\t\"on\",\t//Nome do Solicitante\r\n\t\"Operador\"\t\t\t:\t\"on\",\t//Nome do Operador\r\n\t\"Grupo\"\t\t\t\t:\t\"on\",\t//Nome do Grupo\r\n\t\"Questionarios\"\t\t\t:\t\"on\",\t//Nome do Questionario\r\n\t\"Questoes\"\t\t\t:\t\"on\",\t//Questão\r\n\t\"Alternativas\"\t\t\t:\t\"on\",\t//Alternativa\r\n\t\"RespDissertativa\"\t\t:\t\"on\"\t//Resposta Dissertativa\r\n  },\r\n  \"Filtro\":{\r\n\t\"CodPS\":[\"\"],\t\t\t//Codigo do Questionário\r\n\t\"CodQuestao\":[\"\"],\t\t//Codigo da Questão\r\n\t\"DataPersonalizada\":[\"\"],\t//Caso \"PesquisaSatisfacaoData\" personalizada enviar como \"S\"\r\n\t\"PesquisaSatisfacaoData\":[\"\"],\t//Data de Resposta da Pesquisa\r\n\t\"DataPersonalizada2\":[\"\"],\t//Caso \"ExpiraPesquisaSatisfacao\" personalizada enviar como \"S\"\r\n\t\"ExpiraPesquisaSatisfacao\":[\"\"]  //Data de Expiração da Pesquisa\r\n  }\r\n}\r\n\r\n//OPÇÕES DISPONÍVEIS PARA OS FILTROS DE DATA\r\n#Valores Fixos\r\n\"now,now\" - Hoje\r\n\"-1 days,-1 days\" - Ontem\r\n\"monday this week,sunday this week\" - Esta Semana\r\n\"monday last week,sunday last week\" - Ultima Semana\r\n\"first day of this month,last day of this month\" - Este Mês\r\n\"first day of last month,last day of last month\" - Ultimo Mês\r\n\"first day of january,last day of december\" - Este Ano\r\n\r\n#Datas Personalizadas\r\nPara valores personalizados enviar o seguinte formato [\"dd-mm-AAAA\",\"between\",\"dd-mm-AAAA\"]",
    "Response": "MODO DE EXIBIÇÃO: QUESTIONARIO\r\n{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 1,\r\n            \"Questionarios\": \"Questionario Suporte\",\r\n            \"QtChamados\": \"15\"\r\n        },\r\n        {\r\n            \"Chave\": 2,\r\n            \"Questionarios\": \"Questionario RH\",\r\n            \"QtChamados\": \"7\"\r\n        },\r\n    ],\r\n    \"total\": \"2\"\r\n}\r\n\r\nMODO DE EXIBIÇÃO: QUESTAO\r\n{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"1,41\",\t//Chave do Questionário / Chave da Questão\r\n            \"Questionarios\": \"Questionario Suporte\",\r\n            \"Questoes\": \"Como foi o atendimento?\",\r\n            \"QtChamados\": \"3\"\r\n        },\r\n        {\r\n            \"Chave\": \"1,37\",\r\n            \"Questionarios\": \"Questionario Suporte\",\r\n            \"Questoes\": \"Descreva brevemente como foi o atendimento\",\r\n            \"QtChamados\": \"4\"\r\n        },\r\n        {\r\n            \"Chave\": \"2,35\",\r\n            \"Questionarios\": \"Questionario RH\",\r\n            \"Questoes\": \"Deixe sua dúvida ou sugestão de melhoria\",\r\n            \"QtChamados\": \"4\"\r\n        }\r\n    ],\r\n    \"total\": \"3\"\r\n}\r\n\r\nMODO DE EXIBIÇÃO: ALTERNATIVA\r\n{\r\n    \"root\": [\r\n        {\r\n            \"ReferenciaChamado\": \"0217-000010\",\r\n            \"DataRespostaChamado\": \"2017-02-06\",\r\n            \"DataFinalizacaoChamado\": \"2017-02-06\",\r\n            \"Empresa\": \"Desk Manager\",\r\n            \"Solicitante\": \"José Silva\",\r\n            \"Operador\": \"João dos Santos\",\r\n            \"Grupo\": \"Suporte Nível 1\",\r\n            \"Questionarios\": \"Questionario Suporte\",\r\n            \"Questoes\": \"Como foi o atendimento?\",\r\n            \"Alternativas\": \"Ruim\",\r\n            \"RespDissertativa\": \"Operador fala muito rapido\"\r\n        },\r\n        {\r\n            \"ReferenciaChamado\": \"0217-000010\",\r\n            \"DataRespostaChamado\": \"2017-02-06\",\r\n            \"DataFinalizacaoChamado\": \"2017-02-06\",\r\n            \"Empresa\": \"Desk Manager\",\r\n            \"Solicitante\": \"Erika Souza\",\r\n            \"Operador\": \"Roberta Martins\",\r\n            \"Grupo\": \"RH\",\r\n            \"Questionarios\": \"Questionario RH\",\r\n            \"Questoes\": \"Deixe sua dúvida ou sugestão de melhoria,\r\n            \"Alternativas\": \"\",\r\n            \"RespDissertativa\": \"Equipe está de parabéns, nada a acrescentar!\"\r\n        }\r\n    ]\r\n}"
  }
}
```

---

## Ponto

### Lista de Ponto

- **Chave:** 180
- **Método:** `POST`
- **Ação:** `/Ponto/lista`

**Request:**
```json
{
  "Chave": 180,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 180,
    "Ordem": 3400,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Ponto/lista",
    "Titulo": "Lista de Ponto",
    "Grupo": "Ponto",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Ponto

- **Chave:** 181
- **Método:** `POST`
- **Ação:** `/Ponto`

**Request:**
```json
{
  "Chave": 181,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 181,
    "Ordem": 3401,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Ponto",
    "Titulo": "Dados de um Ponto",
    "Grupo": "Ponto",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TPonto\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Ponto (Simples)

- **Chave:** 182
- **Método:** `PUT`
- **Ação:** `/Ponto`

**Request:**
```json
{
  "Chave": 182,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 182,
    "Ordem": 3402,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Ponto",
    "Titulo": "Salvar Ponto (Simples)",
    "Grupo": "Ponto",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TPonto\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"Aguardando Cliente\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Ponto

- **Chave:** 183
- **Método:** `DELETE`
- **Ação:** `/Ponto`

**Request:**
```json
{
  "Chave": 183,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 183,
    "Ordem": 3403,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Ponto",
    "Titulo": "Deletar Ponto",
    "Grupo": "Ponto",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do ponto\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um ponto",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Projetos

### Lista de Projetos

- **Chave:** 890
- **Método:** `POST`
- **Ação:** `/Projetos/lista`

**Request:**
```json
{
  "Chave": 890,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 890,
    "Ordem": 9000,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Projetos/lista",
    "Titulo": "Lista de Projetos",
    "Grupo": "Projetos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \"\",\r\n    \"Ativo\": \"1\"\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 29,\r\n            \"Nome\": \"Beta\",\r\n            \"Descricao\": \"\",\r\n            \"Dono\": \"Patrícia Souza\",\r\n            \"Gerente\": \"4 Patricia\",\r\n            \"Concluido\": \"N\",\r\n            \"Previsto\": 0,\r\n            \"Realizado\": 0,\r\n            \"DataPrevista\": \"\",\r\n            \"DataConclusao\": \"\",\r\n            \"SProjetoC\": \"\",\r\n            \"SProjetoA\": \"\",\r\n            \"Orcamento\": \"0.00\",\r\n            \"OrcOperadores\": \"\",\r\n            \"PConcluido\": 0,\r\n            \"Favorito\": \"N\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Projetos

- **Chave:** 886
- **Método:** `POST`
- **Ação:** `/Projetos`

**Request:**
```json
{
  "Chave": 886,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 886,
    "Ordem": 9001,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Projetos",
    "Titulo": "Dados de um Projetos",
    "Grupo": "Projetos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única do projeto para obter os dados\r\n}",
    "Response": "{\r\n    \"TProjeto\": {\r\n        \"Chave\": 25,\r\n        \"Nome\": \"Zeta\",\r\n        \"CodDono\": 4,\r\n        \"Descricao\": \"Delta\",\r\n        \"Concluido\": \"N\",\r\n        \"ShrUsu\": \"[{ '31' : 'Patrícia Souza - Patricia.Souza@demo.io' }]\",\r\n        \"Previsto\": 1,\r\n        \"Color\": \"#5CB85C\",\r\n        \"Email\": \"S\",\r\n        \"EmailConcluido\": \"S\",\r\n        \"ObrigNotaConc\": \"on\",\r\n        \"ObrigNotaStop\": \"on\",\r\n        \"TempoStatus\": \"on\",\r\n        \"PermTar\": \"N\",\r\n        \"UsuNotas\": \"S\",\r\n        \"UsuCNotas\": \"S\",\r\n        \"UsuCList\": \"S\",\r\n        \"UsuAnexos\": \"S\",\r\n        \"LabelOpr\": \"[{ '21' : 'Patrícia Souza - Patricia.Souza@demo.io' }]\",\r\n        \"CodTags\": \"[{ '12841' : 'Tags' }]\",\r\n        \"NPlayOpers\": \"[{ '15' : 'Tarefa' }]\",\r\n        \"EPermTarOpers\": \"[{ '15' : 'Tarefa' }]\",\r\n        \"Orcamento\": \"\",\r\n        \"DataIniPrev\": \"26-05-2025\",\r\n        \"DataInicio\": \"27-05-2025\",\r\n        \"ValorSetup\": \"1.00\",\r\n        \"ValorMensal\": \"1.00\",\r\n        \"EmailGerente\": \"Patricia.Souza@ficticia.org\",\r\n        \"VerTodasNotas\": \"on\",\r\n        \"OrcOperadores\": [],\r\n        \"ObrigMultiCli\": \"S\",\r\n        \"ExibeAbaAvan\": \"S\",\r\n        \"PConcluido\": 0,\r\n        \"TipoFim\": \"P\",\r\n        \"CodCliente\": \"[{ '33' : 'TechNova Solutions' }]\",\r\n        \"CodGerente\": \"[{ '21' : 'Patricia' }]\",\r\n        \"Favorito\": \"N\"\r\n    },\r\n    \"TProjetoOperadoresVinculo\": {\r\n        \"CodOperador\": \"[{ '21' : 'Patrícia Souza' }]\"\r\n    },\r\n    \"TProjetoStatus\": [\r\n        {\r\n            \"Chave\": 102,\r\n            \"Nome\": \"Delta\",\r\n            \"Cor\": \"#808080\",\r\n            \"Concluir\": \"N\",\r\n            \"Ordem\": 1,\r\n            \"LimiteOper\": 0,\r\n            \"Descricao\": \"Kappa\",\r\n            \"Envemailopers\": \"[]\",\r\n            \"ObrigNotaSts\": \"\",\r\n            \"MvStsProjAprov\": \"\"\r\n        },\r\n        {\r\n            \"Chave\": 103,\r\n            \"Nome\": \"Alpha\",\r\n            \"Cor\": \"#8E2E56\",\r\n            \"Concluir\": \"N\",\r\n            \"Ordem\": 2,\r\n            \"LimiteOper\": 0,\r\n            \"Descricao\": \"\",\r\n            \"Envemailopers\": \"[]\",\r\n            \"ObrigNotaSts\": \"\",\r\n            \"MvStsProjAprov\": \"\"\r\n        },\r\n        {\r\n            \"Chave\": 104,\r\n            \"Nome\": \"Kappa\",\r\n            \"Cor\": \"#00BCD5\",\r\n            \"Concluir\": \"N\",\r\n            \"Ordem\": 3,\r\n            \"LimiteOper\": 0,\r\n            \"Descricao\": \"\",\r\n            \"Envemailopers\": \"[]\",\r\n            \"ObrigNotaSts\": \"\",\r\n            \"MvStsProjAprov\": \"\"\r\n        },\r\n        {\r\n            \"Chave\": 105,\r\n            \"Nome\": \"Delta\",\r\n            \"Cor\": \"#08A045\",\r\n            \"Concluir\": \"S\",\r\n            \"Ordem\": 4,\r\n            \"LimiteOper\": 0,\r\n            \"Descricao\": \"\",\r\n            \"Envemailopers\": \"[]\",\r\n            \"ObrigNotaSts\": \"\",\r\n            \"MvStsProjAprov\": \"\"\r\n        }\r\n    ],\r\n    \"TProjetoLabels\": [\r\n        {\r\n            \"Chave\": 21,\r\n            \"Nome\": \"Omega\",\r\n            \"Cor\": \"#FFAF00\",\r\n            \"Ordem\": 1\r\n        }\r\n    ],\r\n    \"TProjetoSquads\": [],\r\n    \"function\": {\r\n        \"name\": \"Orcamento\",\r\n        \"parameters\": {\r\n            \"Orcamento\": \"\"\r\n        }\r\n    }\r\n}"
  }
}
```

---

### Salvar Projetos (Simples)

- **Chave:** 889
- **Método:** `PUT`
- **Ação:** `/Projetos`

**Request:**
```json
{
  "Chave": 889,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 889,
    "Ordem": 9002,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Projetos",
    "Titulo": "Salvar Projetos (Simples)",
    "Grupo": "Projetos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TProjeto\": {\r\n        \"Chave\": \"\", // Chave única do projeto (vazio para novo, valor para edição)\r\n        \"Nome\": \"Delta\", // Nome do projeto\r\n        \"Descricao\": \"\", // Descrição do projeto\r\n        \"CodGerente\": \"4\", // Código do gerente responsável\r\n        \"TipoFim\": \"P\", // Tipo de finalização do projeto (ex: 'P' = Previsão, 'D' = Data de Finalização)\r\n        \"Previsto\": \"5\", // Previsão em horas do Projeto\r\n        \"DataPrevista\": \"27-05-2025\", // Data prevista para conclusão (formato: dd-mm-aaaa)\r\n        \"Concluido\": \"N\" // Status em que o Projeto está ('N' = Andamento, 'S' = Concluído, 'C' = Cancelado)\r\n    },\r\n    \"TProjetoOperadoresVinculo\": {\r\n        \"CodOperador\": [\r\n            \"20\"\r\n        ] // Lista de códigos dos operadores vinculados \r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Projetos (Completa)

- **Chave:** 888
- **Método:** `PUT`
- **Ação:** `/Projetos`

**Request:**
```json
{
  "Chave": 888,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 888,
    "Ordem": 9003,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Projetos",
    "Titulo": "Salvar Projetos (Completa)",
    "Grupo": "Projetos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TProjeto\": {\r\n        \"Chave\": \"\", // Chave única do projeto (vazio para novo, valor para edição)\r\n        \"Nome\": \"Beta\", // Nome do projeto\r\n        \"Descricao\": \"Beta\", // Descrição do projeto\r\n        \"CodGerente\": \"21\", // Código do gerente responsável\r\n        \"PermTar\": \"on\", // Limitar os Operadores apenas a tarefas que foram adicionados. (on' ou 'off')\r\n        \"CodCliente\": \"33\", // Código do cliente vinculado\r\n        \"TipoFim\": \"P\", // Tipo de finalização do projeto (ex: 'P' = Previsão, 'D' = Data de Finalização)\r\n        \"Previsto\": \"5\", // Previsão em horas do Projeto\r\n        \"DataPrevista\": \"27-05-2025\", // Data prevista para conclusão (formato: dd-mm-aaaa)\r\n        \"Concluido\": \"N\", // Status em que o Projeto está ('N' = Andamento, 'S' = Concluído, 'C' = Cancelado)\r\n        \"Email\": \"on\", // Envia e-mail de notificações ('on' ou 'off')\r\n        \"PConcluido\": \"0\", // Percentual concluído do projeto (0 a 100)\r\n        \"CodTags\": [\r\n            \"12841\"\r\n        ], // Lista de códigos das tags vinculadas \r\n        \"NPlayOpers\": [\r\n            \"15\"\r\n        ], // Lista de operadores com permissão para play \r\n        \"EPermTarOpers\": [\r\n            \"15\"\r\n        ], // Lista de operadores com permissão de tarefas \r\n        \"EmailConcluido\": \"on\", // Envia e-mail ao concluir ('on' ou 'off')\r\n        \"ObrigNotaConc\": \"on\", // Obrigatório nota ao concluir ('on' ou 'off')\r\n        \"ObrigNotaStop\": \"on\", // Obrigatório nota ao pausar ('on' ou 'off')\r\n        \"VerTodasNotas\": \"on\", // Permite ver todas as notas ('on' ou 'off')\r\n        \"TempoStatus\": \"on\", // Exibe tempo por status ('on' ou 'off')\r\n        \"ExibeAbaAvan\": \"on\", // Exibe aba avançada ('on' ou 'off')\r\n        \"ObrigMultiCli\": \"on\", // Obrigatório múltiplos clientes ('on' ou 'off')\r\n        \"DataIniPrev\": \"26-05-2025\", // Data inicial prevista (formato: dd-mm-aaaa)\r\n        \"DataInicio\": \"27-05-2025\", // Data de início real (formato: dd-mm-aaaa)\r\n        \"ValorSetup\": \"100.00\", // Valor de setup do projeto\r\n        \"ValorMensal\": \"10.00\", // Valor mensal do projeto\r\n        \"LabelOpr\": [\r\n            \"21\"\r\n        ], // Lista de operadores vinculados a labels \r\n        \"ShrUsu\": [\r\n            \"31\"\r\n        ], // Lista de Solicitante compartilhados \r\n        \"UsuNotas\": \"on\", // Solicitante pode ver notas ('on' ou 'off')\r\n        \"UsuCNotas\": \"on\", // Solicitante pode criar notas ('on' ou 'off')\r\n        \"UsuCList\": \"on\", // Solicitante pode criar checklist ('on' ou 'off')\r\n        \"UsuAnexos\": \"on\", // Solicitante pode anexar arquivos ('on' ou 'off')\r\n        \"Color\": \"#5CB85C\" // Cor do projeto (hexadecimal)\r\n    },\r\n    \"TProjetoOperadoresVinculo\": {\r\n        \"CodOperador\": [\r\n            \"20\"\r\n        ] // Lista de códigos dos operadores vinculados \r\n    },\r\n    \"TProjetoStatus\": [\r\n        {\r\n            \"Chave\": \"\", // Chave única do status (vazio para novo)\r\n            \"Ordem\": \"1\", // Ordem de exibição do status\r\n            \"Nome\": \"Zeta\", // Nome do status\r\n            \"Cor\": \"#808080\", // Cor do status (hexadecimal)\r\n            \"Concluir\": \"N\", // Indica se o status conclui o projeto ('N' = não, 'S' = sim)\r\n            \"Descricao\": \"Zeta\", // Descrição do status\r\n            \"LimiteOper\": \"0\" // Limite de operadores para o status\r\n        }\r\n    ],\r\n    \"TProjetoLabels\": [\r\n        {\r\n            \"Chave\": \"\", // Chave única da label (vazio para novo)\r\n            \"Ordem\": \"1\", // Ordem de exibição da label\r\n            \"Nome\": \"Omega\", // Nome da label\r\n            \"Cor\": \"#FFAF00\" // Cor da label (hexadecimal)\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Projetos

- **Chave:** 887
- **Método:** `PUT`
- **Ação:** `/Projetos`

**Request:**
```json
{
  "Chave": 887,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 887,
    "Ordem": 9004,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Projetos",
    "Titulo": "Ativar/Desativar Projetos",
    "Grupo": "Projetos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Chave única do projeto para ativar/desativar\r\n    \"Ativo\": \"S\"\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Projetos

- **Chave:** 885
- **Método:** `DELETE`
- **Ação:** `/Projetos`

**Request:**
```json
{
  "Chave": 885,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 885,
    "Ordem": 9005,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Projetos",
    "Titulo": "Deletar Projetos",
    "Grupo": "Projetos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única do projeto a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Projetos Horas

### Dados de um Projetos Horas

- **Chave:** 892
- **Método:** `POST`
- **Ação:** `/ProjetosHoras`

**Request:**
```json
{
  "Chave": 892,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 892,
    "Ordem": 9900,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosHoras",
    "Titulo": "Dados de um Projetos Horas",
    "Grupo": "Projetos Horas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única do Horas do Projeto para obter os dados\r\n}",
    "Response": "{\r\n    \"TProjetoHora\": {\r\n        \"Chave\": \"000001\",\r\n        \"Descricao\": \"\",\r\n        \"Horas\": 1,\r\n        \"NotifOper\": \"[{ '21' : 'Patrícia Souza - Patricia.Souza@exemplo.com' }]\",\r\n        \"CodProjeto\": \"[{ '25' : 'Projeto Completo' }]\",\r\n        \"CodOperador\": \"[{ '21' : 'Patrícia Souza' }]\",\r\n        \"CodGrupo\": \"[]\"\r\n    }\r\n}"
  }
}
```

---

### Lista de Projetos Horas

- **Chave:** 893
- **Método:** `POST`
- **Ação:** `/ProjetosHoras`

**Request:**
```json
{
  "Chave": 893,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 893,
    "Ordem": 9901,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosHoras",
    "Titulo": "Lista de Projetos Horas",
    "Grupo": "Projetos Horas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \"\",\r\n    \"Ativo\": \"1\"\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000001\",\r\n            \"CodOperador\": 21,\r\n            \"Operador\": \"Patrícia Souza\",\r\n            \"CodGrupo\": 0,\r\n            \"CodProjeto\": 25,\r\n            \"Projeto\": \"Projeto Completo\",\r\n            \"Horas\": \"1\",\r\n            \"Descricao\": \"\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Salvar Projetos Horas (Completa)

- **Chave:** 895
- **Método:** `PUT`
- **Ação:** `/ProjetosHoras`

**Request:**
```json
{
  "Chave": 895,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 895,
    "Ordem": 9902,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosHoras",
    "Titulo": "Salvar Projetos Horas (Completa)",
    "Grupo": "Projetos Horas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n            \"TProjetoHora\": {\r\n              \"Chave\": \"\", // Chave única do registro de horas (vazio para novo, valor para edição)\r\n              \"CodProjeto\": \"25\", // Código do projeto ao qual as horas estão vinculadas\r\n              \"CodGrupo\": \"\", // Código do grupo (opcional)\r\n              \"CodOperador\": \"21\", // Código do operador responsável pelo lançamento das horas\r\n              \"Horas\": \"1\", // Quantidade de horas lançadas\r\n              \"NotifOper\": [\r\n                \"21\"\r\n              ] // Lista de códigos dos operadores notificados \r\n            }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Projetos Horas

- **Chave:** 894
- **Método:** `PUT`
- **Ação:** `/ProjetosHoras`

**Request:**
```json
{
  "Chave": 894,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 894,
    "Ordem": 9903,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosHoras",
    "Titulo": "Ativar/Desativar Projetos Horas",
    "Grupo": "Projetos Horas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Chave única do registro de horas para ativar/desativar\r\n    \"Ativo\": \"S\"\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Projetos Horas

- **Chave:** 891
- **Método:** `DELETE`
- **Ação:** `/ProjetosHoras`

**Request:**
```json
{
  "Chave": 891,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 891,
    "Ordem": 9905,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosHoras",
    "Titulo": "Deletar Projetos Horas",
    "Grupo": "Projetos Horas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única do registro de horas a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Projetos Tags

### Lista de Tags

- **Chave:** 898
- **Método:** `POST`
- **Ação:** `/ProjetosTags/lista`

**Request:**
```json
{
  "Chave": 898,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 898,
    "Ordem": 8900,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosTags/lista",
    "Titulo": "Lista de Tags",
    "Grupo": "Projetos Tags",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \"\", // Termo de pesquisa para filtrar as tags\r\n    \"Ativo\": \"1\"\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": 12835,\r\n            \"Nome\": \"Alpha\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Tags

- **Chave:** 897
- **Método:** `POST`
- **Ação:** `/ProjetosTags`

**Request:**
```json
{
  "Chave": 897,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 897,
    "Ordem": 8901,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosTags",
    "Titulo": "Dados de uma Tags",
    "Grupo": "Projetos Tags",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única da tag para obter os dados\r\n}",
    "Response": "{\r\n    \"TProjetoTag\": {\r\n        \"Chave\": 22935,\r\n        \"Nome\": \"Delta\"\r\n    }\r\n}"
  }
}
```

---

### Salvar Tags (Completa)

- **Chave:** 900
- **Método:** `PUT`
- **Ação:** `/ProjetosTags`

**Request:**
```json
{
  "Chave": 900,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 900,
    "Ordem": 8902,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosTags",
    "Titulo": "Salvar Tags (Completa)",
    "Grupo": "Projetos Tags",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Chave única da tag (vazio para nova, valor para edição)\r\n    \"Nome\": \"Delta\" // Nome da tag\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Tags

- **Chave:** 899
- **Método:** `PUT`
- **Ação:** `/ProjetosTags`

**Request:**
```json
{
  "Chave": 899,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 899,
    "Ordem": 8903,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosTags",
    "Titulo": "Ativar/Desativar Tags",
    "Grupo": "Projetos Tags",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Chave única da tag para ativar/desativar\r\n    \"Ativo\": \"S\"\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Tags

- **Chave:** 896
- **Método:** `DELETE`
- **Ação:** `/ProjetosTags`

**Request:**
```json
{
  "Chave": 896,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 896,
    "Ordem": 8904,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/ProjetosTags",
    "Titulo": "Deletar Tags",
    "Grupo": "Projetos Tags",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única da tag a ser deletada\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Relatórios

### Lista de Relatórios

- **Chave:** 306
- **Método:** `POST`
- **Ação:** `/Relatorios/imprimir`

**Request:**
```json
{
  "Chave": 306,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 306,
    "Ordem": 6000,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Relatorios/imprimir",
    "Titulo": "Lista de Relatórios",
    "Grupo": "Relatórios",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\": \"\",\t//Chave do Relatório\r\n  \"APartirDe\": \"0\", //opcional\r\n  \"Total\": \"5000\" //opcional - consulte quais limite você tem direito por requisição :)\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Assunto\": \"Olá teste 1\"\r\n        },\r\n        {\r\n            \"Assunto\": \"Olá teste 1\"\r\n        },\r\n    ],\r\n    \"NomeRelatorio\":\"Teste\",\r\n    \"TipoRelatorio\":\"TChamado\",\r\n    \"colunas\": [\"Assunto\"],\r\n    \"total\": \"2\"\r\n}"
  }
}
```

---

## SLA

### Lista de SLA

- **Chave:** 156
- **Método:** `POST`
- **Ação:** `/SLA/lista`

**Request:**
```json
{
  "Chave": 156,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 156,
    "Ordem": 2900,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SLA/lista",
    "Titulo": "Lista de SLA",
    "Grupo": "SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um SLA

- **Chave:** 157
- **Método:** `POST`
- **Ação:** `/SLA`

**Request:**
```json
{
  "Chave": 157,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 157,
    "Ordem": 2901,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SLA",
    "Titulo": "Dados de um SLA",
    "Grupo": "SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TSLA\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar SLA (Simples)

- **Chave:** 902
- **Método:** `PUT`
- **Ação:** `/SLA`

**Request:**
```json
{
  "Chave": 902,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 902,
    "Ordem": 2902,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SLA",
    "Titulo": "Salvar SLA (Simples)",
    "Grupo": "SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TSLA\": {\r\n        \"Chave\": \"\", // Chave do SLA (vazio para novo, valor para edição)\r\n        \"Nome\": \"Delta\", // Nome do SLA\r\n        \"Atendimento\": \"4\", // Código da Jornada de Trabalho\r\n        \"SlaPrioridade\": [\r\n            \"4\"\r\n        ] // Prioridade do SLA \r\n    },\r\n    \"TPrimeiroAtendimento\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do primeiro atendimento (vazio para novo, valor para edição)\r\n            \"Sequencia\": \"1\", // Sequência do atendimento\r\n            \"CodStatus\": \"65\" // Código do status do atendimento\r\n        }\r\n    ],\r\n    \"TSegundoAtendimento\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do segundo atendimento (vazio para novo, valor para edição)\r\n            \"Sequencia\": \"1\", // Sequência do atendimento\r\n            \"CodStatus\": \"65\" // Código do status do atendimento\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar SLA

- **Chave:** 158
- **Método:** `PUT`
- **Ação:** `/SLA`

**Request:**
```json
{
  "Chave": 158,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 158,
    "Ordem": 2903,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SLA",
    "Titulo": "Ativar/Desativar SLA",
    "Grupo": "SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do SLA\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um SLA",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar SLA (Completa)

- **Chave:** 901
- **Método:** `PUT`
- **Ação:** `/SLA`

**Request:**
```json
{
  "Chave": 901,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 901,
    "Ordem": 2903,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SLA",
    "Titulo": "Salvar SLA (Completa)",
    "Grupo": "SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TSLA\": {\r\n        \"Chave\": \"\", // Chave do SLA (vazio para novo, valor para edição)\r\n        \"Nome\": \"Delta\", // Nome do SLA\r\n        \"Descricao\": \"Delta\", // Descrição do SLA\r\n        \"Atendimento\": \"5\", // Código da Jornada de Trabalho\r\n        \"Codcontrato\": \"12\", // Código do contrato vinculado\r\n        \"Pergrupo\": [\r\n            \"000035\",\r\n            \"000042\"\r\n        ], // Lista de códigos de grupos de permissão\r\n        \"SlaDepartamento\": [\r\n            \"000069\"\r\n        ], // Lista de códigos de departamentos\r\n        \"SlaLocal\": [\r\n            \"000005\"\r\n        ], // Lista de códigos de locais\r\n        \"SlaUsuarios\": [\r\n            \"113\"\r\n        ], // Lista de códigos de usuários\r\n        \"SlaUsuariosVips\": [\r\n            \"165\"\r\n        ], // Lista de códigos de usuários VIPs\r\n        \"SlaCategoria\": [\r\n            \"005503\"\r\n        ], // Lista de códigos de categorias\r\n        \"SlaCategoriaTipo\": [\r\n            \"000252\"\r\n        ], // Lista de códigos de tipos de categoria\r\n        \"SlaClienteTipoSuporte\": [\r\n            \"000061\"\r\n        ], // Lista de códigos de tipos de suporte do cliente\r\n        \"SlaGrupos\": [\r\n            \"000035\"\r\n        ], // Lista de códigos de grupos\r\n        \"SlaPrioridade\": [\r\n            \"000005\"\r\n        ], // Lista de códigos de prioridades\r\n        \"SlaSolicitacao\": [\r\n            \"000005\"\r\n        ], // Lista de códigos de solicitações\r\n        \"SlaTipoOcorrencia\": [\r\n            \"000008\"\r\n        ], // Lista de códigos de tipos de ocorrência\r\n        \"Donos\": [\r\n            \"31\"\r\n        ], // Lista de códigos dos donos do SLA\r\n        \"GrupoEmpresas\": [\r\n            \"000005\"\r\n        ], // Lista de códigos de grupos de empresas\r\n        \"SlaCliente\": [\r\n            \"32\"\r\n        ], // Lista de códigos de clientes\r\n        \"SlaIcs\": [\r\n            \"7\"\r\n        ] // Lista de códigos de ICs\r\n    },\r\n    \"TPrimeiroAtendimento\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do primeiro atendimento (vazio para novo, valor para edição)\r\n            \"Sequencia\": \"1\", // Sequência do atendimento\r\n            \"CodStatus\": \"65\", // Código do status do atendimento\r\n            \"NotOperador\": [\r\n                \"21\"\r\n            ], // Lista de códigos de operadores notificados\r\n            \"NotifOperadorRespCh\": \"on\", // Notifica operador responsável pelo chamado ('on' ou 'off')\r\n            \"NotifSolCh\": \"on\", // Notifica solicitante do chamado ('on' ou 'off')\r\n            \"NotifSolObsCh\": \"on\", // Notifica solicitante sobre observação do chamado ('on' ou 'off')\r\n            \"NotifOpObsCh\": \"on\", // Notifica operador sobre observação do chamado ('on' ou 'off')\r\n            \"SmsOperador\": [\r\n                \"21\"\r\n            ], // Lista de códigos de operadores para SMS\r\n            \"TransOperador\": \"21\", // Código do operador para transferência\r\n            \"TransGrupo\": \"000035\" // Código do grupo para transferência\r\n        }\r\n    ],\r\n    \"TSegundoAtendimento\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do segundo atendimento (vazio para novo, valor para edição)\r\n            \"Sequencia\": \"1\", // Sequência do atendimento\r\n            \"CodStatus\": \"65\", // Código do status do atendimento\r\n            \"NotOperador\": [\r\n                \"21\"\r\n            ], // Lista de códigos de operadores notificados\r\n            \"NotifOperadorRespCh\": \"on\", // Notifica operador responsável pelo chamado ('on' ou 'off')\r\n            \"NotifSolCh\": \"on\", // Notifica solicitante do chamado ('on' ou 'off')\r\n            \"NotifSolObsCh\": \"on\", // Notifica solicitante sobre observação do chamado ('on' ou 'off')\r\n            \"NotifOpObsCh\": \"on\", // Notifica operador sobre observação do chamado ('on' ou 'off')\r\n            \"SmsOperador\": [\r\n                \"21\"\r\n            ], // Lista de códigos de operadores para SMS\r\n            \"TransOperador\": \"21\", // Código do operador para transferência\r\n            \"TransGrupo\": \"000035\" // Código do grupo para transferência\r\n        }\r\n    ],\r\n    \"TExtras\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do extra (vazio para novo, valor para edição)\r\n            \"CodExtra\": \"8359\" // Código do Campo extra\r\n        }\r\n    ],\r\n    \"TOpGrupo\": [\r\n        {\r\n            \"Chave\": \"\", // Chave do grupo de operação (vazio para novo, valor para edição)\r\n            \"CodGrupo\": \"000035\", // Código do grupo de operação\r\n            \"Sequencia\": \"1\", // Sequência do grupo de operação\r\n            \"CodStatus\": \"65\" // Código do status do grupo de operação\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar SLA

- **Chave:** 159
- **Método:** `DELETE`
- **Ação:** `/SLA`

**Request:**
```json
{
  "Chave": 159,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 159,
    "Ordem": 2904,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/SLA",
    "Titulo": "Deletar SLA",
    "Grupo": "SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do SLA\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um SLA",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Slide Show

### Lista Slide Show

- **Chave:** 905
- **Método:** `POST`
- **Ação:** `/SlideShow/lista`

**Request:**
```json
{
  "Chave": 905,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 905,
    "Ordem": 8800,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SlideShow/lista",
    "Titulo": "Lista Slide Show",
    "Grupo": "Slide Show",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \" \", // Parâmetro de pesquisa (opcional)\r\n    \"Ativo\": \"1\" // Filtra apenas os ativos\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000001\",\r\n            \"Nome\": \"Zeta\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de Slide Show

- **Chave:** 904
- **Método:** `POST`
- **Ação:** `/SlideShow`

**Request:**
```json
{
  "Chave": 904,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 904,
    "Ordem": 8801,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SlideShow",
    "Titulo": "Dados de Slide Show",
    "Grupo": "Slide Show",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave do Slide Show para obter detalhes\r\n}",
    "Response": "{\r\n    \"TSlideShow\": {\r\n        \"Chave\": \"000001\",\r\n        \"Nome\": \"Beta\",\r\n        \"Operadores\": \"[{ '4' : 'Carlos Souza - Carlos.Souza@empresa.com' }]\"\r\n    },\r\n    \"TSlideShowConfiguracoes\": [\r\n        {\r\n            \"Chave\": 1,\r\n            \"Tipo\": \"Chamados\",\r\n            \"Url\": \" \",\r\n            \"Filtro\": \" \",\r\n            \"Valor\": \"0.00\",\r\n            \"Agrupa\": \" \",\r\n            \"Ordem\": 1,\r\n            \"TipoExibicao\": 0,\r\n            \"Time\": 20,\r\n            \"Top\": 15,\r\n            \"CodRelatorioTemp\": \"[{ '2' : 'Chamados em Aberto' }]\"\r\n        }\r\n    ]\r\n}"
  }
}
```

---

### Salvar Slide Show (Completa)

- **Chave:** 907
- **Método:** `PUT`
- **Ação:** `/SlideShow`

**Request:**
```json
{
  "Chave": 907,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 907,
    "Ordem": 8802,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SlideShow",
    "Titulo": "Salvar Slide Show (Completa)",
    "Grupo": "Slide Show",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TSlideShow\": {\r\n        \"Chave\": \" \", // Chave única do Slide Show (vazio para novo, valor para edição)\r\n        \"Nome\": \"Delta\", // Nome do Slide Show\r\n        \"Grupos\": [\r\n            \"000035\"\r\n        ], // Lista de códigos dos grupos vinculados ao Slide Show\r\n        \"Operadores\": [\r\n            \"4\"\r\n        ] // Lista de códigos dos operadores vinculados ao Slide Show\r\n    },\r\n    \"TSlideShowConfiguracoes\": [\r\n        {\r\n            \"Chave\": \" \", // Chave única da configuração (vazio para novo, valor para edição)\r\n            \"Tipo\": \"Chamados\", // Tipo de informação exibida (ex: Chamados, Tarefas, Contratos, ICs, Inventarios, Depesas, Avaliacoes, Pontos)\r\n            \"TipoExibicao\": \"\", // 0 - Blocos, 1 - Barras, 2 - Donuts\r\n            \"Url\": \" \", // URL de origem dos dados (opcional)\r\n            \"CodRelatorio\": \"2\", // Código do relatório vinculado\r\n            \"Ordem\": \"1\", // Ordem de exibição, '1' = Decrescente, '0' = Crescente\r\n            \"Time\": \"20\", // Tempo de exibição em segundos\r\n            \"Top\": \"15\" // Quantidade máxima de itens exibidos\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Slide Show

- **Chave:** 906
- **Método:** `PUT`
- **Ação:** `/SlideShow`

**Request:**
```json
{
  "Chave": 906,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 906,
    "Ordem": 8803,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SlideShow",
    "Titulo": "Ativar/Desativar Slide Show",
    "Grupo": "Slide Show",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \", // Chave do Slide Show a ser ativado/desativado\r\n    \"Ativo\": \"S\" // Define se está ativo (S) ou inativo (N)\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Slide Show

- **Chave:** 903
- **Método:** `DELETE`
- **Ação:** `/SlideShow`

**Request:**
```json
{
  "Chave": 903,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 903,
    "Ordem": 8804,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/SlideShow",
    "Titulo": "Deletar Slide Show",
    "Grupo": "Slide Show",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \" \" // Chave do Slide Show a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Solicitantes

### Lista de Solicitantes

- **Chave:** 194
- **Método:** `POST`
- **Ação:** `/Usuarios/lista`

**Request:**
```json
{
  "Chave": 194,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 194,
    "Ordem": 3700,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Usuarios/lista",
    "Titulo": "Lista de Solicitantes",
    "Grupo": "Solicitantes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Pesquisa por nome do solicitante, nome fantasia ou email\r\n  \"Ativo\": \"S\",\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Colunas\":\t//Colunas a serem exibidas, Caso não seja enviado trará todas \t\r\n  {\r\n\t\"Chave\"\t\t:\t\"on\",\t//Chave do solicitante\r\n\t\"CodigoCliente\"\t:\t\"on\", \t//Chave do Cliente\r\n\t\"Cliente\"\t:\t\"on\",\t//Cliente ao qual o solicitante está vinculado\r\n\t\"Email\"\t\t:\t\"on\",\r\n\t\"Nome\"\t\t:\t\"on\",\r\n\t\"Sobrenome\"\t:\t\"on\"\r\n  }\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n\t{\r\n\t\t\"Chave\":81,\r\n\t\t\"Cliente\":\"Desk Manager\",\r\n\t\t\"Email\":\"raul.fabre@deskmanager.com.br\",\r\n\t\t\"Nome\":\"Raul\",\r\n\t\t\"Sobrenome\":\"Fabre\"\r\n\t}\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Solicitante

- **Chave:** 195
- **Método:** `POST`
- **Ação:** `/Usuarios`

**Request:**
```json
{
  "Chave": 195,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 195,
    "Ordem": 3701,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Usuarios",
    "Titulo": "Dados de um Solicitante",
    "Grupo": "Solicitantes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TCliente\": {\r\n    \"Chave\": 456,\r\n    \"Cliente\": [\t//Chave e nome do cliente vinculado ao solicitante\r\n      {\r\n        \"id\": \"127\",\t\r\n        \"text\": \"1245\"\r\n      }\r\n    ],\r\n    \"Email\": \"felipe.junior@deskmanager.com.br\",\r\n    \"Nome\": \"Felipe\",\r\n    \"Sobrenome\": \"Junior\",\r\n    \"Departamento\": [\t//Chave e nome do departamento\r\n      {\r\n        \"id\": \"56\",\r\n        \"text\": \"TI\"\r\n      }\r\n    ],\r\n    \"Local\": [\t//Chave e nome do local\r\n      {\r\n        \"id\": \"50\",\r\n        \"text\": \"ESCRITORIO\"\r\n      }\r\n    ],\r\n    \"CentroCusto\":[],\t//Chave e nome do centro de custo\r\n    \"CentroCustoAdicional\":[],\t//Chave e nome dos centros de custo adicionais\r\n    \"Telefone\": \"\",\r\n    \"Ramal\": \"\",\r\n    \"Aniversario\": \"16-02\",\r\n    \"Observacao\": \"\",\r\n    \"LoginAd\": \"\",\r\n    \"AdmAtivo\": \"S\",\t//Se é administrador\r\n    \"GerenteAtivo\": \"N\",\t//Se é Gerente\r\n    \"OcultaUser\": \"N\",\t//Se Oculta o Solicitante na lista de abertura de chamado dos operadores\r\n    \"CriaUsuarioAtivo\": \"S\",\t//Se pode criar outros solicitantes\r\n    \"AprovaChamadoAtivo\": \"N\",\t//Se ao aprovar o chamado libera o atendimento\r\n    \"VipAtivo\": \"N\",\t//Se é um solicitante VIP\r\n    \"VisualizaSLAContratoAtivo\": \"N\",\t//Se visualiza o SLA de contrato no portal do cliente\r\n    \"EmailDepLocalAtivo\": \"N\",\t//Se recebe email de atendimentos de outros solicitantes\r\n    \"EmailSuporteAtivo\": \"S\",\t//Se recebe email dos próprios atendimentos\r\n    \"ObservadorPortal\": \"N\", //  Permitir adicionar Observadores no Portal do Solicitante\r\n    \"UnificarMulti\": \"N\", // Unificar Portal\r\n    \"AprovadorGeral\": \"N\", // Aprovação Inter-Empresa\r\n    \"AprovadorGrupoEmpresa\": \"N\", // Aprovador de Grupo de Empresas\r\n    \"SatisfacaoEmailAtivo\": \"S\",\t//Se está marcado para receber pesquisa de satisfação\r\n    \"SatisfacaoObrigAtivo\": \"N\",\t//Se Obriga Responder a Pesquisa de Satisfação para Abrir novos Chamados\r\n    \"NotificacaoAtivo\": \"S\",\t\r\n    \"SMSAtivo\": \"N\",\r\n    \"SMSNumero\": \"\",\t//Número para recebimento de SMS\r\n    \"GoogleAtivo\": \"S\",\t//Se pode se logar no sistema utilizando o google\r\n    \"MicrosoftAtivo\": \"S\",\t//Se pode se logar no sistema utilizando a microsoft\r\n    \"AlteradPessoaisAtivo\": \"S\",\r\n    \"MudarSenhaAtivo\": \"N\",\r\n    \"Cep\": \"\",\r\n    \"Endereco\": \"\",\r\n    \"Numero\": \"0\",\r\n    \"Complemento\": \"\",\r\n    \"Bairro\": \"\",\r\n    \"Cidade\": \"\",\r\n    \"Uf\": \"\"\r\n  },\r\n  \"TCampoExtraGeral\": {\t//Campos Extras Preenchidos do Solicitante\r\n        \"_6747\": \"Categoria B\",\r\n        \"_12721\": \"Sim\"\t//Código do Campo Extra : Valor do Campo Extra\r\n    }\r\n}"
  }
}
```

---

### SSO - URL de Login do Portal do Solicitante

- **Chave:** 196
- **Método:** `POST`
- **Ação:** `/Usuarios/sso`

**Request:**
```json
{
  "Chave": 196,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 196,
    "Ordem": 3702,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Usuarios/sso",
    "Titulo": "SSO - URL de Login do Portal do Solicitante",
    "Grupo": "Solicitantes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Email\":\"\" //Email do solicitante\r\n}",
    "Response": "//se sucesso retorna a url para o login do portal Exemplo: {\"url\":\"string\"}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Solicitantes (Simples)

- **Chave:** 909
- **Método:** `PUT`
- **Ação:** `/Usuarios`

**Request:**
```json
{
  "Chave": 909,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 909,
    "Ordem": 3703,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Usuarios",
    "Titulo": "Salvar Solicitantes (Simples)",
    "Grupo": "Solicitantes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TUsuario\": {\r\n        \"Chave\": \"\", // Chave única do solicitante (vazio para novo, valor para edição)\r\n        \"CodCliente\": \"33\", // Código do cliente vinculado\r\n        \"Email\": \"Solicitante-Simples@dominio.com\", // E-mail do solicitante\r\n        \"Senha\": \"Senha123*\", // Senha de acesso\r\n        \"ConfirmaSenha\": \"Senha123*\", // Confirmação da senha\r\n        \"Nome\": \"Omega\", // Nome do solicitante\r\n        \"Sobrenome\": \"simples\", // Sobrenome do solicitante\r\n        \"CodDepartamento\": \"000068\", // Código do departamento\r\n        \"CodLocal\": \"000005\", // Código do local\r\n        \"Idioma\": \"pt_br\" // Idioma preferencial\r\n    }\r\n}\r\n\r\n//OPÇÕES DE IDIOMA\r\n// pt_br => Português (Brasil)\r\n// pt => Português\r\n// en_us => Inglês\r\n// es_es => Espanhol\r\n// de => Alemão\r\n// it => Italiano\r\n// ru => Russo\r\n// fr => Francês\r\n// ja => Japonês\r\n// zh => Chinês\r\n// hi => Hindi\r\n// ar => Árabe\r\n// bn => Bengali",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Solicitantes (Completa)

- **Chave:** 908
- **Método:** `PUT`
- **Ação:** `/Usuarios`

**Request:**
```json
{
  "Chave": 908,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 908,
    "Ordem": 3704,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Usuarios",
    "Titulo": "Salvar Solicitantes (Completa)",
    "Grupo": "Solicitantes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TUsuario\": {\r\n        \"Chave\": \"\", // Chave única do solicitante (vazio para novo, valor para edição)\r\n        \"CodCliente\": \"33\", // Código do cliente vinculado\r\n        \"Email\": \"Solicitante-Simples@dominio.com\", // E-mail do solicitante\r\n        \"Senha\": \"Senha123*\", // Senha de acesso\r\n        \"ConfirmaSenha\": \"Senha123*\", // Confirmação da senha\r\n        \"Nome\": \"Gamma\", // Nome do solicitante\r\n        \"Sobrenome\": \"Completa\", // Sobrenome do solicitante\r\n        \"CodDepartamento\": \"000068\", // Código do departamento\r\n        \"CodLocal\": \"000005\", // Código do local\r\n        \"Telefone\": \"12345677\", // Telefone do solicitante\r\n        \"Ramal\": \"123\", // Ramal do solicitante\r\n        \"SMS\": \"55119123456789\", // Número para SMS\r\n        \"Telegram\": \"nickname\", // Nickname do Telegram\r\n        \"Prioridade\": \"1\", // Prioridade do solicitante\r\n        \"CodCentroCusto\": \"11\", // Código do centro de custo\r\n        \"CodCentroCustoAdicional\": [\r\n            \"11\"\r\n        ], // Lista de códigos de centros de custo adicionais\r\n        \"NascDia\": \"01\", // Dia de nascimento\r\n        \"NascMes\": \"06\", // Mês de nascimento\r\n        \"Observacao\": \"Observação\", // Observação adicional\r\n        \"DominiosPermitidos\": [\r\n            \"deskmanager.com\"\r\n        ], // Lista de domínios permitidos para e-mail\r\n        \"LoginAd\": \"Login Ad\", // Login do Active Directory\r\n        \"Discord\": \"authorTag Discord\", // Tag do Discord\r\n        \"Idioma\": \"pt_br\", // Idioma preferencial\r\n        \"AdmAtivo\": \"on\", // Administrador ativo ('on' ou 'off') Lembrando que se estar ativado o GerenteAtivo tem que estar Off\r\n        \"GerenteAtivo\": \"on\", // Gerente ativo ('on' ou 'off') Lembrando que se estar ativado o AdmAtivo tem que estar Off\r\n        \"VipAtivo\": \"on\", // VIP ativo ('on' ou 'off')\r\n        \"AprovaChamadoAtivo\": \"on\", // Aprovador Superior ('on' ou 'off')\r\n        \"AprovadorGeral\": \"off\", // Aprovação Inter-Empresa ('on' ou 'off')\r\n        \"AprovadorGrupoEmpresa\": \"on\", // Aprovador de Grupo de Empresas ('on' ou 'off')\r\n        \"OcultaUser\": \"on\", // Ocultar este Solicitante da Lista de Abertura para Operadores ('on' ou 'off')\r\n        \"CriaUsuarioAtivo\": \"on\", // Permitir criação de novos Solicitantes no Portal de Solicitantes ('on' ou 'off')\r\n        \"ObservadorPortal\": \"on\", // Permitir adicionar Observadores no Portal do Solicitante ('on' ou 'off')\r\n        \"VisualizaSLAContratoAtivo\": \"on\", // Visualizar SLAs Contratuais no Portal do Solicitante('on' ou 'off')\r\n        \"VisualizaSLASemContratoAtivo\": \"on\", // Visualizar SLAs Internos no Portal do Solicitante ('on' ou 'off')\r\n        \"UnificarMulti\": \"on\", // Unificar Visualização de Portal do Solicitante para Multi-Empresa ('on' ou 'off')\r\n        \"EmailSuporteAtivo\": \"on\", // Receber Emails de Abertura e Interação dos meus Chamados ('on' ou 'off')\r\n        \"EmailDepLocalAtivo\": \"on\", // Receber Emails de Abertura e Interação de Chamados de outros Solicitantes desta Empresa ('on' ou 'off')\r\n        \"Aberfecmail\": \"on\", // Abertura de chamado por e-mail ('on' ou 'off')\r\n        \"SatisfacaoEmailAtivo\": \"on\", // Receber Pesquisa de Satisfação por Email e pelos Canais de Conversa para este Solicitante ('on' ou 'off')\r\n        \"SatisfacaoObrigAtivo\": \"on\", // Obrigar resposta da Pesquisa de Satisfação para abertura de novos Chamados ('on' ou 'off')\r\n        \"NotificacaoAtivo\": \"on\", // Receber Emails de Notificações para este Solicitante ('on' ou 'off')\r\n        \"SMSAtivo\": \"on\", // Receber SMS de Abertura e Interação de Chamados para este Solicitante ('on' ou 'off')\r\n        \"MudarSenhaAtivo\": \"on\", // Forçar a Mudança de Senha para este Solicitante('on' ou 'off')\r\n        \"AlteradPessoaisAtivo\": \"on\", // Permitir que este Solicitante atualize seus dados pessoais no Portal do Solicitante ('on' ou 'off')\r\n        \"GoogleAtivo\": \"on\", // Ativar o acesso via Conta Google para este Solicitante ('on' ou 'off')\r\n        \"MicrosoftAtivo\": \"on\", // Ativar o acesso via Conta Microsoft para este Solicitante ('on' ou 'off')\r\n        \"BloqLoginLocal\": \"on\", // Bloquear o Login Local com a conta do BlueMatrix Ltda para este Solicitante('on' ou 'off')\r\n        \"Cep\": \"08715-000\", // CEP do solicitante\r\n        \"Endereco\": \"Rua Exemplo\", // Endereço do solicitante\r\n        \"Numero\": \"123\", // Número do endereço\r\n        \"Complemento\": \"1\", // Complemento do endereço\r\n        \"Bairro\": \"Centro\", // Bairro\r\n        \"Cidade\": \"Mogi das Cruzes\", // Cidade\r\n        \"Uf\": \"SP\", // Unidade federativa\r\n        \"BoasVindas\": \"off\" // Mensagem de boas-vindas ('on' ou 'off')\r\n    },\r\n    \"TCampoExtraGeral\": {\r\n        \"16875\": \"1\" // Campo extra geral (personalizável)\r\n    }\r\n}\r\n\r\n\r\n//OPÇÕES DE IDIOMA\r\n// pt_br => Português (Brasil)\r\n// pt => Português\r\n// en_us => Inglês\r\n// es_es => Espanhol\r\n// de => Alemão\r\n// it => Italiano\r\n// ru => Russo\r\n// fr => Francês\r\n// ja => Japonês\r\n// zh => Chinês\r\n// hi => Hindi\r\n// ar => Árabe\r\n// bn => Bengali",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Solicitante

- **Chave:** 198
- **Método:** `PUT`
- **Ação:** `/Usuarios`

**Request:**
```json
{
  "Chave": 198,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 198,
    "Ordem": 3705,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Usuarios",
    "Titulo": "Ativar/Desativar Solicitante",
    "Grupo": "Solicitantes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //Chave do solicitante\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um solicitante",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Definir Solicitante como Padrão

- **Chave:** 199
- **Método:** `PUT`
- **Ação:** `/Usuarios/configuracoes`

**Request:**
```json
{
  "Chave": 199,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 199,
    "Ordem": 3706,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Usuarios/configuracoes",
    "Titulo": "Definir Solicitante como Padrão",
    "Grupo": "Solicitantes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"89,332\", //Chave(s) do(s) solicitantes a serem atualizados.\r\n  \"TUsuario\":{\r\n    \"OptPadraoEnvioEmail\":\"S\" //Obrigatório ser enviado como S para realizar a atualização\r\n  }\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um solicitante",
    "Response": "//se sucesso retorna {\"root\":\"Pronto\"}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Solicitante

- **Chave:** 200
- **Método:** `DELETE`
- **Ação:** `/Usuarios`

**Request:**
```json
{
  "Chave": 200,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 200,
    "Ordem": 3707,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Usuarios",
    "Titulo": "Deletar Solicitante",
    "Grupo": "Solicitantes",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //Chave do solicitante\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um solicitante",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Solicitações

### Lista de Solicitações

- **Chave:** 48
- **Método:** `POST`
- **Ação:** `/Solicitacoes/lista`

**Request:**
```json
{
  "Chave": 48,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 48,
    "Ordem": 800,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Solicitacoes/lista",
    "Titulo": "Lista de Solicitações",
    "Grupo": "Solicitações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Filtro\":[\r\n        {\r\n            \"Telefone\": \"\"\r\n        }\r\n  ],\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Solicitações

- **Chave:** 49
- **Método:** `POST`
- **Ação:** `/Solicitacoes`

**Request:**
```json
{
  "Chave": 49,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 49,
    "Ordem": 801,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Solicitacoes",
    "Titulo": "Dados de uma Solicitações",
    "Grupo": "Solicitações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TSolicitacao\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"TELEFONE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Solicitação (Simples)

- **Chave:** 50
- **Método:** `PUT`
- **Ação:** `/Solicitacoes`

**Request:**
```json
{
  "Chave": 50,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 50,
    "Ordem": 802,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Solicitacoes",
    "Titulo": "Salvar Solicitação (Simples)",
    "Grupo": "Solicitações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TSolicitacao\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"TELEFONE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Solicitações

- **Chave:** 51
- **Método:** `PUT`
- **Ação:** `/Solicitacoes`

**Request:**
```json
{
  "Chave": 51,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 51,
    "Ordem": 803,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Solicitacoes",
    "Titulo": "Ativar/Desativar Solicitações",
    "Grupo": "Solicitações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do solicitacao\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um solicitacao",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Solicitações

- **Chave:** 52
- **Método:** `DELETE`
- **Ação:** `/Solicitacoes`

**Request:**
```json
{
  "Chave": 52,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 52,
    "Ordem": 804,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Solicitacoes",
    "Titulo": "Deletar Solicitações",
    "Grupo": "Solicitações",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do solicitação\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um solicitação",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Squads

### Lista de Squads

- **Chave:** 912
- **Método:** `POST`
- **Ação:** `/Squads/lista`

**Request:**
```json
{
  "Chave": 912,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 912,
    "Ordem": 8700,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Squads/lista",
    "Titulo": "Lista de Squads",
    "Grupo": "Squads",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \"\",\r\n    \"Ativo\": \"1\"\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000009\",\r\n            \"Nome\": \"Kappa\",\r\n            \"NomeProjeto\": \"Projeto Completo\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Squads

- **Chave:** 911
- **Método:** `POST`
- **Ação:** `/Squads/`

**Request:**
```json
{
  "Chave": 911,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 911,
    "Ordem": 8701,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Squads/",
    "Titulo": "Dados de um Squads",
    "Grupo": "Squads",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única do squad para obter os dados\r\n}",
    "Response": "{\r\n    \"TSquad\": {\r\n        \"Chave\": \"000009\",\r\n        \"Nome\": \"Delta\",\r\n        \"PerOperadorTmp\": \"21\",\r\n        \"jPerOperador\": \"[{'Chave':21,'Nome':'Gamma'}\"\r\n    }\r\n}"
  }
}
```

---

### Salvar Squads (Simples)

- **Chave:** 915
- **Método:** `PUT`
- **Ação:** `/Squads`

**Request:**
```json
{
  "Chave": 915,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 915,
    "Ordem": 8702,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Squads",
    "Titulo": "Salvar Squads (Simples)",
    "Grupo": "Squads",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TSquad\": {\r\n        \"Chave\": \"\", // Chave única do squad (vazio para novo, valor para edição)\r\n        \"Nome\": \"Beta\", // Nome do squad\r\n        \"CodProjeto\": \"25\", // Código do projeto ao qual o squad pertence\r\n        \"PerOperador\": [\r\n            \"21\"\r\n        ] // Lista de códigos dos operadores pertencentes ao squad\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Squads (Completa)

- **Chave:** 914
- **Método:** `PUT`
- **Ação:** `/Squads`

**Request:**
```json
{
  "Chave": 914,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 914,
    "Ordem": 8703,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Squads",
    "Titulo": "Salvar Squads (Completa)",
    "Grupo": "Squads",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TSquad\": {\r\n        \"Chave\": \"\", // Chave única do squad (vazio para novo, valor para edição)\r\n        \"Nome\": \"Beta\", // Nome do squad\r\n        \"CodProjeto\": \"25\", // Código do projeto ao qual o squad pertence\r\n        \"PerOperador\": [\r\n            \"21\"\r\n        ] // Lista de códigos dos operadores pertencentes ao squad\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Squads

- **Chave:** 913
- **Método:** `PUT`
- **Ação:** `/Squads`

**Request:**
```json
{
  "Chave": 913,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 913,
    "Ordem": 8704,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Squads",
    "Titulo": "Ativar/Desativar Squads",
    "Grupo": "Squads",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Chave única do squad para ativar/desativar\r\n    \"Ativo\": \"S\"\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Squads

- **Chave:** 910
- **Método:** `DELETE`
- **Ação:** `/Squads`

**Request:**
```json
{
  "Chave": 910,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 910,
    "Ordem": 8705,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Squads",
    "Titulo": "Deletar Squads",
    "Grupo": "Squads",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única do squad a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Status

### Lista de Status

- **Chave:** 43
- **Método:** `POST`
- **Ação:** `/Status/lista`

**Request:**
```json
{
  "Chave": 43,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 43,
    "Ordem": 700,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Status/lista",
    "Titulo": "Lista de Status",
    "Grupo": "Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Sequencia\": \"000121\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Status

- **Chave:** 44
- **Método:** `POST`
- **Ação:** `/Status`

**Request:**
```json
{
  "Chave": 44,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 44,
    "Ordem": 701,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Status",
    "Titulo": "Dados de um Status",
    "Grupo": "Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TStatus\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"ANDAMENTO\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Status (Simples)

- **Chave:** 917
- **Método:** `PUT`
- **Ação:** `/Status`

**Request:**
```json
{
  "Chave": 917,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 917,
    "Ordem": 702,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Status",
    "Titulo": "Salvar Status (Simples)",
    "Grupo": "Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TStatus\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Nome\": \"Beta\" // Nome do status\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Status (Completa)

- **Chave:** 916
- **Método:** `PUT`
- **Ação:** `/Status`

**Request:**
```json
{
  "Chave": 916,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 916,
    "Ordem": 703,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Status",
    "Titulo": "Salvar Status (Completa)",
    "Grupo": "Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TStatus\": {\r\n        \"Chave\": \" \", // Se vazio, cria um novo registro\r\n        \"Nome\": \"Zeta\", // Nome do status\r\n        \"Descricao\": \"Omega\", // Descrição do status\r\n        \"CodFrasePronta\": \"000004\", // Código da frase pronta vinculada\r\n        \"FrasePronta\": \" \", // Texto da frase pronta\r\n        \"Pergrupo\": [\r\n            \"000005\"\r\n        ], // Lista de códigos dos grupos que podem visualizar o status\r\n        \"PerTipoOcorrencia\": [\r\n            \"000010\"\r\n        ], // Lista de códigos dos tipos de ocorrência vinculados\r\n        \"TipoOcorrencia\": \" \", // Tipo de ocorrência (opcional)\r\n        \"PerAutocat\": [\r\n            \"8017\"\r\n        ], // Lista de códigos das auto-categorias vinculadas\r\n        \"AutoCategorias\": \" \", // Auto-categorias vinculadas (opcional)\r\n        \"HashTag\": \"#hashtag\", // Hashtag associada ao status\r\n        \"Transferir\": \"on\", // Permite transferência (on/off)\r\n        \"ObrigarTransferencia\": \"on\", // Obriga transferência (on/off)\r\n        \"AguardarTerceiros\": \"on\", // Aguardar terceiros (on/off)\r\n        \"ObrigarAguardarTerceiros\": \"on\", // Obrigar aguardar terceiros (on/off)\r\n        \"EmailApenasTerceiros\": \"on\", // Enviar e-mail apenas para terceiros (on/off)\r\n        \"PausaSla\": \"on\", // Pausa SLA (on/off)\r\n        \"RetornaSla\": \"on\", // Retorna SLA (on/off)\r\n        \"EnviaEmail\": \"on\", // Envia e-mail (on/off)\r\n        \"InteracaoLib\": \"on\", // Libera interação (on/off)\r\n        \"ObrigarAnexos\": \"on\", // Obriga anexos (on/off)\r\n        \"StatusLiberaAtendimento\": \"0\", // '0' = Não Marcar, '1' = Tempo de Atendimento, '2' = Tempo de Solução\r\n        \"NomeEnUs\": \"Name - English\", // Nome em inglês\r\n        \"DescricaoEnUs\": \"Campo de Descrição - English\", // Descrição em inglês\r\n        \"CodFpIng\": \" \", // Código da frase pronta em inglês\r\n        \"NomeEs\": \"Nombre - Espanol\", // Nome em espanhol\r\n        \"DescricaoEs\": \"Campo de Descrição - Espanol\", // Descrição em espanhol\r\n        \"CodFpEs\": \" \", // Código da frase pronta em espanhol\r\n        \"ReaplicarSLA\": \"off\", // Reaplicar SLA (on/off)\r\n        \"AgendamentoStatus\": \"off\", // Agendamento de status (on/off)\r\n        \"AgendamentoNotOperador\": \"off\", // Notificar operador no agendamento (on/off)\r\n        \"PerDupAgendamento\": \"off\" // Permitir agendamento duplicado (on/off)\r\n    },\r\n    \"TStatusSequencia\": [\r\n        {\r\n            \"Chave\": \" \", // Chave da sequência\r\n            \"CodGrupo\": [\r\n                \"000036\"\r\n            ], // Código do grupo\r\n            \"CodStatus\": \"000001\", // Código do status\r\n            \"CodAutoCat\": [\r\n                \"8020\"\r\n            ] // Código da auto-categoria\r\n        }\r\n    ],\r\n    \"TStatusRestricao\": [\r\n        {\r\n            \"Chave\": \" \", // Chave da restrição\r\n            \"CodGrupo\": \"000005\", // Código do grupo\r\n            \"QtdChamado\": \"2\" // Quantidade de chamados permitidos\r\n        }\r\n    ],\r\n    \"TStatusFrasePronta\": [\r\n        {\r\n            \"Chave\": \" \", // Chave da frase pronta\r\n            \"CodGrupo\": \"000005\", // Código do grupo\r\n            \"CodFrase\": \"000005\" // Código da frase\r\n        }\r\n    ],\r\n    \"TStatusObrigAnexo\": [\r\n        {\r\n            \"Chave\": \" \", // Se vazio, cria um novo registro\r\n            \"CodGrupo\": \"39\", // Código do grupo\r\n            \"CodAutoCategoria\": \"8032\", // Código da auto-categoria\r\n            \"AlertaAnexos\": \"Alerta Anexo Personalizado\", // Mensagem de alerta para anexos\r\n            \"QtdAnexos\": \"1\" // Quantidade mínima de anexos obrigatórios\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Status

- **Chave:** 46
- **Método:** `PUT`
- **Ação:** `/Status`

**Request:**
```json
{
  "Chave": 46,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 46,
    "Ordem": 704,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Status",
    "Titulo": "Ativar/Desativar Status",
    "Grupo": "Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do status\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um status",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Status

- **Chave:** 47
- **Método:** `DELETE`
- **Ação:** `/Status`

**Request:**
```json
{
  "Chave": 47,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 47,
    "Ordem": 705,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Status",
    "Titulo": "Deletar Status",
    "Grupo": "Status",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do status\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um status",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Status ICs

### Lista de Status de ICs

- **Chave:** 136
- **Método:** `POST`
- **Ação:** `/StatusICs/lista`

**Request:**
```json
{
  "Chave": 136,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 136,
    "Ordem": 2500,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusICs/lista",
    "Titulo": "Lista de Status de ICs",
    "Grupo": "Status ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\", \r\n  \"Ativo\": \"\", //S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\" //true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"EM PRODUÇÃO\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Status de ICs

- **Chave:** 137
- **Método:** `POST`
- **Ação:** `/StatusICs`

**Request:**
```json
{
  "Chave": 137,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 137,
    "Ordem": 2501,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusICs",
    "Titulo": "Dados de um Status de ICs",
    "Grupo": "Status ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //Campo obrigatório\r\n}",
    "Response": "{\r\n  \"TStatusIC\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"EM PRODUÇÃO\"\r\n  }\r\n}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Status de ICs (Simples)

- **Chave:** 138
- **Método:** `PUT`
- **Ação:** `/StatusICs`

**Request:**
```json
{
  "Chave": 138,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 138,
    "Ordem": 2502,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusICs",
    "Titulo": "Salvar Status de ICs (Simples)",
    "Grupo": "Status ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TStatusIC\": {\r\n    \"Chave\": \"\", //Se vazio cria registro\r\n    \"Nome\": \"EM MANUTENÇÃO\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Status ICs (Completa)

- **Chave:** 918
- **Método:** `PUT`
- **Ação:** `/StatusICs`

**Request:**
```json
{
  "Chave": 918,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 918,
    "Ordem": 2503,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusICs",
    "Titulo": "Salvar Status ICs (Completa)",
    "Grupo": "Status ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TStatusIC\": {\r\n        \"Chave\": \" \", // Chave única do status de IC (vazio para novo, valor para edição)\r\n        \"Nome\": \"Alpha\", // Nome do status de IC\r\n        \"Tipo\": \"0\" // 0 = Operacional, 1 = Alerta, 2 = Analise, 3 = Manutencao, 4 = Danificado\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Status de ICs

- **Chave:** 139
- **Método:** `PUT`
- **Ação:** `/StatusICs`

**Request:**
```json
{
  "Chave": 139,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 139,
    "Ordem": 2504,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusICs",
    "Titulo": "Ativar/Desativar Status de ICs",
    "Grupo": "Status ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do status ic\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um status ic",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Status de ICs

- **Chave:** 140
- **Método:** `DELETE`
- **Ação:** `/StatusICs`

**Request:**
```json
{
  "Chave": 140,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 140,
    "Ordem": 2505,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusICs",
    "Titulo": "Deletar Status de ICs",
    "Grupo": "Status ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do status ic\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um status ic",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Status de SLA

### Lista de Status de SLA

- **Chave:** 160
- **Método:** `POST`
- **Ação:** `/StatusSla/lista`

**Request:**
```json
{
  "Chave": 160,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 160,
    "Ordem": 3000,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusSla/lista",
    "Titulo": "Lista de Status de SLA",
    "Grupo": "Status de SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Status de SLA

- **Chave:** 161
- **Método:** `POST`
- **Ação:** `/StatusSla`

**Request:**
```json
{
  "Chave": 161,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 161,
    "Ordem": 3001,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusSla",
    "Titulo": "Dados de um Status de SLA",
    "Grupo": "Status de SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TStatusSla\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Status de SLA (Simples)

- **Chave:** 920
- **Método:** `PUT`
- **Ação:** `/StatusSla`

**Request:**
```json
{
  "Chave": 920,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 920,
    "Ordem": 3002,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusSla",
    "Titulo": "Salvar Status de SLA (Simples)",
    "Grupo": "Status de SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TStatusSla\": {\r\n        \"Chave\": \"\", // Chave do status de SLA (vazio para novo, valor para edição)\r\n        \"Nome\": \"Beta\", // Nome do status de SLA\r\n        \"NomeEnUs\": \"\", // Nome em inglês (opcional)\r\n        \"NomeEs\": \"\", // Nome em espanhol (opcional)\r\n        \"Horas\": \"01:30\", // Quantidade de horas do SLA\r\n        \"Dias\": \"1\", // Quantidade de dias do SLA\r\n        \"Cor1\": \"on\" // Indica se a cor 1 está ativa 'on' ou 'off', (Insere a Cor = Cores validas Cor1,Cor2 até a Cor13)\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Status de SLA (Completa)

- **Chave:** 919
- **Método:** `PUT`
- **Ação:** `/StatusSla`

**Request:**
```json
{
  "Chave": 919,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 919,
    "Ordem": 3003,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusSla",
    "Titulo": "Salvar Status de SLA (Completa)",
    "Grupo": "Status de SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TStatusSla\": {\r\n        \"Chave\": \"\", // Chave do status de SLA (vazio para novo, valor para edição)\r\n        \"Cor\": \"\", // Cor do status de SLA (opcional) (Insere a Cor = Cores validas Cor1,Cor2 até a Cor13)\r\n        \"Nome\": \"Alpha\", // Nome do status de SLA\r\n        \"Horas\": \"1\", // Quantidade de horas do SLA\r\n        \"Dias\": \"0\", // Quantidade de dias do SLA\r\n        \"TotalHoras\": \"\", // Total de horas do SLA (opcional)\r\n        \"NomeEnUs\": \"\", // Nome em inglês (opcional)\r\n        \"NomeEs\": \"\", // Nome em espanhol (opcional)\r\n        \"Cor1\": \"on\" // Indica se a cor 1 está ativa ('on' ou 'off'), (Insere a Cor = Cores validas Cor1,Cor2 até a Cor13)\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Status de SLA

- **Chave:** 163
- **Método:** `PUT`
- **Ação:** `/StatusSla`

**Request:**
```json
{
  "Chave": 163,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 163,
    "Ordem": 3004,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusSla",
    "Titulo": "Ativar/Desativar Status de SLA",
    "Grupo": "Status de SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do status SLA\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um status SLA",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Status de SLA

- **Chave:** 164
- **Método:** `DELETE`
- **Ação:** `/StatusSla`

**Request:**
```json
{
  "Chave": 164,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 164,
    "Ordem": 3005,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/StatusSla",
    "Titulo": "Deletar Status de SLA",
    "Grupo": "Status de SLA",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do status SLA\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um status SLA",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Sub-Categorias

### Lista de Sub-Categorias

- **Chave:** 38
- **Método:** `POST`
- **Ação:** `/SubCategorias/lista`

**Request:**
```json
{
  "Chave": 38,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 38,
    "Ordem": 600,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SubCategorias/lista",
    "Titulo": "Lista de Sub-Categorias",
    "Grupo": "Sub-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t\t//Pesquisa por Titulo da SubCategoria ou sua Categoria\r\n  \"Ativo\": \"S\",\t\t\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Ordem\": [\t\t\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"SubCategoria\",\r\n      \"Direcao\": \"true\"\t\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Sequencia\": \"000031\",\r\n      \"Categoria\": \"SOFTWARE\",\r\n      \"SubCategoria\" : \"ANTIVÍRUS\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Sub-Categoria

- **Chave:** 39
- **Método:** `POST`
- **Ação:** `/SubCategorias`

**Request:**
```json
{
  "Chave": 39,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 39,
    "Ordem": 601,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SubCategorias",
    "Titulo": "Dados de uma Sub-Categoria",
    "Grupo": "Sub-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //Deve ser enviada Sequencia exemplo: 000031\r\n}",
    "Response": "{\r\n  \"TSubCategoria\": {\r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"ANTIVÍRUS\",\r\n    \"CodCategoria\": \"[{ \\\"000026\\\" : \\\"TI - SOFTWARE\\\" }]\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Sub-Categoria (Simples)

- **Chave:** 40
- **Método:** `PUT`
- **Ação:** `/SubCategorias`

**Request:**
```json
{
  "Chave": 40,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 40,
    "Ordem": 602,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SubCategorias",
    "Titulo": "Salvar Sub-Categoria (Simples)",
    "Grupo": "Sub-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TSubCategoria\": {\r\n    \"Chave\": \"\", \t\t\t//Se vazio cria registro\r\n    \"CodCategoria\": \"000002\", \t\t//Código da categoria a qual pertence a SubCategoria\r\n    \"Nome\": \"ANTIVÍRUS\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Sub-Categoria

- **Chave:** 41
- **Método:** `PUT`
- **Ação:** `/SubCategorias`

**Request:**
```json
{
  "Chave": 41,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 41,
    "Ordem": 603,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SubCategorias",
    "Titulo": "Ativar/Desativar Sub-Categoria",
    "Grupo": "Sub-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do subcategoria\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um subcategoria",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Sub-Categoria

- **Chave:** 42
- **Método:** `DELETE`
- **Ação:** `/SubCategorias`

**Request:**
```json
{
  "Chave": 42,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 42,
    "Ordem": 604,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/SubCategorias",
    "Titulo": "Deletar Sub-Categoria",
    "Grupo": "Sub-Categorias",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //Chave da SubCategoria\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um subcategoria",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## SubAtivos

### Lista de SubAtivos

- **Chave:** 146
- **Método:** `POST`
- **Ação:** `/SubAtivos/lista`

**Request:**
```json
{
  "Chave": 146,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 146,
    "Ordem": 2700,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SubAtivos/lista",
    "Titulo": "Lista de SubAtivos",
    "Grupo": "SubAtivos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"S\", //S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"SubAtivo\",\r\n      \"Direcao\": \"true\" //true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Ativo\": \"TI - SOFTWARE\",\r\n      \"SubAtivo\" : \"ANTIVÍRUS\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um SubAtivo

- **Chave:** 147
- **Método:** `POST`
- **Ação:** `/SubAtivos`

**Request:**
```json
{
  "Chave": 147,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 147,
    "Ordem": 2701,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/SubAtivos",
    "Titulo": "Dados de um SubAtivo",
    "Grupo": "SubAtivos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TSubAtivo\": {\r\n    \"Chave\": \"000001\",\r\n    \"Nome\": \"MOUSE\",\r\n    \"CodAtivo\": \"[{ \\\"000002\"\\ : \\\"PERIFÉRICO\"\\ }]\"\r\n  }\r\n}"
  }
}
```

---

### Salvar SubAtivo (Simples)

- **Chave:** 148
- **Método:** `PUT`
- **Ação:** `/SubAtivos`

**Request:**
```json
{
  "Chave": 148,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 148,
    "Ordem": 2702,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SubAtivos",
    "Titulo": "Salvar SubAtivo (Simples)",
    "Grupo": "SubAtivos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TSubAtivo\": {\r\n    \"Chave\":\"\",\t//Se vazio cria registro \r\n    \"CodAtivo\":\"2\", //Código do ativo pai\r\n    \"Nome\":\"MOUSE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar SubAtivo

- **Chave:** 149
- **Método:** `PUT`
- **Ação:** `/SubAtivos`

**Request:**
```json
{
  "Chave": 149,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 149,
    "Ordem": 2703,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/SubAtivos",
    "Titulo": "Ativar/Desativar SubAtivo",
    "Grupo": "SubAtivos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do subativo\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um Sub-Ativo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar SubAtivo

- **Chave:** 150
- **Método:** `DELETE`
- **Ação:** `/SubAtivos`

**Request:**
```json
{
  "Chave": 150,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 150,
    "Ordem": 2704,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/SubAtivos",
    "Titulo": "Deletar SubAtivo",
    "Grupo": "SubAtivos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do Sub-Ativo\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um subativo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Tarefas

### Lista de Tarefas

- **Chave:** 108
- **Método:** `POST`
- **Ação:** `/Tarefas/lista`

**Request:**
```json
{
  "Chave": 108,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 108,
    "Ordem": 1900,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Tarefas/lista",
    "Titulo": "Lista de Tarefas",
    "Grupo": "Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}\r\n\r\n//Para obter mais registros além dos 15, use os 2 patametros: \"Tudo\": \"true\",\"Tatual\": \"100\"\r\n//Indica que você poderá obter 100 registros.",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": 50,\r\n      \"Criado\": \"2017-04-13\",\r\n      \"Titulo\": \"Teste\",\r\n      \"Descricao\": \"\",\r\n      \"De\": \"ABRAAO\",\r\n      \"Para\": \"ABRAAO\",\r\n      \"DeGrupo\": \"SERVICE DESK\",\r\n      \"ParaGrupo\": \"SERVICE DESK\",\r\n      \"DataVencimento\": \"2017-04-13 21:45\",\r\n      \"Notas\": \"2\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Tarefa

- **Chave:** 109
- **Método:** `POST`
- **Ação:** `/Tarefas`

**Request:**
```json
{
  "Chave": 109,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 109,
    "Ordem": 1901,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Tarefas",
    "Titulo": "Dados de uma Tarefa",
    "Grupo": "Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TTarefa\": {\r\n    \"Chave\": 50,\r\n    \"Titulo\": \"Teste\",\r\n    \"Descricao\": \"\",\r\n    \"DataVencimento\": \"13-04-2017\",\r\n    \"OperadorEmail\": \"\",\r\n    \"Concluida\": \"S\",\r\n    \"AlertaSistema\": \"\",\r\n    \"DataSistema\": \"\",\r\n    \"IntervaloSistema\": \"\",\r\n    \"AlertaEmail\": \"\",\r\n    \"DataEmail\": \"\",\r\n    \"IntervaloEmail\": \"\",\r\n    \"AlertaSMS\": \"\",\r\n    \"DataSMS\": \"\",\r\n    \"IntervaloSMS\": \"\",\r\n    \"EmailAtraso\": \"on\",\r\n    \"SMSAtraso\": \"on\",\r\n    \"Atraso\": \"35370\",\r\n    \"TotalNotas\": \"2\",\r\n    \"NotaDescricao\": \"Gjjj\",\r\n    \"CodNota\": 3507,\r\n    \"NotaCriado\": \"13-04-2017 21:21\",\r\n    \"OperadorResp\": \"\",\r\n    \"NotaCodResp\": 2,\r\n    \"HoraVencimento\": \"[{ \\\"21:45\\\" : \\\"21:45\\\" }]\",\r\n    \"CodOperador\": \"[{ \\\"2\\\" : \\\"ABC\\\" }]\",\r\n    \"HoraSistema\": \"[]\",\r\n    \"HoraEmail\": \"[]\",\r\n    \"HoraSMS\": \"[]\",\r\n    \"GoogleEvent\": \"\",\r\n    \"OutlookEvent\": {\r\n      \"url\": {\r\n        \"type\": \"text\\/calendar\",\r\n        \"text\": \"Download\",\r\n        \"base64\": \"\",\r\n        \"file\": \"agenda_.ics\"\r\n      }\r\n    },\r\n    \"MinhaNota\": \"S\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Tarefas (Simples)

- **Chave:** 922
- **Método:** `PUT`
- **Ação:** `/Tarefas`

**Request:**
```json
{
  "Chave": 922,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 922,
    "Ordem": 1902,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Tarefas",
    "Titulo": "Salvar Tarefas (Simples)",
    "Grupo": "Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTarefa\": {\r\n        \"Chave\": \"\", // Chave única da tarefa (vazio para nova tarefa ou valor para edição)\r\n        \"CodOperador\": \"4\", // Código do operador responsável pela tarefa\r\n         \"CodProjeto\": \"3\", // Se houver vinculado a um Projeto\r\n        \"Titulo\": \"Tarefa (Simples)\", // Título da tarefa\r\n        \"Descricao\": \"Kappa\", // Descrição detalhada da tarefa\r\n        \"DtaCreate\": \"26-05-2025\", // Data de criação da tarefa (formato: dd-mm-aaaa)\r\n        \"HoraCreate\": \"11:54\", // Hora de criação da tarefa (formato: hh:mm)\r\n        \"DataVencimento\": \"27-05-2025\", // Data de vencimento da tarefa (formato: dd-mm-aaaa)\r\n        \"HoraVencimento\": \"04:15\" // Hora de vencimento da tarefa (formato: hh:mm)\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Tarefas (Completa)

- **Chave:** 921
- **Método:** `PUT`
- **Ação:** `/Tarefas`

**Request:**
```json
{
  "Chave": 921,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 921,
    "Ordem": 1903,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Tarefas",
    "Titulo": "Salvar Tarefas (Completa)",
    "Grupo": "Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTarefa\": {\r\n        \"Chave\": \"\", // Chave única da tarefa (vazio para nova tarefa ou valor para edição)\r\n        \"CodProjeto\": \"20\", // Código do projeto ao qual a tarefa pertence\r\n        \"CodProjetoStatus\": \"80\", // Código do status do projeto\r\n        \"CodOperador\": \"4\", // Código do operador responsável pela tarefa\r\n        \"CodOpersAdd\": [\r\n            \"4\"\r\n        ], // Lista de operadores adicionais vinculados à tarefa \r\n        \"Chamado\": \"\", // Código do chamado relacionado (se houver)\r\n        \"Labels\": \"\", // Labels associadas à tarefa\r\n        \"Titulo\": \"Tarefa (Completa)\", // Título da tarefa\r\n        \"Versao\": \"\", // Versão da Tarefa (opcional)\r\n        \"CodSquad\": \"\", // Código do squad vinculado (opcional)\r\n        \"Descricao\": \"Zeta\", // Descrição detalhada da tarefa\r\n        \"DtaCreate\": \"26-05-2025\", // Data de criação da tarefa (formato: dd-mm-aaaa)\r\n        \"HoraCreate\": \"11:54\", // Hora de criação da tarefa (formato: hh:mm)\r\n        \"DataVencimento\": \"27-05-2025\", // Data de vencimento da tarefa (formato: dd-mm-aaaa)\r\n        \"HoraVencimento\": \"04:15\", // Hora de vencimento da tarefa (formato: hh:mm)\r\n        \"HorasPrevistas\": \"4\", // Quantidade de horas previstas para execução\r\n        \"PConcluido\": \"0\", // Percentual concluído da tarefa (0 a 100)\r\n        \"AlertaSistema\": \"on\", // Indica se alerta do sistema está ativado (\"on\" ou \"off\")\r\n        \"DataSistema\": \"26-05-2025\", // Data para envio do alerta do sistema\r\n        \"HoraSistema\": \"02:45\", // Hora para envio do alerta do sistema\r\n        \"IntervaloSistema\": \"off\", // Intervalo do alerta do sistema (\"on\" ou \"off\")\r\n        \"AlertaEmail\": \"on\", // Indica se alerta por e-mail está ativado (\"on\" ou \"off\")\r\n        \"DataEmail\": \"26-05-2025\", // Data para envio do alerta por e-mail\r\n        \"HoraEmail\": \"02:15\", // Hora para envio do alerta por e-mail\r\n        \"IntervaloEmail\": \"off\", // Intervalo do alerta por e-mail (\"on\" ou \"off\")\r\n        \"EmailAtraso\": \"off\", // Indica se deve enviar e-mail em caso de atraso (\"on\" ou \"off\")\r\n        \"ShrUsu\": [\r\n            \"31\"\r\n        ], // Lista de Solicitante compartilhados \r\n        \"Multiclientes\": [\r\n            \"32\"\r\n        ], // Lista de clientes vinculados \r\n        \"Template\": \"off\" // Indica se a tarefa é um template (\"on\" ou \"off\")\r\n    },\r\n    \"TProjetoCheckList\": [\r\n        {\r\n            \"Chave\": \"\", // Chave única do item do checklist (vazio para novo, valor para edição)\r\n            \"Grupo\": \"Kappa\", // Grupo ou categoria do checklist\r\n            \"Concluida\": \"0\", // Indica se a Subtask está concluída (\"0\" = não, \"1\" = sim)\r\n            \"Titulo\": \"Subtask\", // Título da Subtask\r\n            \"DtEntrega\": \"27-05-2025\" // Data de entrega da Subtask (formato: dd-mm-aaaa)\r\n        }\r\n    ]\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Concluir/Não Concluir Tarefas

- **Chave:** 111
- **Método:** `PUT`
- **Ação:** `/Tarefas`

**Request:**
```json
{
  "Chave": 111,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 111,
    "Ordem": 1904,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Tarefas",
    "Titulo": "Concluir/Não Concluir Tarefas",
    "Grupo": "Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do departamento\r\n  \"Concluida\":\"S\" //S Concluir, N Não Concluir\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um tarefa",
    "Response": "//se sucesso retorna quantidade de registros aplicados\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Tarefas

- **Chave:** 112
- **Método:** `DELETE`
- **Ação:** `/Tarefas`

**Request:**
```json
{
  "Chave": 112,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 112,
    "Ordem": 1905,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Tarefas",
    "Titulo": "Deletar Tarefas",
    "Grupo": "Tarefas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do tarefa\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um tarefa",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Lista de Anexos

- **Chave:** 307
- **Método:** `POST`
- **Ação:** `/v1/lista`

**Request:**
```json
{
  "Chave": 307,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 307,
    "Ordem": 1905,
    "Metodo": "POST",
    "Host": "https://files.desk.ms",
    "Acao": "/v1/lista",
    "Titulo": "Lista de Anexos",
    "Grupo": "Tarefas",
    "Header": "Authorization: Token da API\r\nContent-Type: application/json",
    "Request": "{\r\n  \"codtarefa\": \"\"\r\n}",
    "Response": "//se sucesso retorna \r\n{\r\n  \"root\": [\r\n      {\r\n          \"name\": \"\", //nome do arquivo (test.png)\r\n          \"type\": \"\", //tipo do arquivo (image/png)\r\n          \"urltmp\": \"\" //url temporaria para download (expira em 10 dias)\r\n      }\r\n  ]\r\n}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Enviar Anexos

- **Chave:** 308
- **Método:** `PUT`
- **Ação:** `/v1/enviar`

**Request:**
```json
{
  "Chave": 308,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 308,
    "Ordem": 1906,
    "Metodo": "PUT",
    "Host": "https://files.desk.ms",
    "Acao": "/v1/enviar",
    "Titulo": "Enviar Anexos",
    "Grupo": "Tarefas",
    "Header": "Authorization: Token da API\r\nContent-Type: application/json",
    "Request": "{\r\n    \"codtarefa\": \"\",\r\n    \"base64\": \"\",  //string Base64 (até 4MB) ou URL direta (até 20MB)\r\n    \"type\": \"\",    //tipo do arquivo (image/png)\r\n    \"name\": \"\"\t   //nome do arquivo (test.png)\r\n}",
    "Response": "//se sucesso retorna {\"sucesso\":\"true\"}\r\n//se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Tarefas Programadas

### Lista de Tarefas Programadas

- **Chave:** 925
- **Método:** `POST`
- **Ação:** `/TarefaProgramada/lista`

**Request:**
```json
{
  "Chave": 925,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 925,
    "Ordem": 8600,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TarefaProgramada/lista",
    "Titulo": "Lista de Tarefas Programadas",
    "Grupo": "Tarefas Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Pesquisa\": \"\",\r\n    \"Ativo\": \"1\"\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000006\",\r\n            \"Titulo\": \"Projeto\",\r\n            \"ProximoEnvio\": \"2025-05-27 14:00:00\",\r\n            \"NomeProjeto\": \"Projeto Desenvolvimento\",\r\n            \"Status\": \"Fazendo\",\r\n            \"Operador\": \"Patrícia Souza\"\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de  uma Tarefa Programada

- **Chave:** 924
- **Método:** `POST`
- **Ação:** `/TarefaProgramada`

**Request:**
```json
{
  "Chave": 924,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 924,
    "Ordem": 8601,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TarefaProgramada",
    "Titulo": "Dados de  uma Tarefa Programada",
    "Grupo": "Tarefas Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única da tarefa programada para obter os dados\r\n}",
    "Response": "{\r\n    \"TTarefaProgramada\": {\r\n        \"Chave\": \"000006\",\r\n        \"Titulo\": \"Projeto\",\r\n        \"Descricao\": \"Zeta\",\r\n        \"CodProjetoStatus\": 17,\r\n        \"CodOperador\": 21,\r\n        \"Timer\": \"? * ? ? ? ?\",\r\n        \"CheckList\": \"\",\r\n        \"CodProjeto\": {\r\n            \"5\": \"Projeto Desenvolvimento\"\r\n        }\r\n    }\r\n}"
  }
}
```

---

### Salvar Tarefas Programadas (Simples)

- **Chave:** 928
- **Método:** `PUT`
- **Ação:** `/TarefaProgramada`

**Request:**
```json
{
  "Chave": 928,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 928,
    "Ordem": 8602,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TarefaProgramada",
    "Titulo": "Salvar Tarefas Programadas (Simples)",
    "Grupo": "Tarefas Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTarefaProgramada\": {\r\n        \"Chave\": \"\", // Chave única da tarefa programada (vazio para novo, valor para edição)\r\n        \"Titulo\": \"Tarefa Programada (Simples)\", // Título da tarefa programada\r\n        \"CodProjeto\": \"24\", // Código do projeto vinculado\r\n        \"CodProjetoStatus\": \"98\", // Código do status do projeto\r\n        \"CodOperador\": \"4\" // Código do operador responsável\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Salvar Tarefas Programadas (Completa)

- **Chave:** 927
- **Método:** `PUT`
- **Ação:** `/TarefaProgramada`

**Request:**
```json
{
  "Chave": 927,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 927,
    "Ordem": 8603,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TarefaProgramada",
    "Titulo": "Salvar Tarefas Programadas (Completa)",
    "Grupo": "Tarefas Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTarefaProgramada\": {\r\n        \"Chave\": \"\", // Chave única da tarefa programada (vazio para novo, valor para edição)\r\n        \"Titulo\": \"Tarefa Programada (Completa)\", // Título da tarefa programada\r\n        \"CodProjeto\": \"25\", // Código do projeto vinculado\r\n        \"CodProjetoStatus\": \"102\", // Código do status do projeto\r\n        \"CodOperador\": \"21\", // Código do operador responsável\r\n        \"Descricao\": \"Delta\" // Descrição da tarefa programada\r\n    },\r\n    \"TProjetoCheckList\": [\r\n        {\r\n            \"Chave\": \"\", // Chave única do checklist (vazio para novo, valor para edição)\r\n            \"Concluida\": \"0\", // Indica se o checklist está concluído ('0' = não, '1' = sim)\r\n            \"Titulo\": \"Subtask1\" // Título do checklist\r\n        }\r\n    ],\r\n    \"TCron\": {\r\n        \"Timer\": \"? * ? ? ? ?\" // Cronograma para agendamento da tarefa programada (exemplo: a cada minuto)\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Tarefas Programadas

- **Chave:** 926
- **Método:** `PUT`
- **Ação:** `/TarefaProgramada`

**Request:**
```json
{
  "Chave": 926,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 926,
    "Ordem": 8604,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TarefaProgramada",
    "Titulo": "Ativar/Desativar Tarefas Programadas",
    "Grupo": "Tarefas Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\", // Chave única da tarefa programada para ativar/desativar\r\n    \"Ativo\": \"S\"\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Tarefas Programadas

- **Chave:** 923
- **Método:** `DELETE`
- **Ação:** `/TarefaProgramada`

**Request:**
```json
{
  "Chave": 923,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 923,
    "Ordem": 8605,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/TarefaProgramada",
    "Titulo": "Deletar Tarefas Programadas",
    "Grupo": "Tarefas Programadas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave única da tarefa programada a ser deletada\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Tipo De Suporte

### Lista de Tipo De Suporte

- **Chave:** 211
- **Método:** `POST`
- **Ação:** `/TipoSuporte/lista`

**Request:**
```json
{
  "Chave": 211,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 211,
    "Ordem": 4000,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoSuporte/lista",
    "Titulo": "Lista de Tipo De Suporte",
    "Grupo": "Tipo De Suporte",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Tipo De Suporte

- **Chave:** 212
- **Método:** `POST`
- **Ação:** `/TipoSuporte`

**Request:**
```json
{
  "Chave": 212,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 212,
    "Ordem": 4001,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoSuporte",
    "Titulo": "Dados de um Tipo De Suporte",
    "Grupo": "Tipo De Suporte",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TTipoSuporte\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Tipo De Suporte (Simples)

- **Chave:** 213
- **Método:** `PUT`
- **Ação:** `/TipoSuporte`

**Request:**
```json
{
  "Chave": 213,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 213,
    "Ordem": 4002,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoSuporte",
    "Titulo": "Salvar Tipo De Suporte (Simples)",
    "Grupo": "Tipo De Suporte",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TTipoSuporte\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"Aguardando Cliente\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Tipo de Despesas

### Lista de Tipo de Despesas

- **Chave:** 239
- **Método:** `POST`
- **Ação:** `/TipoDespesas/lista`

**Request:**
```json
{
  "Chave": 239,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 239,
    "Ordem": 4600,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoDespesas/lista",
    "Titulo": "Lista de Tipo de Despesas",
    "Grupo": "Tipo de Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t\t//Pesquisa por Titulo do Tipo de Despesa\r\n  \"Ativo\": \"S\",\t\t\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Ordem\": [\t\t\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\",\r\n      \"Tipo\": \"Fixo\",\t//Tipo da Despesa \"Fixo\" ou \"Km\"\r\n      \"ObrigaAnexo\": \"N\"\t//Se Obriga ou Não anexos\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Tipo de Despesa

- **Chave:** 240
- **Método:** `POST`
- **Ação:** `/TipoDespesas`

**Request:**
```json
{
  "Chave": 240,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 240,
    "Ordem": 4601,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoDespesas",
    "Titulo": "Dados de um Tipo de Despesa",
    "Grupo": "Tipo de Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TTipoDespesa\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Tipo de Despesa (Simples)

- **Chave:** 241
- **Método:** `PUT`
- **Ação:** `/TipoDespesas`

**Request:**
```json
{
  "Chave": 241,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 241,
    "Ordem": 4602,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoDespesas",
    "Titulo": "Salvar Tipo de Despesa (Simples)",
    "Grupo": "Tipo de Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TTipoDespesa\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Tipo de Despesa

- **Chave:** 242
- **Método:** `PUT`
- **Ação:** `/TipoDespesas`

**Request:**
```json
{
  "Chave": 242,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 242,
    "Ordem": 4603,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoDespesas",
    "Titulo": "Ativar/Desativar Tipo de Despesa",
    "Grupo": "Tipo de Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do tipo de despesa\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um tipo de despesa",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Tipo de Despesa

- **Chave:** 243
- **Método:** `DELETE`
- **Ação:** `/TipoDespesas`

**Request:**
```json
{
  "Chave": 243,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 243,
    "Ordem": 4604,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoDespesas",
    "Titulo": "Deletar Tipo de Despesa",
    "Grupo": "Tipo de Despesas",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do tipo de despesa\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um tipo de despesa",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Tipo de Ocorrências

### Lista de Tipo de Ocorrências

- **Chave:** 63
- **Método:** `POST`
- **Ação:** `/TipoOcorrencias/lista`

**Request:**
```json
{
  "Chave": 63,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 63,
    "Ordem": 1100,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoOcorrencias/lista",
    "Titulo": "Lista de Tipo de Ocorrências",
    "Grupo": "Tipo de Ocorrências",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\r\n  \"Ativo\": \"1\",\r\n  \"Ordem\": [\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"HOME OFFICE\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Tipo de Ocorrência

- **Chave:** 64
- **Método:** `POST`
- **Ação:** `/TipoOcorrencias`

**Request:**
```json
{
  "Chave": 64,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 64,
    "Ordem": 1101,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoOcorrencias",
    "Titulo": "Dados de um Tipo de Ocorrência",
    "Grupo": "Tipo de Ocorrências",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TTipoOcorrencia\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Tipo de Ocorrência (Simples)

- **Chave:** 65
- **Método:** `PUT`
- **Ação:** `/TipoOcorrencias`

**Request:**
```json
{
  "Chave": 65,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 65,
    "Ordem": 1102,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoOcorrencias",
    "Titulo": "Salvar Tipo de Ocorrência (Simples)",
    "Grupo": "Tipo de Ocorrências",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TTipoOcorrencia\": {\r\n    \"Chave\": \"\", //se vazio cria registro\r\n    \"Nome\": \"HOME OFFICE\"\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Tipo de Ocorrência

- **Chave:** 66
- **Método:** `PUT`
- **Ação:** `/TipoOcorrencias`

**Request:**
```json
{
  "Chave": 66,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 66,
    "Ordem": 1103,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoOcorrencias",
    "Titulo": "Ativar/Desativar Tipo de Ocorrência",
    "Grupo": "Tipo de Ocorrências",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do tipo\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um tipo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Tipo de Ocorrência

- **Chave:** 67
- **Método:** `DELETE`
- **Ação:** `/TipoOcorrencias`

**Request:**
```json
{
  "Chave": 67,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 67,
    "Ordem": 1104,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoOcorrencias",
    "Titulo": "Deletar Tipo de Ocorrência",
    "Grupo": "Tipo de Ocorrências",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do tipo de ocorrencia\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um tipo de ocorrencia",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Tipo de Suporte

### Salvar Tipo de Suporte (Completa)

- **Chave:** 933
- **Método:** `PUT`
- **Ação:** `/TipoSuporte`

**Request:**
```json
{
  "Chave": 933,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 933,
    "Ordem": 4003,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoSuporte",
    "Titulo": "Salvar Tipo de Suporte (Completa)",
    "Grupo": "Tipo de Suporte",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTipoSuporte\": {\r\n        \"Chave\": \"\", // Se vazio cria Registro\r\n        \"Nome\": \"Omega\", // Nome do Tipo de Suporte\r\n        \"Observacao\": \"\" // Observação do Tipo de Suporte\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Tipo de Suporte

- **Chave:** 932
- **Método:** `PUT`
- **Ação:** `/TipoSuporte`

**Request:**
```json
{
  "Chave": 932,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 932,
    "Ordem": 4004,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoSuporte",
    "Titulo": "Ativar/Desativar Tipo de Suporte",
    "Grupo": "Tipo de Suporte",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTipoSuporte\": {\r\n        \"Chave\": \"\" // Chave do Tipo de Suporte a ser ativado/desativado\r\n    }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Tipo de Suporte

- **Chave:** 929
- **Método:** `DELETE`
- **Ação:** `/TipoSuporte`

**Request:**
```json
{
  "Chave": 929,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 929,
    "Ordem": 4005,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoSuporte",
    "Titulo": "Deletar Tipo de Suporte",
    "Grupo": "Tipo de Suporte",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"Chave\": \"\" // Chave do Grupo de Aprovadores a ser deletado\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Lista de Tipo de Suporte

- **Chave:** 931
- **Método:** `POST`
- **Ação:** `/TipoSuporte/lista`

**Request:**
```json
{
  "Chave": 931,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 931,
    "Ordem": 8500,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoSuporte/lista",
    "Titulo": "Lista de Tipo de Suporte",
    "Grupo": "Tipo de Suporte",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTipoSuporte\": {\r\n        \"Pesquisa\": \"\", // Chave do Tipo de Suporte a ser ativado/desativado\r\n        \"Ativo\": \"1\" // Filtrar apenas Tipos de Suporte ativos (1 = sim, 0 = não)\r\n    }\r\n}",
    "Response": "{\r\n    \"root\": [\r\n        {\r\n            \"Chave\": \"000073\",\r\n            \"Nome\": \"Alpha\",\r\n            \"Icone\": \"sistema/layout/images/icone/no_image.gif\",\r\n            \"Ordem\": 0\r\n        }\r\n    ],\r\n    \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Tipo de Suporte

- **Chave:** 930
- **Método:** `POST`
- **Ação:** `/TipoSuporte`

**Request:**
```json
{
  "Chave": 930,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 930,
    "Ordem": 8501,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/TipoSuporte",
    "Titulo": "Dados de um Tipo de Suporte",
    "Grupo": "Tipo de Suporte",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n    \"TTipoSuporte\": {\r\n        \"Pesquisa\": \"\", // Chave do Tipo de Suporte a ser ativado/desativado\r\n        \"Ativo\": \"1\" // Filtrar apenas Tipos de Suporte ativos (1 = sim, 0 = não)\r\n    }\r\n}",
    "Response": "{\r\n    \"TTipoSuporte\": {\r\n        \"Chave\": \"000073\",\r\n        \"Nome\": \"Beta\",\r\n        \"Icone\": \"sistema/layout/images/icone/no_image.gif\",\r\n        \"Ordem\": 0,\r\n        \"Observacao\": \"Observação\"\r\n    },\r\n    \"TFiles\": [\r\n        {\r\n            \"Imagem\": \"22958/no_image.gif\"\r\n        }\r\n    ]\r\n}"
  }
}
```

---

## Tipos

### Lista de Tipos

- **Chave:** 68
- **Método:** `POST`
- **Ação:** `/Tipos/lista`

**Request:**
```json
{
  "Chave": 68,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 68,
    "Ordem": 1200,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Tipos/lista",
    "Titulo": "Lista de Tipos",
    "Grupo": "Tipos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t\t//Pesquisa pelo Titulo do Tipo\r\n  \"Ativo\": \"S\",\t\t\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Ordem\": [\t\t\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"VERIFICAR\",\r\n      \"Sequencia\": \"000121\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de um Tipo

- **Chave:** 69
- **Método:** `POST`
- **Ação:** `/Tipos`

**Request:**
```json
{
  "Chave": 69,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 69,
    "Ordem": 1201,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/Tipos",
    "Titulo": "Dados de um Tipo",
    "Grupo": "Tipos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n\t\"TTipo\": {\r\n\t\t\"Chave\":\"000106\",\r\n\t\t\"Nome\":\"abc\",\r\n\t\t\"Descricao\":\"\",\r\n\t\t\"Pergrupo\":\"[{ \\\"000001\\\" : \\\"SERVICE DESK\\\" }]\"\r\n\t}\r\n}"
  }
}
```

---

### Salvar Tipo (Simples)

- **Chave:** 70
- **Método:** `PUT`
- **Ação:** `/Tipos`

**Request:**
```json
{
  "Chave": 70,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 70,
    "Ordem": 1202,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Tipos",
    "Titulo": "Salvar Tipo (Simples)",
    "Grupo": "Tipos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TTipo\": {\r\n    \"Chave\": \"\",\t//Se enviado vazio cria um novo registro \r\n    \"Nome\": \"Verificar\",\r\n    \"Descricao\":\"aqui vai a descrição\",\r\n    \"Pergrupo\":[\"000002\",\"000003\"]\t//Código dos grupo(s) de atendimento caso haja alguma limitação\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Tipo

- **Chave:** 71
- **Método:** `PUT`
- **Ação:** `/Tipos`

**Request:**
```json
{
  "Chave": 71,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 71,
    "Ordem": 1203,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/Tipos",
    "Titulo": "Ativar/Desativar Tipo",
    "Grupo": "Tipos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave do tipo\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um tipo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Tipo

- **Chave:** 72
- **Método:** `DELETE`
- **Ação:** `/Tipos`

**Request:**
```json
{
  "Chave": 72,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 72,
    "Ordem": 1204,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/Tipos",
    "Titulo": "Deletar Tipo",
    "Grupo": "Tipos",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //Chave do tipo\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um tipo",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

## Área ICs

### Lista de Área de ICs

- **Chave:** 131
- **Método:** `POST`
- **Ação:** `/AreaICs/lista`

**Request:**
```json
{
  "Chave": 131,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 131,
    "Ordem": 2400,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AreaICs/lista",
    "Titulo": "Lista de Área de ICs",
    "Grupo": "Área ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Pesquisa\": \"\",\t//Pesquisa pelo nome da Area\r\n  \"Ativo\":\"S\",\t//S:Ativos, N:Inativos, Caso não seja enviado trará ativos e inativos.\r\n  \"Filtro\":{\t//Campos para filtragem dos dados\r\n    \"CodCliente\":[\"\"],\t//Código do Cliente\r\n    \"CodDepartamento\":[\"\"],\t//Código do Departamento\r\n    \"CodLocal\":[\"\"],\t//Código do Local \r\n    \"DataCriacao\":[\"\",\"between\",\"\"]\t\r\n    \r\n    //Data de criação da área em Formato DD-MM-AAAA\r\n    //Obs. O item \"between\" sempre deverá ser enviado\r\n  },\r\n  \"Ordem\": [\t//Colunas para ordenação\r\n    {\r\n      \"Coluna\": \"Nome\",\r\n      \"Direcao\": \"true\"\t//true:ASC e false:DESC\r\n    }\r\n  ]\r\n}",
    "Response": "{\r\n  \"root\": [\r\n    {\r\n      \"Chave\": \"000001\",\r\n      \"Nome\": \"LABORATÓRIO 2\",\r\n      \"Cliente\":\"DESK MANAGER\",\r\n      \"Departamento\":\"TI\",\r\n      \"Local\":\"ESCRITÓRIO\"\r\n    }\r\n  ],\r\n  \"total\": \"1\"\r\n}"
  }
}
```

---

### Dados de uma Área de IC

- **Chave:** 132
- **Método:** `POST`
- **Ação:** `/AreaICs`

**Request:**
```json
{
  "Chave": 132,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 132,
    "Ordem": 2401,
    "Metodo": "POST",
    "Host": "https://api.desk.ms",
    "Acao": "/AreaICs",
    "Titulo": "Dados de uma Área de IC",
    "Grupo": "Área ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\"\r\n}",
    "Response": "{\r\n  \"TAreaIC\": {\r\n    \"Chave\": 000001,    \r\n    \"Nome\": \"LABORATÓRIO 2\",\r\n    \"Cliente\":\"DESK MANAGER\",\r\n    \"Departamento\":\"TI\",\r\n    \"Local\":\"ESCRITÓRIO\"\r\n  }\r\n}"
  }
}
```

---

### Salvar Área de IC (Simples)

- **Chave:** 133
- **Método:** `PUT`
- **Ação:** `/AreaICs`

**Request:**
```json
{
  "Chave": 133,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 133,
    "Ordem": 2402,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AreaICs",
    "Titulo": "Salvar Área de IC (Simples)",
    "Grupo": "Área ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"TAreaIC\": {\r\n    \"Chave\": \"\", \t\t\t//se vazio cria registro\r\n    \"Nome\": \"ALMOXARIFADO\",\r\n    \"CodCliente\":\"1\",\t\t//Campo obrigatório\r\n    \"CodDepartamento\":\"1\",\t//Campo obrigatório\r\n    \"CodLocal\":\"1\"\t\t\t//Campo obrigatório\r\n  }\r\n}",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Ativar/Desativar Área de IC

- **Chave:** 134
- **Método:** `PUT`
- **Ação:** `/AreaICs`

**Request:**
```json
{
  "Chave": 134,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 134,
    "Ordem": 2403,
    "Metodo": "PUT",
    "Host": "https://api.desk.ms",
    "Acao": "/AreaICs",
    "Titulo": "Ativar/Desativar Área de IC",
    "Grupo": "Área ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\", //chave da Area de IC\r\n  \"Ativo\":\"S\" //S Ativar, N Desativar\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um areaic",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---

### Deletar Área de IC

- **Chave:** 135
- **Método:** `DELETE`
- **Ação:** `/AreaICs`

**Request:**
```json
{
  "Chave": 135,
  "OrigemID": "App",
  "Panel": ""
}
```

**Response:**
```json
{
  "TDocAPI": {
    "Chave": 135,
    "Ordem": 2404,
    "Metodo": "DELETE",
    "Host": "https://api.desk.ms",
    "Acao": "/AreaICs",
    "Titulo": "Deletar Área de IC",
    "Grupo": "Área ICs",
    "Header": "Authorization: Token da API",
    "Request": "{\r\n  \"Chave\":\"\" //chave do areaic\r\n}\r\n//envie as chaves separadas por vírgula\r\n//para mais de um areaic",
    "Response": "// Se sucesso retorna a chave do registro criado\r\n// Se erro retorna {\"erro\":\"string\"}"
  }
}
```

---
