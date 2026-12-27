import Reveal from "./Reveal";

export default function Hero() {
  return (
    <section aria-labelledby="hero-title" className="px-5 pb-24 pt-32 sm:px-8 md:px-12 md:pt-44">
      <Reveal>
        <p className="mb-8 font-mono text-[11px] uppercase tracking-[0.25em] text-black/55">
          Pairs-trading research · Indian equities · 2015 — 2025
        </p>
      </Reveal>
      <h1 id="hero-title" className="display text-[clamp(2.6rem,9.4vw,10rem)]">
        <Reveal as="span" className="block">
          <span className="small">A</span> Pairs Study <span className="small">for</span>
        </Reveal>
        <Reveal as="span" className="block" delay={120}>
          Indian Stocks <span className="small">and</span>
        </Reveal>
        <Reveal as="span" className="block" delay={240}>
          Honest Results.
        </Reveal>
      </h1>

      <div className="mt-16 grid gap-10 md:mt-24 md:grid-cols-12">
        <Reveal as="div" className="md:col-span-3" delay={100}>
          <a
            href="#strength"
            className="group inline-flex items-center gap-3 font-mono text-xs uppercase tracking-[0.2em]"
          >
            <span className="grid h-10 w-10 place-items-center rounded-full border border-black transition group-hover:bg-black group-hover:text-white">
              ↓
            </span>
            See the evidence
          </a>
        </Reveal>
        <Reveal as="p" className="text-[15px] leading-[1.95] text-black/80 md:col-span-9 md:text-[17px] lg:col-span-8" delay={200}>
          JodiCheck is a research project about Indian listed companies. It asks a simple question: if two stocks have
          moved together in the past, does that pattern last well enough to trade on, once trading costs are paid?
          Great research takes shape when every claim has a number behind it. We test six methods side by side, charge
          realistic costs, compare against random timing, and then report what failed as clearly as what worked. More
          than producing a backtest, we show how a result is built, stress-tested and, sometimes, taken apart. Like a
          pair of stocks that drift apart and close the gap again, the work keeps returning to one rule: tell the truth
          about the spread.
        </Reveal>
      </div>
    </section>
  );
}
