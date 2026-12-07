# 🔗 Guia de Integração: Portal do Fornecedor na Central de Compras

Este documento explica **como integrar** o Portal do Fornecedor que criamos dentro do módulo existente **Central de Compras → Cotações RFQ** do sistema NEXO.

---

## 📍 Contexto

**Sistema existente (sua imagem):**
- Módulo: Central de Compras → Cotações RFQ
- Tela administrativa para gestão de fornecedores e cotações
- Homologação, verificação de RC, categorias

**Sistema que criamos:**
- Portal do Fornecedor para envio de propostas
- Rodadas de cotação com pré-preenchimento
- Bloqueio de rodadas encerradas

**Objetivo:** Integrar ambos para que o administrador possa:
1. Criar rodadas no sistema admin
2. Gerar links com tokens
3. Enviar para fornecedores
4. Fornecedores acessam o Portal e enviam propostas
5. Administrador vê propostas no sistema admin

---

## 🏗️ Arquitetura da Integração

```
┌─────────────────────────────────────────────────────────┐
│          NEXO - Central de Compras (Admin)              │
│                                                         │
│  Módulo: Cotações RFQ                                   │
│  ├─ Criar Cotação                                       │
│  ├─ Adicionar Fornecedores                              │
│  ├─ Iniciar Rodadas                                     │
│  ├─ [NOVO] Gerar Links para Fornecedores               │
│  ├─ [NOVO] Ver Propostas Recebidas                     │
│  └─ Comparar e Fechar Cotação                           │
│                                                         │
└─────────────────────────────────────────────────────────┘
                            ↓
                    Gera tokens JWT
                            ↓
┌─────────────────────────────────────────────────────────┐
│         Email/WhatsApp para Fornecedores                │
│                                                         │
│  "Olá, nova rodada disponível!"                         │
│  Link: https://nexo.com/fornecedor/proposta/TOKEN123   │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│         Portal do Fornecedor (que criamos)              │
│                                                         │
│  - Token identifica fornecedor e rodada                 │
│  - Vê proposta anterior                                 │
│  - Envia nova proposta                                  │
│  - Bloqueado se rodada encerrada                        │
└─────────────────────────────────────────────────────────┘
                            ↓
                    Backend API (Python)
                            ↓
                    Cosmos DB (propostas)
                            ↓
┌─────────────────────────────────────────────────────────┐
│          NEXO - Central de Compras (Admin)              │
│                                                         │
│  - Lista propostas recebidas                            │
│  - Compara preços/prazos                                │
│  - Define vencedor                                      │
└─────────────────────────────────────────────────────────┘
```

---

## 📂 Onde Integrar no Código Existente

### 1. Adicionar Rota no Sistema NEXO Principal

**Arquivo a modificar:** (Depende da estrutura do NEXO, geralmente `routes.py` ou `App.tsx`)

#### Se NEXO é React (Frontend):

**Arquivo:** `src/App.tsx` ou `src/routes/index.tsx`

```typescript
import { BrowserRouter, Routes, Route } from 'react-router-dom';
import PortalFornecedor from './pages/PortalFornecedor'; // ← Componente que criamos

function App() {
  return (
    <BrowserRouter>
      <Routes>
        {/* Rotas existentes do NEXO */}
        <Route path="/" element={<Dashboard />} />
        <Route path="/central-compras" element={<CentralCompras />} />
        <Route path="/central-compras/cotacoes" element={<Cotacoes />} />
        
        {/* 🆕 NOVA ROTA: Portal do Fornecedor */}
        <Route 
          path="/fornecedor/proposta/:token" 
          element={<PortalFornecedor />} 
        />
      </Routes>
    </BrowserRouter>
  );
}
```

#### Se NEXO é Django/Flask (Backend):

**Arquivo:** `nexo/urls.py` ou `routes.py`

```python
from django.urls import path
from .views import portal_fornecedor

urlpatterns = [
    # Rotas existentes
    path('admin/', admin.site.urls),
    path('central-compras/', central_compras_view),
    path('central-compras/cotacoes/', cotacoes_view),
    
    # 🆕 NOVA ROTA: Portal do Fornecedor (renderiza template React)
    path('fornecedor/proposta/<str:token>/', portal_fornecedor_view),
]
```

