# Etapa 1 — Definições do produto

**Status:** proposta operacional aprovada para o MVP, sujeita aos bloqueios indicados  
**Data de registro:** 30/11/2026  
**Escopo desta etapa:** somente decisões e evidências. Nenhum código, migration, integração ou alteração de interface faz parte desta entrega.

## 1. Decisão de produto

### 1.1 Público e escopo

- **Produto inicial:** correção assistida por IA de redações no modelo do ENEM.
- **Exame suportado no MVP:** somente ENEM.
- **Usuários:** estudantes com 18 anos ou mais. Menores de 18 anos não podem criar conta (ver [Idade Mínima e Bloqueio de Menores](./legal/MENORES_E_RESPONSAVEIS.md)).
- **Entradas do MVP:** texto digitado e arquivos PDF/DOCX.
- **Fora do MVP:** correção de vestibulares, questões, chat, dashboard de progresso, simulados e envio de imagens/OCR.

A avaliação deve ser apresentada como **avaliação educacional assistida por IA**, não como nota oficial do INEP e não como garantia de aprovação ou substituição da correção oficial.

### 1.2 Cartilha vigente

- **Cartilha selecionada:** _A Redação do Enem 2026 — Cartilha do(a) Participante_.
- **Órgão/editor:** Inep/MEC.
- **Publicação indicada no documento:** setembro de 2026.
- **Arquivo informado pelo responsável:** `docs/cartilha_enem_2026.pdf`.
- **SHA-256 observado durante a inspeção inicial:** `3782d967330ae9bdda83667cf7680834fd89107b1db2123bbd9707c6cdaf1413`.
- **Formato:** PDF, 82 páginas, A4.
- **Uso:** fonte primária para a versão de regras da correção de 2026.

## 2. Planos comerciais propostos para o MVP

Preços e limites abaixo são uma **proposta inicial conservadora**, condicionada à medição real de custo por correção. O MVP deve expor os limites com clareza e não anunciar uso ilimitado.

| Plano    | Preço mensal proposto |            Limite mensal | Experiência                                                                                           |
| -------- | --------------------: | -----------------------: | ----------------------------------------------------------------------------------------------------- |
| Teste    |               R$ 0,00 | 1 redação, uma única vez | Nota final e feedback de uma única competência; feedback restante borrado e com convite ao plano pago |
| Básico   |              R$ 19,90 |              10 redações | Nota geral e feedback completo das cinco competências                                                 |
| Completo |              R$ 39,90 |              30 redações | Tudo do Básico; funcionalidades adicionais somente após existirem de fato                             |

### 2.3 Regras de custo e revisão

- Não foi tomada decisão de custo em reais por token porque preço, modelo e taxas podem variar antes do lançamento.
- Antes de publicar os preços, deve ser executado um teste com 100 redações representativas para medir tokens, latência e custo p50/p95.
- O orçamento de IA inicialmente recomendado é **no máximo 40% da receita mensal de cada plano em uso normal**, incluindo retries e reavaliação técnica.
- A plataforma deve aplicar limite atômico por usuário e não zerar nem conceder correções por retorno do navegador.
- Correções que falharem antes de gerar avaliação ao usuário não devem consumir a cota.
- Os preços devem ser revistos após o primeiro mês com receita e novamente sempre que o custo médio por correção aumentar 20%.
- Nenhum plano terá garantia de aprovação, volume de questões, mentoria, suporte prioritário ou recurso “ilimitado” até existir operacionalmente e estar documentado.

O valor inicial de R$ 19,90 para 10 correções foi escolhido para dar margem acima da hipótese de custo variável, sem competir por preço irrestrito. A confirmação final depende da medição de consumo real com o provedor de IA adotado.

### 2.4 Política comercial pendente

Decisões que continuam bloqueadas antes do checkout:

- periodicidade anual;
- cancelamento, reembolso e inadimplência;
- tolerância de vencimento;
- cupons e afiliados;
- política fiscal e emissão de notas fiscais;
- país, impostos e moeda além do Brasil/BRL;
- tratamento de créditos não utilizados ao cancelar ou trocar de plano.

## 3. Pagamentos

**Recomendação para o MVP: Mercado Pago, com checkout hospedado e Pix/cartão.**

Motivos da recomendação:

- menor atrito de entrada para uma operação brasileira iniciante;
- suporte local a Pix e cartão;
- checkout hospedado reduz o escopo de coleta e tratamento direto dos dados do cartão;
- documentação e sandbox adequados para implementar pagamento e webhooks posteriormente.

