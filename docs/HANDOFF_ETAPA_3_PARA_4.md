# Handoff: Etapa 3 concluída → Etapa 4 (Cartilha e avaliação oficial)

**Data:** 02/12/2026. Detalhes da Etapa 3 em [PRODUTO_ETAPA_3.md](./PRODUTO_ETAPA_3.md).

## O que foi feito na Etapa 3

- **Backend (FastAPI):** cadastro com data de nascimento (18+ validado no servidor; menor é recusado sem gravar dados, só contador diário agregado), aceite versionado de termos/privacidade, login/logout, verificação de e-mail, recuperação e troca de senha, perfil, exclusão de conta. Argon2id, sessão opaca em cookie `HttpOnly` (token só como hash no banco), CSRF por `Origin`, rate limit em memória, respostas anti-enumeração, e-mail via SMTP genérico (modo `console` em dev).
- **Banco:** migration `20261202_0002` (`users`, `user_sessions`, `email_tokens`, `age_refusal_counters`), testada com upgrade, `alembic check` e downgrade.
- **Frontend:** `AuthProvider`/`useAuth`, páginas `/login`, `/cadastro`, `/esqueci-senha`, `/redefinir-senha`, `/verificar-email`, `/conta`; `/conta` e `/redacoach` protegidas por `RequireAuth`; modal de login/Google simulado removido de `Planos`.
- **Extras:** `python -m app.cli suspend-user|delete-user EMAIL`; docs e `.env.example` atualizados.
- **Verificação:** 84 testes de backend passando; `tsc`, `eslint` e `vite build` do frontend passando; fluxo conferido por `curl` contra a API real. As telas **não** foram testadas em navegador (ferramenta travou); use o roteiro manual em `PRODUTO_ETAPA_3.md`.

## Pontos que a Etapa 4 deve usar

- Dependências prontas em `backend/app/api/deps.py`: `get_current_user` e `get_verified_user` (use esta nas rotas de correção).
- Erros no formato `ApiError(status, code, message)` → `detail={"code","message"}`.
- Rate limiter em `app/core/rate_limit.py` (adicione um limite por usuário para correções; é por processo).
- Rotas que alteram estado exigem `Origin` válido; o frontend usa `src/lib/api.ts` (`credentials: 'include'`). Use-o também para a correção.
- Testes: fixtures `client`/`db` em `backend/tests/conftest.py` e `tests/helpers.py` (`create_user`, `login`).

## Estado herdado que importa

- **Não existe endpoint de correção no backend.** `frontend/src/pages/RedaCoach.tsx` chama `POST /corrigir-redacao`, que não existe mais. A Etapa 4 deve criá-lo (autenticado) e ajustar o frontend; não recriar um endpoint sem autenticação.
- Cartilha oficial: `docs/fontes/cartilha_enem_2026.pdf` (SHA-256 `3782d967330ae9bdda83667cf7680834fd89107b1db2123bbd9707c6cdaf1413`; URLs oficiais em `docs/PENDENCIAS.md`, P1). O arquivo foi movido de `docs/` para `docs/fontes/` (aparece como removido/novo no git).
- Provedor de IA ainda **não decidido** (PENDENCIAS P5: Claude recomendado; sem conta, modelo, teto de custo nem DPA). Não há chave de IA no repositório; não leia nem copie `backend/.env`.

## Instruções para o agente da Etapa 4

Escopo do handoff (`IMPLEMENTATION_HANDOFF.md` §2 etapa 4 e §4–5): sessão **exclusivamente** sobre qualidade da correção.

1. **Antes de codar:** confirmar com o responsável o provedor/modelo de IA, o teto de custo e a decisão de enviar redações a esse fornecedor (LGPD; ver `docs/legal/`). Sem isso, implementar apenas a camada de regras e a avaliação offline.
2. Transformar a cartilha em **regras versionadas** (arquivo de dados + versão): 5 competências, níveis 0/40/80/120/160/200, anulação, tangenciamento, direitos humanos, recusas. Citar página/seção da cartilha em cada regra; não usar fontes de terceiros.
3. Substituir o prompt antigo por um **pipeline**: adequação do texto → sinais de anulação → competência por competência com evidências → validar escala e **soma = nota geral** → verificação cruzada. Remover instruções contraditórias (ex.: "não seja muito criterioso") e qualquer "dois avaliadores" simulado.
4. Gravar a **versão da cartilha/configuração** usada em cada correção (a persistência do histórico é a Etapa 5; aqui basta o contrato do resultado).
5. Criar o **conjunto de redações de referência** e o relatório de métricas por competência (MAE, concordância por nível, falsa anulação, JSON inválido, latência p50/p95, custo). Só usar redações com licença/permissão; sem dados pessoais reais.
6. Endpoint autenticado e verificado (`get_verified_user`), com limite por usuário, tratamento de indisponibilidade do provedor e logs **sem** texto da redação.
7. Testes automatizados com o provedor **simulado** (fake injetável) e instruções de validação manual. Não afirmar acurácia que não foi medida; documentar riscos em `docs/PRODUTO_ETAPA_4.md`.

## Pendências herdadas (não bloqueiam a Etapa 4, mas bloqueiam publicar)

- Publicar termos/privacidade com data de vigência (Etapa 9) e implementar exportação de dados; **não coletar dados reais antes**.
- Escolher provedor SMTP, hospedagem e PostgreSQL (PENDENCIAS P3/P4).
- Rate limit em memória só serve para uma instância.
- Sem MFA, login social, auditoria administrativa ou renovação deslizante de sessão.
- Planos/preços/promessas em `Planos.tsx` continuam fictícios (Etapa 9).
