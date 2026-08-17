import { useEffect, useState } from "react";
import { CAMERAS } from "@/lib/demo-data";
import tigerHero from "@/assets/tiger-hero.jpg";

export function LiveFeed() {
  const [tick, setTick] = useState(0);
  const [detections, setDetections] = useState(() => CAMERAS.map((c) => c.detection));

  useEffect(() => {
    const t = setInterval(() => {
      setTick((n) => n + 1);
      setDetections((prev) =>
        prev.map((d, i) =>
          CAMERAS[i]?.status === "offline" ? false : Math.random() < 0.22 ? !d : d,
        ),
      );
    }, 3200);
    return () => clearInterval(t);
  }, []);

  return (
    <section>
      <header className="mb-5 flex flex-wrap items-end justify-between gap-3">
        <div>
          <h2 className="font-[Fraunces] text-2xl text-foreground">Live feed</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Camera-trap wall · refreshed every few seconds
          </p>
        </div>
        <span className="inline-flex items-center gap-2 rounded-full border border-border bg-card px-3 py-1.5 text-xs text-muted-foreground">
          <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-destructive" />
          {detections.filter(Boolean).length} active detection(s)
        </span>
      </header>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {CAMERAS.map((cam, i) => {
          const offline = cam.status === "offline";
          const detecting = detections[i];
          return (
            <article
              key={cam.id}
              className="overflow-hidden rounded-xl border border-border bg-card shadow-sm"
            >
              <div className="relative aspect-video overflow-hidden bg-muted">
                {offline ? (
                  <div className="flex h-full items-center justify-center bg-[repeating-linear-gradient(45deg,var(--muted),var(--muted)_10px,var(--secondary)_10px,var(--secondary)_20px)]">
                    <span className="rounded-md bg-background/80 px-2 py-1 text-xs text-muted-foreground">
                      Signal lost
                    </span>
                  </div>
                ) : (
                  <>
                    <img
                      src={tigerHero}
                      alt={`Camera trap still from ${cam.name}`}
                      className="h-full w-full object-cover opacity-90"
                      style={{
                        filter: `grayscale(${detecting ? 0 : 0.55}) contrast(1.05) brightness(${
                          0.82 + ((tick + i) % 3) * 0.04
                        })`,
                      }}
                    />
                    {detecting && (
                      <div className="pointer-events-none absolute left-[18%] top-[24%] h-[52%] w-[58%] rounded border-2 border-destructive">
                        <span className="absolute -top-6 left-0 rounded bg-destructive px-1.5 py-0.5 text-[10px] font-medium text-destructive-foreground">
                          TIGER 0.9{(7 + (i % 3)).toString()}
                        </span>
                      </div>
                    )}
                  </>
                )}
                <span className="absolute right-2 top-2 rounded bg-background/80 px-1.5 py-0.5 font-mono text-[10px] text-foreground">
                  {cam.id}
                </span>
              </div>
              <div className="flex items-center justify-between px-4 py-3">
                <div>
                  <p className="text-sm font-medium text-foreground">{cam.name}</p>
                  <p className="text-xs text-muted-foreground">{cam.zone}</p>
                </div>
                <span
                  className={`inline-flex items-center gap-1.5 rounded-full border px-2 py-1 text-[11px] ${
                    offline
                      ? "border-border bg-muted text-muted-foreground"
                      : detecting
                        ? "border-destructive/40 bg-destructive/10 text-destructive"
                        : "border-border bg-secondary text-secondary-foreground"
                  }`}
                >
                  <span
                    className={`h-1.5 w-1.5 rounded-full ${
                      offline
                        ? "bg-muted-foreground"
                        : detecting
                          ? "animate-pulse bg-destructive"
                          : "bg-[oklch(0.6_0.15_145)]"
                    }`}
                  />
                  {offline ? "Offline" : detecting ? "Detection" : "Clear"}
                </span>
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}
