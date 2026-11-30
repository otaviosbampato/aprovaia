# Idade Mínima e Bloqueio de Menores — Aprova.ia

**Versão:** 1.0 · **Status:** regra de produto adotada. Substitui a versão anterior, que previa autorização parental.

## 1. Regra

**O Aprova.ia não aceita cadastro, uso ou envio de conteúdo por menores de 18 anos, com ou sem autorização de responsáveis.** Não há fluxo de autorização parental, não há coleta de dados de responsáveis e não há exceção.

## 2. Validação no cadastro

1. O formulário de cadastro pede a **data de nascimento** e a declaração de ter 18 anos ou mais.
2. Se a idade for inferior a 18 anos, o cadastro é recusado com a mensagem: _"Este cadastro é permitido somente para maiores de 18 anos."_
3. Nenhum dado do cadastro recusado é armazenado. O sistema não guarda e-mail, nome nem data de nascimento de quem foi recusado.
4. A recusa não tem texto de marketing e não exibe avisos sobre público-alvo ou "+18" fora dessa validação.

## 3. Controles após o cadastro

- **Verificação no servidor:** a validação de idade é feita pelo backend, não pelo cliente.
- **Bloqueio de envio:** nenhum texto ou arquivo é aceito de conta sem idade declarada igual ou superior a 18 anos.
- **Conta identificada como de menor:** suspensão imediata, bloqueio de envio e cobrança e exclusão dos dados conforme a [Política de Retenção e Exclusão](./RETENCAO_E_EXCLUSAO.md), em até 15 dias.
- **Uso de dados de terceiros:** criar conta com CPF, documentos ou credenciais de outra pessoa, incluindo pais ou responsáveis, é proibido pelos [Termos de Uso](./TERMOS_DE_USO.md) (seção 3.3). A responsabilidade pela declaração falsa é de quem a fez.

## 4. Escopo da decisão

- A regra vale para toda a plataforma, incluindo planos pagos. Não há contratação de planos por menor, nem por intermédio de responsável.
- Quem completar 18 anos pode criar conta normalmente, sem vínculo com cadastros anteriores de menor, que já terão sido excluídos.
- Não há publicidade ou marketing que anuncie o público "+18". A restrição aparece apenas na validação do cadastro.

## 5. Riscos assumidos

**Controle adotado:** autodeclaração de data de nascimento, sem verificação de identidade. Essa escolha foi feita pelo responsável para o MVP, com aceitação do risco residual de declaração falsa. A verificação por documento ou gov.br fica como alternativa para revisão futura.

Esta regra reduz o tratamento de dados de menores, mas não elimina toda a responsabilidade do Aprova.ia:

- A Lei nº 15.211/2025 (ECA Digital) pode aplicar obrigações a serviços digitais prováveis de serem acessados por crianças e adolescentes, mesmo sem público declarado. A autodeclaração de idade pode não ser suficiente para afastar essas obrigações. Esse é um risco aceito, a ser reavaliado se o ECA Digital e sua regulamentação exigirem verificação adicional.
- Se soubermos que um menor usa a conta, precisamos agir. Ignorar um caso conhecido aumenta o risco regulatório e civil.
- O público do ENEM inclui muitos estudantes com 17 anos. A regra reduz esse público no MVP.

## 6. Requisitos técnicos

- Campo de data de nascimento obrigatório no cadastro, validado no backend.
- Log de recusa sem dados pessoais (apenas contador agregado e data).
- Rotina de suspensão e exclusão de contas identificadas como de menor.
- Teste automatizado: cadastro com menos de 18 anos é recusado e não cria registro.
