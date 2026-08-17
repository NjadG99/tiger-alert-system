import { useState } from "react";
import { HOTSPOTS } from "@/lib/demo-data";

export function ReserveMap() {
  const [active, setActive] = useState<string | null>(HOTSPOTS[0]?.id ?? null);
  const selected = HOTSPOTS.find((h) => h.id === active) ?? null;

  return (
    <section>
      <header className="mb-5">
        <h2 className="font-[Fraunces] text-2xl text-foreground">Reserve map</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Sighting density across core zones and the buffer perimeter.
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1.6fr_1fr]">
        <div className="overflow-hidden rounded-xl border border-border bg-card shadow-sm">
          <svg viewBox="0 0 100 78" className="block w-full" role="img" aria-label="Reserve hotspot map">
            {/* terrain */}
            <rect width="100" height="78" fill="var(--secondary)" />
            <path d="M0 52 Q22 40 44 48 T100 42 L100 78 L0 78 Z" fill="var(--muted)" opacity="0.8" />
            <path d="M0 62 Q30 54 58 60 T100 56 L100 78 L0 78 Z" fill="var(--secondary)" opacity="0.9" />
            {/* river */}
            <path
              d="M8 4 C 22 20, 12 34, 30 44 S 58 52, 70 70"
              fill="none"
              stroke="oklch(0.72 0.07 220)"
              strokeWidth="1.4"
              opacity="0.7"
            />
            {/* core boundary */}
            <path
              d="M14 10 L70 8 L88 34 L74 66 L26 68 L8 38 Z"
              fill="none"
              stroke="var(--primary)"
              strokeWidth="0.7"
              strokeDasharray="2 1.6"
              opacity="0.7"
            />
            <text x="16" y="15" fontSize="2.6" fill="var(--muted-foreground)">
              CORE ZONE
            </text>
            <text x="80" y="74" fontSize="2.6" fill="var(--muted-foreground)" textAnchor="end">
              BUFFER
            </text>

            {HOTSPOTS.map((h) => (
              <g
                key={h.id}
                onClick={() => setActive(h.id)}
                className="cursor-pointer"
                aria-label={h.name}
              >
                <circle
                  cx={h.x}
                  cy={h.y * 0.78}
                  r={3 + h.intensity * 7}
                  fill="var(--destructive)"
                  opacity={0.14 + h.intensity * 0.18}
                />
                <circle
                  cx={h.x}
                  cy={h.y * 0.78}
                  r={1.4 + h.intensity * 2.2}
                  fill="var(--destructive)"
                  opacity={0.85}
                />
                {active === h.id && (
                  <circle
                    cx={h.x}
                    cy={h.y * 0.78}
                    r={3 + h.intensity * 7}
                    fill="none"
                    stroke="var(--foreground)"
                    strokeWidth="0.4"
                  />
                )}
              </g>
            ))}
          </svg>

          <div className="flex flex-wrap items-center gap-4 border-t border-border px-4 py-3 text-[11px] text-muted-foreground">
            <span className="inline-flex items-center gap-1.5">
              <span className="h-2.5 w-2.5 rounded-full bg-destructive" /> Tiger hotspot
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-0.5 w-4 bg-[oklch(0.72_0.07_220)]" /> Banjar river
            </span>
            <span className="inline-flex items-center gap-1.5">
              <span className="h-0.5 w-4 border-t border-dashed border-primary" /> Core boundary
            </span>
          </div>
        </div>

        <div>
          <ul className="space-y-3">
            {HOTSPOTS.map((h) => (
              <li key={h.id}>
                <button
                  type="button"
                  onClick={() => setActive(h.id)}
                  className={`w-full rounded-xl border p-4 text-left transition-colors ${
                    active === h.id
                      ? "border-primary bg-secondary/70"
                      : "border-border bg-card hover:bg-secondary/40"
                  }`}
                >
                  <div className="flex items-center justify-between gap-3">
                    <p className="text-sm font-medium text-foreground">{h.name}</p>
                    <span className="font-mono text-xs text-muted-foreground">{h.sightings} sightings</span>
                  </div>
                  <div className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-muted">
                    <div
                      className="h-full rounded-full bg-destructive/70"
                      style={{ width: `${h.intensity * 100}%` }}
                    />
                  </div>
                </button>
              </li>
            ))}
          </ul>

          {selected && (
            <div className="mt-5 rounded-xl border border-border bg-card p-5">
              <h3 className="font-[Fraunces] text-lg text-foreground">{selected.name}</h3>
              <p className="mt-1.5 text-sm text-muted-foreground">
                Dominant individual: {selected.tiger}
              </p>
              <p className="mt-1 text-sm text-muted-foreground">
                Activity index {(selected.intensity * 100).toFixed(0)} / 100 over the last 30 days.
              </p>
            </div>
          )}
        </div>
      </div>
    </section>
  );
}
