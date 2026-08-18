import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import emblem from "@/assets/tiger-emblem.png";
import { getDemoSession, signOutDemo } from "@/lib/demo-auth";
import { ALERTS } from "@/lib/demo-data";
import { LiveFeed } from "@/components/dashboard/LiveFeed";
import { UploadPanel } from "@/components/dashboard/UploadPanel";
import { TigerReId } from "@/components/dashboard/TigerReId";
import { ReserveMap } from "@/components/dashboard/ReserveMap";
import { AlertsPanel } from "@/components/dashboard/AlertsPanel";

export const Route = createFileRoute("/dashboard")({
  head: () => ({
    meta: [
      { title: "Control Dashboard — Tiger Alert System" },
      {
        name: "description",
        content:
          "Live camera feed, uploads, tiger re-identification, hotspot map and detection alerts for reserve personnel.",
      },
      { property: "og:title", content: "Control Dashboard — Tiger Alert System" },
      {
        property: "og:description",
        content:
          "Live camera feed, uploads, tiger re-identification, hotspot map and detection alerts for reserve personnel.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
      { name: "robots", content: "noindex" },
    ],
  }),
  component: Dashboard,
});

const SECTIONS = [
  { key: "feed", label: "Live feed" },
  { key: "upload", label: "Upload" },
  { key: "reid", label: "Tiger re-ID" },
  { key: "map", label: "Reserve map" },
  { key: "alerts", label: "Alerts" },
] as const;

type SectionKey = (typeof SECTIONS)[number]["key"];

function Dashboard() {
  const navigate = useNavigate();
  const [officer, setOfficer] = useState<string | null>(null);
  const [section, setSection] = useState<SectionKey>("feed");

  useEffect(() => {
    const session = getDemoSession();
    if (!session) {
      void navigate({ to: "/login", replace: true });
      return;
    }
    setOfficer(session.employeeId);
  }, [navigate]);

  if (!officer) {
    return (
      <div className="flex min-h-screen items-center justify-center bg-background">
        <p className="text-sm text-muted-foreground">Verifying credentials…</p>
      </div>
    );
  }

  const criticalCount = ALERTS.filter((a) => a.severity === "critical").length;

  return (
    <div className="min-h-screen bg-background">
      <header className="sticky top-0 z-30 border-b border-border bg-background/90 backdrop-blur">
        <div className="mx-auto flex max-w-7xl flex-wrap items-center gap-4 px-6 py-3.5">
          <div className="flex items-center gap-3">
            <img src={emblem} alt="" width={34} height={34} />
            <span className="leading-tight">
              <span className="block font-[Fraunces] text-sm font-medium text-foreground">
                Tiger Alert System
              </span>
              <span className="block text-[10px] uppercase tracking-[0.22em] text-muted-foreground">
                Control Dashboard
              </span>
            </span>
          </div>

          <div className="ml-auto flex items-center gap-3">
            <span className="hidden items-center gap-2 rounded-full border border-destructive/40 bg-destructive/10 px-3 py-1.5 text-xs text-destructive sm:inline-flex">
              <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-destructive" />
              {criticalCount} critical alert{criticalCount === 1 ? "" : "s"}
            </span>
            <span className="text-xs text-muted-foreground">{officer}</span>
            <button
              type="button"
              onClick={() => {
                signOutDemo();
                void navigate({ to: "/", replace: true });
              }}
              className="rounded-lg border border-input bg-card px-3 py-1.5 text-xs font-medium text-foreground transition-colors hover:bg-secondary"
            >
              Sign out
            </button>
          </div>
        </div>

        <nav className="mx-auto max-w-7xl overflow-x-auto px-6">
          <ul className="flex gap-1 pb-2">
            {SECTIONS.map((s) => (
              <li key={s.key}>
                <button
                  type="button"
                  onClick={() => setSection(s.key)}
                  className={`whitespace-nowrap rounded-lg px-3.5 py-2 text-sm font-medium transition-colors ${
                    section === s.key
                      ? "bg-secondary text-foreground"
                      : "text-muted-foreground hover:text-foreground"
                  }`}
                >
                  {s.label}
                </button>
              </li>
            ))}
          </ul>
        </nav>
      </header>

      <main className="mx-auto max-w-7xl px-6 py-8">
        {section === "feed" && <LiveFeed />}
        {section === "upload" && <UploadPanel />}
        {section === "reid" && <TigerReId />}
        {section === "map" && <ReserveMap />}
        {section === "alerts" && <AlertsPanel />}
      </main>
    </div>
  );
}
