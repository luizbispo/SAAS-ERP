import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { TimesheetsPage } from "./TimesheetsPage";
import { useAuth } from "../auth/AuthContext";
import { apiClient } from "../api/client";
import type { TimeEntry, TimesheetSummaryRow, User } from "../types";

vi.mock("../auth/AuthContext", () => ({
  useAuth: vi.fn(),
}));

vi.mock("../api/client", () => ({
  apiClient: { get: vi.fn(), post: vi.fn(), delete: vi.fn() },
}));

function mockUser(role: User["role"]) {
  vi.mocked(useAuth).mockReturnValue({
    user: {
      id: 1,
      email: "user@acme.com",
      full_name: "Test User",
      role,
      is_active: true,
      created_at: "",
      updated_at: "",
    },
    loading: false,
    login: vi.fn(),
    signup: vi.fn(),
    logout: vi.fn(),
    refreshUser: vi.fn(),
  });
}

const sampleEntry: TimeEntry = {
  id: 1,
  project: 1,
  user: 1,
  user_email: "user@acme.com",
  date: "2026-07-31",
  hours: "4.50",
  description: "Levantamento em campo",
  created_at: "",
  updated_at: "",
};

const sampleSummary: TimesheetSummaryRow[] = [
  { user_id: 1, user__email: "user@acme.com", total_hours: "4.50" },
];

function mockApiGet(
  overrides: Partial<{ entries: TimeEntry[]; summary: TimesheetSummaryRow[] }> = {},
) {
  const entries = overrides.entries ?? [sampleEntry];
  const summary = overrides.summary ?? sampleSummary;
  vi.mocked(apiClient.get).mockImplementation((url: string) => {
    if (url === "/projects/1/timesheets/") return Promise.resolve({ data: entries });
    if (url === "/projects/1/timesheets/summary/") return Promise.resolve({ data: summary });
    if (url === "/admin/users/") return Promise.resolve({ data: [] });
    return Promise.reject(new Error(`unexpected GET ${url}`));
  });
}

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/projects/1/timesheets"]}>
      <Routes>
        <Route path="/projects/:projectId/timesheets" element={<TimesheetsPage />} />
        <Route path="/projects/:projectId" element={<p>project overview page</p>} />
      </Routes>
    </MemoryRouter>,
  );
}

describe("TimesheetsPage", () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockReset();
    vi.mocked(apiClient.post).mockReset();
    vi.mocked(apiClient.delete).mockReset();
  });

  it("redirects CLIENT to the project overview instead of rendering", async () => {
    mockUser("CLIENT");
    mockApiGet();

    renderPage();

    expect(await screen.findByText("project overview page")).toBeInTheDocument();
    expect(apiClient.get).not.toHaveBeenCalledWith("/projects/1/timesheets/");
  });

  it("lists entries and the aggregated summary", async () => {
    mockUser("ENGINEER");
    mockApiGet();

    renderPage();

    expect(await screen.findByText(/2026-07-31/)).toBeInTheDocument();
    expect(screen.getByText(/4\.50h/)).toBeInTheDocument();
    expect(screen.getByText(/Levantamento em campo/)).toBeInTheDocument();
    // Summary table also shows the same email/hours.
    expect(screen.getAllByText("4.50").length).toBeGreaterThan(0);
  });

  it("does not show a user picker for non-management", async () => {
    mockUser("ENGINEER");
    mockApiGet();

    renderPage();
    await screen.findByText(/2026-07-31/);
    expect(screen.queryByRole("combobox")).not.toBeInTheDocument();
  });

  it("logs an entry for self with a fractional hour value (regression: step mismatch)", async () => {
    mockUser("ENGINEER");
    mockApiGet({ entries: [], summary: [] });
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderPage();
    await screen.findAllByText("Nenhum apontamento ainda.");

    const dateInput = document.querySelector('input[type="date"]') as HTMLInputElement;
    await user.type(dateInput, "2026-07-31");
    await user.type(screen.getByPlaceholderText("Horas"), "4.5");
    await user.type(screen.getByPlaceholderText("Descrição (opcional)"), "Trabalho de campo");
    await user.click(screen.getByRole("button", { name: "Lançar horas" }));

    expect(apiClient.post).toHaveBeenCalledWith("/projects/1/timesheets/", {
      date: "2026-07-31",
      hours: "4.5",
      description: "Trabalho de campo",
    });
  });

  it("lets management log an entry on behalf of another user", async () => {
    mockUser("ADMIN");
    vi.mocked(apiClient.get).mockImplementation((url: string) => {
      if (url === "/projects/1/timesheets/") return Promise.resolve({ data: [] });
      if (url === "/projects/1/timesheets/summary/") return Promise.resolve({ data: [] });
      if (url === "/admin/users/") {
        return Promise.resolve({
          data: [
            {
              id: 1,
              email: "user@acme.com",
              full_name: "Test User",
              role: "ADMIN",
              is_active: true,
              created_at: "",
              updated_at: "",
            },
            {
              id: 2,
              email: "eng@acme.com",
              full_name: "Engenheira",
              role: "ENGINEER",
              is_active: true,
              created_at: "",
              updated_at: "",
            },
          ],
        });
      }
      return Promise.reject(new Error(`unexpected GET ${url}`));
    });
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderPage();
    await screen.findAllByText("Nenhum apontamento ainda.");

    const dateInput = document.querySelector('input[type="date"]') as HTMLInputElement;
    await user.type(dateInput, "2026-07-31");
    await user.type(screen.getByPlaceholderText("Horas"), "2");
    await user.selectOptions(await screen.findByRole("combobox"), "2");
    await user.click(screen.getByRole("button", { name: "Lançar horas" }));

    expect(apiClient.post).toHaveBeenCalledWith("/projects/1/timesheets/", {
      date: "2026-07-31",
      hours: "2",
      description: "",
      user: 2,
    });
  });

  it("deletes an entry", async () => {
    mockUser("ENGINEER");
    mockApiGet();
    vi.mocked(apiClient.delete).mockResolvedValueOnce({ data: undefined });

    const user = userEvent.setup();
    renderPage();
    await screen.findByText(/2026-07-31/);
    await user.click(screen.getByRole("button", { name: "Excluir" }));

    expect(apiClient.delete).toHaveBeenCalledWith("/projects/1/timesheets/1/");
  });
});
