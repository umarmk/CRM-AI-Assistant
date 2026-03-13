// Format opportunity amounts for the CRM-style UI cards.
export function formatCurrency(amount: number) {
  return new Intl.NumberFormat("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 0,
  }).format(amount);
}

// Format API timestamps and keep missing values explicit in the UI.
export function formatDate(value?: string | null) {
  if (!value) {
    return "Not recorded";
  }
  return new Intl.DateTimeFormat("en-US", {
    month: "short",
    day: "numeric",
    year: "numeric",
  }).format(new Date(value));
}

// Map workflow status values to the badge styles used across the app.
export function toneForStatus(status: string) {
  switch (status) {
    case "completed":
      return "bg-emerald-100 text-emerald-900";
    case "rejected":
      return "bg-rose-100 text-rose-900";
    case "awaiting_approval":
      return "bg-amber-100 text-amber-900";
    case "failed":
      return "bg-red-100 text-red-900";
    default:
      return "bg-stone-200 text-stone-800";
  }
}
