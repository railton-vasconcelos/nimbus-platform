# Requirements Document

## Introduction

Este documento especifica os requisitos para a reescrita completa do aplicativo Nimbus em uma aplicação web Django + Tailwind CSS + HTMX, auto-hospedada em VPS e empacotada como APK Android via Capacitor. O Nimbus é um sistema de reserva de assentos de ônibus universitário que atende aproximadamente 60 alunos semanalmente. A arquitetura atual (Flutter/FlutterFlow + Supabase) será substituída por uma stack server-side rendering com Django, eliminando complexidade de sincronização cliente-servidor, centralizando toda lógica de negócio no backend e simplificando drasticamente o deploy e manutenção.

A nova arquitetura prioriza:
- **Usabilidade**: Interface HTMX que responde instantaneamente sem recarregar páginas, otimizada para mobile
- **Segurança**: Toda validação e controle de tempo server-side, sem lógica sensível no cliente
- **Confiabilidade**: Stack mínima (Django + SQLite + Caddy) com poucos pontos de falha, deploy atômico via Docker

## Glossary

- **Sistema**: A aplicação web Nimbus (Django + Tailwind + HTMX) operando como monolito server-side
- **Aluno**: Usuário autenticado com papel "estudante" que utiliza o transporte universitário
- **Administrador**: Usuário autenticado com papel "admin" responsável pela gestão operacional
- **Perfil**: Modelo de dados do Aluno contendo informações pessoais, acadêmicas e documentos comprobatórios
- **Janela_de_Inscricao**: Intervalo semanal recorrente (dia+hora abertura → dia+hora fechamento) durante o qual inscrições são permitidas; avaliada exclusivamente no servidor
- **Inscricao**: Registro atômico de interesse semanal do Aluno, contendo Ponto_de_Embarque para IDA e/ou VOLTA, timestamp de criação (ordem de chegada) e status de vaga
- **Ponto_de_Embarque**: Local de embarque/desembarque selecionado pelo Aluno, gerenciado dinamicamente pelo Administrador (exemplos: "Pici", "Benfica"); pode ser específico para IDA, VOLTA ou ambos; nulo indica que o Aluno não utilizará aquele trecho
- **IDA**: Trecho de saída — viagem rumo à universidade
- **VOLTA**: Trecho de retorno — viagem de volta da universidade
- **Fila**: Sequência ordenada por timestamp de criação da Inscricao; determina prioridade para vagas
- **Capacidade**: Inteiro positivo representando o total de assentos disponíveis, configurável pelo Administrador
- **Status_Analise**: Enum do Perfil com três estados: "pendente" (aguardando revisão), "aprovado" (acesso liberado), "reprovado" (acesso bloqueado com motivo)
- **Informe**: Mensagem publicada pelo Administrador, visível para todos os Alunos com controle de leitura
- **CPF**: Cadastro de Pessoa Física — 11 dígitos numéricos, exibido mascarado como `***.XXX.XXX-**`
- **Chamada**: Registro de presença dos passageiros no momento do embarque, realizado por Administrador ou Aluno com papel "chamada"
- **Consolidar Chamada**: Ação que finaliza a chamada de um trecho, atribuindo falta a todos os passageiros confirmados que não foram marcados como presentes
- **Falta**: Registro de ausência de um Aluno confirmado que não compareceu ao embarque; expira após 30 dias
- **Punição**: Bloqueio temporário de 7 dias aplicado automaticamente quando um Aluno acumula 3 faltas ativas em janela de 30 dias; ao ser aplicada, zera o contador de faltas
- **Reset Semestral**: Ação administrativa que invalida comprovantes de matrícula de alunos de instituições selecionadas, exigindo reenvio para o novo período letivo
- **Role**: Papel atribuído ao usuário que define suas permissões no sistema (estudante, chamada, admin)

## Requirements

### Requisito 1: Autenticação de Alunos

**User Story:** Como Aluno, eu quero criar uma conta e autenticar-me com e-mail e senha, para que eu possa acessar o sistema de reservas de forma segura.

#### Critérios de Aceitação

1. WHEN um visitante submeter o formulário de registro com e-mail em formato válido (contendo "@" e domínio com pelo menos um ponto, máximo 254 caracteres) e senha entre 8 e 128 caracteres, THE Sistema SHALL criar a conta via Django Auth, associar um Perfil vazio e redirecionar para o fluxo de completar perfil
2. WHEN um Aluno submeter credenciais válidas no formulário de login, THE Sistema SHALL criar uma sessão autenticada (cookie httpOnly + secure) com expiração de 7 dias de inatividade e redirecionar para a tela principal conforme o Status_Analise do Perfil
3. IF um visitante submeter e-mail já cadastrado no formulário de registro, THEN THE Sistema SHALL exibir mensagem de erro informando que o e-mail já está em uso
4. IF um Aluno submeter credenciais inválidas no formulário de login, THEN THE Sistema SHALL exibir mensagem de erro genérica sem revelar se o e-mail existe
5. WHEN um Aluno autenticado solicitar logout, THE Sistema SHALL invalidar a sessão server-side e redirecionar para a tela de login
6. THE Sistema SHALL limitar tentativas de login a 5 por IP em janela de 15 minutos, retornando erro 429 após exceder o limite; o contador SHALL ser resetado automaticamente após expiração da janela de 15 minutos
7. IF a criação do Perfil falhar após a conta ser criada durante o registro, THEN THE Sistema SHALL reverter a criação da conta (transação atômica) e exibir mensagem de erro solicitando nova tentativa

