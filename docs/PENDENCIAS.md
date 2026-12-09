# Pendências — Etapas 1 e 2

**Atualizado em:** 02/12/2026  
**Objetivo:** separar claramente o que ainda exige ação humana do que já está implementado e indicar exatamente o que deve ser criado ou baixado.

## Leitura rápida

A estrutura técnica da Etapa 2 está concluída e validada. Ainda não há pendência de código dentro do escopo aprovado da etapa: a aplicação é modular, possui configuração centralizada, banco SQLAlchemy, migration, CORS restrito e health checks.

Existem pendências de produto, comprovação documental, infraestrutura externa e jurídico. Elas não impedem a execução local da Etapa 2, mas impedem publicação e impedem certas etapas futuras.

## 1. Pendências que exigem ação manual do responsável

### P0 — Higienizar credenciais que tenham estado no `.env` (RESOLVIDO)

### P1 — Confirmar a origem oficial da cartilha (RESOLVIDO)

**Situação:** o PDF em `docs/cartilha_enem_2026.pdf` passou nas validações técnica e de conteúdo, mas ainda falta registrar a URL primária oficial do gov.br/Inep.

**Você deve fazer manualmente:**

1. Abrir no navegador a página oficial do Inep/MEC que disponibiliza a cartilha 2026.
2. Copiar a URL completa da página oficial, não uma repostagem de escola, portal educacional ou buscador.
3. Salvar, quando o navegador permitir, a página como PDF em:
   - `docs/fontes/cartilha_enem_2026_pagina_oficial.pdf`
4. Confirmar se o PDF baixado pelo link oficial é idêntico ao arquivo atual. O checksum esperado do arquivo atual é:
   - `3782d967330ae9bdda83667cf7680834fd89107b1db2123bbd9707c6cdaf1413`
5. Informar neste chat apenas a URL pública e a data de acesso. Não enviar credenciais ou cookies.

url download: https://download.inep.gov.br/publicacoes/institucionais/avaliacoes_e_exames_da_educacao_basica/cartilha_enem_2026.pdf
url pagina: https://www.gov.br/inep/pt-br/centrais-de-conteudo/acervo-linha-editorial/publicacoes-institucionais/avaliacoes-e-exames-da-educacao-basica/a-redacao-do-enem-2026-cartilha-do-a-participante

### P2 — Políticas legais e proteção de menores (REDIGIDAS — PUBLICAÇÃO PENDENTE DE DATA E REVISÃO FINAL)

**Situação:** as políticas foram redigidas em [docs/legal/](./legal/) com as decisões adotadas pelo responsável:

- **Idade mínima de 18 anos.** Menores não criam conta, com ou sem autorização de responsáveis. A validação é feita por data de nascimento no cadastro, sem fluxo parental e sem coleta de dados de responsáveis.
- Textos de menores não são coletados nem usados para treino.
- Os demais itens estão descritos em cada documento.

Documentos:

- [TERMOS_DE_USO.md](./legal/TERMOS_DE_USO.md);
- [POLITICA_DE_PRIVACIDADE.md](./legal/POLITICA_DE_PRIVACIDADE.md);
- [MENORES_E_RESPONSAVEIS.md](./legal/MENORES_E_RESPONSAVEIS.md) (regra de idade mínima e bloqueio);
- [RETENCAO_E_EXCLUSAO.md](./legal/RETENCAO_E_EXCLUSAO.md);
- [REGISTRO_DE_APROVACAO.md](./legal/REGISTRO_DE_APROVACAO.md).

**Você deve fazer:**

- confirmar as decisões do registro, principalmente a idade mínima e a responsabilidade por cadastros falsos;
- decidir se vai contratar revisão jurídica antes da publicação (recomendado, mas não bloqueia o MVP sem coleta real);
- publicar os documentos com data de vigência;
- confirmar os operadores definitivos após a escolha de infraestrutura (P3).

**Controle de idade:** autodeclaração no cadastro, com suspensão, exclusão e canal de denúncia. Ver [MENORES_E_RESPONSAVEIS.md](./legal/MENORES_E_RESPONSAVEIS.md), seção 5.

**Bloqueio:** não coletar dados reais antes de publicar os documentos e implementar a validação de idade, exportação e exclusão.

### P3 — Decisões de infraestrutura

