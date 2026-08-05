# SAAS-ERP — Contexto do projeto

ERP multi-tenant para escritórios de engenharia/arquitetura. Django + DRF +
django-tenants (schema-per-tenant) + Postgres + Celery/Redis + S3(MinIO) + Stripe.

## Como rodar localmente

```bash
# Postgres precisa estar rodando (local ou via docker-compose)
export DJANGO_SECRET_KEY=dev-secret
export DATABASE_URL=postgres://postgres:postgres@localhost:5432/erp_saas
export ALLOWED_HOSTS="*"
export PUBLIC_TENANT_DOMAINS="localhost,127.0.0.1"

pip install -r requirements-dev.txt
python erp_saas/manage.py migrate_schemas
python erp_saas/manage.py runserver 0.0.0.0:8000
```

Testar multi-tenant localmente: usar `Host: <subdominio>.localhost` nas
requisições (funciona sem configurar DNS/hosts).

### Frontend (`frontend/`)

React + Vite + TypeScript, SPA separada consumindo a API via JWT
(`Authorization: Bearer`, sem cookies). Fica em `frontend/`, roda em porta
própria (5173), não é servida pelo Django.

```bash
cd frontend
npm install
npm run dev  # http://localhost:5173
```

Como o backend é multi-tenant por subdomínio, a SPA resolve a `baseURL` da
API **dinamicamente por requisição** (`frontend/src/api/tenant.ts`), a
partir do subdomínio salvo em `localStorage` (`erp_tenant_subdomain`) —
não existe uma única `baseURL` fixa. `frontend/.env` só define as peças
fixas (`VITE_API_PROTOCOL`, `VITE_API_PORT`, `VITE_TENANT_BASE_DOMAIN`);
o subdomínio em si vem do login (campo "Subdomínio do escritório") ou do
cadastro em `/signup`, que fala com o schema público
(`erp_saas.apps.tenants`) via `publicApiClient` (baseURL fixa, sem tenant).

Backend precisa de `django-cors-headers` (já em `requirements.txt`) pra
aceitar requisições de `localhost:5173`/`127.0.0.1:5173` e de qualquer
`<tenant>.localhost:5173` (ver `CORS_ALLOWED_ORIGINS` /
`CORS_ALLOWED_ORIGIN_REGEXES` em `config/settings.py`).

## Testes

```bash
python -m pytest erp_saas/ -v
```

Suíte com 48 testes (users, projects, documents, budgets, invoices,
timesheets, tenants/onboarding). CI roda isso automaticamente em
`.github/workflows/tests.yml` a cada push/PR.

### Frontend (`frontend/`)

```bash
cd frontend
npm test         # roda uma vez (vitest run)
npm run test:watch
```

Vitest + React Testing Library + `axios-mock-adapter` (rede real nunca é
tocada). 80 testes em 17 arquivos, cobrindo a infraestrutura compartilhada
(auth/API) e todas as telas de módulo:

- `src/api/tenant.test.ts`, `errors.test.ts`, `list.test.ts`,
  `auth/roles.test.ts` — funções puras.
- `src/api/client.test.ts` — o interceptor de refresh de JWT em 401
  (retry único, dedupe de refresh concorrente, limpeza de sessão quando o
  refresh falha, sem loop quando quem falhou é o próprio
  `/auth/login/`/`/auth/refresh/`).
- `src/auth/AuthContext.test.tsx` — login/signup/logout/bootstrap de sessão.
- `src/routes/ProtectedRoute.test.tsx`, `pages/LoginPage.test.tsx`,
  `pages/SignupPage.test.tsx`, `pages/RegisterPage.test.tsx`,
  `pages/ProfilePage.test.tsx`, `pages/AdminUsersPage.test.tsx`.
- Um teste por tela de módulo: `pages/ProjectsListPage.test.tsx`,
  `pages/DocumentsPage.test.tsx` (inclui upload multipart via
  `userEvent.upload` + `fireEvent.submit`), `pages/BudgetsPage.test.tsx`,
  `pages/InvoicesPage.test.tsx`, `pages/TimesheetsPage.test.tsx`.

CI (`.github/workflows/tests.yml`, job `frontend-test`) roda `npm ci`,
`tsc -b` e `npm test` a cada push/PR, em paralelo com a suíte Python.

