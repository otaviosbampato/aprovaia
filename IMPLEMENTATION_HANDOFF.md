# Handoff - Aprova.ia pronto para hospedagem

Este documento define o que deve ser juntado e decidido antes da
implementacao. Nao assumir regras novas da cartilha, limites comerciais,
provedores ou design sem validar os itens abaixo.

## INSTRUÇÕES GERAIS

Ordem sugerida

1. Definições do produto
   Planos, preços, limites e período de trial.
   Provedor de pagamento.
   Cartilha oficial vigente.
   Política de LGPD, retenção e exclusão.
   Licenciamento das questões.
   Infraestrutura e limites de custo.
   Entrega: decisões registradas, sem código ainda.

2. Estrutura do backend
   Reorganizar backend/main.py.
   Configuração centralizada.
   Modelos Pydantic.
   Banco, migrations e testes.
   CORS restrito.
   Health checks.
3. Autenticação
   Cadastro, login e recuperação de senha.
   Verificação de email.
   Sessões ou JWT.
   Perfis e rotas protegidas.
   Testes de segurança.
4. Cartilha e avaliação oficial
   Transformar a cartilha em regras versionadas.
   Cobrir as cinco competências, anulação e tangenciamento.
   Eliminar instruções contraditórias do prompt atual.
   Validar escala e soma das notas.
   Criar conjunto de redações de referência.
   Registrar métrica por competência.
   Essa deve ser uma sessão exclusivamente dedicada à qualidade da correção.

5. Histórico de redações
   Persistência do texto e resultado.
   Histórico do estudante.
   Versão da cartilha utilizada.
   Comparação entre tentativas.
   Retenção e exclusão dos dados.
6. Upload e OCR
   PDF, DOCX e imagem.
   Validação de formato e tamanho.
   OCR e extração.
   Confirmação do texto pelo usuário.
   Fila de processamento.
7. Dashboard do estudante
   Perfil e histórico.
   Progresso e uso.
   Estados vazios, erros e carregamento.
   Download real do relatório.
8. Billing
   Modelos de plano e assinatura.
   Checkout.
   Webhooks assinados e idempotentes.
   Renovação, cancelamento, reembolso e inadimplência.
   Controle de limites.
   Testes completos em sandbox.
9. Planos e interface comercial
   Remover preços e promessas fictícias.
   Integrar checkout real.
   Portal de assinatura.
   Termos, privacidade e avisos legais.
   Contador de uso.
10. Banco de questões
    Fonte licenciada.
    Importação e normalização.
    Imagens, alternativas e gabaritos.
    Respostas e progresso.
    Remover dados e estatísticas fictícias.
11. Chat com IA
    Migração das respostas locais fixas.
    Endpoint no backend.
    Histórico, limites e moderação.
    Tratamento de indisponibilidade.
    Controle de custo.
12. Qualidade e segurança
    Revisão de segurança.
    Rate limiting.
    Upload malicioso.
    Dependências.
    LGPD.
    Testes E2E e acessibilidade.
    Testes de carga da correção.
13. Staging e deploy
    Containers.
    Banco gerenciado.
    Secrets.
    Migrations.
    Staging separado.
    Monitoramento, backup e rollback.
    Produção somente após homologação.
    Como trabalhar em cada sessão
    Toda sessão deve terminar com:

Objetivo único e limitado.
Código e migrations completos.
Testes automatizados.
Instruções de validação manual.
Riscos e pendências documentados.
Nenhuma funcionalidade falsa ou simulada.
Pull request ou diff revisável.

## 1. Estado atual confirmado

- Frontend em React 19, TypeScript e Vite.
- Backend em FastAPI com correcao via Groq.
- O chat da pagina inicial usa respostas locais fixas.
- O banco de questoes usa dados locais e apenas oito itens de exemplo.
- Login, cadastro, Google, recuperação de senha e logout sao simulados.
- Os botoes de planos nao iniciam checkout real.
- O upload de arquivo nao envia nem extrai conteudo no backend.
- O download do relatório apenas dispara um alerta.
- O backend permite CORS para qualquer origem.
- Existe `backend/.env`, mas ele nao deve ser lido, copiado ou registrado
  em logs. Confirmar somente os nomes das variaveis necessarias.
- Estatisticas comerciais e de aprovacao exibidas na interface nao possuem
  base de dados ou evidencias verificaveis.
