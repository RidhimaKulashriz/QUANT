import Reveal from "./Reveal";
import { failed, limits, REPO_URL } from "../data";

export default function Limits() {
  return (
    <section id="limits" aria-labelledby="limits-title" className="px-5 py-24 sm:px-8 md:px-12 md:py-36">
      <h2 id="limits-title" className="display text-[clamp(2.4rem,8.4vw,9rem)]">
        <Reveal as="span" className="block">WHAT FAILED</Reveal>
        <Reveal as="span" className="block" delay={120}>
          <span className="small">&amp;</span> HONEST LIMITS
        </Reveal>
      </h2>

      <div className="mt-20 grid gap-16 lg:grid-cols-12">
        <div className="lg:col-span-5">
          <Reveal>
            <h3 className="font-mono text-[11px] uppercase tracking-[0.25em] text-black/55">Negative results</h3>
          </Reveal>
          <ol className="mt-6">
            {failed.map((f, i) => (
              <Reveal as="li" key={i} delay={i * 60} className="flex gap-5 border-t border-black/15 py-5">
                <span className="font-mono text-xs text-black/40">{String(i + 1).padStart(2, "0")}</span>
                <p className="text-[15px] leading-relaxed">{f}</p>
              </Reveal>
            ))}
            <div className="border-t border-black/15" />
          </ol>
        </div>

        <div className="lg:col-span-7">
          <Reveal>
            <h3 className="font-mono text-[11px] uppercase tracking-[0.25em] text-black/55">Limits of the work</h3>
          </Reveal>
          <div className="mt-6 grid gap-x-10 sm:grid-cols-2">
            {limits.map((l, i) => (
              <Reveal key={l.t} delay={(i % 2) * 80} className="border-t border-black/15 py-6">
                <h4 className="text-xl font-extrabold tracking-tight">{l.t}</h4>
                <p className="mt-2 text-sm leading-relaxed text-black/65">{l.d}</p>
              </Reveal>
            ))}
          </div>
        </div>
      </div>

      <Reveal className="mt-24 flex flex-col items-start justify-between gap-8 border-t border-black pt-10 md:flex-row md:items-end">
        <p className="max-w-xl text-lg font-medium leading-snug md:text-2xl">
          Read the code, the decision log and the 100-question defence. Reproduce every number from the repository.
        </p>
        <a
          href={REPO_URL}
          target="_blank"
          rel="noreferrer"
          className="rounded-full bg-black px-8 py-4 font-mono text-xs uppercase tracking-[0.2em] text-white transition hover:scale-[1.03]"
        >
          Open the repository ↗
        </a>
      </Reveal>
    </section>
  );
}
