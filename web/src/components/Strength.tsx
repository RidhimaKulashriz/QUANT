import Reveal from "./Reveal";
import { methods, costSweep, stats, surprises, panels } from "../data";

function Bar({ value, max, color, delay }: { value: number; max: number; color: string; delay: number }) {
  const pct = (Math.abs(value) / max) * 50;
  const neg = value < 0;
  return (
    <div className="relative h-3 w-full bg-black/[0.07]">
      <div className="absolute inset-y-0 left-1/2 w-px bg-black/40" />
      <div
        className="fill absolute inset-y-0"
        style={{
          width: `${pct}%`,
          [neg ? "right" : "left"]: "50%",
          background: color,
          transformOrigin: neg ? "right" : "left",
          ["--d" as string]: `${delay}ms`,
        }}
      />
    </div>
  );
}

export default function Strength() {
  const maxRet = 20;
  return (
    <section id="strength" aria-labelledby="strength-title" className="bg-black px-5 py-24 text-[#f3f2ee] sm:px-8 md:px-12 md:py-36">
      <Reveal>
        <p className="mb-6 font-mono text-[11px] uppercase tracking-[0.25em] text-white/50">REAL · development period</p>
      </Reveal>
      <h2 id="strength-title" className="display text-[clamp(2.4rem,8.4vw,9rem)]">
        <Reveal as="span" className="block">RESEARCH</Reveal>
        <Reveal as="span" className="block" delay={120}>STRENGTH</Reveal>
      </h2>

      {/* headline numbers */}
      <div className="mt-20 grid gap-px bg-white/15 sm:grid-cols-2 lg:grid-cols-4">
        {stats.map((s, i) => (
          <Reveal key={s.label} delay={i * 80} className="bg-black p-6 md:p-8">
            <div className="text-[clamp(2.2rem,4.4vw,4rem)] font-extrabold leading-none tracking-tighter" style={{ color: panels[i * 2].color }}>
              {s.big}
            </div>
            <div className="mt-5 font-mono text-[11px] uppercase tracking-[0.2em]">{s.label}</div>
            <p className="mt-3 text-sm leading-relaxed text-white/60">{s.note}</p>
          </Reveal>
        ))}
      </div>

      {/* methods table */}
      <div className="mt-24 grid gap-10 lg:grid-cols-12">
        <Reveal className="lg:col-span-4">
          <h3 className="text-3xl font-extrabold tracking-tight md:text-4xl">Six methods, one honest table.</h3>
          <p className="mt-5 text-sm leading-relaxed text-white/60">
            Total return after default costs. Only the distance method has a meaningful positive result, and its Sharpe
            interval (−0.15 to 1.05) still includes zero.
          </p>
        </Reveal>
        <div className="lg:col-span-8">
          <div className="hidden grid-cols-12 gap-4 border-b border-white/20 pb-3 font-mono text-[10px] uppercase tracking-[0.2em] text-white/50 sm:grid">
            <span className="col-span-3">Method</span>
            <span className="col-span-2 text-right">Sharpe then</span>
            <span className="col-span-2 text-right">Sharpe now</span>
            <span className="col-span-3 pl-4">Return</span>
            <span className="col-span-2 text-right">Trades</span>
          </div>
          {methods.map((m, i) => (
            <Reveal key={m.name} delay={i * 60} className="grid grid-cols-12 items-center gap-x-4 gap-y-3 border-b border-white/10 py-5">
              <span className="col-span-12 text-xl font-bold tracking-tight sm:col-span-3">{m.name}</span>
              <span className="col-span-4 font-mono text-sm text-white/50 sm:col-span-2 sm:text-right">{m.before.toFixed(2)}</span>
              <span className="col-span-4 font-mono text-sm font-medium sm:col-span-2 sm:text-right">{m.now.toFixed(2)}</span>
              <span className="col-span-4 font-mono text-sm sm:hidden text-right">{m.trades} trades</span>
              <div className="col-span-12 sm:col-span-3 sm:pl-4">
                <Bar value={m.ret} max={maxRet} color={m.ret >= 0 ? "#46a758" : "#e5484d"} delay={i * 80} />
                <span className="mt-1 block font-mono text-[11px] text-white/60">
                  {m.ret > 0 ? "+" : ""}
                  {m.ret.toFixed(1)}%
                </span>
              </div>
              <span className="hidden font-mono text-sm sm:col-span-2 sm:block sm:text-right">{m.trades}</span>
            </Reveal>
          ))}
        </div>
      </div>

      {/* cost sweep */}
      <div className="mt-24 grid gap-10 lg:grid-cols-12">
        <Reveal className="lg:col-span-4">
          <h3 className="text-3xl font-extrabold tracking-tight md:text-4xl">Costs bite.</h3>
          <p className="mt-5 text-sm leading-relaxed text-white/60">
            The distance method as trading costs rise. It gets worse every step, but stays positive even at three times
            the default.
          </p>
        </Reveal>
        <div className="grid grid-cols-3 gap-4 lg:col-span-8">
          {costSweep.map((c, i) => (
            <Reveal key={c.label} delay={i * 100} className="flex flex-col justify-end">
              <div className="flex h-48 items-end md:h-64">
                <div
                  className="bar w-full"
                  style={{ height: `${(c.value / 12.5) * 100}%`, background: panels[2 + i].color, ["--d" as string]: `${i * 150}ms` }}
                />
              </div>
              <div className="mt-3 text-3xl font-extrabold tracking-tighter md:text-5xl">{c.value}%</div>
              <div className="font-mono text-[11px] uppercase tracking-[0.2em] text-white/50">{c.label}</div>
            </Reveal>
          ))}
        </div>
      </div>

      {/* surprises */}
      <div className="mt-28 border-t border-white/20">
        {surprises.map((s, i) => (
          <Reveal key={s.n} delay={i * 80} className="grid gap-4 border-b border-white/15 py-8 md:grid-cols-12 md:gap-8">
            <span className="font-mono text-xs text-white/40 md:col-span-1">{s.n}</span>
            <h4 className="text-2xl font-extrabold leading-tight tracking-tight md:col-span-6 md:text-3xl">{s.t}</h4>
            <p className="text-sm leading-relaxed text-white/60 md:col-span-5 md:text-base">{s.d}</p>
          </Reveal>
        ))}
      </div>
    </section>
  );
}
