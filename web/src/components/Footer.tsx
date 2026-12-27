import { REPO_URL } from "../data";

export default function Footer() {
  return (
    <footer className="border-t border-black/15 px-5 pb-10 pt-12 sm:px-8 md:px-12">
      <div className="display text-[clamp(3.5rem,19vw,20rem)] leading-[0.8]">JodiCheck</div>
      <div className="mt-10 flex flex-col gap-4 font-mono text-[11px] uppercase tracking-[0.18em] text-black/60 md:flex-row md:items-center md:justify-between">
        <p className="max-w-2xl normal-case tracking-normal md:text-xs">
          Not trading advice and no promise of profit. Every number is labelled REAL, SYNTHETIC or SIMULATED. Nothing
          has been traded with real money.
        </p>
        <div className="flex gap-6">
          <a href={REPO_URL} target="_blank" rel="noreferrer" className="hover:text-black">GitHub</a>
          <a href="#top" className="hover:text-black">Top ↑</a>
          <span>MIT Licence</span>
        </div>
      </div>
    </footer>
  );
}