---

### 2. Criar Tela Admin "Gerenciar Rodadas"

**Localização:** Dentro do módulo "Central de Compras → Cotações RFQ"

#### Nova Tela: "Gerenciar Rodadas"

**Arquivo:** `src/pages/CentralCompras/GerenciarRodadas.tsx`

```typescript
import React, { useState, useEffect } from 'react';
import { Button, Table, Chip, IconButton, Dialog } from '@mui/material';
import { ContentCopy, Send, Visibility } from '@mui/icons-material';

const GerenciarRodadas: React.FC = () => {
  const [rodadas, setRodadas] = useState([]);
  const [fornecedores, setFornecedores] = useState([]);
  
  // Buscar rodadas do Cosmos DB
  useEffect(() => {
    fetch('/api/admin/rodadas')
      .then(res => res.json())
      .then(data => setRodadas(data));
  }, []);
  
  // 🆕 GERAR TOKEN PARA FORNECEDOR
  const gerarLinkFornecedor = (rodadaId: string, fornecedorId: string) => {
    // Chama backend para gerar JWT
    fetch('/api/admin/gerar-token', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ rodada_id: rodadaId, fornecedor_id: fornecedorId })
    })
      .then(res => res.json())
      .then(data => {
        const link = `https://nexo.com/fornecedor/proposta/${data.token}`;
        
        // Copiar para clipboard
        navigator.clipboard.writeText(link);
        alert('Link copiado! Envie para o fornecedor.');
      });
  };
  
  // 🆕 VER PROPOSTAS RECEBIDAS
  const verPropostas = (rodadaId: string) => {
    // Abre modal com lista de propostas
    fetch(`/api/admin/rodadas/${rodadaId}/propostas`)
      .then(res => res.json())
      .then(data => {
        // Exibir em modal ou redirecionar
        console.log('Propostas recebidas:', data);
      });
  };
  
  return (
    <div>
      <h2>Gerenciar Rodadas de Cotação</h2>
      
      <Table>
        <thead>
          <tr>
            <th>Cotação</th>
            <th>Rodada</th>
            <th>Status</th>
            <th>Fornecedores</th>
            <th>Propostas</th>
            <th>Ações</th>
          </tr>
        </thead>
        <tbody>
          {rodadas.map(rodada => (
            <tr key={rodada.id}>
              <td>{rodada.cotacao_id}</td>
              <td>#{rodada.numero_rodada}</td>
              <td>
                <Chip 
                  label={rodada.status} 
                  color={rodada.status === 'aberta' ? 'success' : 'default'}
                />
              </td>
              <td>
                {/* Lista de fornecedores convidados */}
                {rodada.fornecedores.map(forn => (
                  <div key={forn.id}>
                    {forn.nome}
                    
                    {/* 🆕 BOTÃO: COPIAR LINK */}
                    <IconButton 
                      size="small"
                      onClick={() => gerarLinkFornecedor(rodada.id, forn.id)}
                      title="Copiar link para enviar ao fornecedor"
                    >
                      <ContentCopy />
                    </IconButton>
                    
                    {/* 🆕 BOTÃO: ENVIAR EMAIL */}
                    <IconButton 
                      size="small"
                      onClick={() => enviarEmail(rodada.id, forn.id)}
                      title="Enviar email com link"
                    >
                      <Send />
                    </IconButton>
                  </div>
                ))}
              </td>
              <td>
                {/* Contador de propostas recebidas */}
                {rodada.propostas_count} / {rodada.fornecedores.length}
              </td>
              <td>
                {/* 🆕 BOTÃO: VER PROPOSTAS */}
                <Button
                  variant="outlined"
                  startIcon={<Visibility />}
                  onClick={() => verPropostas(rodada.id)}
                >
                  Ver Propostas
                </Button>
              </td>
            </tr>
          ))}
        </tbody>
      </Table>
    </div>
  );
};

export default GerenciarRodadas;
```

**O que essa tela faz:**
- ✅ Lista todas as rodadas criadas
- ✅ Para cada fornecedor, tem botão "Copiar Link"
- ✅ Gera token JWT único por fornecedor
- ✅ Link pode ser enviado por email/WhatsApp
- ✅ Botão "Ver Propostas" mostra o que foi recebido

---

### 3. Adicionar Endpoints Admin no Backend

**Arquivo:** `nexo-compras-api/app.py` (ou criar novo arquivo `admin_routes.py`)

```python
from flask import Blueprint, request, jsonify
from functools import wraps
import jwt
import os