### Requisito 2: Recuperação de Senha Funcional

**User Story:** Como Aluno, eu quero recuperar minha senha via e-mail, para que eu possa restaurar acesso à minha conta sem depender do Administrador.

#### Critérios de Aceitação

1. WHEN um Aluno informar um e-mail no formulário de recuperação de senha, THE Sistema SHALL utilizar o fluxo PasswordResetView do Django para gerar token HMAC e enviar e-mail com link de redefinição, limitando a 3 solicitações por e-mail em janela de 15 minutos e retornando erro 429 após exceder o limite
2. WHEN um Aluno acessar o link de redefinição com token válido e não expirado, THE Sistema SHALL exibir formulário para definição de nova senha (mínimo 8 caracteres) com campo de confirmação
3. IF um Aluno acessar o link de redefinição com token expirado ou inválido, THEN THE Sistema SHALL exibir mensagem de erro e link para solicitar nova redefinição
4. THE Sistema SHALL expirar o token de redefinição após o uso único ou após 60 minutos da emissão (o que ocorrer primeiro)
5. WHEN um e-mail não cadastrado for informado no formulário de recuperação, THE Sistema SHALL exibir a mesma mensagem de sucesso exibida para e-mails existentes para impedir enumeração de contas
6. IF um Aluno submeter nova senha que não atenda ao mínimo de 8 caracteres ou cujo campo de confirmação não corresponda, THEN THE Sistema SHALL rejeitar a submissão exibindo mensagem de erro específica por campo sem invalidar o token
7. WHEN um Aluno submeter nova senha válida com confirmação correspondente, THE Sistema SHALL atualizar a senha, invalidar o token utilizado, encerrar todas as sessões ativas do Aluno e redirecionar para a tela de login com mensagem de sucesso

### Requisito 3: Onboarding — Completar Perfil com Documentos

**User Story:** Como Aluno recém-registrado, eu quero preencher meus dados pessoais e enviar documentos, para que meu cadastro seja avaliado e eu possa usar o sistema.

#### Critérios de Aceitação

1. WHILE o Perfil do Aluno estiver incompleto (campos obrigatórios nulos), THE Sistema SHALL redirecionar qualquer acesso autenticado para o formulário de completar perfil via middleware
2. THE Sistema SHALL exigir preenchimento de: nome completo (máximo 150 caracteres), CPF (11 dígitos numéricos), instituição de ensino (máximo 200 caracteres), curso (máximo 200 caracteres), ano de ingresso (4 dígitos, entre 1990 e o ano corrente), ano de formatura prevista (4 dígitos, entre o ano de ingresso e ano corrente + 10), foto do RG e comprovante de matrícula
3. WHEN um Aluno submeter o formulário com todos os campos válidos e documentos anexados, THE Sistema SHALL salvar atomicamente os dados e documentos, definir Status_Analise como "pendente" e redirecionar para tela de aguardando análise
4. IF um Aluno submeter o formulário com campos inválidos (CPF com formato incorreto, campos de texto vazios, ano fora do intervalo permitido), THEN THE Sistema SHALL rejeitar o formulário exibindo mensagem de erro específica junto a cada campo inválido sem descartar os demais dados preenchidos
5. THE Sistema SHALL aceitar uploads nos formatos JPEG, PNG e PDF com tamanho máximo de 10MB por arquivo, validando content-type server-side
6. IF um Aluno submeter arquivo com formato não permitido ou tamanho superior a 10MB, THEN THE Sistema SHALL rejeitar o upload exibindo mensagem de erro indicando o motivo da rejeição (formato inválido ou tamanho excedido) sem descartar os demais dados preenchidos no formulário
7. THE Sistema SHALL salvar documentos com nome de arquivo aleatório (UUID) em diretório protegido fora do MEDIA_URL público, acessível apenas via views autenticadas
8. IF um Aluno submeter CPF já cadastrado por outro Aluno, THEN THE Sistema SHALL rejeitar o formulário com mensagem de erro no campo CPF indicando que o documento já está em uso

### Requisito 4: Análise de Cadastro pelo Administrador

**User Story:** Como Administrador, eu quero revisar e aprovar/rejeitar cadastros de Alunos com documentação, para que apenas estudantes legítimos tenham acesso ao sistema.

#### Critérios de Aceitação