Duas pegadinhas reais de teste (não específicas de bug de produto, mas
vale saber pra não perder tempo redescobrindo):
- `<input type="number">`/`type="date"` — `userEvent.click` no botão de
  submit às vezes não dispara o `onSubmit` do formulário depois de
  `userEvent.upload()` num input de arquivo (viu isso em
  `DocumentsPage.test.tsx`); `fireEvent.submit(form)` funciona.
  `userEvent.type()` num `<input type="date">` só funciona com o valor no
  formato ISO (`2026-07-31`) — outros formatos (`07/31/2026`) fazem o
  input ficar vazio e o submit falhar silenciosamente (mesma causa raiz
  dos bugs reais abaixo, mas aqui é um problema do teste, não do app).
- Texto quebrado em múltiplos nós (ex.: `{"· "}{entry.description}`)
  precisa de matcher com regex (`screen.getByText(/.../)"`) em vez de
  string exata — `getByText` só casa com o texto exato de UM nó/elemento.

`testTimeout` está em 15s (`vite.config.ts`) porque `userEvent.type`
preenchendo formulários com vários campos (ex.: `SignupPage`) pode passar
do timeout padrão de 5s em máquina sob carga — já aconteceu um falso
negativo por isso, não é um teste realmente lento.

`npm audit` acusa `react-router-dom` (via `react-router`) de uma falha
alta de CSRF (GHSA-qwww-vcr4-c8h2). Investigado e **decidido não corrigir**:
o advisory só afeta quem usa as APIs instáveis de RSC Mode — não é o
nosso caso (só `BrowserRouter`/`Routes`/`Route`/`Link`/`NavLink`/
`Navigate`/`Outlet`/`useParams`/`useNavigate`, confirmado via grep). A
versão corrigida (`react-router@8.3.0`) nem existe como
`react-router-dom` — a partir da v8 o pacote `-dom` foi descontinuado e
seria preciso migrar todos os imports para o pacote `react-router` puro,
uma mudança real de quebra pra zero ganho de segurança no nosso caso.
Revisitar só se o frontend um dia adotar RSC/data routers.

**Bugs reais achados ao escrever estes testes/testar no navegador:**

*HTML5 constraint validation bloqueia o submit silenciosamente, sem erro
visível:*
1. `TimesheetsPage`: `<input type="number" min="0.01" step="0.25">` —
   `step` não é múltiplo do `min`, então valores válidos como `4.5` falham
   validação nativa. Corrigido para `step="0.01"`.
2. `SignupPage`: `<input pattern="[a-z0-9-]+">` no subdomínio sem
   lowercase automático — digitar `Acme` (maiúscula) bloqueava o submit.
   Removido o `pattern` (o backend já valida e retorna erro claro).

Ao adicionar novo `<input type="number">` ou com `pattern`, checar se
`min`/`step`/`pattern` realmente aceitam o que o usuário vai digitar.

*Fetch disparado antes do guard de acesso/role rodar:* em telas que
redirecionam com base em papel (`AdminUsersPage`: não-management;
`TimesheetsPage`: CLIENT), o `useEffect` que busca dados rodava
incondicionalmente **antes** do `if (...) return <Navigate />` mais
abaixo no corpo do componente — hooks sempre executam na ordem
declarada, independente de onde o early return acontece. Resultado:
requisição desperdiçada (e, em teste, `apiClient.get` mockado
retornando `undefined` quebrava com `TypeError` síncrono). Corrigido
guardando a própria chamada dentro do efeito
(`useEffect(() => { if (allowed) load(); }, [...])`), não só a
renderização. Checar esse padrão em qualquer tela nova que combine
`useEffect` de fetch + redirect condicional.

## Arquitetura — decisões importantes (não óbvias)

### Users é SHARED_APPS, não TENANT_APPS
`User` (`erp_saas/apps/users/models.py`) vive no schema público, com uma FK
explícita `tenant`, e NÃO usa isolamento por schema como os demais apps.
Motivo: `django.contrib.admin` (schema público) tem FK para
`AUTH_USER_MODEL` via `LogEntry` — se User estivesse em TENANT_APPS, o
schema público quebraria (a tabela de usuários não existiria lá).
Isolamento entre tenants para User é feito via `tenant_id`, não por schema.

