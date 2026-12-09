# Etapa 4 — Cartilha e avaliação oficial

**Data:** 02/12/2026 · **Escopo:** qualidade da correção. Regras versionadas da cartilha, pipeline de correção, avaliação offline, endpoint autenticado e tela do RedaCoach. Sem persistência de histórico (Etapa 5), upload/OCR (Etapa 6) ou billing.

## Estado honesto

- **Não há provedor de IA real conectado.** A decisão P5 (conta, modelo, teto de custo, DPA) continua aberta. `GRADING_PROVIDER=disabled` é o único valor; `POST /corrections` responde **503** e o frontend mostra "indisponível".
- **Nenhuma acurácia foi medida.** Todos os testes usam um provedor simulado, que só prova que o pipeline, as regras e os limites funcionam. Não existe ainda um conjunto com notas de especialistas; as redações-exemplo da cartilha não trazem nota numérica por competência (p. 43–75 do PDF).
- O que está pronto: tudo exceto o cliente do provedor e a medição.

## Decisões

- **Fonte única das regras:** a cartilha oficial 2026 (`docs/fontes/cartilha_enem_2026.pdf`, SHA-256 `3782d967…f1413`, publicada pelo Inep). Nenhuma fonte de terceiros. Cada regra carrega página do PDF e página impressa (PDF − 2).
- **Regras como dados versionados:** `backend/app/grading/data/cartilha_enem_2026.json`, versão `enem-2026.1`. O carregador valida o arquivo (níveis, competências, critérios) e falha ao subir se estiver inconsistente.
- **Uma avaliação assistida por IA, não a oficial.** A nota oficial é a média de dois corretores humanos independentes, com terceira correção em caso de discrepância (cartilha, p. 7–9). A plataforma não simula dois avaliadores nem discrepância; o resultado traz o aviso `DISCLAIMER` e deve ser apresentado como segunda opinião.
- **Falsa anulação é o erro mais caro** (zera a redação). Por isso anulação e tetos só valem com confiança "alta" **e** trecho citado que de fato exista na redação; caso contrário vira alerta com `revisao_recomendada`.
- **O código decide, o modelo propõe:** tetos (tangenciamento ≤ 40 em C2/C3/C5; direitos humanos zera C5), validação de escala e soma são feitos por código. O modelo não calcula a nota geral.
- **Verificação cruzada não altera notas:** só adiciona alertas e recomenda revisão.
- **Texto do aluno é dado, não instrução:** redação, tema e motivadores vão entre marcadores com nonce por requisição; todos os prompts mandam ignorar instruções contidas neles.
- **Sem texto da redação em logs:** apenas id do usuário, status, tamanho, chamadas, latência, flag de revisão e versão da configuração.

## Pipeline (`app/grading/pipeline.py`)

1. **Adequação (regras, sem IA):** branco; texto insuficiente (< 50 palavras próprias, descontando cópia dos motivadores); predominância de inglês/espanhol; alertas para texto curto (< 100) e cópia ≥ 20%.
2. **Sinais de anulação (modelo):** fuga total ao tema, não dissertativo-argumentativo, impropérios, parte desconectada, identificação, e sinal de tangenciamento.
3. **Cinco competências em paralelo (modelo):** nível 0/40/80/120/160/200, justificativa, trechos citados, pontos fortes e melhorias. Trechos que não existem no texto são descartados.
4. **Verificação cruzada (modelo):** busca inconsistências entre competências; falha dela não derruba a correção.
5. **Agregação (código):** aplica tetos, zera C5 por direitos humanos, soma e valida o contrato (`GradingResult`): anulada → nota 0 sem competências; avaliada → C1..C5 em ordem, escala válida, soma = `nota_geral`.

JSON inválido é refeito uma vez; persistindo, a resposta é 502 `grading_invalid_output`. O resultado inclui `versoes` (regras, SHA da cartilha, pipeline, configuração = hash das regras + prompts + provedor + modelo) e `uso` (chamadas, tokens, latência, JSON inválido, custo estimado).

## Aproximações próprias (não estão na cartilha)