1. WHEN um Administrador acessar a lista de cadastros pendentes, THE Sistema SHALL exibir todos os perfis com Status_Analise "pendente" ordenados por data de submissão ascendente (mais antigo primeiro)
2. WHEN um Administrador visualizar detalhes de um perfil pendente, THE Sistema SHALL exibir nome, instituição, curso, e-mail, data de envio e permitir visualização inline ou download dos documentos (RG e matrícula)
3. WHEN um Administrador aprovar um perfil, THE Sistema SHALL atualizar atomicamente o Status_Analise para "aprovado"
4. WHEN um Administrador rejeitar um perfil, THE Sistema SHALL exigir a seleção de pelo menos um motivo de rejeição e atualizar atomicamente o Status_Analise para "reprovado" e o campo motivo_rejeicao com o texto selecionado
5. THE Sistema SHALL oferecer motivos de rejeição pré-definidos como chips selecionáveis (documento ilegível, documento cortado, comprovante de matrícula desatualizado, dados inconsistentes) combinados com campo de texto livre opcional
6. WHEN um Administrador digitar no campo de busca, THE Sistema SHALL filtrar cadastros por nome ou e-mail via HTMX sem recarregar a página
7. THE Sistema SHALL permitir ao Administrador filtrar a lista por status (pendente, aprovado, reprovado) via abas ou seletor

### Requisito 5: Fluxo de Rejeição e Reenvio

**User Story:** Como Aluno com cadastro reprovado, eu quero ver o motivo real da rejeição e corrigir meus dados, para que eu possa ter meu cadastro reanalisado.

#### Critérios de Aceitação

1. WHILE o Status_Analise do Aluno for "reprovado", THE Sistema SHALL redirecionar qualquer acesso autenticado para a tela de reprovação, exibindo os dados reais do Perfil (nome, instituição, curso) e o motivo_rejeicao armazenado no banco de dados
2. WHEN um Aluno reprovado clicar em "Corrigir Meus Dados", THE Sistema SHALL exibir o formulário de completar perfil pré-preenchido com os dados atuais e permitir reenvio de documentos
3. WHEN um Aluno reprovado reenviar o formulário corrigido, THE Sistema SHALL atualizar os dados do Perfil, redefinir Status_Analise para "pendente", limpar o motivo_rejeicao anterior e retornar à tela de aguardando análise

### Requisito 6: Motor de Janela de Inscrição (Server-Authoritative)

**User Story:** Como Administrador, eu quero que a janela de inscrição semanal seja controlada exclusivamente pelo servidor, para que nenhum Aluno manipule horários e garanta justiça no processo.

#### Critérios de Aceitação

1. THE Sistema SHALL armazenar a configuração da Janela_de_Inscricao como singleton no banco: dia_abertura (1=segunda a 7=domingo), hora_abertura (HH:MM), dia_fechamento (1-7), hora_fechamento (HH:MM), validando no salvamento que dia_abertura e dia_fechamento estejam entre 1 e 7 e que hora_abertura e hora_fechamento estejam em formato HH:MM válido (00:00 a 23:59)
2. THE Sistema SHALL avaliar a abertura/fechamento da Janela_de_Inscricao utilizando exclusivamente `django.utils.timezone.now()` no fuso horário configurado (America/Fortaleza), sem aceitar timestamps do cliente
3. WHILE a Janela_de_Inscricao estiver aberta, THE Sistema SHALL permitir criação e modificação de inscrições por Alunos aprovados
4. WHILE a Janela_de_Inscricao estiver fechada, THE Sistema SHALL rejeitar com HTTP 403 qualquer tentativa de criar ou modificar inscrição e exibir na interface a contagem regressiva até a próxima abertura calculada server-side
5. WHEN o Administrador alterar a configuração da Janela_de_Inscricao, THE Sistema SHALL aplicar a nova configuração a partir do próximo request que consultar o estado da janela, sem necessidade de restart do servidor
6. THE Sistema SHALL suportar janelas cujo dia_fechamento seja anterior ao dia_abertura na semana (ex: abertura domingo dia 7 às 18:00, fechamento segunda dia 1 às 12:00), interpretando o fechamento como pertencente à semana seguinte
7. WHEN a Janela_de_Inscricao fechar, THE Sistema SHALL deletar todas as Inscricoes existentes no banco para preparar a próxima rodada, executando a limpeza antes que a próxima janela abra
8. IF a configuração da Janela_de_Inscricao não existir no banco (singleton ausente), THEN THE Sistema SHALL considerar a janela como fechada e exibir mensagem indicando que o período de inscrição ainda não foi configurado pelo Administrador

### Requisito 7: Inscrição no Ônibus (Declaração de Interesse)

**User Story:** Como Aluno aprovado, eu quero declarar meu interesse em utilizar o ônibus na IDA e/ou VOLTA, para que eu obtenha uma vaga confirmada ou entre na fila de espera.

#### Critérios de Aceitação

