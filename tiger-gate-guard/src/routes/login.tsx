import { createFileRoute, Link, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import tigerHero from "@/assets/tiger-hero.jpg";
import emblem from "@/assets/tiger-emblem.png";

export const Route = createFileRoute("/login")({
  head: () => ({
    meta: [
      { title: "Sign in — Tiger Alert System" },
      {
        name: "description",
        content:
          "Secure sign-in for National Tiger Reserve Authority rangers and control-room personnel.",
      },
      { property: "og:title", content: "Sign in — Tiger Alert System" },
      {
        property: "og:description",
        content:
          "Secure sign-in for National Tiger Reserve Authority rangers and control-room personnel.",
      },
      { property: "og:type", content: "website" },
      { name: "twitter:card", content: "summary_large_image" },
    ],
  }),
  component: LoginPage,
});

function LoginPage() {
  const navigate = useNavigate();
  const [showPassword, setShowPassword] = useState(false);
  const [rangerId, setRangerId] = useState("");
  const [password, setPassword] = useState("");
  const [remember, setRemember] = useState(false);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    setIsLoading(true);

    try {
      // TEMPORARY BYPASS: Accept any credentials and create fake session
      // In a real implementation, this would call the login API

      // Simulate successful login with default ranger data
      const fakeRanger = {
        id: 1,
        ranger_id: rangerId || "NTRA-10437", // Use entered ID or default
        name: "Rajesh Kumar",
        role: "ranger",
        created_at: new Date().toISOString(),
        last_login: new Date().toISOString(),
        is_active: true
      };

      const fakeToken = `demo-token-${fakeRanger.id}-${Date.now()}`;

      // Store fake session data
      localStorage.setItem('ranger_token', fakeToken);
      localStorage.setItem('ranger_info', JSON.stringify(fakeRanger));

      // Navigate to dashboard
      void navigate({ to: "/dashboard" });
    } catch (err) {
      setError('An unexpected error occurred. Please try again.');
    } finally {
      setIsLoading(false);
    }
  }

  return (
    <main className="grid min-h-screen grid-cols-1 bg-background lg:grid-cols-[1.05fr_1fr]">
      {/* Left — tiger hero panel */}
      <section className="relative hidden overflow-hidden lg:block">
        <img
          src={tigerHero}
          alt="Bengal tiger resting in a sunlit forest"
          className="absolute inset-0 h-full w-full object-cover"
        />
        <div className="absolute inset-0 bg-gradient-to-t from-[oklch(0.22_0.04_152)] via-[oklch(0.22_0.04_152/0.45)] to-[oklch(0.22_0.04_152/0.15)]" />

        <div className="relative flex h-full flex-col justify-between p-10 xl:p-14">
          <Link to="/" className="flex items-center gap-3 text-primary-foreground">
            <img src={emblem} alt="" width={44} height={44} className="opacity-90" />
            <span className="leading-tight">
              <span className="block font-[Fraunces] text-base font-medium tracking-wide">
                National Tiger Reserve Authority
              </span>
              <span className="block text-[11px] uppercase tracking-[0.22em] text-primary-foreground/70">
                Tiger Alert System
              </span>
            </span>
          </Link>

          <div className="max-w-md text-primary-foreground">
            <p className="font-[Fraunces] text-3xl leading-snug xl:text-4xl">
              "The tiger is the soul of the forest, and the forest is the
              heritage we are sworn to protect."
            </p>
            <p className="mt-5 text-xs uppercase tracking-[0.22em] text-primary-foreground/65">
              Secure Personnel Portal · Est. 1973
            </p>
          </div>
        </div>
      </section>

      {/* Right — login form */}
      <section className="flex flex-col bg-background">
        <div className="flex items-center gap-3 p-6 lg:hidden">
          <img src={emblem} alt="" width={40} height={40} />
          <div className="leading-tight">
            <p className="font-[Fraunces] text-sm font-medium text-foreground">
              National Tiger Reserve Authority
            </p>
            <p className="text-[10px] uppercase tracking-[0.22em] text-muted-foreground">
              Tiger Alert System
            </p>
          </div>
        </div>

        <div className="flex flex-1 items-center justify-center px-6 py-10 sm:px-10">
          <div className="w-full max-w-sm">
            <div className="flex flex-col items-center text-center">
              <div className="flex h-16 w-16 items-center justify-center rounded-full border border-accent/40 bg-secondary/60">
                <img src={emblem} alt="Authority seal" width={40} height={40} />
              </div>
              <h1 className="mt-5 font-[Fraunces] text-2xl font-semibold tracking-tight text-foreground">
                Secure Portal Access
              </h1>
              <p className="mt-2 text-sm text-muted-foreground">
                Sign in with your official credentials to continue.
              </p>
            </div>

            <form className="mt-8 space-y-5" onSubmit={handleSubmit}>
              <div className="space-y-1.5">
                <label
                  htmlFor="rangerId"
                  className="text-xs font-medium uppercase tracking-wider text-muted-foreground"
                >
                  Ranger ID
                </label>
                <input
                  id="rangerId"
                  type="text"
                  autoComplete="username"
                  required
                  maxLength={40}
                  value={rangerId}
                  onChange={(e) => setRangerId(e.target.value)}
                  placeholder="e.g. NTRA-10437"
                  className="h-11 w-full rounded-lg border border-input bg-card px-3.5 text-sm text-foreground shadow-sm transition-colors placeholder:text-muted-foreground/60 focus:border-primary focus:outline-none focus:ring-2 focus:ring-ring/30"
                />
              </div>

              <div className="space-y-1.5">
                <div className="flex items-center justify-between">
                  <label
                    htmlFor="password"
                    className="text-xs font-medium uppercase tracking-wider text-muted-foreground"
                  >
                    Password
                  </label>
                  <button
                    type="button"
                    className="text-xs font-medium text-primary/80 transition-colors hover:text-primary"
                  >
                    Forgot?
                  </button>
                </div>
                <div className="relative">
                  <input
                    id="password"
                    type={showPassword ? "text" : "password"}
                    autoComplete="current-password"
                    required
                    maxLength={128}
                    value={password}
                    onChange={(e) => setPassword(e.target.value)}
                    placeholder="Enter your password"
                    className="h-11 w-full rounded-lg border border-input bg-card px-3.5 pr-11 text-sm text-foreground shadow-sm transition-colors placeholder:text-muted-foreground/60 focus:border-primary focus:outline-none focus:ring-2 focus:ring-ring/30"
                  />
                  <button
                    type="button"
                    onClick={() => setShowPassword((s) => !s)}
                    aria-label={showPassword ? "Hide password" : "Show password"}
                    className="absolute right-2 top-1/2 -translate-y-1/2 rounded-md px-2 py-1 text-xs font-medium text-muted-foreground transition-colors hover:text-foreground"
                  >
                    {showPassword ? "Hide" : "Show"}
                  </button>
                </div>
              </div>

              <div className="flex items-center justify-between">
                <label className="flex cursor-pointer items-center gap-2 text-sm text-muted-foreground">
                  <input
                    type="checkbox"
                    checked={remember}
                    onChange={(e) => setRemember(e.target.checked)}
                    className="h-4 w-4 rounded border-input accent-[oklch(0.36_0.05_152)]"
                  />
                  Remember this device
                </label>
                <span className="inline-flex items-center gap-1.5 text-xs text-muted-foreground">
                  <span className="h-1.5 w-1.5 rounded-full bg-[oklch(0.6_0.15_145)]" />
                  Systems operational
                </span>
              </div>

              <button
                type="submit"
                disabled={isLoading}
                className={`h-11 w-full rounded-lg bg-primary text-sm font-medium text-primary-foreground shadow-sm transition-all hover:brightness-110 hover:shadow-md focus:outline-none focus:ring-2 focus:ring-ring/40 active:scale-[0.99] ${isLoading ? 'opacity-70' : ''}`}
              >
                {isLoading ? 'Signing in...' : 'Sign in securely'}
              </button>

              {error && (
                <p className="mt-3 text-center text-sm text-destructive">
                  {error}
                </p>
              )}

              <p className="text-center text-xs text-muted-foreground">
                TEMPORARY BYPASS: Any credentials will work
              </p>
            </form>

            <p className="mt-7 text-center text-sm text-muted-foreground">
              <Link to="/" className="font-medium text-primary transition-colors hover:underline">
                Back to home
              </Link>
            </p>
          </div>
        </div>

        <footer className="border-t border-border px-6 py-5 sm:px-10">
          <p className="text-[11px] leading-relaxed text-muted-foreground">
            This is a secured government portal. Unauthorized access is
            prohibited and monitored under the Information Technology Act.
          </p>
        </footer>
      </section>
    </main>
  );
}