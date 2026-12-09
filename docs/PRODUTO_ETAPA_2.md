# Etapa 2 — Estrutura do backend

**Status:** implementada para validação local  
**Data:** 30/11/2026  
**Escopo:** somente infraestrutura do backend; não há autenticação, checkout, upload, OCR ou correção de redações.

## Validação prévia da cartilha

Antes das alterações de código, `docs/cartilha_enem_2026.pdf` foi verificado novamente:

- arquivo PDF válido;
- título interno: _A Redação do Enem 2026 — Cartilha do(a) Participante_;
- órgão: Inep/MEC;
- publicação on-line indicada no próprio documento: setembro de 2026;
- 82 páginas, A4;
- SHA-256: `3782d967330ae9bdda83667cf7680834fd89107b1db2123bbd9707c6cdaf1413`, igual ao registrado na Etapa 1.

A URL primária oficial ainda não foi localizada nos metadados do PDF nem validada nesta sessão. Portanto, a implementação desta etapa não extrai nem incorpora regras da cartilha; o documento permanece apenas como fonte versionada para a Etapa 4.

## Entrega

- entrada da aplicação reorganizada em `backend/main.py`, com aplicação modular em `backend/app`;
- configuração centralizada por `pydantic-settings`;
- modelos Pydantic de resposta de health;
- SQLAlchemy, dependência de sessão síncrona para esta etapa e readiness com `SELECT 1`;
- Alembic e migration inicial para metadados operacionais da aplicação;
- CORS limitado a origens configuradas; `*` bloqueado em staging e produção;
- endpoints `/health/live` e `/health/ready`;
- `.env` removido do versionamento e `.env.example` adicionado;
- dependências de runtime e teste pinadas;
- testes automatizados de saúde, conectividade, configuração e CORS.

O endpoint monolítico anterior de correção e sua integração com Groq foram desativados nesta entrega. A reintrodução controlada pertence exclusivamente à Etapa 4.

## Critérios de aceite

- [x] backend modular;
- [x] configuração centralizada e sem segredo versionado;
- [x] banco SQLAlchemy e migration;
- [x] CORS restrito;
- [x] health checks;
- [x] testes automatizados;
- [x] nenhuma autenticação, checkout ou correção nova implementada.

## Validação manual

```bash
cd backend
python -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
alembic -c alembic.ini upgrade head
uvicorn main:app --reload
```

Em outro terminal:

```bash
curl -i http://127.0.0.1:8000/health/live
curl -i http://127.0.0.1:8000/health/ready
```

Para validar CORS:

```bash
curl -i -X OPTIONS http://127.0.0.1:8000/health/live \
  -H 'Origin: http://localhost:5173' \
  -H 'Access-Control-Request-Method: GET'
```

## Riscos e pendências

1. A URL primária oficial da cartilha permanece pendente; o checksum local não substitui essa validação de origem.
2. A infraestrutura de banco existe, mas PostgreSQL gerenciado, região e credenciais continuam pendentes.
3. A tabela inicial de metadados não representa domínio de produto; usuários, assinaturas, redações e uso serão modelados nas etapas autorizadas.
4. A remoção temporária do endpoint de correção é intencional: o código anterior não atendia à cartilha vigente e sua correção deve ocorrer somente na Etapa 4.
5. Migração deve ser executada contra staging antes de qualquer promoção futura; SQLite cobre apenas desenvolvimento e testes.
6. Não há rate limiting, observabilidade externa ou logs estruturados completos; pertencem à Etapa 12/13.

O acompanhamento consolidado das pendências, responsáveis e ações manuais está em [PENDENCIAS.md](./PENDENCIAS.md).