1. WHILE a Janela_de_Inscricao estiver aberta, WHEN um Aluno aprovado submeter declaração de interesse via POST com pelo menos um Ponto_de_Embarque selecionado (IDA e/ou VOLTA), THE Sistema SHALL registrar a Inscricao com timestamp do servidor (precisão de milissegundos) como ordem_chegada dentro de transação atômica (select_for_update)
2. WHEN um Aluno selecionar Ponto_de_Embarque para IDA ou VOLTA, THE Sistema SHALL contar inscrições confirmadas naquele trecho específico e atribuir status "confirmado" se total < Capacidade, ou "lista_espera" se total >= Capacidade, e exibir ao Aluno o status resultante com sua posição numérica na fila caso entre em lista de espera
3. THE Sistema SHALL determinar prioridade de vagas pela ordem_chegada (timestamp menor tem prioridade absoluta); em caso de timestamps idênticos, o desempate será pelo ID menor da Inscricao
4. WHEN um Aluno com status "confirmado" cancelar IDA ou VOLTA, THE Sistema SHALL promover automaticamente o primeiro Aluno da Fila de espera daquele trecho para "confirmado", dentro da mesma transação
5. WHEN um Aluno modificar Ponto_de_Embarque em inscrição existente (trocar de Pici para Benfica), THE Sistema SHALL manter a ordem_chegada original sem penalizar posição
6. WHEN um Aluno cancelar completamente um trecho (selecionar nulo para IDA ou VOLTA), THE Sistema SHALL remover o Ponto_de_Embarque daquele trecho e liberar a vaga; caso o Aluno reinscreva no mesmo trecho dentro da mesma janela, THE Sistema SHALL atribuir o timestamp do momento da reinscrição como nova ordem_chegada para aquele trecho
7. IF um Aluno selecionar nulo para IDA e VOLTA simultaneamente, THEN THE Sistema SHALL deletar o registro de Inscricao
8. IF um Aluno aprovado submeter o formulário sem selecionar nenhum Ponto_de_Embarque (nulo para IDA e nulo para VOLTA ao criar nova inscrição), THEN THE Sistema SHALL rejeitar a submissão com mensagem de erro indicando que pelo menos um trecho deve ser selecionado
9. THE Sistema SHALL garantir que apenas Alunos com Status_Analise "aprovado" e sem punição ativa acessem o formulário de inscrição, retornando 403 para outros estados ou exibindo mensagem de punição quando aplicável

### Requisito 8: Painel de Status em Tempo Real

**User Story:** Como Aluno, eu quero ver em tempo real a lotação do ônibus e minha posição na fila, para que eu tenha clareza imediata sobre minha situação.

#### Critérios de Aceitação

1. WHEN um Aluno acessar a tela principal, THE Sistema SHALL renderizar para IDA e VOLTA separadamente: vagas confirmadas/Capacidade total, total em fila de espera
2. WHILE o Aluno possuir Inscricao ativa, THE Sistema SHALL exibir seu status individual ("confirmado" com badge verde ou "lista_espera" com badge amarela e posição numérica na fila)
3. THE Sistema SHALL atualizar o painel automaticamente a cada 3 segundos via HTMX polling (hx-trigger="every 3s") em endpoint leve que retorna apenas o fragmento HTML do painel
4. WHILE a Janela_de_Inscricao estiver fechada e o Aluno não possuir inscrição, THE Sistema SHALL exibir contagem regressiva até a próxima abertura, calculada server-side no fragmento HTMX

### Requisito 9: Lista de Passageiros Confirmados

**User Story:** Como Aluno, eu quero consultar a lista de passageiros confirmados por trecho, para que eu saiba quem viajará comigo e em qual ponto embarca.

#### Critérios de Aceitação

1. THE Sistema SHALL exibir a lista de passageiros confirmados com alternância entre IDA e VOLTA via abas HTMX (sem recarregar página)
2. THE Sistema SHALL exibir para cada passageiro: nome e Ponto_de_Embarque, agrupados visualmente por ponto
3. WHEN um Aluno digitar no campo de busca, THE Sistema SHALL filtrar passageiros por nome via HTMX (hx-trigger="keyup changed delay:300ms") sem recarregar a página
4. THE Sistema SHALL exibir contadores de total de passageiros confirmados no cabeçalho de cada aba

### Requisito 10: Painel Administrativo de Configuração

**User Story:** Como Administrador, eu quero configurar capacidade, horários e janela de inscrição em uma interface dedicada, para que o sistema reflita a logística real do transporte.

#### Critérios de Aceitação

1. WHEN um Administrador acessar a página de configurações, THE Sistema SHALL exibir formulário com valores atuais: Capacidade total, horário de partida IDA (HH:MM), horário de partida VOLTA (HH:MM), configuração completa da Janela_de_Inscricao
2. WHEN um Administrador reduzir a Capacidade abaixo do número de inscrições confirmadas, THE Sistema SHALL mover os excedentes para fila de espera (últimos por ordem_chegada são rebaixados)
3. WHEN um Administrador aumentar a Capacidade acima do número de inscrições confirmadas, THE Sistema SHALL promover Alunos da fila de espera (por ordem_chegada ascendente) para "confirmado"
4. WHEN um Administrador salvar configurações, THE Sistema SHALL validar: Capacidade >= 1, horários em formato HH:MM válido, e salvar atomicamente
5. THE Sistema SHALL registrar log de auditoria (quem alterou, valor anterior, valor novo, timestamp) para cada alteração de configuração

### Requisito 10.1: Gestão de Rotas / Pontos de Embarque

