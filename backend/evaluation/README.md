# Avaliação offline da correção

Mede o pipeline de `app/grading/` contra um conjunto de referência. Nada aqui chama um provedor real a menos que você passe um.

## Regras para o conjunto

- Só entram redações **com licença ou permissão** e **sem dados pessoais reais** (nome, endereço, documentos, contatos). Registre a licença no campo `licenca`.
- Dados reais ou privados vão em `backend/evaluation/private/` (ignorado pelo git). Não versione redações de alunos.
- Não colete dados reais de usuários antes de publicar termos/privacidade (Etapa 9).
- As redações-exemplo da cartilha oficial **não têm nota numérica por competência**; não servem como gabarito numérico.
- `synthetic_annulment.jsonl` (8 casos) é escrito pela equipe e só rotula anulação. Serve para testar o ferramental, não mede acurácia.
- Para métricas com significado são necessárias **≥100 redações rotuladas por especialistas**, cobrindo notas altas/médias/baixas, anulação, tangenciamento e direitos humanos. O relatório avisa quando n < 100 ou quando os rótulos são sintéticos.

## Formato (JSONL, uma redação por linha)

```json
{"id": "esp-001", "origem": "especialista", "licenca": "...", "tema": "...", "textos_motivadores": "...", "texto": "...",
 "rotulo": {"anulada": false, "notas": {"C1": 160, "C2": 120, "C3": 120, "C4": 160, "C5": 80}, "tangenciamento": false}}
```

- `origem`: `sintetica`, `licenciada` ou `especialista`.
- `rotulo.anulada` é obrigatório; `motivo` (id do critério de anulação), `notas` (C1..C5 em 0/40/80/120/160/200) e `tangenciamento` são opcionais.

## Uso

```bash
cd backend
# 1) Calcular métricas de previsões já geradas
python -m app.grading.evaluation score --dataset evaluation/synthetic_annulment.jsonl \
  --predictions evaluation/private/run1.predictions.jsonl --out-json evaluation/runs/run1.json --out-md evaluation/runs/run1.md

# 2) Rodar o pipeline com um provedor (módulo:fábrica que devolve um GradingProvider)
python -m app.grading.evaluation run --dataset evaluation/private/dataset.jsonl \
  --provider meu_modulo:build_provider --out evaluation/private/run1.predictions.jsonl [--limit 20]
```

Métricas: falsa anulação e anulação perdida, MAE e viés por competência, concordância exata e em ±1 nível, distribuição das notas previstas, falso tangenciamento, cobertura de evidências, JSON inválido, taxa de revisão recomendada, latência p50/p95 e custo estimado. O que não foi medido aparece em "não medido" no relatório. Não cite números do relatório como acurácia se houver avisos.