A entrada é texto digitado, não manuscrito; por isso dois critérios são aproximados (versionados no JSON, seção `heuristicas_texto_digitado`):

- **Texto insuficiente:** a cartilha fala em 7 linhas; usamos 50 palavras próprias (~7 palavras × 7 linhas, abaixo da densidade manuscrita típica, para reduzir falsa anulação).
- **Língua estrangeira:** comparação de frequência de palavras funcionais em pt × en/es em textos com 30+ palavras. Cobre inglês e espanhol; outros idiomas tendem a cair em "texto insuficiente" ou nas competências.
- Critérios que dependem de leitura (fuga, gênero, impropérios, parte desconectada, identificação) são do modelo e ainda **não foram validados**.

## Endpoint

- `GET /corrections/status` → `{disponivel, versao_regras}` (usuário verificado).
- `POST /corrections` `{texto, tema, textos_motivadores?}` → `GradingResult`. Exige sessão, e-mail verificado e `Origin` confiável.
- Limites: 5/hora e 20/dia por usuário (configuráveis; em memória, por processo) e uma correção simultânea por usuário (409 `correction_in_progress`).
- Erros: 401/403 auth, 422 validação, 429 limite, 409 em andamento, 502 `grading_invalid_output`/`grading_failed`, 503 `grading_unavailable`. Indisponibilidade não consome cota.

## Avaliação offline

`backend/evaluation/README.md` descreve o formato do conjunto, o CLI (`score` e `run`) e as regras de licença. O relatório traz falsa anulação, anulação perdida, MAE e viés por competência, concordância por nível, falso tangenciamento, cobertura de evidências, JSON inválido, latência p50/p95, custo, e lista o que não foi medido. O conjunto incluído (`synthetic_annulment.jsonl`, 8 casos sintéticos) só valida o ferramental; três casos exigem um modelo real para serem detectados.

## Testes

`cd backend && pytest -q` → 149 passam (regras, pipeline com provedor simulado, endpoint, avaliação). Frontend: `cd frontend && npx tsc -b && npx eslint src && npx vite build` passam. A tela **não** foi aberta em navegador nesta etapa.

## Validação manual

1. Backend e frontend como na Etapa 3; crie e verifique uma conta.
2. Em `/redacoach` a tela deve mostrar "correção temporariamente indisponível" e o botão desabilitado.
3. Via API (cookie de sessão + `Origin: http://localhost:5173`): `POST /corrections` responde `503 grading_unavailable`; sem login, 401; sem `Origin`, bloqueado.
4. Para ver um resultado completo sem IA real, rode os testes (`pytest tests/test_corrections_api.py -q`), que injetam o provedor simulado, ou use `python -m app.grading.evaluation run --provider modulo:fabrica` com um provedor seu.
5. Com um provedor real (futuro): verifique nos logs que não aparece texto da redação, confira 429 após 5 correções em uma hora e o 502 com provedor fora do ar.

## Riscos e pendências

- **P5:** falta conta/modelo/teto/DPA e o cliente do provedor. Enviar redações a um fornecedor exige a base legal e os termos publicados (Etapa 9); não coletar dados reais antes.
- **Qualidade desconhecida:** sem ≥100 redações rotuladas por especialistas não se pode dizer quão perto das notas oficiais o modelo fica. Modelos tendem a notas centrais e a inflar C5; medir antes de abrir ao público.
- **Prompt injection:** mitigada (marcadores, tratamento como dado, citações verificadas), não eliminada.
- **Heurísticas de texto digitado** podem errar para textos curtos legítimos ou em outros idiomas; revisar com dados reais.
- **Custo e latência** (7 chamadas por correção, ~1 min) desconhecidos até haver provedor; o relatório estima custo se os preços forem configurados.
- **Rate limit e trava de concorrência em memória:** por processo.
- **Sem persistência:** o resultado não é guardado; histórico e comparação ficam para a Etapa 5.
- **Sem atendimento especializado:** critérios próprios para participantes com atendimento especializado não são aplicados (cartilha, p. 11–12).