**User Story:** Como Administrador, eu quero adicionar, editar e remover pontos de embarque (rotas) para IDA e VOLTA, para que o sistema reflita mudanças reais nos itinerários sem necessidade de alterar código.

#### Critérios de Aceitação

1. THE Sistema SHALL armazenar Pontos_de_Embarque como registros no banco (não hardcoded), cada um com: nome, trecho (IDA, VOLTA, ou ambos), ordem de exibição e status ativo/inativo
2. WHEN um Administrador acessar a tela de gestão de rotas, THE Sistema SHALL exibir lista de pontos existentes separados por trecho (IDA / VOLTA), com opções de editar, desativar e reordenar
3. WHEN um Administrador adicionar um novo ponto, THE Sistema SHALL exigir nome (único por trecho, máximo 100 caracteres) e trecho(s) aplicável(is), salvando via HTMX sem recarregar página
4. WHEN um Administrador editar o nome de um ponto existente, THE Sistema SHALL atualizar o nome em todas as referências de inscrições futuras; inscrições da rodada atual que usem o ponto antigo SHALL manter o nome original
5. WHEN um Administrador desativar um ponto, THE Sistema SHALL removê-lo das opções de seleção para novas inscrições sem deletar registros históricos que o referenciem
6. IF um Administrador tentar desativar um ponto que possua inscrições ativas na rodada atual, THEN THE Sistema SHALL exibir alerta informando quantos alunos estão inscritos naquele ponto e solicitar confirmação
7. THE Sistema SHALL exibir os Pontos_de_Embarque ativos e ordenados nos formulários de inscrição (declaração de interesse e gerenciamento)
8. WHEN um Administrador reordenar pontos via drag-and-drop ou controles de seta, THE Sistema SHALL persistir a nova ordem de exibição

### Requisito 10.2: Iniciar Novo Semestre (Reset Seletivo por Instituição)

**User Story:** Como Administrador, eu quero iniciar um novo semestre para uma ou mais instituições, apagando documentos e exigindo reenvio, para que os comprovantes de matrícula estejam atualizados a cada período letivo.

#### Critérios de Aceitação

1. WHEN um Administrador acessar a opção "Iniciar Novo Semestre", THE Sistema SHALL exibir lista de todas as instituições cadastradas com checkbox de seleção múltipla
2. WHEN um Administrador selecionar uma ou mais instituições e confirmar, THE Sistema SHALL para cada Aluno aprovado dessas instituições: (a) deletar o arquivo de comprovante de matrícula do filesystem, (b) limpar o campo `matricula_url` do Perfil, (c) alterar Status_Analise para "incompleto"
3. THE Sistema SHALL manter o RG intacto — apenas o comprovante de matrícula é apagado e exigido novamente
4. THE Sistema SHALL manter todos os outros dados do Perfil intactos (nome, CPF, curso, ano de ingresso/formatura)
5. AFTER o reset semestral, WHEN um Aluno afetado acessar o sistema, THE Sistema SHALL redirecioná-lo para o formulário de completar perfil (parcial — apenas upload de novo comprovante de matrícula), com os demais campos pré-preenchidos e somente-leitura
6. THE Sistema SHALL exibir modal de confirmação antes de executar o reset, informando: quantidade de alunos que serão afetados, instituições selecionadas, e aviso de que a ação é irreversível
7. THE Sistema SHALL registrar log de auditoria: quem executou, quais instituições, quantos alunos afetados, timestamp
8. IF nenhum Aluno estiver cadastrado nas instituições selecionadas, THEN THE Sistema SHALL informar que não há alunos a afetar e não realizar alterações
9. THE Sistema SHALL impedir execução do reset semestral se houver uma Janela_de_Inscricao aberta no momento, exigindo que seja fechada primeiro

### Requisito 11: Sistema de Informes

**User Story:** Como Administrador, eu quero publicar informes visíveis para todos os Alunos, para que eu comunique mudanças operacionais, cancelamentos ou avisos importantes de forma centralizada.

#### Critérios de Aceitação

1. WHEN um Administrador criar um Informe com título (obrigatório) e conteúdo (obrigatório, texto rico básico), THE Sistema SHALL salvar com timestamp de publicação e torná-lo visível imediatamente
2. WHEN um Aluno acessar a seção de informes, THE Sistema SHALL listar informes ordenados por data de publicação descendente (mais recente primeiro)
3. WHEN um Administrador excluir um Informe, THE Sistema SHALL realizar soft-delete (marcar como inativo) removendo da listagem de Alunos
4. THE Sistema SHALL exibir badge numérico na navegação indicando quantidade de informes não lidos pelo Aluno (publicados após sua última visualização da seção)
5. WHEN um Aluno acessar a seção de informes, THE Sistema SHALL marcar todos os informes exibidos como lidos para aquele Aluno

### Requisito 12: Chamada / Registro de Presença

**User Story:** Como Administrador ou Aluno com papel "chamada", eu quero registrar a presença dos passageiros no embarque, para que haja controle de quem realmente utilizou o transporte.

#### Critérios de Aceitação