Todos os outros models de negócio (Project, Document, Budget, Invoice,
TimeEntry) vivem em TENANT_APPS — isolamento real por schema Postgres.

### RBAC
Sem tabela de permissões — papéis fixos em `users.models.Role` (ADMIN,
MANAGER, ENGINEER, ARCHITECT, CLIENT). `is_management` e `is_client` são
properties do User. Cada app tem seu `permissions.py`; `projects/permissions.py`
expõe `can_view_project`/`can_edit_project`, reaproveitadas por
documents/budgets/invoices/timesheets (acesso herdado do projeto).

Regra geral de visibilidade por módulo:
- **Project**: management vê tudo; equipe interna só o que é membro; client só o vinculado.
- **Document**: igual a Project (leitura), mas client nunca edita/deleta.
- **Budget**: equipe interna edita em DRAFT; só o client aprova/rejeita; trava após decidido.
- **Invoice**: só gerado a partir de Budget APPROVED, só por management; client só lê.
- **TimeEntry**: cada um só lança/vê as próprias horas; management vê tudo; **client nunca vê** (dado de custo interno).

### Storage de documentos (DMS)
`django-storages` com S3Boto3Storage configurável via env
(`AWS_STORAGE_BUCKET_NAME` + `AWS_S3_ENDPOINT_URL` para MinIO local). Sem
essas envs, cai pra FileSystemStorage automaticamente (ver
`config/settings.py`). Versionamento: `Document` (lógico) + `DocumentVersion`
(arquivo real, imutável, numerado incrementalmente).

### Trilha de auditoria
App `audit` (TENANT_APPS — cada tenant só vê a própria trilha, isolamento
real por schema). Rastreia create/update/delete de Project, ProjectMember,
Document, DocumentVersion, Budget, BudgetItem, Invoice, TimeEntry via
sinais `post_save`/`post_delete` (conectados em `AuditConfig.ready()`, ver
`audit/signals.py`) — **não** rastreia `User`/`Client`/`Domain` (schema
público, semântica diferente) nem o próprio `AuditLogEntry` (evita loop).

Cada linha guarda um **snapshot completo dos campos no momento da ação**
(não um diff campo-a-campo) — mais simples de implementar, ainda cobre o
caso de uso principal ("o que era isso quando X aconteceu, e quem fez").
`FileField` (ex.: `DocumentVersion.file`) vira só o nome/caminho no
snapshot, nunca o conteúdo binário.

Saber "quem fez" exige um truque: sinais não recebem `request`, então
`audit/middleware.py:CurrentUserMiddleware` guarda a **requisição** (não
`request.user` já resolvido!) num `ContextVar` (`audit/context.py`) a
cada request. Isso é proposital — a autenticação JWT do DRF só resolve
`request.user` dentro de `APIView.dispatch()`, que roda depois que o
middleware do Django (inclusive este) já chamou `get_response(request)`;
guardando a resolução de `.user` pra quando os sinais realmente disparam
(durante a view, já depois do DRF autenticar) é o que faz `get_current_user()`
funcionar. Ação sem contexto de requisição (shell, migração, comando de
management) grava `user=None` — não quebra, só fica sem autor.

Consulta via `GET /api/audit-log/` (só leitura, ADMIN/MANAGER), com
filtros opcionais `?app_label=&model_name=&object_id=&action=`.

### Backup/restore por tenant
`python manage.py backup_tenant <schema_name> [--output arquivo.json]` e
`python manage.py restore_tenant <arquivo.json> [--yes]`
(`tenants/management/commands/`). Usa a serialização nativa do Django
(`django.core.serializers`), não `pg_dump` — mais portátil, dá pra
inspecionar o JSON, e lida naturalmente com a mistura de schema público
(Client/Domain/User) + schema do tenant (Project, Document, Budget,
Invoice, TimeEntry etc.) que um dump por schema do Postgres não separaria
do jeito certo sozinho.

