import { createFileRoute, Link } from "@tanstack/react-router";
import tigerHero from "@/assets/tiger-hero.jpg";
import emblem from "@/assets/tiger-emblem.png";

export const Route = createFileRoute("/")({
  head: () => ({
    meta: [
      { title: "Tiger Alert System — National Tiger Reserve Authority" },
      {
        name: "description",
        content:
          "Real-time tiger detection, re-identification and hotspot mapping that alerts forest rangers and warns nearby settlements.",
      },
      { property: "og:title", content: "Tiger Alert System — National Tiger Reserve Authority" },
      {
        property: "og:description",
        content:
          "Real-time tiger detection, re-identification and hotspot mapping that alerts forest rangers and warns nearby settlements.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: Home,
});

const FEATURES = [
  {
    title: "Live camera-trap feed",
    body: "Every trap in the reserve streams into one wall, with detections flagged the moment a big cat enters frame.",
  },
  {
    title: "Field upload",
    body: "Rangers push photographs and clips from the field straight into the detection queue for analysis.",
  },
  {
    title: "Tiger re-identification",
    body: "Stripe-pattern matching names the individual animal, so movement can be tracked across the whole reserve.",
  },
  {
    title: "Reserve hotspot map",
    body: "Sighting density is plotted over the reserve, exposing corridors and conflict-prone buffer zones.",
  },
  {
    title: "Alerts to rangers & villages",
    body: "Critical detections near settlements dispatch simultaneous notices to patrol units and hostile-risk perimeters.",
  },
  {
    title: "Auditable log",
    body: "Every detection, dispatch and acknowledgement is recorded for review by reserve administration.",
  },
];

function Home() {
  return (
    <div className="min-h-screen bg-background">
      {/* Nav */}
      <header className="sticky top-0 z-30 border-b border-border bg-background/85 backdrop-blur">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <Link to="/" className="flex items-center gap-3">
            <img src={emblem} alt="" width={36} height={36} />
            <span className="leading-tight">
              <span className="block font-[Fraunces] text-sm font-medium text-foreground">
                National Tiger Reserve Authority
              </span>
              <span className="block text-[10px] uppercase tracking-[0.22em] text-muted-foreground">
                Tiger Alert System
              </span>
            </span>
          </Link>
          <div className="flex items-center gap-2">
            <a
              href="#features"
              className="hidden rounded-md px-3 py-2 text-sm text-muted-foreground transition-colors hover:text-foreground sm:block"
            >
              Capabilities
            </a>
            <Link
              to="/login"
              className="rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground shadow-sm transition-all hover:brightness-110 active:scale-[0.99]"
            >
              Login
            </Link>
          </div>
        </div>
      </header>

      {/* Hero */}
      <section className="relative overflow-hidden">
        <img
          src={tigerHero}
          alt="Bengal tiger resting in a sunlit forest"
          className="absolute inset-0 h-full w-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-r from-[oklch(0.22_0.04_152/0.94)] via-[oklch(0.22_0.04_152/0.75)] to-[oklch(0.22_0.04_152/0.25)]" />
        <div className="relative mx-auto max-w-6xl px-6 py-24 sm:py-32">
          <p className="text-[11px] uppercase tracking-[0.28em] text-primary-foreground/70">
            Government of India · Est. 1973
          </p>
          <h1 className="mt-5 max-w-2xl font-[Fraunces] text-4xl leading-tight text-primary-foreground sm:text-5xl">
            A tiger moves. The reserve knows within seconds.
          </h1>
          <p className="mt-5 max-w-xl text-base leading-relaxed text-primary-foreground/80">
            The Tiger Alert System watches every camera trap across the reserve,
            identifies the individual animal, plots where it roams, and warns
            both patrolling rangers and the settlements in its path.
          </p>
          <div className="mt-9 flex flex-wrap gap-3">
            <Link
              to="/login"
              className="rounded-lg bg-accent px-5 py-3 text-sm font-medium text-accent-foreground shadow-sm transition-all hover:brightness-110 active:scale-[0.99]"
            >
              Ranger login
            </Link>
            <a
              href="#features"
              className="rounded-lg border border-primary-foreground/30 px-5 py-3 text-sm font-medium text-primary-foreground transition-colors hover:bg-primary-foreground/10"
            >
              What it does
            </a>
          </div>

          <dl className="mt-16 grid max-w-2xl grid-cols-2 gap-8 sm:grid-cols-4">
            {[
              ["1,240", "Camera traps"],
              ["87", "Tigers profiled"],
              ["< 9 s", "Alert dispatch"],
              ["24/7", "Control room"],
            ].map(([value, label]) => (
              <div key={label}>
                <dt className="font-[Fraunces] text-2xl text-primary-foreground">{value}</dt>
                <dd className="mt-1 text-[11px] uppercase tracking-[0.18em] text-primary-foreground/60">
                  {label}
                </dd>
              </div>
            ))}
          </dl>
        </div>
      </section>

      {/* Features */}
      <section id="features" className="mx-auto max-w-6xl px-6 py-20">
        <h2 className="font-[Fraunces] text-3xl text-foreground">Inside the system</h2>
        <p className="mt-3 max-w-xl text-sm leading-relaxed text-muted-foreground">
          Six modules, one control surface. Available to authorised personnel
          after sign-in.
        </p>
        <div className="mt-10 grid gap-px overflow-hidden rounded-xl border border-border bg-border sm:grid-cols-2 lg:grid-cols-3">
          {FEATURES.map((f) => (
            <article key={f.title} className="bg-card p-6">
              <h3 className="font-[Fraunces] text-lg text-foreground">{f.title}</h3>
              <p className="mt-2 text-sm leading-relaxed text-muted-foreground">{f.body}</p>
            </article>
          ))}
        </div>
      </section>

      {/* Alert flow */}
      <section className="border-y border-border bg-secondary/40">
        <div className="mx-auto max-w-6xl px-6 py-20">
          <h2 className="font-[Fraunces] text-3xl text-foreground">From detection to dispatch</h2>
          <ol className="mt-10 grid gap-8 sm:grid-cols-4">
            {[
              ["01", "Detect", "A trap frames a tiger and the model confirms the sighting."],
              ["02", "Identify", "Stripe patterns are matched against the reserve registry."],
              ["03", "Locate", "The sighting is pinned to the reserve map and hotspot layer."],
              ["04", "Alert", "Rangers and at-risk settlements are notified simultaneously."],
            ].map(([n, title, body]) => (
              <li key={n}>
                <span className="text-xs font-medium tracking-[0.2em] text-accent-foreground">{n}</span>
                <h3 className="mt-2 font-[Fraunces] text-lg text-foreground">{title}</h3>
                <p className="mt-1.5 text-sm leading-relaxed text-muted-foreground">{body}</p>
              </li>
            ))}
          </ol>
        </div>
      </section>

      <footer className="mx-auto max-w-6xl px-6 py-10">
        <p className="text-[11px] leading-relaxed text-muted-foreground">
          Secured government portal. Unauthorized access is prohibited and
          monitored under the Information Technology Act.
        </p>
        <p className="mt-2 text-[11px] uppercase tracking-[0.18em] text-muted-foreground/70">
          © National Tiger Reserve Authority · Government of India
        </p>
      </footer>
    </div>
  );
}