1. WHEN um usuário com papel "admin" ou "chamada" acessar a tela de chamada, THE Sistema SHALL exibir a lista de passageiros confirmados da rodada atual com checkbox de presença ao lado de cada nome
2. THE Sistema SHALL exibir a lista agrupada por Ponto_de_Embarque, com separadores visuais entre cada ponto
3. WHEN um usuário com papel "admin" ou "chamada" selecionar filtro por Ponto_de_Embarque (Pici, Benfica, ou Todos), THE Sistema SHALL exibir apenas os passageiros daquele ponto via HTMX sem recarregar a página
4. WHEN um usuário com papel "admin" ou "chamada" selecionar filtro por trecho (IDA, VOLTA), THE Sistema SHALL exibir apenas os passageiros confirmados naquele trecho
5. WHEN um usuário com papel "admin" ou "chamada" marcar/desmarcar o checkbox de presença de um passageiro, THE Sistema SHALL salvar imediatamente via HTMX (hx-post) sem recarregar a página, registrando timestamp e quem fez a marcação
6. THE Sistema SHALL exibir contadores em tempo real: total de confirmados, total de presentes, total de ausentes para o trecho e ponto filtrado
7. THE Sistema SHALL permitir busca por nome na lista de chamada via campo de texto com HTMX (hx-trigger="keyup changed delay:300ms")
8. THE Sistema SHALL armazenar o registro de presença com: perfil_id do passageiro, trecho (IDA/VOLTA), presente (boolean), timestamp da marcação e perfil_id de quem registrou
9. IF a Janela_de_Inscricao estiver fechada e não houver inscrições na rodada, THEN THE Sistema SHALL exibir mensagem informando que não há chamada disponível
10. WHEN um usuário com papel "admin" ou "chamada" clicar no botão "Consolidar Chamada" para um trecho (IDA ou VOLTA), THE Sistema SHALL marcar como "falta" todos os passageiros confirmados daquele trecho que não foram marcados como presentes, registrando uma Falta com data atual para cada um
11. AFTER a chamada ser consolidada para um trecho, THE Sistema SHALL desabilitar o botão "Consolidar Chamada" daquele trecho e exibir badge "Consolidada" indicando que não pode ser refeita
12. THE Sistema SHALL exibir confirmação (modal ou prompt) antes de consolidar, informando quantos passageiros receberão falta

### Requisito 12.1: Sistema de Faltas e Punição

**User Story:** Como Administrador, eu quero que alunos que não comparecem repetidamente ao ônibus sejam temporariamente impedidos de se inscrever, para que vagas não sejam desperdiçadas.

#### Critérios de Aceitação

1. THE Sistema SHALL registrar cada Falta com: perfil_id do Aluno, trecho (IDA/VOLTA), data da falta, e data de expiração (data da falta + 30 dias)
2. THE Sistema SHALL considerar apenas faltas não expiradas (data atual <= data de expiração) ao contabilizar o total de faltas ativas de um Aluno
3. WHEN um Aluno acumular 3 ou mais faltas ativas (não expiradas, dentro da janela de 30 dias), THE Sistema SHALL aplicar punição automática: bloquear inscrições por 7 dias a partir da data da terceira falta
4. WHEN a punição for aplicada, THE Sistema SHALL zerar o contador de faltas do Aluno (soft-delete ou marcar as 3 faltas como "consumidas pela punição"), de modo que ao voltar o Aluno recomeça do zero
5. WHILE um Aluno estiver punido (data atual < data_fim_punicao), THE Sistema SHALL impedir que ele crie ou modifique inscrições, exibindo na tela principal mensagem com: motivo da punição, data de início e data de liberação
6. WHEN a data de liberação da punição for atingida, THE Sistema SHALL liberar automaticamente o Aluno para inscrições sem necessidade de ação manual
7. THE Sistema SHALL exibir na tela de perfil do Aluno: quantidade de faltas ativas e, se punido, a data de liberação
8. WHEN um Administrador acessar o painel, THE Sistema SHALL permitir visualizar o histórico de faltas e punições de qualquer Aluno
9. IF um Administrador julgar necessário, THE Sistema SHALL permitir remoção manual de uma falta específica (com registro de auditoria: quem removeu, quando, motivo)

### Requisito 13: Gestão de Roles pelo Administrador

**User Story:** Como Administrador, eu quero atribuir e revogar papéis (admin, chamada) para outros usuários, para que eu possa delegar responsabilidades sem acessar o Django Admin técnico.

#### Critérios de Aceitação

1. WHEN um Administrador acessar a tela de gestão de roles, THE Sistema SHALL exibir lista de todos os Alunos aprovados com seu papel atual (estudante, chamada, admin)
2. WHEN um Administrador selecionar um Aluno e alterar seu papel via dropdown/select, THE Sistema SHALL salvar imediatamente via HTMX e exibir confirmação visual (toast/snackbar)
3. THE Sistema SHALL permitir busca por nome ou e-mail na lista de gestão de roles via HTMX
4. THE Sistema SHALL permitir os seguintes papéis: "estudante" (padrão), "chamada" (pode registrar presença), "admin" (acesso total)
5. IF um Administrador tentar revogar seu próprio papel de admin, THEN THE Sistema SHALL rejeitar a operação com mensagem de erro informando que não é possível remover seu próprio acesso administrativo
6. THE Sistema SHALL exibir badge com o papel atual ao lado do nome de cada usuário na lista
7. WHEN um papel for alterado, THE Sistema SHALL registrar log de auditoria: quem alterou, para quem, papel anterior, papel novo, timestamp

