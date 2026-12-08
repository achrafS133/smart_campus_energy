import { useState } from "react";
import { FileDown, Loader2 } from "lucide-react";

/**
 * Triggers POST /api/audit/generate and downloads the executive PDF.
 */
export function AuditReportButton() {
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const generate = async () => {
    setBusy(true);
    setError(null);
    try {
      const res = await fetch("/api/audit/generate", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ push_notion: true }),
      });
      if (!res.ok) {
        const text = await res.text();
        throw new Error(text || `HTTP ${res.status}`);
      }
      const blob = await res.blob();
      const url = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = url;
      a.download = "omega_executive_audit.pdf";
      a.click();
      URL.revokeObjectURL(url);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Audit failed");
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex items-center gap-2">
      <button
        type="button"
        onClick={() => void generate()}
        disabled={busy}
        className="hud-btn-scifi-gold disabled:opacity-50"
      >
        {busy ? <Loader2 className="h-3 w-3 animate-spin" /> : <FileDown className="h-3 w-3" />}
        {busy ? "Generating…" : "Generate Executive Audit"}
      </button>
      {error && <span className="hud-led-error max-w-[180px] truncate text-[9px]">{error}</span>}
    </div>
  );
}