A decisão é uma recomendação operacional; a contratação e a criação da conta do produto ainda precisam ser realizadas pelo responsável. Nenhuma credencial deve ser enviada pelo chat ou versionada.

Restrições obrigatórias para a futura Etapa 8:

- teste integral em sandbox;
- webhooks assinados e idempotentes;
- liberação apenas por webhook verificado ou reconciliação segura;
- registro de checkout, aprovação, pendência, recusa, assinatura, renovação, cancelamento, expiração e reembolso;
- sem acesso liberado apenas pelo redirecionamento do navegador.

## 4. LGPD, privacidade e menores

A regra de idade mínima de 18 anos reduz a exposição a menores, mas a revisão das políticas legais continua recomendada antes da coleta real. As decisões abaixo são uma base mínima de produto, **não aconselhamento jurídico**.

### 4.1 Retenção aprovada para o MVP

- **Texto enviado à IA:** processamento necessário à avaliação, sem retenção adicional pelo produto após a conclusão, salvo se o usuário salvar explicitamente o resultado.
- **Resultado salvo pelo usuário:** retenção de até 12 meses, para histórico do próprio estudante, com exclusão sob solicitação e na exclusão da conta.
- **Dados de faturamento e segurança:** retenção pelo prazo legal/operacional a definir com apoio jurídico e contábil.
- **Dados para melhoria do modelo:** opt-in separado, desabilitado por padrão, por até 12 meses e sujeito a pseudonimização.
- **Uso dos textos de menores para melhoria:** proibido até existir consentimento do responsável, mecanismo verificável, base legal e documentação revisada.
- **Backups:** deverão respeitar prazo e exclusão lógica equivalente; a política final de expurgo precisa ser validada na arquitetura.
- **Exportação e exclusão:** devem estar previstas na experiência do produto antes da abertura pública.

O sistema não deverá realizar fine-tuning com redações por padrão. Caso isso seja desejado no futuro, exige-se consentimento específico, licença de uso e uma revisão de impacto e segurança.

### 4.2 Pendências jurídicas obrigatórias

Antes de coletar contas ou textos reais, o responsável deverá obter:

- termos de uso;
- política de privacidade;
- base legal para cada finalidade;
- verificação de idade mínima de 18 anos no cadastro (sem fluxo parental, ver [MENORES_E_RESPONSAVEIS.md](./legal/MENORES_E_RESPONSAVEIS.md));
- política de retenção, exportação e exclusão;
- contato do encarregado/DPO;
- relação de operadores/suboperadores de IA, pagamentos, hospedagem e analytics;
- informação sobre país/local de processamento;
- tratamento de incidentes, backups e solicitações de titulares;
- aviso de que a avaliação por IA não é nota oficial;
- revisão por profissional jurídico habilitado.

## 5. Licenciamento das questões

O licenciamento das questões **não foi definido**. Em consequência:

- nenhuma afirmação sobre milhares de questões deve ser considerada válida;
- o banco de questões fica fora do MVP e bloqueado até existir fonte licenciada;
- o inventário futuro deve registrar fonte, autoria, exame, ano, direito de redistribuição, alterações e expiração da licença;
- as oito questões locais existentes não são prova de licença e não devem ser publicadas como banco oficial.

## 6. Infraestrutura econômica proposta

A configuração abaixo é uma recomendação de menor custo e complexidade para homologação, não uma compra nem integração já realizada.

| Camada               | Escolha sugerida para começar                               | Limite inicial proposto                                     |
| -------------------- | ----------------------------------------------------------- | ----------------------------------------------------------- |
| Frontend             | Vercel, plano gratuito/Hobby enquanto os termos permitirem  | domínio e preview separados                                 |
| Backend              | Railway ou Render no menor plano estável                    | um serviço web, sem réplicas iniciais                       |
| Banco                | PostgreSQL gerenciado de baixo volume                       | uma instância pequena, backups habilitados                  |
| Arquivos temporários | Armazenamento de objeto S3 compatível com ciclo de exclusão | expiração curta; sem repositório permanente de PDFs         |
| IA                   | Claude via API, escolhido pelo responsável                  | teto mensal rígido e fallback definido somente após teste   |
| Email                | provedor transacional gratuito/de baixo custo               | somente templates indispensáveis                            |
| Monitoramento        | Sentry compatível com o orçamento + uptime básico           | sem registrar texto da redação ou dados pessoais            |
| Fila/OCR             | fora do MVP inicial                                         | adicionar somente se upload exigir processamento assíncrono |

