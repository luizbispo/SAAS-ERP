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

## Testes

```bash
python -m pytest erp_saas/ -v
```

Suíte com 48 testes (users, projects, documents, budgets, invoices,
timesheets, tenants/onboarding). CI roda isso automaticamente em
`.github/workflows/tests.yml` a cada push/PR.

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
   atômica que o `TestCase` normal envolve cada teste.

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

Cada app de negócio segue o mesmo padrão de arquivos:
`models.py`, `permissions.py`, `serializers.py`, `views.py`, `urls.py`, `admin.py`.

## Pendente / próximos passos

- [ ] **Frontend** (React/Vue consumindo essa API) — próximo passo combinado com o usuário.
- [ ] MFA opcional para contas administrativas.
- [ ] Testes E2E com Robot Framework.
- [ ] Backup/restore por tenant + trilha de auditoria.
- [ ] Mover criação de schema (onboarding) pra task assíncrona se TENANT_APPS crescer.

## Convenções

- Comentários e mensagens de erro da API em português (é o idioma do time/cliente).
- Nomes de variáveis/código em inglês (padrão do restante do projeto Django).
- Toda permissão de objeto segue o padrão: management sempre tem acesso total;
  regras específicas de cada papel ficam no `permissions.py` do próprio app.
