export type Role = "ADMIN" | "MANAGER" | "ENGINEER" | "ARCHITECT" | "CLIENT";

export interface User {
  id: number;
  email: string;
  full_name: string;
  role: Role;
  is_active: boolean;
  created_at: string;
  updated_at: string;
}

export interface SignupPayload {
  company_name: string;
  subdomain: string;
  admin_full_name: string;
  admin_email: string;
  admin_password: string;
}

export type ProjectStatus = "PLANNING" | "IN_PROGRESS" | "ON_HOLD" | "COMPLETED";

export interface ProjectListItem {
  id: number;
  name: string;
  status: ProjectStatus;
  start_date: string | null;
  end_date: string | null;
  manager_email: string | null;
}

export interface ProjectMember {
  id: number;
  user: number;
  user_email: string;
  user_role: Role;
  added_at: string;
}

export interface Project {
  id: number;
  name: string;
  description: string;
  status: ProjectStatus;
  start_date: string | null;
  end_date: string | null;
  manager: number | null;
  manager_email: string | null;
  client: number | null;
  client_email: string | null;
  created_by: number | null;
  created_at: string;
  updated_at: string;
  members: ProjectMember[];
}

export type DocumentCategory =
  | "DRAWING"
  | "SPECIFICATION"
  | "CONTRACT"
  | "REPORT"
  | "OTHER";

export interface DocumentVersion {
  id: number;
  version: number;
  file_url: string | null;
  file_name: string;
  content_type: string;
  size: number;
  notes: string;
  uploaded_by: number | null;
  created_at: string;
}

export interface ProjectDocument {
  id: number;
  project: number;
  title: string;
  category: DocumentCategory;
  created_by: number | null;
  created_at: string;
  updated_at: string;
  latest_version: DocumentVersion | null;
  versions_count: number;
}

export type BudgetStatus = "DRAFT" | "APPROVED" | "REJECTED";

export interface BudgetItem {
  id: number;
  description: string;
  quantity: string;
  unit_price: string;
  subtotal: string;
}

export interface Budget {
  id: number;
  project: number;
  title: string;
  currency: string;
  total_amount: string;
  status: BudgetStatus;
  created_by: number | null;
  decided_by: number | null;
  decided_at: string | null;
  created_at: string;
  updated_at: string;
  items: BudgetItem[];
}

export type InvoiceStatus = "PENDING" | "PAID" | "OVERDUE" | "CANCELED";

export interface Invoice {
  id: number;
  budget: number;
  project_name: string;
  issue_date: string;
  due_date: string;
  amount: string;
  currency: string;
  status: InvoiceStatus;
  stripe_invoice_id: string;
  stripe_hosted_invoice_url: string;
  created_by: number | null;
  created_at: string;
  updated_at: string;
}

export interface TimeEntry {
  id: number;
  project: number;
  user: number;
  user_email: string;
  date: string;
  hours: string;
  description: string;
  created_at: string;
  updated_at: string;
}

export interface TimesheetSummaryRow {
  user_id: number;
  user__email: string;
  total_hours: string;
}
