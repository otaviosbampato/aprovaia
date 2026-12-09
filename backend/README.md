# Backend

API FastAPI do Aprova.ia. Inclui infraestrutura (Etapa 2) e autenticação (Etapa 3). Checkout, upload e correção de redações permanecem fora do escopo.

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
uvicorn app.main:app --reload
```

Endpoints de operação:

- `GET /health/live`: confirma que o processo responde.
- `GET /health/ready`: confirma conectividade com o banco ou retorna `503`.

Autenticação (sessão por cookie `HttpOnly`; respostas com `Cache-Control: no-store`):

| Rota | Função |
| --- | --- |
| `POST /auth/register` | Cadastro (18+ validado no servidor). Resposta `202` genérica. |
| `POST /auth/verify-email` | Confirma e-mail com token de uso único (24 h). |
| `POST /auth/resend-verification` | Novo link de confirmação. `202` genérico. |
| `POST /auth/login` / `POST /auth/logout` | Abre/encerra a sessão (cookie). |
| `POST /auth/forgot-password` / `POST /auth/reset-password` | Recuperação de senha (token de 1 h, uso único; encerra todas as sessões). |
| `GET/PATCH /users/me` | Perfil. |
| `POST /users/me/change-password` | Troca de senha; encerra as outras sessões. |
| `POST /users/me/delete` | Exclui a conta (corpo: `{"password": ...}`). |

Regras importantes:

- **Origin obrigatório:** `POST/PATCH/PUT/DELETE` precisam do cabeçalho `Origin` presente em `CORS_ORIGINS`, senão `403 untrusted_origin` (defesa contra CSRF). Navegadores enviam sozinhos; clientes como `curl` precisam enviar `-H "Origin: ..."`.
- **Mesmo domínio raiz:** com `SameSite=lax`, site e API precisam estar sob o mesmo domínio registrável (ex.: `app.exemplo.com` e `api.exemplo.com`, usando `SESSION_COOKIE_DOMAIN=.exemplo.com`).
- **Rate limit em memória:** vale por processo (uma instância). Atrás de proxy, rode o uvicorn com `--proxy-headers --forwarded-allow-ips=<IP do proxy>` para enxergar o IP real. Com várias instâncias, será preciso um armazenamento compartilhado.
- **Staging/produção** exigem `EMAIL_BACKEND=smtp` + `SMTP_HOST`, cookie `secure` e `FRONTEND_BASE_URL` em `https`; a aplicação não inicia sem isso.
- **Administração mínima:** `python -m app.cli suspend-user EMAIL` e `python -m app.cli delete-user EMAIL` (suspensão/exclusão de menores identificados).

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
| `FRONTEND_BASE_URL` | Base dos links enviados por e-mail (`/verificar-email`, `/redefinir-senha`). |
| `TERMS_VERSION` / `PRIVACY_VERSION` | Versões gravadas no aceite do cadastro. |
| `SESSION_COOKIE_NAME` / `_DOMAIN` / `_SAMESITE` / `_SECURE` | Cookie de sessão (`secure` automático fora de dev/test). |
| `SESSION_TTL_DAYS` | Duração fixa da sessão (1–90, padrão 14). |
| `RATE_LIMIT_ENABLED` | Liga/desliga limites de tentativas. |
| `EMAIL_BACKEND` / `EMAIL_FROM` | `console` (dev/test) ou `smtp`. |
| `SMTP_HOST` / `SMTP_PORT` / `SMTP_USERNAME` / `SMTP_PASSWORD` / `SMTP_STARTTLS` | Servidor SMTP (qualquer provedor). |
| `GRADING_PROVIDER` / `GRADING_MODEL` | Provedor de IA da correção. Hoje só `disabled` existe (o endpoint responde 503). |
| `GRADING_MAX_WORKERS` | Chamadas de competência em paralelo (1–5). |
| `GRADING_LIMIT_PER_HOUR` / `GRADING_LIMIT_PER_DAY` | Correções por usuário (padrão 5/h e 20/dia, por processo). |
| `GRADING_PRICE_INPUT_PER_MTOK` / `GRADING_PRICE_OUTPUT_PER_MTOK` | Preços em USD por milhão de tokens, só para estimar custo. |

## Correção (Etapa 4)

O pacote `app/grading/` contém as regras versionadas da cartilha (`data/cartilha_enem_2026.json`), o pipeline (adequação → anulação → 5 competências → verificação cruzada → agregação) e a avaliação offline (`python -m app.grading.evaluation`; veja `evaluation/README.md`). `POST /corrections` e `GET /corrections/status` exigem usuário verificado. Sem cliente de IA configurado (decisão P5), a resposta é 503. Detalhes em [docs/PRODUTO_ETAPA_4.md](../docs/PRODUTO_ETAPA_4.md).

## Pendências

Ainda não existem planos, assinaturas, checkout nem upload; dependem das etapas posteriores do handoff e das decisões jurídicas/comerciais. Pendências específicas da autenticação estão em [docs/PRODUTO_ETAPA_3.md](../docs/PRODUTO_ETAPA_3.md).
