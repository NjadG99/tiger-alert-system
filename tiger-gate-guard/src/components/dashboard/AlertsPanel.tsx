import { useState } from "react";
import { ALERTS, severityToken, type Severity } from "@/lib/demo-data";

const FILTERS: Array<{ key: "all" | Severity; label: string }> = [
  { key: "all", label: "All" },
  { key: "critical", label: "Critical" },
  { key: "warning", label: "Warning" },
  { key: "info", label: "Info" },
];

export function AlertsPanel() {
  const [filter, setFilter] = useState<"all" | Severity>("all");
  const [acked, setAcked] = useState<string[]>([]);
  const [toRangers, setToRangers] = useState(true);
  const [toVillages, setToVillages] = useState(true);

  const list = ALERTS.filter((a) => filter === "all" || a.severity === filter);

  return (
    <section>
      <header className="mb-5 flex flex-wrap items-end justify-between gap-4">
        <div>
          <h2 className="font-[Fraunces] text-2xl text-foreground">Notification alerts</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Tiger detections dispatched to patrol units and at-risk settlements.
          </p>
        </div>
        <div className="flex gap-1 rounded-lg border border-border bg-card p-1">
          {FILTERS.map((f) => (
            <button
              key={f.key}
              type="button"
              onClick={() => setFilter(f.key)}
              className={`rounded-md px-3 py-1.5 text-xs font-medium transition-colors ${
                filter === f.key
                  ? "bg-primary text-primary-foreground"
                  : "text-muted-foreground hover:text-foreground"
              }`}
            >
              {f.label}
            </button>
          ))}
        </div>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
        <ul className="space-y-3">
          {list.map((a) => {
            const isAcked = acked.includes(a.id);
            return (
              <li
                key={a.id}
                className="rounded-xl border border-border bg-card p-5 shadow-sm"
              >
                <div className="flex flex-wrap items-center gap-3">
                  <span
                    className={`rounded-full border px-2.5 py-1 text-[11px] font-medium uppercase tracking-wider ${severityToken(a.severity)}`}
                  >
                    {a.severity}
                  </span>
                  <p className="font-[Fraunces] text-base text-foreground">{a.tiger}</p>
                  <span className="ml-auto text-xs text-muted-foreground">{a.minutesAgo} min ago</span>
                </div>
                <p className="mt-3 text-sm leading-relaxed text-foreground">{a.message}</p>
                <div className="mt-4 flex flex-wrap items-center gap-3 text-xs text-muted-foreground">
                  <span className="font-mono">{a.camera}</span>
                  <span>·</span>
                  <span>{a.zone}</span>
                  <button
                    type="button"
                    disabled={isAcked}
                    onClick={() => setAcked((p) => [...p, a.id])}
                    className={`ml-auto rounded-lg px-3 py-1.5 text-xs font-medium transition-all ${
                      isAcked
                        ? "border border-border bg-muted text-muted-foreground"
                        : "bg-primary text-primary-foreground hover:brightness-110 active:scale-[0.99]"
                    }`}
                  >
                    {isAcked ? "Acknowledged" : "Acknowledge"}
                  </button>
                </div>
              </li>
            );
          })}
          {list.length === 0 && (
            <li className="rounded-xl border border-border bg-card p-6 text-sm text-muted-foreground">
              No alerts at this severity.
            </li>
          )}
        </ul>

        <aside className="rounded-xl border border-border bg-card p-5">
          <h3 className="font-[Fraunces] text-lg text-foreground">Dispatch channels</h3>
          <p className="mt-1.5 text-sm text-muted-foreground">
            Who receives a critical detection.
          </p>
          <div className="mt-5 space-y-4">
            <label className="flex cursor-pointer items-start gap-3">
              <input
                type="checkbox"
                checked={toRangers}
                onChange={(e) => setToRangers(e.target.checked)}
                className="mt-0.5 h-4 w-4 rounded border-input accent-[oklch(0.36_0.05_152)]"
              />
              <span>
                <span className="block text-sm text-foreground">Patrol rangers</span>
                <span className="block text-xs text-muted-foreground">
                  Radio + handheld push to the nearest beat unit.
                </span>
              </span>
            </label>
            <label className="flex cursor-pointer items-start gap-3">
              <input
                type="checkbox"
                checked={toVillages}
                onChange={(e) => setToVillages(e.target.checked)}
                className="mt-0.5 h-4 w-4 rounded border-input accent-[oklch(0.36_0.05_152)]"
              />
              <span>
                <span className="block text-sm text-foreground">Settlement sirens & SMS</span>
                <span className="block text-xs text-muted-foreground">
                  Buffer-zone villages within 2 km of the sighting.
                </span>
              </span>
            </label>
          </div>
          <div className="mt-6 rounded-lg border border-accent/40 bg-accent/15 p-4">
            <p className="text-xs leading-relaxed text-accent-foreground">
              Current policy dispatches to{" "}
              {[toRangers && "rangers", toVillages && "settlements"].filter(Boolean).join(" and ") ||
                "no channel"}{" "}
              within 9 seconds of a confirmed detection.
            </p>
          </div>
        </aside>
      </div>
    </section>
  );
}
