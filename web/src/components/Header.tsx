import { useEffect, useState } from "react";
import { REPO_URL } from "../data";

const links = [
  { href: "#about", label: "About" },
  { href: "#scope", label: "Scope" },
  { href: "#info", label: "Info" },
  { href: "#strength", label: "Evidence" },
  { href: "#limits", label: "Limits" },
];

export default function Header() {
  const [solid, setSolid] = useState(false);
  const [open, setOpen] = useState(false);

  useEffect(() => {
    const on = () => setSolid(window.scrollY > 40);
    on();
    window.addEventListener("scroll", on, { passive: true });
    return () => window.removeEventListener("scroll", on);
  }, []);

  return (
    <header
      className={`fixed inset-x-0 top-0 z-50 transition-colors duration-300 ${
        solid || open ? "bg-[#f3f2ee]/90 backdrop-blur" : ""
      }`}
    >
      <div className="flex items-center justify-between px-5 py-4 sm:px-8 md:px-12">
        <a href="#top" className="flex items-center gap-2 text-lg font-extrabold tracking-tight">
          <span className="grid h-7 w-7 place-items-center rounded-full bg-black text-[11px] text-white">J</span>
          JodiCheck
        </a>
        <nav className="hidden items-center gap-8 md:flex">
          {links.map((l) => (
            <a key={l.href} href={l.href} className="font-mono text-[11px] uppercase tracking-[0.2em] hover:underline underline-offset-8">
              {l.label}
            </a>
          ))}
          <a
            href={REPO_URL}
            target="_blank"
            rel="noreferrer"
            className="rounded-full border border-black px-4 py-2 font-mono text-[11px] uppercase tracking-[0.2em] transition hover:bg-black hover:text-white"
          >
            GitHub ↗
          </a>
        </nav>
        <button
          className="font-mono text-[11px] uppercase tracking-[0.2em] md:hidden"
          onClick={() => setOpen((v) => !v)}
          aria-expanded={open}
          aria-label="Toggle menu"
        >
          {open ? "Close" : "Menu"}
        </button>
      </div>
      {open && (
        <nav className="flex flex-col gap-5 px-5 pb-8 pt-2 md:hidden">
          {links.map((l) => (
            <a key={l.href} href={l.href} onClick={() => setOpen(false)} className="text-3xl font-extrabold tracking-tight">
              {l.label}
            </a>
          ))}
          <a href={REPO_URL} target="_blank" rel="noreferrer" className="text-3xl font-extrabold tracking-tight">
            GitHub ↗
          </a>
        </nav>
      )}
    </header>
  );
}
