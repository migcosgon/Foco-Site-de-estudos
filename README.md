# FOCO — Organizador de estudos

Aplicação web em Python + Flet para organizar matérias e tarefas de estudo. O projeto separa interface (`views`), regras de fluxo (`controllers`) e acesso/validação de dados (`models`); autenticação e persistência usam Supabase.

## Requisitos

- Python 3.10 ou superior
- Projeto Supabase
- Chave pública `publishable` (ou `anon` legada); nunca use `service_role` ou `sb_secret_`

## Executar localmente

1. Instale as dependências: `pip install -r requirements.txt`.
2. Copie `.env.example` para `.env` e preencha `SUPABASE_URL` com a URL base do projeto, `SUPABASE_KEY` com a chave pública e `APP_URL` com `http://localhost:8080`.
3. No Supabase, abra **SQL Editor**, execute `supabase/migrations/20261201000000_create_study_planner.sql` e confirme que RLS está ativo nas três tabelas.
4. Em **Authentication → URL Configuration**, adicione `http://localhost:8080` à lista de URLs de redirecionamento permitidas. Se a confirmação de e-mail estiver ativa, confirme o endereço recebido antes do primeiro login; o formulário permite solicitar o reenvio se necessário.
5. Execute `python main.py` e acesse `http://localhost:8080`.

O cadastro usa Supabase Auth e aceita endereços de e-mail pessoais ou institucionais. Use uma caixa de entrada ativa para receber a confirmação; filtros da instituição podem direcionar a mensagem para spam ou bloquear o envio. Na primeira entrada autenticada, o sistema cria o perfil; depois, cadastre matérias e tarefas. Tarefas dependem de uma matéria e informam prazo opcional no formato `AAAA-MM-DD`.

## Estrutura MVC

- `models/study_model.py`: valida entradas e realiza operações nas tabelas do Supabase.
- `controllers/app_controller.py`: coordena login, sessão, autorização da interface e operações do sistema.
- `views/login_view.py` e `views/dashboard_view.py`: telas de acesso, perfil, matérias e tarefas.
- `main.py`: configura Flet para web e carrega as variáveis de ambiente.
- `supabase/migrations/`: esquema relacional, chaves estrangeiras, permissões e políticas RLS.

## Banco e segurança

As três tabelas têm `user_id` como chave estrangeira para `auth.users`; matérias e tarefas também se relacionam ao perfil, e tarefas têm chave estrangeira composta para garantir que a matéria pertença ao mesmo usuário. O script ativa RLS e define políticas separadas de SELECT, INSERT, UPDATE e DELETE para cada tabela, sempre comparando `auth.uid()` com `user_id`.

As telas internas só são mostradas após login; os métodos protegidos também verificam a sessão. Validações são feitas antes das consultas, erros técnicos ficam nos logs do servidor e as mensagens apresentadas ao usuário não revelam detalhes internos. A chave fica fora do repositório em `.env` local ou nas variáveis da hospedagem.

## Publicar no Render

1. Envie o projeto ao seu próprio repositório GitHub, sem o arquivo `.env`.
2. Crie um **Web Service** no Render ligado ao repositório.
3. Use `pip install -r requirements.txt` como Build Command e `python main.py` como Start Command.
4. Cadastre `SUPABASE_URL`, `SUPABASE_KEY` e `APP_URL` em **Environment Variables** do serviço. Defina `APP_URL` como a URL pública do Render e adicione essa mesma URL à lista de redirecionamentos permitidos em **Authentication → URL Configuration** no Supabase. A plataforma fornece `PORT`; o app escuta nessa porta.
5. Depois do deploy, teste o link público em uma janela anônima e valide cadastro, login, CRUD e isolamento com duas contas.

## Verificações e entrega

Execute os testes de validação com `python -m unittest discover -v`.

Antes de entregar, peça a alguém para testar sem ajuda e pergunte o que foi difícil ou confuso; use as respostas para ajustar a interface. Grave um vídeo de 5 a 10 minutos mostrando o sistema e explicando o tema, o código MVC, as três tabelas e relações, as políticas RLS, as medidas de segurança e a hospedagem. O link público e o vídeo precisam ser adicionados à entrega no Classroom depois da configuração e publicação.