admin_bp = Blueprint('admin', __name__)

# 🔒 Decorator para proteger rotas admin
def validar_admin(f):
    @wraps(f)
    def decorated(*args, **kwargs):
        # Verificar se usuário é admin (sessão, JWT, etc.)
        # ... sua lógica de autenticação admin
        return f(*args, **kwargs)
    return decorated

# 🆕 ENDPOINT: Listar Rodadas
@admin_bp.route('/api/admin/rodadas', methods=['GET'])
@validar_admin
def listar_rodadas():
    """
    Lista todas as rodadas com contagem de propostas
    """
    query = """
        SELECT * FROM c 
        WHERE c.type = 'rodada'
        ORDER BY c.created_at DESC
    """
    
    rodadas = list(container_rodadas.query_items(
        query=query,
        enable_cross_partition_query=True
    ))
    
    # Para cada rodada, contar propostas recebidas
    for rodada in rodadas:
        query_propostas = """
            SELECT COUNT(1) as count FROM c
            WHERE c.rodada_id = @rodada_id
        """
        
        count = list(container_propostas.query_items(
            query=query_propostas,
            parameters=[{'name': '@rodada_id', 'value': rodada['id']}],
            enable_cross_partition_query=True
        ))
        
        rodada['propostas_count'] = count[0]['count'] if count else 0
    
    return jsonify(rodadas), 200

# 🆕 ENDPOINT: Gerar Token para Fornecedor
@admin_bp.route('/api/admin/gerar-token', methods=['POST'])
@validar_admin
def gerar_token():
    """
    Gera token JWT para fornecedor acessar rodada específica
    """
    dados = request.get_json()
    
    rodada_id = dados.get('rodada_id')
    fornecedor_id = dados.get('fornecedor_id')
    
    if not all([rodada_id, fornecedor_id]):
        return jsonify({'erro': 'Dados incompletos'}), 400
    
    # Buscar rodada para pegar cotacao_id
    rodada = container_rodadas.read_item(
        item=rodada_id,
        partition_key=fornecedor_id
    )
    
    # Gerar JWT com expiração de 30 dias
    payload = {
        'fornecedor_id': fornecedor_id,
        'cotacao_id': rodada['cotacao_id'],
        'rodada_id': rodada_id,
        'exp': datetime.utcnow() + timedelta(days=30)
    }
    
    token = jwt.encode(
        payload,
        os.getenv('JWT_SECRET'),
        algorithm='HS256'
    )
    
    # 📧 OPCIONAL: Enviar email automaticamente
    # enviar_email(fornecedor_email, token)
    
    return jsonify({
        'token': token,
        'link': f"https://nexo.com/fornecedor/proposta/{token}",
        'expira_em': '30 dias'
    }), 200

# 🆕 ENDPOINT: Listar Propostas de uma Rodada
@admin_bp.route('/api/admin/rodadas/<rodada_id>/propostas', methods=['GET'])
@validar_admin
def listar_propostas_rodada(rodada_id):
    """
    Lista todas as propostas recebidas para uma rodada
    """
    query = """
        SELECT * FROM c
        WHERE c.rodada_id = @rodada_id
        ORDER BY c.preco_total ASC
    """
    
    propostas = list(container_propostas.query_items(
        query=query,
        parameters=[{'name': '@rodada_id', 'value': rodada_id}],
        enable_cross_partition_query=True
    ))
    
    # Enriquecer com dados do fornecedor
    for proposta in propostas:
        fornecedor = buscar_fornecedor(proposta['fornecedor_id'])
        proposta['fornecedor_nome'] = fornecedor['nome']
        proposta['fornecedor_email'] = fornecedor['email']
    
    return jsonify(propostas), 200

