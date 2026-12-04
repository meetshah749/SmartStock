import { AlertCircle, Loader2 } from "lucide-react";
export function DataState({
  title,
  description,
  loading = false,
  onRetry,
}: {
  title: string;
  description?: string;
  loading?: boolean;
  onRetry?: () => void;
}) {
  return (
    <div
      role={onRetry ? "alert" : "status"}
      className="flex flex-wrap items-center gap-3 rounded-md border border-border bg-surface-card p-4 text-sm"
    >
      {loading ? (
        <Loader2
          aria-hidden="true"
          className="h-4 w-4 shrink-0 animate-spin text-txt-muted"
        />
      ) : (
        <AlertCircle
          aria-hidden="true"
          className="h-4 w-4 shrink-0 text-txt-muted"
        />
      )}
      <div className="min-w-0 flex-1">
        <p className="font-medium">{title}</p>
        {description && (
          <p className="mt-1 text-xs text-txt-muted">{description}</p>
        )}
      </div>
      {onRetry && (
        <button
          onClick={onRetry}
          className="rounded-md border border-border px-3 py-2 text-xs font-medium hover:bg-surface-elevated"
        >
          Try again
        </button>
      )}
    </div>
  );
}
