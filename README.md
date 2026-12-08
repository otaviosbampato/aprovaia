<p align="center">
  <img src="docs/assets/logo.png" alt="Logo Aprova.ia" width="160" />
</p>

# Aprova.ia

Plataforma de preparação para o ENEM com correção de redações assistida por IA, baseada na cartilha oficial do Inep.

> [!NOTE]
> Parte da interface ainda usa dados de exemplo, veja [Status](#status).

## Sobre o Projeto

A redação é a parte mais pesada do ENEM e a que menos recebe explicação. O Aprova.ia usa IA para preencher essa lacuna, aplicada a uma regra concreta: a cartilha oficial do Inep para 2026.

A IA não decide a nota. As regras da cartilha ficam versionadas como dados (níveis, competências, tetos de anulação e tangenciamento) e são validadas pelo código. O modelo propõe a avaliação com trechos citados da própria redação; trechos inexistentes são descartados, e a anulação só é aplicada com alta confiança e evidência. O resultado é apresentado como segunda opinião, não como nota oficial.

O projeto também inclui autenticação completa (verificação de e-mail, recuperação de senha e sessões em cookie `HttpOnly`), cadastro restrito a maiores de 18 anos validado no servidor e documentos legais de LGPD e proteção de menores.

## Status

| Área                                                                  | Situação                         |
| --------------------------------------------------------------------- | -------------------------------- |
| Cadastro, verificação de e-mail, login, recuperação de senha e perfil | Pronto                           |
| Correção de redação (RedaCoach): pipeline, regras e limites de uso    | Pronto, sem provedor de IA ativo |
| Banco de questões                                                     | Dados de exemplo (8 itens)       |
| Chat com IA                                                           | Respostas fixas na interface     |
| Planos e checkout                                                     | Não implementado                 |
| Upload de PDF, DOCX ou imagem                                         | Não implementado                 |
| Histórico de redações e dashboard                                     | Não implementado                 |

### Próximos focos

- Ativar um provedor de IA e medir a acurácia da correção por competência.
- Histórico de redações e painel do estudante.
- Upload e OCR de redações.
- Billing com limites por plano.
- Banco de questões com fonte licenciada.
- Conformidade com a LGPD (documentos em [docs/legal](docs/legal)).

## Tecnologias

### Frontend

- React 19
- TypeScript
- Vite
- React Router DOM

### Backend

- Python 3.10+
- FastAPI
- SQLAlchemy e Alembic (SQLite local, PostgreSQL em produção)
- Groq (IA, integração pronta e desabilitada por padrão)

## Estrutura do Projeto

```
aprovaia/
├── frontend/          # Aplicação React (Vite)
│   └── src/           # Páginas, componentes e estilos
├── backend/           # API FastAPI
│   ├── app/           # Rotas, serviços, modelos e pipeline de correção
│   ├── alembic/       # Migrations do banco
│   └── tests/         # Testes automatizados
└── docs/              # Produto, handoffs, cartilha e documentos legais
```

## Instalação

> [!IMPORTANT]
> Requisitos: Node.js 20.19+ e Python 3.10+.

### Backend

```bash
cd backend
python -m venv .venv
. .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env
alembic -c alembic.ini upgrade head
uvicorn app.main:app --reload
```

A API ficará disponível em `http://localhost:8000`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

A aplicação ficará disponível em `http://localhost:5173`. A URL da API vem de `VITE_API_URL` (padrão `http://localhost:8000`).

## Variáveis de Ambiente

> [!WARNING]
> Nunca versione o arquivo `.env` nem chaves de API.

O `backend/.env.example` já traz os valores de desenvolvimento. As principais variáveis são:

| Variável            | Finalidade                                                                  |
| ------------------- | --------------------------------------------------------------------------- |
| `DATABASE_URL`      | SQLite local por padrão; PostgreSQL usa `postgresql+psycopg://`             |
| `CORS_ORIGINS`      | Origens do frontend, separadas por vírgula                                  |
| `FRONTEND_BASE_URL` | Base dos links enviados por e-mail                                          |
| `EMAIL_BACKEND`     | `console` em desenvolvimento: os links de e-mail aparecem no log do backend |
| `GRADING_PROVIDER`  | `disabled` (padrão) ou `groq`                                               |
| `GROQ_API_KEY`      | Obrigatória apenas com `GRADING_PROVIDER=groq`                              |

A lista completa está em [backend/README.md](backend/README.md).

## Testes

```bash
cd backend
pytest -q
```

```bash
cd frontend
npm run build
```

## Documentação

- [Backend](backend/README.md): rotas, variáveis e pipeline de correção.
- [Etapas do produto](docs/) e [pendências](docs/PENDENCIAS.md).
- [Documentos legais](docs/legal): termos, privacidade e política para menores.

## Autoria

[Otávio Sbampato Andrade](https://github.com/otaviosbampato)