### Requisito 14: Notificações Push de Abertura da Janela

**User Story:** Como Aluno, eu quero ser notificado automaticamente quando a janela de inscrição abrir, para que eu não perca o período e garanta minha posição na fila.

#### Critérios de Aceitação

1. WHEN a Janela_de_Inscricao abrir (avaliada via cron job ou Celery beat a cada minuto), THE Sistema SHALL disparar notificação Web Push para todos os Alunos aprovados com subscription ativa
2. WHEN um Aluno com Status_Analise "aprovado" acessar o sistema com navegador compatível e ainda não tiver concedido permissão, THE Sistema SHALL exibir prompt solicitando autorização para notificações push
3. THE Sistema SHALL armazenar as subscriptions Web Push (endpoint, keys) associadas ao Perfil do Aluno
4. IF o navegador do Aluno não suportar Web Push ou a permissão for negada, THEN THE Sistema SHALL exibir banner destacado na tela principal informando que a janela está aberta na próxima visita

### Requisito 15: Perfil do Aluno — Visualização e Edição

**User Story:** Como Aluno, eu quero visualizar meu perfil completo e editar dados acadêmicos quando necessário, para manter minhas informações atualizadas.

#### Critérios de Aceitação

1. WHEN um Aluno acessar a tela de perfil, THE Sistema SHALL exibir: nome, e-mail, CPF mascarado (`***.XXX.XXX-**` mostrando apenas 6 dígitos centrais), instituição, curso, ano de ingresso e ano de formatura
2. WHEN um Aluno editar instituição ou curso via formulário inline (HTMX), THE Sistema SHALL salvar as alterações sem modificar o Status_Analise
3. THE Sistema SHALL renderizar campos nome, CPF e e-mail como somente leitura (sem controle de formulário editável) para Alunos com Status_Analise "aprovado"

### Requisito 16: Controle de Acesso e Roteamento por Papel

**User Story:** Como o Sistema, eu quero aplicar controle de acesso por papel em cada request, para que usuários vejam apenas funcionalidades autorizadas.

#### Critérios de Aceitação

1. THE Sistema SHALL implementar controle de acesso via middleware Django que avalia o papel do usuário (campo `role` no Perfil) e o Status_Analise em cada request autenticado
2. WHILE um usuário possuir papel "estudante" e Status_Analise "aprovado", THE Sistema SHALL permitir acesso a: tela principal, lista de passageiros, informes e perfil
3. WHILE um usuário possuir papel "admin", THE Sistema SHALL permitir acesso adicional a: painel admin, gestão de cadastros, configurações do ônibus, gerenciamento de informes, chamada e gestão de roles
4. WHILE um usuário possuir papel "chamada" e Status_Analise "aprovado", THE Sistema SHALL permitir acesso a: todas as funcionalidades de estudante + tela de chamada (registrar presença)
5. IF um usuário sem papel "admin" ou "chamada" realizar request para URL de chamada, THEN THE Sistema SHALL retornar HTTP 403
6. IF um usuário sem papel "admin" realizar request para URL com prefixo `/admin-painel/`, THEN THE Sistema SHALL retornar HTTP 403
7. THE Sistema SHALL atribuir papel "estudante" por padrão no registro; promoção para "admin" ou "chamada" ocorre via painel de gestão de roles
8. WHILE um Aluno possuir Status_Analise "pendente", THE Sistema SHALL redirecionar para tela de aguardando análise em qualquer acesso a rotas protegidas

### Requisito 17: Interface Mobile-First com Tema Escuro

**User Story:** Como Aluno, eu quero uma interface rápida e confortável no celular com tema escuro, para que a experiência seja fluida em qualquer dispositivo.

#### Critérios de Aceitação

1. THE Sistema SHALL renderizar todas as telas com tema escuro usando classes Tailwind CSS: backgrounds zinc-900/zinc-800, cards zinc-800/zinc-700, texto zinc-100, e acentos emerald-500 para ações primárias e indicadores positivos
2. THE Sistema SHALL ser mobile-first (breakpoint base 360px), com layout adaptado para desktop (lg: 1024px+) usando container centralizado para telas admin
3. THE Sistema SHALL implementar barra de navegação inferior fixa (sticky bottom) no mobile com ícones e labels para: Ticket (inscrição), Lista (passageiros), Informes e Perfil
4. THE Sistema SHALL ser instalável como PWA com manifest.json (name, short_name, icons, theme_color, background_color, display: standalone) e service worker para cache de assets estáticos
5. THE Sistema SHALL utilizar HTMX para todas as interações que não requeiram navegação completa, evitando recarregamentos de página e proporcionando experiência similar a SPA

### Requisito 18: Empacotamento Android via Capacitor

