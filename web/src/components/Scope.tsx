import Reveal from "./Reveal";
import Spectrum from "./Spectrum";
import { panels, company } from "../data";

export default function Scope() {
  const marquee = panels.flatMap((p) => p.items);
  return (
    <section id="scope" aria-label="Scope of the project" className="border-t border-black/15 pb-24">
      <div className="px-5 py-14 sm:px-8 md:px-12">
        <Reveal>
          <Spectrum />
        </Reveal>
      </div>

      <ul className="border-t border-black/15">
        {panels.map((p, i) => (
          <Reveal as="li" key={p.id} delay={40}>
            <div
              className="panel-row grid gap-5 border-b border-black/15 px-5 py-8 sm:px-8 md:grid-cols-12 md:items-center md:px-12 md:py-10"
              style={{ ["--c" as string]: p.color }}
            >
              <div className="flex items-baseline gap-4 md:col-span-6">
                <span className="font-mono text-xs text-black/45">{String(i + 1).padStart(2, "0")}</span>
                <h3 className="display flex flex-wrap items-baseline gap-x-3 text-[clamp(2rem,5.6vw,5.2rem)]">
                  {p.heading.map((w, k) =>
                    w === "&" ? (
                      <span key={k} className="text-[0.45em] font-light" style={{ color: p.color }}>
                        &amp;
                      </span>
                    ) : (
                      <span key={k}>{w}</span>
                    ),
                  )}
                </h3>
              </div>
              <p className="chips flex flex-wrap gap-2 md:col-span-6 md:justify-end">
                {p.items.map((it) => (
                  <span
                    key={it}
                    className="rounded-full border border-black/30 px-4 py-1.5 text-[13px] font-medium md:text-sm"
                  >
                    {it}
                  </span>
                ))}
              </p>
            </div>
          </Reveal>
        ))}
      </ul>

      <div className="overflow-hidden border-b border-black/15 bg-black py-5 text-white" aria-hidden>
        <div className="marquee">
          {[0, 1].map((n) => (
            <div key={n} className="flex shrink-0 items-center">
              {marquee.map((m, i) => (
                <span key={`${n}-${i}`} className="flex items-center whitespace-nowrap text-2xl font-extrabold tracking-tight md:text-4xl">
                  <span className="px-6">{m}</span>
                  <span style={{ color: panels[i % panels.length].color }}>●</span>
                </span>
              ))}
            </div>
          ))}
        </div>
      </div>

      <dl id="info" className="px-5 pt-16 sm:px-8 md:px-12 md:pt-24">
        {company.map((c, i) => (
          <Reveal key={c.k} delay={i * 40} className="grid gap-2 border-t border-black/15 py-6 md:grid-cols-12 md:gap-8">
            <dt className="font-mono text-[11px] uppercase tracking-[0.25em] text-black/55 md:col-span-3">{c.k}</dt>
            <dd className="text-lg font-medium leading-snug md:col-span-9 md:text-2xl">
              {c.href ? (
                <a href={c.href} target="_blank" rel="noreferrer" className="underline underline-offset-4 hover:no-underline">
                  {c.v} ↗
                </a>
              ) : (
                c.v
              )}
            </dd>
          </Reveal>
        ))}
        <div className="border-t border-black/15" />
      </dl>
    </section>
  );
}
