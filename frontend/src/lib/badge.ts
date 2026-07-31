export type BadgeTone = "neutral" | "info" | "warning" | "success" | "danger";

const STATUS_TONES: Record<string, BadgeTone> = {
  PLANNING: "info",
  IN_PROGRESS: "warning",
  ON_HOLD: "neutral",
  COMPLETED: "success",
  DRAFT: "neutral",
  APPROVED: "success",
  REJECTED: "danger",
  PENDING: "warning",
  PAID: "success",
  OVERDUE: "danger",
  CANCELED: "neutral",
};

export function badgeToneFor(status: string): BadgeTone {
  return STATUS_TONES[status] ?? "neutral";
}