**User Story:** Como Aluno, eu quero instalar o Nimbus como app Android nativo a partir de APK, para que eu tenha ícone na home screen e notificações push nativas.

#### Critérios de Aceitação

1. THE Sistema SHALL manter projeto Capacitor configurado apontando para a URL de produção da aplicação Django, gerando APK assinado para distribuição
2. THE Sistema SHALL funcionar completamente dentro da WebView do Capacitor incluindo: upload de arquivos via input[type=file], notificações push via plugin Capacitor Push Notifications, e navegação com deep links
3. THE Sistema SHALL incluir splash screen personalizada e ícone do app configurados no projeto Capacitor (resources/)

### Requisito 19: Ambiente de Desenvolvimento Local

**User Story:** Como desenvolvedor, eu quero rodar e testar o sistema localmente no Windows sem dependências externas, para que eu possa iterar rapidamente durante o desenvolvimento.

#### Critérios de Aceitação

1. THE Sistema SHALL rodar localmente via `python manage.py runserver` sem necessidade de Docker, Caddy, ou qualquer serviço externo durante o desenvolvimento
2. THE Sistema SHALL utilizar SQLite como banco de dados padrão em desenvolvimento (zero configuração — já vem com Python)
3. THE Sistema SHALL utilizar o backend de e-mail `console` do Django em desenvolvimento (imprime e-mails no terminal ao invés de enviar realmente), permitindo testar fluxos de recuperação de senha sem SMTP
4. THE Sistema SHALL incluir um script ou management command `seed` que cria dados de teste: 1 admin, 5 alunos em estados variados (pendente, aprovado, reprovado), configuração de ônibus, e inscrições de exemplo
5. THE Sistema SHALL servir arquivos estáticos (Tailwind CSS, JS) e uploads de media via Django em modo DEBUG=True sem necessidade de Caddy ou collectstatic
6. THE Sistema SHALL incluir arquivo `requirements.txt` com todas as dependências Python pinadas, instaláveis via `pip install -r requirements.txt`
7. THE Sistema SHALL documentar no README.md os passos mínimos para rodar localmente: criar venv, instalar dependências, migrate, seed, runserver — testável em no máximo 5 comandos

### Requisito 20: Infraestrutura e Deploy (Produção)

**User Story:** Como Administrador técnico, eu quero deploy containerizado com HTTPS automático e manutenção mínima, para que o sistema seja confiável em produção com um único VPS.

#### Critérios de Aceitação

1. THE Sistema SHALL ser containerizado via docker-compose com: serviço `web` (Django + Gunicorn, workers=3), serviço `caddy` (reverse proxy + HTTPS automático via ACME/Let's Encrypt)
2. THE Sistema SHALL utilizar SQLite como banco de dados com volume Docker persistido (`./data/db.sqlite3`) — adequado para a escala de 60 usuários
3. THE Sistema SHALL servir assets estáticos (collectstatic) via Caddy com headers `Cache-Control: public, max-age=31536000, immutable` para arquivos com hash no nome
4. THE Sistema SHALL armazenar uploads em volume persistido (`./data/uploads/`) fora do diretório estático, acessíveis apenas via Django views autenticadas
5. IF o container Django reiniciar, THEN THE Sistema SHALL retomar operação normal automaticamente sem perda de dados (volumes externos ao container)
6. THE Sistema SHALL incluir Makefile ou script de deploy com comandos: build, migrate, collectstatic, createsuperuser e restart
7. THE Sistema SHALL definir variáveis de ambiente via arquivo `.env` para: SECRET_KEY, ALLOWED_HOSTS, EMAIL_HOST, EMAIL_PORT, EMAIL_HOST_USER, EMAIL_HOST_PASSWORD, VAPID keys

### Requisito 21: Segurança e Proteção de Dados

**User Story:** Como Aluno, eu quero que meus documentos pessoais e dados sensíveis estejam protegidos contra acesso não autorizado, para que minha privacidade seja preservada.

#### Critérios de Aceitação

1. THE Sistema SHALL armazenar senhas exclusivamente via algoritmo PBKDF2 com SHA-256 e salt aleatório (padrão Django AUTH_PASSWORD_VALIDATORS)
2. THE Sistema SHALL servir documentos (RG, matrícula) via view protegida que verifica: usuário autenticado E (proprietário do documento OU Administrador), retornando 403 caso contrário
3. THE Sistema SHALL forçar HTTPS via redirect 301 no Caddy para todas as requisições HTTP e definir headers de segurança: Strict-Transport-Security, X-Content-Type-Options, X-Frame-Options
4. THE Sistema SHALL implementar proteção CSRF via middleware Django padrão em todos os formulários POST, com token incluído automaticamente nos requests HTMX via meta tag
5. THE Sistema SHALL validar e sanitizar todos os uploads server-side: verificar magic bytes do arquivo, rejeitar extensões não permitidas e limitar tamanho a 10MB
6. THE Sistema SHALL configurar SESSION_COOKIE_SECURE=True, SESSION_COOKIE_HTTPONLY=True e CSRF_COOKIE_SECURE=True em produção

