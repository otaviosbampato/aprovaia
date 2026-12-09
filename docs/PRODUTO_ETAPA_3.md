# Etapa 3 — Autenticação e perfis

**Data:** 02/12/2026 · **Escopo:** cadastro, login, recuperação de senha, verificação de e-mail, sessões, rotas protegidas, perfil e exclusão de conta. Sem billing, correção, upload ou páginas legais (Etapas 4–9).

## Decisões

- **Sessão opaca em cookie `HttpOnly`** (`aprovaia_session`), token aleatório guardado só como hash SHA-256 no banco; 14 dias fixos; revogável. Sem JWT.
- **Sem login com Google** no MVP (removido; os botões eram simulados).
- **Idade mínima 18 anos**, calculada no servidor (fuso America/Sao_Paulo). Cadastro de menor é recusado sem gravar nada além de um contador diário agregado (`age_refusal_counters`).
- **Aceite versionado** de termos e privacidade (`TERMS_VERSION`/`PRIVACY_VERSION`) gravado com data.
- **Senhas com Argon2id**; mínimo 10 caracteres.
- **Anti-enumeração:** cadastro, "esqueci a senha" e reenvio respondem `202` idêntico; login com e-mail inexistente consome o mesmo tempo de verificação e dá o mesmo erro.
- **CSRF:** `Origin` obrigatório e validado em métodos que alteram estado; `SameSite=lax`.
- **Rate limit em memória** (por processo).
- **E-mail:** SMTP genérico (qualquer provedor); modo `console` apenas em dev/teste.

## Critérios de aceite (cobertos por testes automatizados)

- Cadastro válido, e-mail duplicado (resposta idêntica), menor de 18, data futura, campos extras, senha igual ao e-mail.
- Verificação: uso único, expiração, token de outra finalidade rejeitado, reenvio invalida o anterior.
- Login: cookie `HttpOnly`/`SameSite`, resposta sem hash nem data de nascimento, erro idêntico para senha errada e e-mail inexistente, conta suspensa.
- Sessão: expirada, cookie adulterado, logout revoga no servidor, token armazenado só como hash.
- Recuperação: uso único, expiração, novo pedido invalida o anterior, encerra todas as sessões.
- Perfil, troca de senha (mantém só a sessão atual), exclusão de conta com cascata e cookie limpo.
- Segurança: CSRF (Origin ausente/estranho), rate limits, `no-store`, validação de configuração em staging/produção, SMTP (STARTTLS/SSL), falha de envio sem vazar dados.
- Migration: upgrade, `alembic check`, downgrade e novo upgrade.

Executar: `cd backend && pytest -q` (84 testes). Frontend: `cd frontend && npm install && npm run lint && npm run build`.

## Validação manual

1. `cd backend && cp .env.example .env && alembic -c alembic.ini upgrade head && uvicorn app.main:app --reload`
2. `cd frontend && npm install && npm run dev` (http://localhost:5173).
3. Em `/cadastro`, crie uma conta maior de 18 anos. O link de confirmação aparece no **log do backend** (modo `console`).
4. Abra o link (`/verificar-email?token=...`), faça login e acesse `/conta` e `/redacoach`.
5. Tente cadastrar com data de nascimento de menor: deve ser recusado.
6. Sem login, `/conta` e `/redacoach` redirecionam para `/login`.
7. Teste "Esqueci minha senha" (link no log), troca de senha e exclusão da conta.

## Staging/produção (manual)

- Escolher provedor SMTP, criar remetente/domínio (SPF, DKIM) e configurar `EMAIL_BACKEND=smtp`, `SMTP_*`, `EMAIL_FROM` nos secrets.
- Site e API sob o mesmo domínio raiz; `CORS_ORIGINS` e `FRONTEND_BASE_URL` com o endereço real (https); `SESSION_COOKIE_DOMAIN` com o domínio raiz.
- Atrás de proxy: `uvicorn --proxy-headers --forwarded-allow-ips=...`.
- Rodar `alembic upgrade head`.

## Riscos e pendências

- **Rate limit por processo:** não protege contra distribuição entre instâncias; trocar por Redis/banco se houver mais de uma instância.
- **Idade por autodeclaração:** é a decisão registrada; não há verificação documental. Menores identificados: `python -m app.cli suspend-user|delete-user EMAIL`.
- **Termos/privacidade:** o cadastro grava o aceite, mas as páginas legais ainda não existem (Etapa 9); por isso a caixa de aceite não tem links. Não coletar dados reais antes de publicá-las.
- **Exportação de dados (LGPD)** ainda não implementada; exclusão de conta já remove conta, sessões e tokens (dados de redações serão cobertos nas etapas 5+).
- **Sem MFA, sem login social, sem trilha de auditoria administrativa.**
- Sessão com duração fixa de 14 dias (sem renovação deslizante).
- Teste visual no navegador integrado não foi concluído (a ferramenta travou); o fluxo foi validado por testes automatizados, `curl` contra a API real e build/lint/tsc do frontend. Recomenda-se passar pelo roteiro manual acima.
