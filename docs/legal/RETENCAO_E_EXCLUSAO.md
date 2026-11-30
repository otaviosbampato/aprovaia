# Retenção, Exportação e Exclusão — Aprova.ia

**Versão:** 1.0 (rascunho para publicação)

## 1. Tabela de retenção

| Categoria                                         | Prazo                                                                                   | Fundamento                                        |
| ------------------------------------------------- | --------------------------------------------------------------------------------------- | ------------------------------------------------- |
| Arquivo PDF/DOCX enviado                          | Excluído após a extração do texto; **máximo de 24 h**, mesmo em falha                   | Minimização (art. 6º, III)                        |
| Texto enviado à IA                                | Não persistido após a avaliação, salvo resultado salvo pelo usuário                     | Execução de contrato                              |
| Resultado salvo (texto, nota, feedback)           | Até **12 meses** da criação ou exclusão pelo usuário, o que ocorrer primeiro            | Execução de contrato; escolha do usuário          |
| Conta e perfil                                    | Enquanto a conta existir; exclusão em até **15 dias** do pedido                         | Execução de contrato                              |
| Conta inativa                                     | Aviso após 12 meses sem uso; exclusão após 24 meses sem uso                             | Minimização                                       |
| Data de nascimento e registro de idade            | Enquanto a conta existir; excluída com ela                                              | Cumprimento de obrigação de idade mínima          |
| Dados de cobrança, transações e fiscais           | **5 anos**, isolados, com acesso restrito                                               | Obrigação fiscal e contábil (art. 16, I)          |
| Logs de acesso à aplicação (IP, data/hora)        | **6 meses**                                                                             | Marco Civil da Internet, art. 15                  |
| Logs de segurança e auditoria (sem conteúdo)      | **12 meses**                                                                            | Legítimo interesse: segurança e prevenção a fraude |
| Mensagens de suporte                              | 24 meses após o encerramento do chamado                                                 | Legítimo interesse e defesa de direitos           |
| Dados para melhoria do modelo (opt-in)            | Até 12 meses, pseudonimizados                                                           | Consentimento separado e revogável                |
| Backups                                           | Rotação de **até 35 dias**                                                              | Continuidade e recuperação                        |
| Dados sob ordem judicial ou disputa               | Preservados até o fim do processo, pelo prazo legal                                     | Exercício regular de direitos (art. 7º, VI)       |

Texto de redação **nunca** deve constar em logs, monitoramento (Sentry), analytics ou mensagens de erro.

## 2. Exportação

- Disponível no menu da conta e pelo formulário **Ajuda e Privacidade**.
- Formato: arquivo ZIP com JSON e PDF das redações salvas, resultados, plano e histórico de consentimentos.
- Entrega em até **15 dias**; a meta de produto é a geração automática em até 24 horas.
- O link de download é autenticado e expira em 7 dias.

## 3. Correção

O usuário edita nome e e-mail na conta. Outros dados são corrigidos mediante pedido pelo formulário, em até 15 dias. Resultados de IA não são "corrigidos": o usuário pode pedir nova avaliação (consome cota) ou revisão (Política de Privacidade, seção 3.3).

## 4. Exclusão

1. **Pedido:** pelo menu da conta ou pelo formulário, com confirmação por e-mail para evitar exclusão indevida.
2. **Carência:** 7 dias para desistir, com acesso suspenso. Se você pedir exclusão imediata, a carência não se aplica.
3. **Execução (até 15 dias):** apaga ou anonimiza conta, perfil, redações, resultados, arquivos, consentimentos opcionais e tokens de sessão.
4. **Retidos por lei:** dados fiscais e logs obrigatórios ficam isolados, com acesso restrito e finalidade única. Você é informado do que permanece e por quê.
5. **Provedores:** solicitamos a exclusão aos operadores que tenham cópia dos dados e registramos a confirmação.
6. **Backups:** a exclusão é aplicada nos backups por rotação. Ao restaurar um backup, reaplicamos a lista de exclusões antes de reabrir o serviço.
7. **Comprovação:** e-mail confirmando a conclusão, sem repetir dados pessoais.
8. **Plano pago ativo:** a assinatura é cancelada antes da exclusão, com reembolso conforme os Termos de Uso.

## 5. Anonimização

Dados anonimizados de forma irreversível deixam de ser dados pessoais (art. 12 da LGPD) e podem ser usados em estatísticas agregadas. Texto livre de redação não é tratado como anonimizável, pois pode permitir reidentificação.

## 6. Incidentes e ordens de autoridade

- **Incidente com risco ou dano relevante:** avaliação em até 24 horas; comunicação à ANPD e aos titulares em até **3 dias úteis** (Resolução CD/ANPD nº 15/2024); registro do incidente por 5 anos.
- **Ordens de autoridade:** atendidas somente na medida estritamente exigida, com registro.

## 7. Requisitos técnicos

- TTL automático de 24 horas nos arquivos temporários e job de expurgo de resultados após 12 meses.
- Rotina de exclusão por usuário, com auditoria sem dados pessoais.
- Lista de exclusões reaplicada após restauração de backup.
- Filtro de logs que impede o registro de conteúdo de redação.
- Telas e endpoints de exportação e exclusão antes da abertura pública.
