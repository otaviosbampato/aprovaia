# Registro de Decisões Jurídicas — Aprova.ia

**Versão:** 1.0 · **Status:** decisões adotadas pelo responsável. Documentos prontos para publicação, aguardando apenas a data de publicação e a revisão final de quem for assinar.

## 1. Documentos

| Documento                                                | Versão | Data de publicação | Status                  |
| -------------------------------------------------------- | ------ | ------------------ | ----------------------- |
| [Termos de Uso](./TERMOS_DE_USO.md)                      | 1.0    | pendente           | pronto para publicação  |
| [Política de Privacidade](./POLITICA_DE_PRIVACIDADE.md)  | 1.0    | pendente           | pronto para publicação  |
| [Idade Mínima e Bloqueio de Menores](./MENORES_E_RESPONSAVEIS.md) | 1.0 | pendente       | regra adotada           |
| [Retenção, Exportação e Exclusão](./RETENCAO_E_EXCLUSAO.md) | 1.0 | pendente          | pronto para publicação  |

## 2. Decisões adotadas

- Idade mínima de **18 anos**, validada por data de nascimento no cadastro. Menores não criam conta, com ou sem responsável.
- Controle de idade: **autodeclaração** do usuário, com suspensão e exclusão ao identificar menor e canal de denúncia.
- Controlador: Otavio Sbampato; canal de privacidade: formulário no próprio Serviço.
- Prazos: resultados salvos por 12 meses; dados fiscais por 5 anos; logs de acesso por 6 meses; backups por 35 dias; arquivos temporários por 24 horas.
- Direito de arrependimento: 7 dias com reembolso integral.
- Inadimplência: suspensão após 5 dias de atraso.
- Responsabilidade: integral nas relações de consumo; nos demais casos, limitada a danos diretos e ao valor pago em 12 meses.
- Foro: domicílio do consumidor nas relações de consumo; comarca do domicílio do Controlador nas demais.
- IA: treinamento com redações proibido; provedor contratado com cláusulas de não treinamento e retenção mínima.

## 3. Pendências técnicas e de operação

- Definir a região de hospedagem e do banco e incluí-los na lista de operadores (ver P3 em [PENDENCIAS.md](../PENDENCIAS.md)).
- ~~Implementar a validação de idade no backend e os testes correspondentes.~~ Feito na Etapa 3 (ver [PRODUTO_ETAPA_3.md](../PRODUTO_ETAPA_3.md)).
- Implementar exportação, exclusão e expurgo antes da abertura pública.
- Publicar os documentos com a data de vigência.

## 4. Condição para coletar dados reais

- [ ] Documentos publicados no site, com data de vigência.
- [x] Validação de idade implementada e testada (Etapa 3: servidor calcula a idade, recusa menores sem armazenar dados, guarda apenas contador agregado).
- [ ] Exportação e exclusão implementadas.
- [ ] Contratos com Anthropic, Mercado Pago, Vercel, Sentry e provedor de nuvem assinados.
- [ ] Formulário Ajuda e Privacidade funcionando.

**Coleta real liberada:** `NÃO` até que todos os itens acima estejam marcados.