O que **não** entra no backup: conteúdo binário de `DocumentVersion.file`
(responsabilidade do storage S3/MinIO, não deste comando) nem a trilha de
auditoria (`audit.AuditLogEntry`) — é log derivado, restaurar os dados de
negócio já gera novas entradas de auditoria naturalmente.

`restore_tenant` **espera que o tenant já exista** — não recria um schema
apagado do zero (isso envolveria disparar `auto_create_schema` e rodar
migrations de TENANT_APPS antes de inserir qualquer dado, um caminho mais
arriscado, não testado). Cobre o caso mais comum: recuperar um tenant
existente depois de uma exclusão acidental/bug/migração ruim — não perda
catastrófica do banco inteiro. A ordem dos objetos no JSON importa (seguem
dependência de FK: Client → Domain → User → Project → ... ); tanto backup
quanto restore respeitam essa ordem.

Verificado de ponta a ponta contra um tenant de dev real (não só nos
testes): backup → apagar um projeto pela API → restore → projeto
reaparece intacto.

### Onboarding de tenant
`POST /api/signup/` roda no **schema público** (`config/urls_public.py`,
não `config/urls.py`). Cria Client+Domain+primeiro admin numa operação só,
com rollback manual se algo falhar no meio (ver `tenants/views.py`).
`Client.auto_create_schema = True` roda as migrations do novo schema de
forma síncrona — se o número de TENANT_APPS crescer muito, considerar
mover isso pra uma task Celery.

## Pegadinhas de teste multi-tenant (já resolvidas, não redescobrir)

1. **Cascade delete cross-schema**: apagar um tenant que tem Users
   cadastrados falha com `relation does not exist` se feito direto do
   schema público — o collector do Django tenta checar reverse-FKs de
   User (ex. ProjectMember) que só existem no schema DO tenant. Solução:
   usar `erp_saas.testing.delete_tenant_safely(tenant)`, que apaga os
   Users de dentro do schema do tenant primeiro.

2. **TenantTestCase vs TransactionTestCase**: testes que criam/apagam
   tenants dentro do próprio método de teste (DDL real) precisam de
   `TransactionTestCase`, não `TestCase` — senão o Postgres reclama de
   "pending trigger events" ao tentar `DROP SCHEMA` dentro da transação
   atômica que o `TestCase` normal envolve cada teste. Isso vale mesmo
   pra um insert trivial numa tabela de TENANT_APPS com FK nullable (ex.:
   `audit.AuditLogEntry.user`) — não precisa ser uma FK "importante" pra
   disparar o problema, qualquer INSERT na(s) tabela(s) do schema que vai
   ser dropado dentro da mesma transação já é suficiente (ver
   `audit/tests/test_audit.py::AuditTrailTenantIsolationTests`, que
   esbarrou nisso e por isso é `TransactionTestCase`, diferente dos
   outros testes do mesmo arquivo).

3. **`TransactionTestCase` faz `flush()` entre testes**, o que apaga até
   os registros de tenant/domain público criados pelas migrations
   (`tenants/migrations/0002_create_public_tenant.py`). O middleware
   `PublicFallbackTenantMiddleware` recria isso automaticamente quando
   necessário — mas só funciona porque corrigimos um bug real nele (ver
   próximo item).

4. **Bug real corrigido**: `PublicFallbackTenantMiddleware.get_tenant()`
   chamava `self.get_tenant_model()` (método que não existe) em vez da
   função `get_tenant_model()` de `django_tenants.utils`. Só foi
   descoberto ao rodar testes com `TransactionTestCase` — nunca tinha
   sido exercitado antes.

5. `AUTH_PASSWORD_VALIDATORS` estava ausente do settings (ficava `[]`,
   Django não valida senha fraca por padrão). Já corrigido — os 4
   validadores padrão do Django estão ativos.

## Estrutura de apps (`erp_saas/apps/`)

| App | Papel | Schema |
|---|---|---|
| `tenants` | Client/Domain (django-tenants) + onboarding self-service | público |
| `users` | User custom, auth JWT, RBAC | público (shared) |
| `projects` | Project, ProjectMember | por tenant |
| `documents` | Document, DocumentVersion (S3/MinIO) | por tenant |
| `budgets` | Budget, BudgetItem, fluxo de aprovação | por tenant |
| `invoices` | Invoice, integração Stripe (opcional/best-effort), webhook | por tenant |
| `timesheets` | TimeEntry, resumo agregado | por tenant |
| `audit` | AuditLogEntry (trilha de create/update/delete) | por tenant |