# 🆕 ENDPOINT: Comparar Propostas (Quadro Comparativo)
@admin_bp.route('/api/admin/rodadas/<rodada_id>/comparar', methods=['GET'])
@validar_admin
def comparar_propostas(rodada_id):
    """
    Retorna quadro comparativo de propostas
    """
    propostas = listar_propostas_rodada(rodada_id)
    
    # Encontrar menor preço
    menor_preco = min(p['preco_total'] for p in propostas)
    
    # Encontrar menor prazo
    menor_prazo = min(p['prazo_entrega'] for p in propostas)
    
    comparativo = {
        'total_propostas': len(propostas),
        'menor_preco': menor_preco,
        'menor_prazo': menor_prazo,
        'propostas': propostas,
        'recomendacao': propostas[0]['fornecedor_id'] if propostas else None
    }
    
    return jsonify(comparativo), 200

# Registrar blueprint
app.register_blueprint(admin_bp)
```

**O que esses endpoints fazem:**
- ✅ **GET /api/admin/rodadas** - Lista rodadas com contadores
- ✅ **POST /api/admin/gerar-token** - Cria JWT único para fornecedor
- ✅ **GET /api/admin/rodadas/:id/propostas** - Lista propostas recebidas
- ✅ **GET /api/admin/rodadas/:id/comparar** - Quadro comparativo

---

### 4. Adicionar Menu na Interface Admin

**Arquivo:** `src/components/Sidebar.tsx` ou `Menu.tsx`

```typescript
<MenuItem onClick={() => navigate('/central-compras')}>
  <ListItemIcon><ShoppingCart /></ListItemIcon>
  <ListItemText primary="Central de Compras" />
</MenuItem>

<Collapse in={expandedCompras}>
  <List component="div" disablePadding>
    <MenuItem onClick={() => navigate('/central-compras/cotacoes')}>
      <ListItemText primary="Cotações RFQ" inset />
    </MenuItem>
    
    {/* 🆕 NOVO SUBMENU */}
    <MenuItem onClick={() => navigate('/central-compras/rodadas')}>
      <ListItemText primary="Gerenciar Rodadas" inset />
    </MenuItem>
    
    {/* 🆕 NOVO SUBMENU */}
    <MenuItem onClick={() => navigate('/central-compras/propostas')}>
      <ListItemText primary="Propostas Recebidas" inset />
    </MenuItem>
  </List>
</Collapse>
```

---

## 🔄 Fluxo Completo Integrado

### Passo a Passo (Admin → Fornecedor → Admin)

#### **Fase 1: Admin Cria Rodada**

1. Admin acessa: **Central de Compras → Cotações RFQ → Nova Cotação**
2. Preenche dados da cotação (itens, quantidades, especificações)
3. Adiciona fornecedores da lista homologada
4. Clica em **"Iniciar Rodada 1"**
5. Sistema cria documento no Cosmos DB:
   ```json
   {
     "id": "rodada-123",
     "cotacao_id": "cot-456",
     "numero_rodada": 1,
     "status": "aberta",
     "ativa": true,
     "fornecedores": [
       {"id": "forn-123", "nome": "Almeida Presentes"},
       {"id": "forn-789", "nome": "Barbosa Brindes"}
     ]
   }
   ```

#### **Fase 2: Admin Gera e Envia Links**

6. Admin acessa: **Central de Compras → Gerenciar Rodadas**
7. Vê lista de rodadas com fornecedores convidados
8. Para cada fornecedor, clica em **"📋 Copiar Link"**
9. Sistema gera token JWT único:
   ```
   https://nexo.com/fornecedor/proposta/eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
   ```
10. Admin cola link no email/WhatsApp e envia para fornecedor

**Exemplo de email:**
```
Assunto: Nova Rodada de Cotação - [Nome da Cotação]

Olá Fornecedor,

Você está convidado a participar da Rodada #1 da cotação [Nome].

Acesse o link abaixo para visualizar os itens e enviar sua proposta:
👉 https://nexo.com/fornecedor/proposta/TOKEN_UNICO_123

Prazo para envio: 20/01/2025 até 18h00

