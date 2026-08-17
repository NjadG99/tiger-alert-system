import { useState } from "react";
import { TIGERS } from "@/lib/demo-data";
import tigerHero from "@/assets/tiger-hero.jpg";

export function TigerReId() {
  const [selected, setSelected] = useState(TIGERS[0]!.id);
  const [running, setRunning] = useState(false);
  const match = TIGERS.find((t) => t.id === selected)!;

  return (
    <section>
      <header className="mb-5">
        <h2 className="font-[Fraunces] text-2xl text-foreground">Tiger re-identification</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Stripe-pattern matching against the reserve registry.
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1fr_1.1fr]">
        <div className="overflow-hidden rounded-xl border border-border bg-card shadow-sm">
          <div className="relative aspect-[4/3]">
            <img src={tigerHero} alt="Query frame under analysis" className="h-full w-full object-cover" />
            <div className="pointer-events-none absolute inset-0">
              <div className="absolute left-[20%] top-[22%] h-[54%] w-[56%] rounded border-2 border-accent">
                <span className="absolute -top-6 left-0 rounded bg-accent px-1.5 py-0.5 text-[10px] font-medium text-accent-foreground">
                  Flank ROI
                </span>
              </div>
              {running && (
                <div className="absolute inset-x-0 top-0 h-1 animate-[pulse_1.2s_ease-in-out_infinite] bg-accent/80" />
              )}
            </div>
          </div>
          <div className="flex items-center justify-between px-4 py-3">
            <p className="text-sm text-muted-foreground">Query frame · CT-041 · today 14:02</p>
            <button
              type="button"
              onClick={() => {
                setRunning(true);
                setTimeout(() => setRunning(false), 1400);
              }}
              className="rounded-lg bg-primary px-3 py-1.5 text-xs font-medium text-primary-foreground transition-all hover:brightness-110 active:scale-[0.99]"
            >
              {running ? "Matching…" : "Run re-ID"}
            </button>
          </div>
        </div>

        <div>
          <p className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
            Candidate matches
          </p>
          <ul className="mt-3 space-y-3">
            {TIGERS.map((t) => {
              const active = t.id === selected;
              return (
                <li key={t.id}>
                  <button
                    type="button"
                    onClick={() => setSelected(t.id)}
                    className={`w-full rounded-xl border p-4 text-left transition-colors ${
                      active
                        ? "border-primary bg-secondary/70"
                        : "border-border bg-card hover:bg-secondary/40"
                    }`}
                  >
                    <div className="flex items-center justify-between gap-3">
                      <p className="font-[Fraunces] text-base text-foreground">
                        {t.id} · {t.name}
                      </p>
                      <span className="font-mono text-sm text-foreground">
                        {(t.confidence * 100).toFixed(1)}%
                      </span>
                    </div>
                    <div className="mt-2.5 h-1.5 overflow-hidden rounded-full bg-muted">
                      <div
                        className="h-full rounded-full bg-accent"
                        style={{ width: `${t.confidence * 100}%` }}
                      />
                    </div>
                    <p className="mt-2 text-xs text-muted-foreground">
                      {t.sex} · {t.age} · {t.lastSeen}
                    </p>
                  </button>
                </li>
              );
            })}
          </ul>

          <div className="mt-5 rounded-xl border border-border bg-card p-5">
            <h3 className="font-[Fraunces] text-lg text-foreground">
              Confirmed: {match.id} “{match.name}”
            </h3>
            <dl className="mt-4 grid grid-cols-2 gap-4 text-sm">
              {[
                ["Sex", match.sex],
                ["Age", match.age],
                ["Stripe hash", match.stripeHash],
                ["Confidence", `${(match.confidence * 100).toFixed(1)}%`],
                ["Last seen", match.lastSeen],
              ].map(([k, v]) => (
                <div key={k}>
                  <dt className="text-[11px] uppercase tracking-wider text-muted-foreground">{k}</dt>
                  <dd className="mt-0.5 text-foreground">{v}</dd>
                </div>
              ))}
            </dl>
          </div>
        </div>
      </div>
    </section>
  );
}
