import { useRef, useState } from "react";

interface QueuedFile {
  name: string;
  size: string;
  progress: number;
  result: string | null;
}

function formatSize(bytes: number) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

export function UploadPanel() {
  const inputRef = useRef<HTMLInputElement>(null);
  const [dragging, setDragging] = useState(false);
  const [files, setFiles] = useState<QueuedFile[]>([]);
  const [zone, setZone] = useState("Zone A");
  const [note, setNote] = useState("");

  function enqueue(list: FileList | null) {
    if (!list) return;
    const incoming = Array.from(list)
      .slice(0, 6)
      .map((f) => ({ name: f.name.slice(0, 80), size: formatSize(f.size), progress: 0, result: null }));
    setFiles((prev) => [...incoming, ...prev].slice(0, 8));

    incoming.forEach((file, idx) => {
      let p = 0;
      const timer = setInterval(() => {
        p += 12 + Math.random() * 18;
        setFiles((prev) =>
          prev.map((f) =>
            f.name === file.name
              ? {
                  ...f,
                  progress: Math.min(100, Math.round(p)),
                  result:
                    p >= 100
                      ? idx % 2 === 0
                        ? "Tiger detected · queued for re-ID"
                        : "No tiger detected · archived"
                      : null,
                }
              : f,
          ),
        );
        if (p >= 100) clearInterval(timer);
      }, 420);
    });
  }

  return (
    <section>
      <header className="mb-5">
        <h2 className="font-[Fraunces] text-2xl text-foreground">Upload</h2>
        <p className="mt-1 text-sm text-muted-foreground">
          Submit field photographs or clips for automated detection.
        </p>
      </header>

      <div className="grid gap-6 lg:grid-cols-[1.4fr_1fr]">
        <div>
          <div
            onDragOver={(e) => {
              e.preventDefault();
              setDragging(true);
            }}
            onDragLeave={() => setDragging(false)}
            onDrop={(e) => {
              e.preventDefault();
              setDragging(false);
              enqueue(e.dataTransfer.files);
            }}
            className={`flex flex-col items-center justify-center rounded-xl border-2 border-dashed p-12 text-center transition-colors ${
              dragging ? "border-primary bg-secondary/60" : "border-input bg-card"
            }`}
          >
            <p className="font-[Fraunces] text-lg text-foreground">Drop media here</p>
            <p className="mt-1.5 text-sm text-muted-foreground">
              JPG, PNG or MP4 from camera traps and handheld devices
            </p>
            <button
              type="button"
              onClick={() => inputRef.current?.click()}
              className="mt-5 rounded-lg bg-primary px-4 py-2 text-sm font-medium text-primary-foreground shadow-sm transition-all hover:brightness-110 active:scale-[0.99]"
            >
              Browse files
            </button>
            <input
              ref={inputRef}
              type="file"
              multiple
              accept="image/*,video/*"
              className="hidden"
              onChange={(e) => enqueue(e.target.files)}
            />
          </div>

          <ul className="mt-5 space-y-3">
            {files.map((f) => (
              <li key={f.name} className="rounded-lg border border-border bg-card p-4">
                <div className="flex items-center justify-between gap-4">
                  <p className="truncate text-sm font-medium text-foreground">{f.name}</p>
                  <span className="shrink-0 text-xs text-muted-foreground">{f.size}</span>
                </div>
                <div className="mt-3 h-1.5 overflow-hidden rounded-full bg-muted">
                  <div
                    className="h-full rounded-full bg-primary transition-all duration-300"
                    style={{ width: `${f.progress}%` }}
                  />
                </div>
                <p className="mt-2 text-xs text-muted-foreground">
                  {f.result ?? `Analysing… ${f.progress}%`}
                </p>
              </li>
            ))}
            {files.length === 0 && (
              <li className="text-sm text-muted-foreground">No submissions in this session.</li>
            )}
          </ul>
        </div>

        <aside className="rounded-xl border border-border bg-card p-5">
          <h3 className="font-[Fraunces] text-lg text-foreground">Capture details</h3>
          <div className="mt-4 space-y-4">
            <div className="space-y-1.5">
              <label htmlFor="zone" className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                Zone
              </label>
              <select
                id="zone"
                value={zone}
                onChange={(e) => setZone(e.target.value)}
                className="h-10 w-full rounded-lg border border-input bg-background px-3 text-sm text-foreground focus:border-primary focus:outline-none focus:ring-2 focus:ring-ring/30"
              >
                {["Zone A", "Zone B", "Zone C", "Buffer"].map((z) => (
                  <option key={z}>{z}</option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <label htmlFor="note" className="text-xs font-medium uppercase tracking-wider text-muted-foreground">
                Field note
              </label>
              <textarea
                id="note"
                rows={5}
                maxLength={500}
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="Pugmarks near the nullah, fresh kill 200 m east…"
                className="w-full resize-none rounded-lg border border-input bg-background px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground/60 focus:border-primary focus:outline-none focus:ring-2 focus:ring-ring/30"
              />
              <p className="text-right text-[11px] text-muted-foreground">{note.length}/500</p>
            </div>
          </div>
        </aside>
      </div>
    </section>
  );
}