Atenciosamente,
Equipe de Compras NEXO
```

#### **Fase 3: Fornecedor Acessa e Envia Proposta**

11. Fornecedor clica no link recebido
12. Sistema valida token e identifica fornecedor automaticamente
13. Fornecedor vê:
    - Número da rodada atual
    - Itens da cotação
    - Proposta anterior (se houver)
14. Fornecedor preenche/edita:
    - Preço total
    - Prazo de entrega
    - Condição de pagamento
15. Clica em **"Enviar Proposta"**
16. Sistema salva no Cosmos DB e confirma

#### **Fase 4: Admin Analisa Propostas**

17. Admin acessa: **Central de Compras → Gerenciar Rodadas**
18. Vê contador atualizado: "2/2 propostas recebidas"
19. Clica em **"Ver Propostas"**
20. Sistema exibe quadro comparativo:

```
╔══════════════════════════════════════════════════════════╗
║           Propostas Recebidas - Rodada #1               ║
╠══════════════════════════════════════════════════════════╣
║ Fornecedor          │ Preço      │ Prazo │ Condição     ║
╠══════════════════════════════════════════════════════════╣
║ Almeida Presentes   │ R$ 15.000  │ 30d   │ 30 dias      ║
║ Barbosa Brindes     │ R$ 14.500  │ 35d   │ 30/60 dias   ║
╠══════════════════════════════════════════════════════════╣
║ 🏆 Menor Preço: Barbosa Brindes (R$ 14.500)             ║
║ ⏱️ Menor Prazo: Almeida Presentes (30 dias)              ║
╚══════════════════════════════════════════════════════════╝
```

21. Admin decide:
    - **Aceitar proposta** e fechar cotação, OU
    - **Iniciar Rodada 2** com novas negociações

#### **Fase 5: Rodada 2 (Opcional)**

22. Admin clica em **"Iniciar Rodada 2"**
23. Sistema cria nova rodada no Cosmos DB
24. Admin gera novos links (ou usa os mesmos tokens)
25. Fornecedores acessam e veem:
    - **Proposta anterior pré-preenchida** (Rodada 1)
    - Podem melhorar preço/prazo
26. Enviam novas propostas
27. Admin compara novamente e fecha cotação

---

## 📊 Tabela de Integração

| Componente | Sistema Existente | Sistema Novo | Integração |
|------------|-------------------|--------------|------------|
| **Frontend Admin** | Central de Compras → Cotações | - | Adicionar submenu "Gerenciar Rodadas" |
| **Frontend Fornecedor** | - | Portal do Fornecedor (React) | Nova rota `/fornecedor/proposta/:token` |
| **Backend Admin** | Endpoints existentes | - | Adicionar rotas `/api/admin/*` |
| **Backend Fornecedor** | - | API Python/Flask | Endpoints `/api/fornecedor/*` |
| **Banco de Dados** | Cosmos DB (existente) | Cosmos DB (novos containers) | Containers `rodadas` e `propostas` |
| **Autenticação Admin** | Sistema existente | - | Usar middleware existente |
| **Autenticação Fornecedor** | - | JWT no token da URL | Novo decorator `@validar_token_fornecedor` |

---

## 🛠️ Checklist de Implementação

### Backend
- [ ] Criar containers `rodadas` e `propostas` no Cosmos DB
- [ ] Implementar endpoints admin (`/api/admin/*`)
- [ ] Implementar endpoints fornecedor (`/api/fornecedor/*`)
- [ ] Adicionar geração de tokens JWT
- [ ] Configurar CORS para permitir frontend
- [ ] Testar isolamento entre fornecedores

### Frontend Admin
- [ ] Adicionar submenu "Gerenciar Rodadas"
- [ ] Criar componente `GerenciarRodadas.tsx`
- [ ] Adicionar botão "Copiar Link" para cada fornecedor
- [ ] Criar modal "Ver Propostas" com quadro comparativo
- [ ] Integrar com backend admin

### Frontend Fornecedor
- [ ] Adicionar rota `/fornecedor/proposta/:token`
- [ ] Copiar componente `PortalFornecedor.tsx` para projeto principal
- [ ] Configurar URL da API no `.env`
- [ ] Testar fluxo completo

### Comunicação
- [ ] Configurar envio de emails com links
- [ ] Template de email para convidar fornecedores
- [ ] Notificações quando proposta é recebida

### Testes
- [ ] Testar criação de rodada
- [ ] Testar geração de tokens
- [ ] Testar acesso de fornecedor
- [ ] Testar pré-preenchimento
- [ ] Testar bloqueio de rodada encerrada
- [ ] Testar visualização de propostas no admin

---

## 🎨 Mockup da Integração

### Tela Admin "Gerenciar Rodadas"

```
╔════════════════════════════════════════════════════════════════════════╗
║ NEXO - Central de Compras › Cotações RFQ › Gerenciar Rodadas          ║
╠════════════════════════════════════════════════════════════════════════╣
║                                                                        ║
║  [+ Nova Cotação]  [🔄 Atualizar]  [🔍 Filtrar]                       ║
║                                                                        ║
║  ┌────────────────────────────────────────────────────────────────┐   ║
║  │ Cotação: Materiais de Escritório 2025 Q1                       │   ║
║  │ Rodada: #1                           Status: 🟢 Aberta          │   ║
║  │                                                                 │   ║
║  │ Fornecedores Convidados:                                        │   ║
║  │  ☑ Almeida Presentes Ltda                                      │   ║
║  │     [📋 Copiar Link] [📧 Enviar Email] [✅ Proposta Recebida]  │   ║
║  │                                                                 │   ║
║  │  ☑ Barbosa Brindes Ltda                                        │   ║
║  │     [📋 Copiar Link] [📧 Enviar Email] [⏳ Aguardando]         │   ║
║  │                                                                 │   ║
║  │ Propostas: 1/2 recebidas                                        │   ║
║  │                                                                 │   ║
║  │ [👁️ Ver Propostas] [➕ Rodada 2] [🔒 Encerrar Rodada]           │   ║
║  └────────────────────────────────────────────────────────────────┘   ║
║                                                                        ║
║  ┌────────────────────────────────────────────────────────────────┐   ║
║  │ Cotação: Brindes Corporativos                                   │   ║
║  │ Rodada: #2                           Status: 🔴 Encerrada       │   ║
║  │                                                                 │   ║
║  │ Propostas: 3/3 recebidas                                        │   ║
║  │ [👁️ Ver Propostas] [📊 Relatório] [✔️ Fechar Cotação]          │   ║
║  └────────────────────────────────────────────────────────────────┘   ║
║                                                                        ║
╚════════════════════════════════════════════════════════════════════════╝
```

---

## 📧 Template de Email Sugerido

```html
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <title>Nova Rodada de Cotação - NEXO</title>
</head>
<body style="font-family: Arial, sans-serif; line-height: 1.6;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px; border: 1px solid #ddd;">
        <h2 style="color: #2c3e50;">Nova Rodada de Cotação</h2>
        
        <p>Olá <strong>{{fornecedor_nome}}</strong>,</p>
        
        <p>Você está convidado a participar da <strong>Rodada #{{numero_rodada}}</strong> da cotação:</p>
        
        <div style="background: #f4f4f4; padding: 15px; margin: 20px 0; border-left: 4px solid #3498db;">
            <strong>{{cotacao_nome}}</strong><br>
            Prazo: {{prazo_envio}}<br>
            Itens: {{quantidade_itens}} itens
        </div>
        
        <p>Acesse o Portal do Fornecedor para visualizar os detalhes e enviar sua proposta:</p>
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{link_portal}}" 
               style="display: inline-block; padding: 12px 30px; background: #3498db; color: white; text-decoration: none; border-radius: 5px; font-weight: bold;">
                📋 Acessar Portal e Enviar Proposta
            </a>
        </div>
        
        <p><small style="color: #7f8c8d;">
            Este link é único e intransferível. Ele expira em 30 dias.<br>
            Se você participou de rodadas anteriores, sua última proposta estará pré-preenchida para facilitar.
        </small></p>
        
        <hr style="border: none; border-top: 1px solid #ddd; margin: 30px 0;">
        
        <p style="color: #7f8c8d; font-size: 12px;">
            Atenciosamente,<br>
            <strong>Equipe de Compras NEXO</strong><br>
            compras@nexo.com
        </p>
    </div>
</body>
</html>
```

---

## 🚀 Próximos Passos

1. **Integrar componentes** nos arquivos do sistema NEXO existente
2. **Configurar rotas** no React Router ou Django URLs
3. **Implementar endpoints admin** no backend
4. **Testar fluxo completo** end-to-end
5. **Configurar envio de emails** (opcional, mas recomendado)
6. **Deploy** em ambiente de staging para validação

---
