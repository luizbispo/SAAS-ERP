# SaaS ERP para Escritórios de Engenharia e Arquitetura

Este repositório contém o esqueleto conceitual de um SaaS ERP focado em escritórios de engenharia/arquitetura. O objetivo é centralizar gestão de projetos, documentos, orçamento/faturamento e apontamento de horas em um único sistema multi-tenant, pronto para ser evoluído em um MVP com Django + DRF.

## Visão geral do produto
- **Multi-tenant**: isolamento lógico por empresa/cliente.
- **Projetos**: cadastro de projetos, fases e status.
- **DMS**: upload e versionamento de documentos técnicos.
- **Orçamento e faturamento**: orçamentos por projeto e emissão de faturas com Stripe (modo teste).
- **Timesheets**: apontamento de horas por projeto/usuário.
- **RBAC**: papéis como admin, gerente, engenheiro/arquitetor e cliente.

## Stack recomendada
- **Backend**: Django 5.x + Django REST Framework.
- **Multi-tenancy**: `django-tenants` (schema-per-tenant) ou coluna `tenant_id` compartilhada.
- **Banco**: PostgreSQL.
- **Armazenamento**: S3 ou compatível para arquivos grandes.
- **Jobs**: Celery + Redis para tarefas assíncronas (thumbnails, exports, integrações CAD/BIM).
- **Billing**: Stripe Billing em modo teste (webhooks para sincronizar status de faturas).
- **Infra**: Docker/Compose para dev; CI/CD em GitHub Actions ou similar.

## Estrutura de pastas sugerida
```
erp_saas/
├── apps/
│   ├── tenants/       # Tenant e configuração multi-tenant
│   ├── users/         # Autenticação e gestão de usuários
│   ├── projects/      # Gestão de projetos
│   ├── documents/     # Documentos e versionamento
│   ├── budgets/       # Orçamentos
│   ├── invoices/      # Faturamento
│   └── timesheets/    # Apontamento de horas
├── config/            # Configurações Django
├── docker-compose.yml
├── Dockerfile
└── requirements.txt
```

Este repositório já inclui o esqueleto inicial com os diretórios listados acima, arquivos básicos de configuração do Django +
DRF e o setup de Celery. Use-o como ponto de partida para evoluir o MVP.

## Variáveis de ambiente (`.env`)
Copie `.env.example` para `.env` e ajuste as credenciais/conexões conforme seu ambiente local ou de cloud.

```env
DJANGO_SECRET_KEY=chave-secreta
DJANGO_DEBUG=True
DATABASE_URL=postgres://postgres:postgres@db:5432/erp_saas
STRIPE_API_KEY=sk_test_sua_chave_aqui
ALLOWED_HOSTS=localhost,127.0.0.1
PUBLIC_TENANT_NAME=Public
PUBLIC_TENANT_DOMAINS=localhost,localhost:8000,127.0.0.1,127.0.0.1:8000
```

## Comandos iniciais
1. **Subir containers**
   ```bash
   docker-compose up --build
   ```
   O compose já inclui containers para Postgres, Redis, o servidor web (Gunicorn) e um worker Celery. O entrypoint troca para `/SAAS-ERP/erp_saas`, aguarda o banco ficar disponível e dispara `migrate_schemas --shared` automaticamente, reduzindo erros 500 por falta de migração. Caso o banco demore mais de 60s para responder, ajuste `WAIT_FOR_DB_TIMEOUT` no `.env` (use `0` para aguardar indefinidamente). Se quiser usar um `.env` local diferente do `.env.example`, defina `ENV_FILE=.env` (ou outro caminho) ao chamar o Compose: `ENV_FILE=.env docker-compose up --build`.
2. **Rodar migrações (multi-tenant)**
   Normalmente já são aplicadas pelo entrypoint. Para reexecutar manualmente (ex.: após alterar modelos):
   ```bash
   docker-compose exec web python manage.py migrate_schemas --shared
   ```
   As migrações criam automaticamente um tenant público (`schema_name="public"`) com domínios `localhost`, `localhost:8000`,
   `127.0.0.1` e `127.0.0.1:8000`, o que permite acessar API/admin sem cadastrar tenant manualmente. Caso esses domínios não
   existam (banco antigo), o middleware passa a criar o tenant/domínio público na primeira requisição e faz fallback para ele
   em hosts desconhecidos para evitar erro 500.
3. **Criar superusuário**
   ```bash
   docker-compose exec web python manage.py createsuperuser
   ```
4. **Acessar**
   - API: http://localhost:8000/api/
   - Admin: http://localhost:8000/admin/

## Onboarding self-service de tenant
Um novo escritório se cadastra sozinho, sem intervenção manual:

```bash
curl -X POST http://localhost:8000/api/signup/ \
  -H "Content-Type: application/json" \
  -H "Host: localhost" \
  -d '{
    "company_name": "Acme Engenharia",
    "subdomain": "acme",
    "admin_full_name": "Fundador",
    "admin_email": "fundador@acme.com",
    "admin_password": "SenhaForte123!"
  }'
```

Isso cria o schema do tenant, o registro de domínio (`acme.<TENANT_BASE_DOMAIN>`),
o primeiro usuário ADMIN, e já devolve tokens JWT (`access`/`refresh`) prontos
para uso — o próprio admin cadastrado já pode criar projetos imediatamente,
sem precisar logar separadamente depois. Roda no domínio público (não em um
subdomínio de tenant), com período de trial configurável (`TENANT_TRIAL_DAYS`).

## Stripe em modo teste
- Cadastre produtos/planos no dashboard Stripe.
- Configure webhooks (ex.: `http://localhost:8000/api/stripe/webhook/`).
- Use cartões de teste da Stripe (ex.: `4242 4242 4242 4242`).

## Testes automatizados
Suíte pytest cobrindo autenticação/RBAC, isolamento multi-tenant, versionamento
de documentos, fluxo orçamento→fatura e apontamento de horas.

```bash
pip install -r requirements-dev.txt
export DJANGO_SECRET_KEY=test-secret-key
export DATABASE_URL=postgres://postgres:postgres@localhost:5432/erp_saas
python -m pytest erp_saas/ -v
```

Roda automaticamente no CI (GitHub Actions, `.github/workflows/tests.yml`) a
cada push/PR na branch `main`.

## Próximos passos recomendados
- Implementar MFA opcional para contas administrativas.
- Adicionar Robot Framework para testes E2E dos fluxos principais (onboarding, criação de projeto, upload de documento, emissão de fatura).
- Planejar política de backup/restore por tenant e trilha de auditoria.

## Referências úteis
- [Django Tenants](https://django-tenants.readthedocs.io/)
- [Stripe Billing](https://docs.stripe.com/billing)
- [Robot Framework](https://robotframework.org/)
- [AWS SaaS Lens](https://docs.aws.amazon.com/wellarchitected/latest/saas-lens/)