**Situação:** a infraestrutura foi recomendada, mas nenhum provedor, região, domínio ou conta foi contratado e validado.

**Você deve decidir:**

- hospedar o backend em Railway ou Render, ou escolher outro provedor;
- contratar um PostgreSQL gerenciado;
- escolher a região de banco e backend;
- confirmar backups automáticos e política de restauração;
- escolher domínio e subdomínios, por exemplo site e API;
- escolher onde os secrets serão armazenados;
- escolher provedor de monitoramento;
- definir quem administra as contas e como será feita a recuperação delas;
- confirmar o orçamento máximo de R$ 300/mês ou alterá-lo.

**Eu posso fazer depois:** preparar configuração de deploy, variáveis, Docker, pipeline e documentação específicos do provedor escolhido.

### P4 — Criar o PostgreSQL de staging

**Observação importante:** você não precisa criar um banco gerenciado para rodar localmente. O padrão local usa SQLite, e a migration cria o arquivo `backend/aprovaia.db`.

Para staging ou produção, **crie o banco manualmente no painel do provedor**:

1. Entre no provedor de PostgreSQL escolhido.
2. Crie uma instância nova separada para staging.
3. Escolha a mesma região aproximada do backend, quando possível.
4. Habilite conexões TLS, backups e restauração.
5. Defina usuário com acesso somente à base do Aprova.ia; não use o superusuário do provedor na aplicação.
6. Copie a URL de conexão diretamente para o gerenciador de secrets do backend.
7. Configure a variável `DATABASE_URL` com este formato, sem colocar o valor neste chat ou no repositório:

   ```text
   postgresql+psycopg://USUARIO:SENHA@HOST:PORTA/NOME_DO_BANCO
   ```

8. Configure também:

   ```text
   ENVIRONMENT=staging
   CORS_ORIGINS=https://staging.seu-dominio.example
   LOG_LEVEL=INFO
   ```

9. Depois do deploy do backend, execute no ambiente de staging:

   ```bash
   alembic -c alembic.ini upgrade head
   ```

10. Valide:

```bash
curl -i https://api-staging.seu-dominio.example/health/live
curl -i https://api-staging.seu-dominio.example/health/ready
```

`/health/ready` só deve retornar `200` após a aplicação conseguir executar a consulta de prontidão no PostgreSQL.

**Nunca faça:** publicar a URL de conexão, a senha, um token ou um print contendo secrets. No projeto, mantenha somente `.env.example`.

**Rollback da migration:**

```bash
alembic -c alembic.ini downgrade base
```

Esse rollback deve ser testado primeiro em staging, nunca diretamente em produção sem backup validado.

### P5 — Conta e modelo de IA

**Situação:** Claude foi recomendado, mas modelo, região/processamento, limites, fallback e orçamento ainda não foram fechados. A Etapa 4 deixou pipeline, endpoint, avaliação offline e testes prontos com provedor simulado; falta apenas o cliente real (`app/grading/factory.py` hoje devolve sempre `DisabledProvider`, e `POST /corrections` responde 503).

**Você deve fazer manualmente:**

- criar a conta organizacional da API;
- definir o modelo que será avaliado;
- habilitar teto financeiro e alertas;
- guardar a chave no gerenciador de secrets;
- revisar retenção, treinamento, termos e localização do processamento no contrato/DPA;
- aprovar verba para testar 100 redações representativas;
- decidir fallback e comportamento em indisponibilidade.

**Eu posso fazer depois:** implementar o cliente de IA real atrás da interface `GradingProvider`, rodar a avaliação offline com redações rotuladas e medir custo, latência e falhas. Sem esse conjunto (≥100 redações licenciadas e rotuladas por especialistas), nenhuma acurácia pode ser afirmada.

### P6 — Regras comerciais finais e Mercado Pago

**Situação:** Mercado Pago com checkout hospedado foi recomendado, mas a conta, sandbox e políticas comerciais continuam pendentes.

**Você deve decidir antes da Etapa 8:**

- mensal ou anual;
- cancelamento, reembolso, reativação e inadimplência;
- tolerância de vencimento;
- cupons e afiliados;
- créditos não usados;
- impostos e emissão fiscal;
- aprovação final dos preços e limites;
- criação da conta e das credenciais de sandbox do Mercado Pago.