- Nao existem banco de dados, migrations, fila, testes, CI/CD, Docker,
  autenticacao, auditoria ou dashboard de administracao.

## 2. Insumos obrigatorios antes do desenvolvimento

### 2.1 Nova cartilha oficial da ENEM

O proximo agente deve obter e versionar no repositorio de documentacao:

- PDF ou HTML oficial da cartilha vigente;
- ano editorial aplicavel e data de vigencia;
- matrizes detalhadas das cinco competencias;
- regras de anulacao completas;
- niveis de pontuacao permitidos;
- regras de tangenciamento;
- regras de proposta de intervencao e direitos humanos;
- exemplos oficiais de aplicacao da cartilha;
- redacoes-anotadas ou amostras oficiais com nota por competencia;
- criterios sobre recusa de avaliacao, texto ilegivel e identificacao;
- politica oficial sobre leitura humana, IA e uso educacional, se existir.

Nao usar posts de terceiros como fonte primaria. Registrar URL, data de
captura e checksum ou referencia do arquivo baixado.

### 2.2 Prova e tema

Confirmar se o produto corrige somente ENEM ou tambem vestibulares.
Para a primeira versao:

- confirmar ano ou edital do exame;
- confirmar se o tema pode ser informado pelo usuario;
- confirmar se os textos motivadores serao enviados;
- decidir se o usuario deve digitar, enviar PDF/DOCX ou enviar imagem;
- definir limites de paginas, caracteres, formato e tamanho.

### 2.3 Regras comerciais

O dono do produto deve decidir antes da implementacao:

- plano gratuito e limites;
- nomes e precos dos planos;
- limite mensal de correcoes por plano;
- limite de mensagens de chat por plano;
- limite de simulados e banco de questoes por plano;
- trial gratuito e duracao;
- periodicidade mensal ou anual;
- politica de cancelamento, reembolso e inadimplencia;
- se existe garantia de 7 dias;
- se "unlimited" sera uso justo ou sem limite tecnico;
- se existe plano por credito avulso;
- se estagiarios, menores ou escolas precisam de regras especiais;
- como cupons, afiliados e impostos serao tratados;
- moeda e pais inicial.

O plano atual nao pode ser publicado como promessa sem cumprir ou sem
documentacao e produto real.

### 2.4 LGPD e termos

Reunir ou redigir com suporte juridico:

- termos de uso;
- politica de privacidade;
- consentimento para uso de dados;
- finalidade, prazo e local de processamento da IA;
- politica de retencao e exclusao de textos;
- contato do encarregado/DPO;
- base legal para menores;
- direito de exclusao e exportacao dos dados;
- regras para logs, analytics e backups;
- aviso de que a avaliacao por IA nao substitui avaliacao oficial.

Nao enviar redacoes ou dados pessoais a fornecedores sem documentacao
destes itens.

### 2.5 Provedor de pagamento

Escolher e configurar em ambiente de teste:

- Asaas, Mercado Pago, Stripe ou outro provedor;
- Pix, cartao ou ambos;
- checkout hospedado ou embarcado;
- assinaturas e metodos de pagamento;
- webhooks assinados;
- periodicidade, trial e prorrata;
- reembolso e cancelamento;
- notas fiscais e emissao, se aplicavel;
- split ou repasse, somente se houver terceiros.

O proximo agente deve registrar a decisao, custos, taxas e prazos de
saque antes da implementacao do checkout.

### 2.6 Identidade visual e conteudo

Juntar, validar ou produzir:

- dominio, marca e logotipo oficiais;
- paleta e tipografia;
- favicon e imagem social;
- copy do produto;
- telas legais;
- textos de estados vazios, erros e sucesso;
- estatisticas verdadeiras ou remocao das atuais;
- politica sobre garantia de aprovacao;
- assets licenciados.

Evitar alegacoes nao verificadas de taxa de aprovacao e quantidade de
questoes.

### 2.7 Infraestrutura e operacao

Definir:

- dominio e subdominios;
- provedor de hosting;
- banco de dados gerenciado;
- armazenamento de arquivos;
- armazenamento de filas;
- provedor de IA principal e fallback;
- custos mensais e limites da conta;
- estrategia de backup e restore;
- plano de logs e erros;
- monitoramento de disponibilidade;
- plano para incidente e vazamento;
- politica de escalabilidade e rate limits.

