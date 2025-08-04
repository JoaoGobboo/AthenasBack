# Sistema de Votação Blockchain - Backend

Backend do sistema de votação descentralizado baseado em blockchain Ethereum, desenvolvido como parte do Trabalho de Conclusão de Curso da Universidade Positivo.

## 🏗️ Arquitetura

### Tecnologias Utilizadas
- **Python 3.11** - Linguagem principal
- **Flask** - Framework web
- **SQLAlchemy** - ORM para banco de dados
- **Web3.py** - Integração com blockchain Ethereum
- **MySQL** - Banco de dados relacional
- **Docker** - Containerização
- **Ganache** - Blockchain local para desenvolvimento

### Estrutura do Projeto
```
backend/
├── app.py                     # Arquivo principal Flask
├── config.py                  # Configurações
├── routes/
│   └── voting_routes.py       # Rotas da API REST
├── models/
│   └── models.py              # Modelos SQLAlchemy
├── services/
│   └── blockchain_service.py  # Integração blockchain
├── contracts/
│   └── VotingContract.sol     # Smart contract
└── requirements.txt           # Dependências
```

## 🚀 Como Executar

### Pré-requisitos
- Docker e Docker Compose
- Python 3.11+ (para desenvolvimento local)
- Git

### 1. Com Docker (Recomendado)
```bash
# Clone o repositório
git clone <repository-url>
cd backend

# Configure as variáveis de ambiente
cp .env.example .env
# Edite o arquivo .env conforme necessário

# Execute todos os serviços
docker-compose up --build

# A API estará disponível em http://localhost:5000
```

### 2. Desenvolvimento Local
```bash
# Crie ambiente virtual
python -m venv venv
source venv/bin/activate  # Linux/Mac
# venv\Scripts\activate   # Windows

# Instale dependências
pip install -r requirements.txt

# Configure variáveis de ambiente
cp .env.example .env

# Execute a aplicação
python app.py
```

## 📋 Requisitos Funcionais Implementados

Baseado na especificação do TCC:

- **RF01** - ✅ Autenticar usuário via MetaMask
- **RF02** - ✅ Registrar voto na blockchain
- **RF03** - ✅ Consultar resultados das eleições
- **RF04** - ✅ Gerenciar eleições (criar/ativar)
- **RF05** - ✅ Armazenar metadados em banco relacional
- **RF06** - ✅ Validar votos registrados
- **RF07** - ✅ Verificar integridade via auditoria
- **RF08** - ✅ Proteger dados sensíveis

## 🔗 API Endpoints

### Autenticação
```http
POST /api/auth/login
Content-Type: application/json

{
  "wallet_address": "0x1234...",
  "username": "João Silva"
}
```

### Eleições
```http
# Listar eleições
GET /api/elections

# Criar eleição (requer auth de admin)
POST /api/elections
Authorization: Bearer <jwt_token>

{
  "titulo": "Eleição 2025",
  "descricao": "Eleição para diretoria",
  "data_inicio": "2025-01-01T10:00:00Z",
  "data_fim": "2025-01-07T18:00:00Z",
  "candidatos": [
    {"nome": "Candidato A", "numero": 1},
    {"nome": "Candidato B", "numero": 2}
  ]
}

# Ativar eleição
POST /api/elections/{id}/activate
Authorization: Bearer <jwt_token>

# Consultar resultados
GET /api/elections/{id}/results
```

### Votação
```http
# Registrar voto
POST /api/elections/{id}/vote
Authorization: Bearer <jwt_token>

{
  "candidate_id": 1
}
```

### Auditoria
```http
# Auditar voto específico
GET /api/audit/{vote_hash}

# Auditar eleição completa
GET /api/audit/election/{election_id}
```

## 🗄️ Modelos de Dados

### Usuario
- `wallet_address` - Endereço da carteira (MetaMask)
- `username` - Nome do usuário
- `tipo` - ELEITOR | AUDITOR | ADMIN
- `is_active` - Status ativo

### Eleicao
- `titulo` - Título da eleição
- `descricao` - Descrição
- `status` - RASCUNHO | ATIVA | ENCERRADA | CANCELADA
- `data_inicio/data_fim` - Período de votação
- `blockchain_tx_hash` - Hash da transação na blockchain

### Candidato
- `nome` - Nome do candidato
- `numero` - Número do candidato
- `eleicao_id` - Referência à eleição

### Voto
- `vote_hash` - Hash único do voto
- `blockchain_tx_hash` - Hash da transação na blockchain
- `usuario_id` - Referência ao eleitor
- `eleicao_id` - Referência à eleição
- `candidato_id` - Referência ao candidato

## 🔐 Segurança

### Autenticação
- JWT tokens para sessões
- Autenticação via assinatura da carteira MetaMask
- Verific