**Eu posso fazer depois:** implementar checkout, webhook assinado, idempotência e reconciliação. Nada de pagamento será liberado pelo retorno do navegador.

### P7 — Identidade e conteúdo publicável

**Você deve aprovar ou fornecer:**

- domínio e subdomínios;
- nome e logotipo finais;
- paleta, tipografia, favicon e imagem social;
- copy final dos planos;
- textos jurídicos aprovados;
- remoção ou comprovação das estatísticas comerciais atuais.

## 2. Documentos ou arquivos que você precisa baixar

### Necessários agora

1. **Página oficial de origem da cartilha 2026**, salva pelo navegador em:
   - `docs/fontes/cartilha_enem_2026_pagina_oficial.pdf`

   Motivo: comprovar a publicação do Inep/MEC e a URL primária.

2. **URL oficial em texto**, enviada no chat sem autenticação:
   - URL completa;
   - data em que você acessou;
   - nome exibido da publicação.

   Não é necessário baixar cookies ou HTML autenticado.

3. **Confirmação visual de que a página oficial disponibiliza o mesmo PDF**, por meio de uma captura somente se a impressão da página não funcionar. Arquivo sugerido:
   - `docs/fontes/cartilha_enem_2026_comprovacao.png`

O PDF da cartilha já está no projeto como `docs/cartilha_enem_2026.pdf`; não substitua nem duplique arquivos até eu comparar o checksum.

### Úteis, mas ainda não bloqueadores da Etapa 2

- edital oficial do Enem 2026, se houver necessidade de registrar datas e condições fora da cartilha: `docs/fontes/edital_enem_2026.pdf`;
- páginas oficiais dos provedores escolhidos para banco, hosting e monitoramento não precisam ser commitadas; consulte-as diretamente durante a contratação;
- documentação completa do Mercado Pago será necessária quando a Etapa 8 começar, mas não precisa ser baixada agora;
- inventário ou licença das questões somente será necessário quando o banco de questões sair do bloqueio atual.

### Não devem ser baixados nem adicionados ao projeto

- chaves, tokens, cookies, arquivos de sessão ou senhas;
- dumps reais com dados pessoais;
- arquivos `.env` de produção ou staging;
- banco real ou backups;
- PDFs de terceiros como fonte primária da cartilha;
- banco de questões sem comprovação de licença.

## 3. O que já está resolvido tecnicamente

- [x] cartilha local validada por formato, título, órgão, data editorial, páginas e checksum;
- [x] backend reorganizado em módulos;
- [x] configuração centralizada;
- [x] CORS aberto removido;
- [x] SQLAlchemy instalado e estruturado;
- [x] migration inicial criada, aplicada e revertida em teste;
- [x] endpoints de liveness e readiness;
- [x] testes automatizados das rotas, banco e CORS;
- [x] `.env` removido do versionamento;
- [x] dependências pinadas;
- [x] documento de validação manual da Etapa 2.

## 4. Ordem recomendada para resolver

1. Confirmar e salvar a fonte oficial da cartilha.
2. Escolher hosting, PostgreSQL e região de staging.
3. Criar o PostgreSQL de staging e configurar os secrets no provedor, sem enviá-los ao projeto ou chat.
4. Executar migration e validar `/health/live` e `/health/ready` em staging.
5. Obter revisão jurídica para menores, contas, retenção e consentimento.
6. Configurar conta de IA e limite financeiro.
7. Fechar políticas comerciais e somente então contratar/configurar o sandbox do Mercado Pago.
8. Com documentação jurídica e infraestrutura concluídas, autorizar as etapas funcionais seguintes.

## 5. Quando a etapa seguinte poderá começar

A Etapa 3 — Autenticação está **implementada** ([PRODUTO_ETAPA_3.md](./PRODUTO_ETAPA_3.md)), com idade mínima de 18 anos e sem fluxo parental. O código existe, mas **nenhum dado real deve ser coletado** antes de publicar os documentos legais (com data de vigência), escolher o provedor de e-mail/SMTP e concluir exportação e exclusão completas (P2).

A Etapa 4 — Cartilha e avaliação oficial só deve começar depois da confirmação da URL oficial e do tratamento das regras em uma sessão exclusiva, conforme o handoff.

A Etapa 8 — Billing só deve começar depois do fechamento das políticas comerciais e da configuração do sandbox.
