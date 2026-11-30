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

## 5. Declaração de idade e responsabilidade

1. A idade é informada pelo próprio usuário no cadastro. A declaração é de responsabilidade exclusiva de quem a faz, conforme os [Termos de Uso](./TERMOS_DE_USO.md), seção 3.3.
2. Ao tomar conhecimento de conta de menor de 18 anos, o Aprova.ia aplica imediatamente a suspensão, o bloqueio de envio e a exclusão de dados previstos nesta política e na [Política de Retenção e Exclusão](./RETENCAO_E_EXCLUSAO.md).
3. Canal de denúncia: qualquer pessoa pode comunicar a existência de conta de menor pelo formulário Ajuda e Privacidade. Denúncias são analisadas em até 2 dias úteis.
4. Não há obrigação de verificação de identidade além da declaração prevista no item 1, salvo exigência legal superveniente, caso em que a política será revisada.

## 6. Requisitos técnicos

- Campo de data de nascimento obrigatório no cadastro, validado no backend.
- Log de recusa sem dados pessoais (apenas contador agregado e data).
- Rotina de suspensão e exclusão de contas identificadas como de menor.
- Teste automatizado: cadastro com menos de 18 anos é recusado e não cria registro.
