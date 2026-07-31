import { isAxiosError } from "axios";

export function extractApiError(error: unknown): string {
  if (!isAxiosError(error)) return "Erro inesperado. Tente novamente.";

  const data = error.response?.data as Record<string, unknown> | undefined;
  if (!data) return "Não foi possível conectar ao servidor.";
  if (typeof data.detail === "string") return data.detail;

  const firstFieldError = Object.values(data).find(
    (value): value is string[] => Array.isArray(value) && value.length > 0,
  );
  if (firstFieldError) return firstFieldError[0];

  return "Não foi possível concluir a operação.";
}
