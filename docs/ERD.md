# Modelo ER mínimo para SaaS ERP (Engenharia/Arquitetura)

Este diagrama textual resume as entidades centrais para um MVP multi-tenant com Django + DRF.

## Entidades
- **Tenant**: representa a empresa/cliente.
- **User**: usuário associado a um tenant, com papéis (ADMIN, MANAGER, ENGINEER, ARCHITECT, CLIENT).
- **Project**: projeto vinculado a um tenant.
- **Document**: arquivo/versionamento atrelado a um projeto.
- **Budget**: orçamento por projeto.
- **Invoice**: fatura derivada de um orçamento (integra Stripe via `stripe_invoice_id`).
- **TimeEntry**: apontamento de horas por usuário/projeto.

## Atributos essenciais
```
[Tenant]
- id (PK)
- name
- subdomain
- created_at
- updated_at

[User]
- id (PK)
- tenant_id (FK → Tenant)
- email (unique within tenant)
- password_hash
- full_name
- role (enum: ADMIN, MANAGER, ENGINEER, ARCHITECT, CLIENT)
- is_active (bool)
- created_at
- updated_at

[Project]
- id (PK)
- tenant_id (FK → Tenant)
- name
- description
- start_date
- end_date
- status (enum: PLANNING, IN_PROGRESS, COMPLETED, ON_HOLD)
- created_at
- updated_at

[Document]
- id (PK)
- tenant_id (FK → Tenant)
- project_id (FK → Project)
- file_path (S3 key)
- file_name
- version (int)
- uploaded_by (FK → User)
- created_at

[Budget]
- id (PK)
- tenant_id (FK → Tenant)
- project_id (FK → Project)
- total_amount
- currency
- status (enum: DRAFT, APPROVED, REJECTED)
- created_at
- updated_at

[Invoice]
- id (PK)
- tenant_id (FK → Tenant)
- budget_id (FK → Budget)
- issue_date
- due_date
- amount
- currency
- status (enum: PENDING, PAID, OVERDUE, CANCELED)
- stripe_invoice_id
- created_at
- updated_at

[TimeEntry]
- id (PK)
- tenant_id (FK → Tenant)
- project_id (FK → Project)
- user_id (FK → User)
- date
- hours
- description
- created_at
```

## Notas de implementação
- Para **multi-tenancy**, começar com coluna `tenant_id` e filtros globais; se precisar de isolamento mais forte, migrar para `schema-per-tenant` com `django-tenants`.
- Adicionar **AuditLog** é recomendado para rastrear alterações críticas.
- Para arquivos grandes (DWG/RVT/IFC), usar storage S3 com processamento assíncrono para pré-visualizações.