Cada app de negócio segue o mesmo padrão de arquivos:
`models.py`, `permissions.py`, `serializers.py`, `views.py`, `urls.py`, `admin.py`.

## Pendente / próximos passos

- [x] **Frontend** — `frontend/` (React + Vite + TS): login JWT com refresh
      automático (`src/api/client.ts`), rota protegida
      (`src/routes/ProtectedRoute.tsx`), cadastro self-service de
      escritório (`/signup`, fala com o schema público). Resolução de
      tenant é dinâmica por subdomínio (`src/api/tenant.ts`), não uma
      `baseURL` fixa.
      Telas de módulo (todas em `src/pages/`, com sub-nav em
      `src/layout/ProjectSubNav.tsx`): Projetos (lista + CRUD +
      equipe/gerente/cliente), Documentos (upload multipart com
      versionamento), Orçamentos (itens + aprovar/rejeitar), Faturas
      (aninhada em orçamento aprovado, marcar paga/cancelar), Horas
      (lançamento + resumo agregado, bloqueada para CLIENT). Visibilidade
      de botões no frontend é só UX (aproximada por papel via
      `src/auth/roles.ts`) — a regra real de RBAC continua 100% no
      backend; o frontend não tenta replicar `can_edit_project` com
      precisão total (ex.: não checa membership individual antes de
      mostrar um botão de criar).
      `/profile` (`src/pages/ProfilePage.tsx`) — editar nome/e-mail
      (`PATCH /users/me/`) e trocar a própria senha
      (`POST /users/me/password/`); `AuthContext` expõe `refreshUser()`
      pra sincronizar o header depois de editar o perfil.
      `/register` (`src/pages/RegisterPage.tsx`) — auto-registro de um
      novo usuário (papel ENGINEER, definido pelo backend) num tenant já
      existente, via `POST /auth/register/`; como esse endpoint não
      devolve tokens, a página chama `login()` em seguida pra autenticar.
      `/admin/users` (`src/pages/AdminUsersPage.tsx`, só ADMIN/MANAGER,
      link "Usuários" no header) — lista usuários do tenant, muda papel
      e ativa/desativa via `PATCH /admin/users/:id/`, exclui via
      `DELETE`. **Não** oferece criação de usuário por essa tela de
      propósito: `UserAdminViewSet.perform_create` no backend cria com
      senha aleatória sem nenhum canal de entrega (ver
      `users/views.py`) — criar por aqui deixaria a conta inutilizável
      até existir um fluxo de convite/redefinição de senha. Uso de
      criação continua sendo `/register`/`/signup`. A tela também
      bloqueia um ADMIN/MANAGER de mudar o próprio papel ou se
      desativar/excluir (evita se autoexcluir do sistema sem querer).
      Design system em `src/index.css` (tokens `--bg`/`--text`/`--accent`/
      `--danger`/`--warning`/`--success`/`--info` etc., claro/escuro via
      `prefers-color-scheme`) + `src/lib/badge.ts` (mapeia status de
      Project/Budget/Invoice pra tom de badge — `badge-success`,
      `badge-warning` etc.; reaproveitar esse helper em vez de inventar
      cor nova ao adicionar um badge de status).
      Falta: tratamento de erros mais fino; fluxo de convite/redefinição
      de senha pra criação de usuário via admin (ver acima).
- [ ] MFA opcional para contas administrativas.
- [ ] Testes E2E com Robot Framework.
- [x] Backup/restore por tenant + trilha de auditoria (ver seções
      "Trilha de auditoria" e "Backup/restore por tenant" acima).
- [ ] Mover criação de schema (onboarding) pra task assíncrona se TENANT_APPS crescer.

## Convenções

- Comentários e mensagens de erro da API em português (é o idioma do time/cliente).
- Nomes de variáveis/código em inglês (padrão do restante do projeto Django).
- Toda permissão de objeto segue o padrão: management sempre tem acesso total;
  regras específicas de cada papel ficam no `permissions.py` do próprio app.