### 2.8 Acesso a contas

O proximo agente precisa receber somente quando necessario:

- conta de hosting;
- conta do banco;
- conta do provedor de IA;
- conta do provedor de pagamento;
- conta de email transacional;
- conta de autenticacao;
- dominio e DNS;
- conta de analytics, se aprovada;
- credenciais em um gerenciador de segredos;
- catalogo de questoes ou licenca para uso.

Nao compartilhar chaves no chat ou em arquivos versionados.

## 3. Arquitetura-alvo

### Frontend

- React com rotas protegidas;
- telas de autenticacao e recuperacao;
- dashboard do aluno;
- historico de correcoes;
- comparacao entre tentativas;
- contador de uso;
- configuracao de perfil;
- tela de assinatura e faturamento;
- cancelamento e reativacao;
- relatorios exportaveis;
- estados de loading, erro, vazio e proibido;
- acessibilidade basica e responsividade.

### Backend

- FastAPI modular;
- autenticacao JWT ou sessao segura;
- autorizacao por plano e recurso;
- banco relacional;
- migrations;
- modelos de usuario, assinatura, uso, redacao, avaliacao e feedback;
- repositorio de catalogo de questoes;
- registro de tentativas e idempotencia;
- endpoint de pagamento e webhooks;
- fila para correcoes e upload;
- OCR e extracao de documentos;
- limites por plano e por usuario;
- logs estruturados sem dados sensiveis;
- observabilidade;
- health checks e readiness checks.

## 4. Correção fiel

Substituir o prompt atual por um pipeline versionado:

1. Classificar o tipo e a adequacao do texto.
2. Detectar sinais de anulacao antes da pontuacao.
3. Aplicar criterios oficiais da cartilha vigente.
4. Avaliar cada competencia separadamente com evidencias citadas.
5. Exigir escala oficial: 0, 40, 80, 120, 160 ou 200 por competencia.
6. Validar soma igual a `nota_geral`.
7. Executar verificacao adicional cruzada para inconsistencias.
8. Envolver feedback em linguagem segura, especifica e construtiva.
9. Comparar com amostras oficiais ou rotuladas por especialistas.
10. Armazenar versao da cartilha e da configuracao usada em cada correcao.

Nao deve haver instrucoes contraditorias como "NÃO SEJA MUITO CRITERIOSO".
Nao deve haver cotacao de dois avaliadores humanos simulada pela IA sem
metodologia explicita.

## 5. Qualidade da avaliacao

Criar um conjunto de avaliacao antes de alterar o prompt:

- pelo menos 100 redacoes se houver amostras licenciadas;
- distribuicao nas cinco competencias;
- casos de nota 1000, notas medias, notas baixas e anulacao;
- casos de tangenciamento e fuga;
- casos de direitos humanos;
- casos de cada desvio linguistico relevante;
- texto curto, ilegivel e predominantemente estrangeiro;
- comparacao com humanos especialistas ou gabarito oficial.

Metricas:

- MAE por competencia;
- concordancia por nivel de 40 pontos;
- taxa de notas 200/160/120/80/40/0;
- taxa de falsa anulacao;
- taxa de falso tangenciamento;
- cobertura das evidencias;
- consistencia entre execucoes;
- taxa de JSON invalido;
- latencia p50/p95;
- custo por correcao;
- taxa de retrabalho humano.

Meta inicial nao deve ser "100%". A funcionalidade publica deve declarar
se e uma segunda opiniao ou avaliacao assistida e definir limites.

## 6. Pipeline de arquivos

Definir o formato v1:

- texto diretamente no frontend;
- PDF com texto extraivel;
- DOCX;
- imagem com OCR;
- PDF escaneado com OCR.

Implementar:

- validacao por tipo, tamanho e magia do arquivo;
- antivirus ou motor seguro de scan;
- armazenamento temporario com expiracao;
- OCR em fila;
- deteccao de paginas ilegiveis;
- confirmacao do texto extraido pelo usuario;
- exclusao apos prazo definido;
- reprocessamento e auditorias.

O metodo atual de upload deve ser bloqueado ate existir este pipeline.

## 7. Banco de questoes

Antes de falar em milhares de questoes:

- inventariar a fonte;
- validar licenca e direito de redistribucao;
- confirmar autoria, ano, prova e materia;
- normalizar campos;
- importar imagens, alternativas e gabaritos;
- armazenar explicacoes proprias ou licenciadas;
- criar relatorio de qualidade;
- detectar duplicidades;
- bloquear questoes sensiveis ou incompletas.

