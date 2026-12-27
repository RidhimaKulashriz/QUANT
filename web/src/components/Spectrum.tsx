import { panels } from "../data";

// A wide "spectrum" strip: one colour band per research area, drawn as bars
// whose heights follow a smooth wave (like the signal of a spread).
const BARS = 96;

export default function Spectrum() {
  const per = BARS / panels.length;
  return (
    <div
      role="img"
      aria-label="Spectrum of the eight research areas of the project"
      className="flex h-28 w-full items-end gap-[3px] sm:h-40 md:h-52"
    >
      {Array.from({ length: BARS }).map((_, i) => {
        const p = panels[Math.min(panels.length - 1, Math.floor(i / per))];
        const t = i / BARS;
        const h = 0.34 + 0.3 * Math.sin(t * Math.PI * 3.2) * Math.cos(t * 5) + 0.3 * Math.sin(t * Math.PI * 9) ** 2 * 0.6 + 0.16 * Math.sin(t * 31);
        const height = Math.max(0.12, Math.min(1, h + 0.12));
        return (
          <div key={i} className="flex h-full flex-1 items-end">
            <div
              className="bar w-full"
              style={{ height: `${height * 100}%`, background: p.color, ["--d" as string]: `${i * 14}ms` }}
            >
              <div className="bar-live h-full w-full" style={{ background: "inherit", ["--pd" as string]: `${(i % 12) * 220}ms` }} />
            </div>
          </div>
        );
      })}
    </div>
  );
}
