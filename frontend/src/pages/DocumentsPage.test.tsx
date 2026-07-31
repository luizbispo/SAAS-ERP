import { fireEvent, render, screen, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter, Route, Routes } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { DocumentsPage } from "./DocumentsPage";
import { useAuth } from "../auth/AuthContext";
import { apiClient } from "../api/client";
import type { User } from "../types";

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

function renderPage() {
  return render(
    <MemoryRouter initialEntries={["/projects/1/documents"]}>
      <Routes>
        <Route path="/projects/:projectId/documents" element={<DocumentsPage />} />
      </Routes>
    </MemoryRouter>,
  );
}

const sampleDoc = {
  id: 5,
  project: 1,
  title: "Planta baixa",
  category: "DRAWING" as const,
  created_by: 1,
  created_at: "",
  updated_at: "",
  latest_version: {
    id: 9,
    version: 1,
    file_url: "http://acme.localhost:8000/media/planta.txt",
    file_name: "planta.txt",
    content_type: "text/plain",
    size: 42,
    notes: "",
    uploaded_by: 1,
    created_at: "",
  },
  versions_count: 1,
};

describe("DocumentsPage", () => {
  beforeEach(() => {
    vi.mocked(apiClient.get).mockReset();
    vi.mocked(apiClient.post).mockReset();
    vi.mocked(apiClient.delete).mockReset();
  });

  it("lists documents with their latest version", async () => {
    mockUser("ENGINEER");
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [sampleDoc] });

    renderPage();

    expect(await screen.findByText("Planta baixa")).toBeInTheDocument();
    expect(screen.getByText("DRAWING")).toBeInTheDocument();
    expect(screen.getByText("planta.txt")).toBeInTheDocument();
  });

  it("shows an empty state with no documents", async () => {
    mockUser("ENGINEER");
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [] });

    renderPage();
    expect(await screen.findByText("Nenhum documento encontrado.")).toBeInTheDocument();
  });

  it("creates a document and refreshes the list", async () => {
    mockUser("ENGINEER");
    vi.mocked(apiClient.get)
      .mockResolvedValueOnce({ data: [] })
      .mockResolvedValueOnce({ data: [sampleDoc] });
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: "Novo documento" }));
    await user.type(screen.getByLabelText("Título"), "Planta baixa");
    await user.click(screen.getByRole("button", { name: "Criar documento" }));

    expect(apiClient.post).toHaveBeenCalledWith("/projects/1/documents/", {
      title: "Planta baixa",
      category: "OTHER",
    });
    expect(await screen.findByText("planta.txt")).toBeInTheDocument();
  });

  it("hides the delete action for non-management roles", async () => {
    mockUser("ENGINEER");
    vi.mocked(apiClient.get).mockResolvedValueOnce({ data: [sampleDoc] });

    renderPage();
    await screen.findByText("Planta baixa");
    expect(screen.queryByRole("button", { name: "Excluir" })).not.toBeInTheDocument();
  });

  it("lets management delete a document", async () => {
    mockUser("ADMIN");
    vi.mocked(apiClient.get)
      .mockResolvedValueOnce({ data: [sampleDoc] })
      .mockResolvedValueOnce({ data: [] });
    vi.mocked(apiClient.delete).mockResolvedValueOnce({ data: undefined });

    const user = userEvent.setup();
    renderPage();
    await screen.findByText("Planta baixa");
    await user.click(screen.getByRole("button", { name: "Excluir" }));

    expect(apiClient.delete).toHaveBeenCalledWith("/projects/1/documents/5/");
    expect(await screen.findByText("Nenhum documento encontrado.")).toBeInTheDocument();
  });

  it("expands a document to show versions and uploads a new one", async () => {
    mockUser("ENGINEER");
    vi.mocked(apiClient.get)
      .mockResolvedValueOnce({ data: [sampleDoc] }) // document list (initial)
      .mockResolvedValueOnce({ data: [sampleDoc.latest_version] }) // versions on expand
      .mockResolvedValueOnce({ data: [sampleDoc.latest_version] }) // versions reload after upload
      .mockResolvedValueOnce({ data: [sampleDoc] }); // document list reload (onUploaded)
    vi.mocked(apiClient.post).mockResolvedValueOnce({ data: {} });

    const user = userEvent.setup();
    renderPage();

    await user.click(await screen.findByRole("button", { name: "Ver versões" }));
    const nestedBlock = document.querySelector(".nested-block") as HTMLElement;
    expect(await within(nestedBlock).findByText(/v1 —/)).toBeInTheDocument();

    const file = new File(["conteudo"], "revisao.txt", { type: "text/plain" });
    const fileInput = document.querySelector('input[type="file"]') as HTMLInputElement;
    await user.upload(fileInput, file);
    // NOTE: user.click() on this submit button doesn't reliably trigger the
    // form's onSubmit in jsdom once a file input has a value — fireEvent
    // works, so use it directly rather than chase the user-event quirk.
    fireEvent.submit(fileInput.closest("form")!);

    expect(apiClient.post).toHaveBeenCalledWith(
      "/documents/5/versions/",
      expect.any(FormData),
    );
  });
});