## 8. Billing

Implementar por fases:

1. Modelos e migrations de usuario, plano e assinatura.
2. Identidade e login.
3. Checkout de teste.
4. Webhook assinando evento e idempotencia.
5. Provisionamento e revogacao de acesso.
6. Contador de uso atomico.
7. Pagina de assinatura.
8. Cancelamento e reativacao.
9. Retry e dunning.
10. Invoice e recibo.
11. Ambiente de producao e reconciliacao.

Eventos a cobrir:

- checkout iniciado;
- pagamento aprovado;
- pagamento pendente;
- pagamento recusado;
- assinatura criada;
- assinatura renovada;
- assinatura cancelada;
- assinatura expirada;
- reembolso;
- disputa, se aplicavel.

Nunca liberar acesso apenas por retorno do navegador. A liberacao deve
depender do webhook verificado ou da reconciliacao segura.

## 9. Seguranca

- remover CORS aberto;
- configurar CORS por dominio;
- validar origin em prod;
- rate limiting por IP e usuario;
- protecao contra abuso de IA;
- secrets apenas no gerenciador do ambiente;
- rotacao de chave;
- TLS;
- headers de seguranca;
- sanitizacao de HTML;
- protecao contra upload malicioso;
- auditoria administrativa;
- revisao de dependencias;
- dependencia pinada;
- escaneamento de container e codigo;
- backup criptografado;
- segregacao de ambientes;
- planilha de incidentes.

## 10. Testes e CI

Antes do deploy:

- testes unitarios do backend;
- testes de integracao da API;
- testes de contrato;
- testes de frontend;
- testes de rotas protegidas;
- testes de pagamento com webhooks simulados;
- testes de concorrencia de uso;
- testes de OCR;
- testes end-to-end dos fluxos criticos;
- testes de mobile;
- acessibilidade;
- carga para correcoes;
- teste de falha do provedor de IA;
- dry-run de migrations;
- rollback testado.

CI deve executar lint, formatacao, tipos, testes e build em pull requests.

## 11. Deploy

Criar primeiro:

- Dockerfile para backend;
- Dockerfile ou pipeline para frontend;
- migrations automatizadas;
- variaveis de ambiente documentadas por nome;
- ambientes local, staging e producao;
- staging com dados ficticios;
- build reproducivel;
- health check;
- preview ou dominio de staging;
- politica de release;
- rollback;
- backups;
- politicas de cache;
- CDN;
- dominio e certificados;
- monitoramento de uptime;
- alertas de custo e erro.

Nao publicar diretamente em producao sem staging.

## 12. Backlog recomendado

1. Handoff, LGPD, cartilha e decisoes comerciais.
2. Arquitetura, banco e migrations.
3. Autenticacao e perfis.
4. Correcoes com cartilha versionada e avaliacoes.
5. Historico e dashboard do aluno.
6. Upload, OCR e confirmacao.
7. Billing e controle de uso.
8. Pagina de planos reais.
9. Questoes licenciadas e historico de tentativas.
10. Chat ligado ao backend com limites.
11. Admin basico.
12. Observabilidade e seguranca.
13. Testes, staging e homologacao.
14. Deploy e operacao.

Cada entrega deve incluir migrations, testes, documentacao e criterio de
aceite. Nao iniciar pela UI apenas.

## 13. Criterios de aceite da versao hospedavel

- Usuario cria conta e recupera senha.
- Usuario realiza checkout e recebe acesso.
- Webhook confirma ou remove acesso corretamente.
- Plano limita uso de forma atomica.
- Cancelamento atualiza o acesso sem fraude.
- Usuario envia texto ou arquivo e recebe correcao.
- O texto extraido pode ser confirmado.
- Resultado respeita a escala oficial.
- Resultado informa versao da cartilha utilizada.
- Nota geral corresponde a soma das competencias.
- Historico persiste e exclui dados conforme LGPD.
- Todas as telas legais estao publicadas.
- Nenhuma promessa nao verificavel aparece no produto.
- Nenhuma chave existe no frontend ou no controle de versao.
- CORS restrito ao dominio real.
- Staging aprova testes, carga e rollback.
- Monitoramento alerta sobre erros e custos.
