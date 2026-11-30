# Backend

Infraestrutura FastAPI da Etapa 2. Esta entrega expõe somente liveness e readiness; autenticação, checkout, upload e correção de redações permanecem fora do escopo.

## Configuração local

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Nunca versione `.env`. Em `staging` e `production`, use um gerenciador de segredos e configure origens CORS explícitas, sem `*`.

## Banco e migrations

SQLite é o padrão local. PostgreSQL deve usar uma URL iniciada por `postgresql+psycopg://`.

```bash
cd backend
alembic -c alembic.ini upgrade head
```

O downgrade da revisão atual pode ser verificado antes de promovê-la para outro ambiente:

```bash
alembic -c alembic.ini downgrade base
```

## Execução

```bash
cd backend
uvicorn main:app --reload
```

Endpoints de operação:

- `GET /health/live`: confirma que o processo responde.
- `GET /health/ready`: confirma conectividade com o banco ou retorna `503`.

## Testes

```bash
cd backend
pytest -q
```

## Variáveis

| Variável | Finalidade |
| --- | --- |
| `APP_NAME` | Nome exibido na API. |
| `APP_VERSION` | Versão declarada na API. |
| `ENVIRONMENT` | `development`, `test`, `staging` ou `production`. |
| `LOG_LEVEL` | Nível de logs estruturais. |
| `DATABASE_URL` | URL do PostgreSQL ou SQLite local. |
| `CORS_ORIGINS` | Lista de origens separadas por vírgula. |

## Pendências da próxima etapa

Este esqueleto não cria contas, planos, assinaturas, checkout, tabelas de usuários ou pipeline de correção. Esses recursos dependem das etapas posteriores do handoff e das decisões jurídicas/comerciais ainda bloqueadas.