### 6.1 Orçamento de operação

- **Teto-alvo inicial sugerido:** R$ 300/mês, excluindo impostos e incluindo infraestrutura e IA.
- **Alertas de custo:** 50%, 75%, 90% e 100% do teto.
- Ao atingir 100%, suspender novas correções pagas por segurança, registrar o evento e preservar os dados mínimos necessários para reconciliação.
- Hospedagem gratuita só deve ser usada se as limitações e os termos permitirem os dados tratados. Staging deve permanecer separado da produção.

### 6.2 Itens ainda a decidir

- provedor final de hosting e região;
- domínio e subdomínios;
- provedor/região do PostgreSQL;
- modelo Claude, limites de token e fallback;
- armazenamento dos arquivos e tempo de expiração;
- plano de backup/restore;
- limites por IP e por usuário;
- provedor de email transacional.

## 7. Identidade, alegações e estado vigente

Até a futura etapa de interface comercial:

- preços, limites e garantias existentes na implementação devem ser tratados como fictícios, não como ofertas;
- as estatísticas de 50 mil questões, 10 mil redações, 95% de aprovação e matérias atualizadas não possuem evidência registrada;
- login, cadastro, recuperação, Google, logout, download e checkout continuam simulados;
- o upload continua sem pipeline de segurança, extração e confirmação;
- o chat usa respostas locais;
- as alegações precisam ser removidas ou substituídas por texto verdadeiro antes de qualquer publicação;
- domínio, marca final, paleta, favicon, textos jurídicos e assets licenciados ainda não foram formalmente aprovados.

## 8. Critérios de conclusão da Etapa 1

Decisões disponíveis:

- [x] escopo: somente ENEM;
- [x] entrada: texto e PDF/DOCX;
- [x] planos, limites e proposta inicial de preço;
- [x] trial limitado;
- [x] provedor de pagamento recomendado;
- [x] política inicial de retenção e opt-in para melhoria;
- [x] infraestrutura mínima recomendada e teto provisório;
- [x] cartilha 2026 selecionada;
- [x] cartilha 2026 recolocada e checksum confirmado em 30/11/2026 (`3782d967330ae9bdda83667cf7680834fd89107b1db2123bbd9707c6cdaf1413`); URL primária oficial ainda pendente de registro;
- [ ] revisão jurídica de LGPD e menores;
- [x] decisão: idade mínima de 18 anos, sem consentimento ou fluxo parental (validação no cadastro implementada na Etapa 3);
- [ ] provedor de pagamento contratado e sandbox configurado;
- [ ] custos reais de correção medidos;
- [ ] licença das questões;
- [ ] política comercial de cancelamento, reembolso e inadimplência;
- [ ] identidade visual e textos legais aprovados;
- [ ] contas de infraestrutura e domínio definidos.

## 9. Riscos e bloqueios

1. **Alto — Menores:** o produto é restrito a maiores de 18 anos (sem fluxo parental). Não iniciar coleta real de dados antes de publicar os documentos legais e, de preferência, obter revisão jurídica da regra de idade e de autodeclaração.
2. **Alto — Cartilha:** o arquivo recolocado foi validado pelo título, órgão, data de publicação, formato, 82 páginas A4 e checksum. A correção oficializada na Etapa 4 continua dependente do registro da URL primária oficial; nenhuma regra foi incorporada nesta etapa.
3. **Alto — Custo da IA:** preços são provisórios até medir tokens e custo p95.
4. **Alto — Questões:** fonte/licença pendente; manter o banco fora do MVP.
5. **Médio — Pagamento:** definição recomendada, mas conta, sandbox e regras comerciais ainda não existem.
6. **Médio — Infraestrutura:** provedores e região ainda precisam ser escolhidos; não há credenciais nem contratos configurados.
7. **Médio — Documentação legal:** textos existentes são inexistentes ou simulados.

## 10. Próxima sessão autorizada

A próxima etapa deve ser exclusivamente **Etapa 2 — Estrutura do backend**. Ela só deve começar quando o responsável aceitar ou alterar explicitamente as recomendações comerciais e de infraestrutura acima. A estrutura deve ser implementada sem iniciar checkout, autenticação, regras de correção ou upload completo.

As pendências atualizadas das Etapas 1 e 2 estão consolidadas em [PENDENCIAS.md](./PENDENCIAS.md).
