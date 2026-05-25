# Desafio: Conexão Python com NoSQL (MongoDB e Redis)

Este projeto demonstra como conectar um script Python a um banco MongoDB Atlas e a um Redis Cloud/Upstash.
Ele realiza operações básicas de CRUD no MongoDB, manipula dados no Redis e implementa um caso de uso de cache entre os dois bancos.

## Requisitos

- Python 3.8+
- `pymongo`
- `redis`

## Instalação

1. Crie um ambiente virtual Python (recomendado):

```bash
python -m venv .venv
.\.venv\Scripts\activate
```

2. Instale as dependências:

```bash
pip install -r requirements.txt
```

## Configuração

Defina as variáveis de ambiente necessárias para a conexão:

- `MONGODB_URI` - string de conexão do MongoDB Atlas
- `REDIS_URL` - string de conexão do Redis Cloud ou Upstash

Exemplo no PowerShell:

```powershell
$env:MONGODB_URI = "sua_mongodb_uri"
$env:REDIS_URL = "sua_redis_url"
```

## Execução

```powershell
python mongo_redis_demo.py
```

## O que o script faz

- Conecta ao MongoDB Atlas e cria o banco `desafio_nosql` e a coleção `produtos`
- Insere 3 produtos de exemplo
- Consulta produtos com preço maior que 10
- Atualiza o preço de um produto específico
- Remove produtos de uma categoria
- Conecta ao Redis e grava:
  - chave string `mensagem:inicio`
  - hash `usuario:1`
  - lista `logs:acesso`
- Recupera e exibe os logs de acesso
- Busca um produto pelo nome com cache Redis por 60 segundos

## Observações

- As credenciais de conexão não estão hardcoded no repositório. Use variáveis de ambiente para testes locais.
- Caso queira alterar o banco e coleção MongoDB, ajuste `MONGODB_DB` e `MONGODB_COLLECTION`.

## Arquivos gerados

- `.venv/` - ambiente virtual Python
- `__pycache__/` - cache de módulos Python
- `*.pyc` - arquivos compilados Python
- `.env` - arquivo de configuração do ambiente
