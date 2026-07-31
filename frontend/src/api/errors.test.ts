import { AxiosError, AxiosHeaders } from "axios";
import { describe, expect, it } from "vitest";
import { extractApiError } from "./errors";

function makeAxiosError(data: unknown, status = 400): AxiosError {
  return new AxiosError("Request failed", String(status), undefined, undefined, {
    data,
    status,
    statusText: "Bad Request",
    headers: {},
    config: { headers: new AxiosHeaders() },
  });
}

describe("extractApiError", () => {
  it("returns a generic message for non-axios errors", () => {
    expect(extractApiError(new Error("boom"))).toBe("Erro inesperado. Tente novamente.");
  });

  it("returns a connection message when there is no response", () => {
    const error = new AxiosError("Network Error");
    expect(extractApiError(error)).toBe("Não foi possível conectar ao servidor.");
  });

  it("prefers a top-level 'detail' string", () => {
    const error = makeAxiosError({ detail: "Este orçamento já foi decidido." });
    expect(extractApiError(error)).toBe("Este orçamento já foi decidido.");
  });

  it("falls back to the first field error array", () => {
    const error = makeAxiosError({ subdomain: ["Este subdomínio já está em uso."] });
    expect(extractApiError(error)).toBe("Este subdomínio já está em uso.");
  });

  it("falls back to a generic message when the shape is unrecognized", () => {
    const error = makeAxiosError({ unexpected: "shape" });
    expect(extractApiError(error)).toBe("Não foi possível concluir a operação.");
  });
});
