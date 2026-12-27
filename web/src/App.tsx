import { useEffect, useRef, useState, type ReactNode } from "react";

const disciplines = [
  { n: "01", title: "DIRECTION", tags: ["Creative Direction", "Art Direction", "Design Direction", "Web Direction", "Film Direction"] },
  { n: "02", title: "GRAPHIC & BRAND", tags: ["Graphic Design", "Brand Design", "Editorial Design", "Type Design", "Illustration"] },
  { n: "03", title: "WEB & DIGITAL", tags: ["Web Design", "Front-end Development", "Creative Development", "Web Motion Design"] },
  { n: "04", title: "FILM & PHOTO", tags: ["Photography", "Film Production", "Cinematography", "Film Editing", "Motion Design", "Animation"] },
  { n: "05", title: "3D & CG", tags: ["3D Design", "3D Production", "CG Production", "VFX"] },
  { n: "06", title: "PRODUCT & PACKAGE", tags: ["Product Design", "Industrial Design", "Package Design"] },
  { n: "07", title: "SPACE & INTERIOR", tags: ["Interior Design", "Spatial Design", "Exhibition Design", "Set Design", "Installation"] },
  { n: "08", title: "WORDS & PLANNING", tags: ["Planning", "Copywriting", "Editing", "Brand Strategy", "Content Planning"] },
];

const strengths = [
  { t: "Right people, every project", d: "We assemble a dedicated team of independent creators for each brief, matching craft and temperament to the idea instead of fitting the idea to a fixed staff." },
  { t: "Direction to delivery", d: "From the first concept to the final frame or pixel, direction and production live under one roof, so intent is never lost in handoff." },
  { t: "Every discipline, one vortex", d: "Branding, film, digital, 3D, space and words are developed together, producing work that feels coherent across every touchpoint." },
  { t: "Individuality, amplified", d: "We bring out each creator's voice and share their work with the world, building a movement larger than any single project." },
];

function useReveal<T extends HTMLElement>() {
  const ref = useRef<T>(null);
  useEffect(() => {
    const el = ref.current;
    if (!el) return;
    const io = new IntersectionObserver(
      ([e]) => {
        if (e.isIntersecting) {
          el.classList.add("in");
          io.disconnect();
        }
      },
      { threshold: 0.12 }
    );
    io.observe(el);
    return () => io.disconnect();
  }, []);
  return ref;
}

function Reveal({ children, delay = 0, className = "" }: { children: ReactNode; delay?: number; className?: string }) {
  const ref = useReveal<HTMLDivElement>();
  return (
    <div ref={ref} className={`reveal ${className}`} style={{ transitionDelay: `${delay}ms` }}>
      {children}
    </div>
  );
}

function Header() {
  const [scrolled, setScrolled] = useState(false);
  const [open, setOpen] = useState(false);
  useEffect(() => {
    const f = () => setScrolled(window.scrollY > 40);
    f();
    window.addEventListener("scroll", f, { passive: true });
    return () => window.removeEventListener("scroll", f);
  }, []);
  const links = [
    ["About", "#about"],
    ["Services", "#services"],
    ["Strength", "#strength"],
    ["Company", "#company"],
    ["Contact", "#contact"],
  ];
  return (
    <header
      className={`fixed top-0 inset-x-0 z-50 transition-all duration-500 ${
        scrolled ? "bg-[#f6f5f1]/85 backdrop-blur-md border-b border-black/10" : ""
      }`}
    >
      <div className="flex items-center justify-between px-5 md:px-10 h-16 md:h-20">
        <a href="#top" className="text-2xl md:text-3xl font-extrabold tracking-tight">
          UZU<span className="inline-block w-2 h-2 rounded-full ml-1 spectrum-bar" />
        </a>
        <nav className="hidden md:flex items-center gap-9 text-[13px] font-medium tracking-wide uppercase">
          {links.map(([l, h]) => (
            <a key={h} href={h} className="relative group">
              {l}
              <span className="absolute left-0 -bottom-1 h-px w-0 bg-black transition-all duration-300 group-hover:w-full" />
            </a>
          ))}
          <span className="flex text-xs border border-black/20 rounded-full overflow-hidden">
            <span className="px-3 py-1 bg-black text-white">EN</span>
            <span className="px-3 py-1 text-black/50">JP</span>
          </span>
        </nav>
        <button
          aria-label="Menu"
          onClick={() => setOpen(!open)}
          className="md:hidden w-10 h-10 flex flex-col items-center justify-center gap-1.5"
        >
          <span className={`w-6 h-px bg-black transition-transform ${open ? "translate-y-[3.5px] rotate-45" : ""}`} />
          <span className={`w-6 h-px bg-black transition-transform ${open ? "-translate-y-[3.5px] -rotate-45" : ""}`} />
        </button>
      </div>
      {open && (
        <nav className="md:hidden bg-[#f6f5f1] border-t border-black/10 px-5 py-6 flex flex-col gap-5 text-2xl font-semibold">
          {links.map(([l, h]) => (
            <a key={h} href={h} onClick={() => setOpen(false)}>
              {l}
            </a>
          ))}
        </nav>
      )}
    </header>
  );
}

function Hero() {
  return (
    <section id="top" className="relative min-h-screen flex flex-col justify-end overflow-hidden px-5 md:px-10 pb-10 md:pb-14 pt-32">
      <div className="absolute right-[-20vmin] top-1/2 -translate-y-1/2 w-[110vmin] h-[110vmin] pointer-events-none">
        <div className="vortex absolute inset-0 rounded-full" />
        <div className="vortex-sharp absolute inset-0 rounded-full" />
      </div>
      <div className="relative">
        <p className="text-xs md:text-sm tracking-[0.3em] uppercase mb-6 md:mb-8 font-medium">Creative Label — Tokyo</p>
        <h1 className="font-extrabold tracking-[-0.04em] leading-[0.92] text-[13vw] md:text-[8.4vw]">
          <span className="line-mask"><span style={{ animationDelay: "0.1s" }}>A Creative Label for</span></span>
          <span className="line-mask"><span style={{ animationDelay: "0.25s" }}>Thoughtful Ideas</span></span>
          <span className="line-mask"><span style={{ animationDelay: "0.4s" }}>and Bold Expressions.</span></span>
        </h1>
        <div className="mt-10 md:mt-16 flex items-end justify-between border-t border-black/20 pt-5 text-xs md:text-sm font-medium tracking-wide uppercase">
          <span>Est. 2024</span>
          <span className="hidden md:block">Creative Direction &amp; Production</span>
          <span className="flex items-center gap-2">
            Scroll <span className="inline-block animate-bounce">↓</span>
          </span>
        </div>
      </div>
    </section>
  );
}

function Marquee() {
  const words = ["BRANDING", "VISUAL COMMUNICATION", "DIGITAL EXPERIENCES", "FILM", "PHOTOGRAPHY", "SPATIAL DESIGN", "EMERGING TECHNOLOGIES"];
  const row = [...words, ...words];
  return (
    <div className="bg-black text-[#f6f5f1] overflow-hidden py-5 border-y border-black">
      <div className="marquee flex w-max whitespace-nowrap">
        {[0, 1].map((k) => (
          <div key={k} className="flex">
            {row.map((w, i) => (
              <span key={i} className="text-2xl md:text-4xl font-bold tracking-tight mx-6 md:mx-10 flex items-center gap-6 md:gap-10">
                {w}
                <span className="inline-block w-2.5 h-2.5 rounded-full spectrum-bar" />
              </span>
            ))}
          </div>
        ))}
      </div>
    </div>
  );
}

function About() {
  return (
    <section id="about" className="px-5 md:px-10 py-24 md:py-40 grid md:grid-cols-12 gap-10">
      <Reveal className="md:col-span-3">
        <h2 className="text-xs tracking-[0.3em] uppercase font-semibold">About / 渦</h2>
      </Reveal>
      <div className="md:col-span-9 space-y-10">
        <Reveal>
          <p className="text-2xl md:text-5xl font-semibold leading-[1.2] tracking-tight">
            UZU is a Tokyo-based creative label providing creative direction and production for advertising and brand communication.
          </p>
        </Reveal>
        <div className="grid md:grid-cols-2 gap-8 text-[15px] md:text-base leading-relaxed text-black/70">
          <Reveal>
            <p>
              Great ideas take shape when the right people come together. We assemble teams of independent creators for each project, working across branding, visual communication, digital experiences, film, photography, spatial design, and emerging technologies.
            </p>
          </Reveal>
          <Reveal delay={120}>
            <p>
              More than producing creative work, we help shape how ideas are expressed, experienced, and remembered. We bring out creators' individuality and share their work with the world. Like a vortex (<em>uzu</em> in Japanese), creative work draws in creators, clients, and audiences, growing into a larger movement.
            </p>
          </Reveal>
        </div>
      </div>
    </section>
  );
}

function Spectrum() {
  return (
    <section className="relative px-5 md:px-10 pb-24 md:pb-40">
      <Reveal>
        <div className="relative h-[46vh] md:h-[70vh] rounded-[28px] overflow-hidden bg-black flex items-center justify-center">
          <div className="absolute w-[160%] aspect-square top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2">
            <div className="vortex absolute inset-0 rounded-full" style={{ animationDuration: "18s" }} />
          </div>
          <div className="absolute w-[90vmin] h-[90vmin] max-w-[900px] max-h-[900px]">
            <div className="vortex-sharp absolute inset-0 rounded-full" style={{ filter: "invert(1)" }} />
          </div>
          <span className="relative text-white text-[18vw] md:text-[14vw] font-extrabold tracking-[-0.05em] mix-blend-difference">SPECTRUM</span>
        </div>
      </Reveal>
    </section>
  );
}

function Services() {
  return (
    <section id="services" className="px-5 md:px-10 pb-24 md:pb-40">
      <Reveal>
        <div className="flex items-end justify-between mb-10 md:mb-16">
          <h2 className="text-5xl md:text-8xl font-extrabold tracking-[-0.04em]">Services</h2>
          <span className="text-xs tracking-[0.3em] uppercase font-semibold pb-2">08 Fields</span>
        </div>
      </Reveal>
      <div className="border-t border-black/20">
        {disciplines.map((d, i) => (
          <Reveal key={d.n} delay={i % 2 ? 60 : 0}>
            <div className="disc-row group grid md:grid-cols-12 gap-3 md:gap-8 py-7 md:py-9 border-b border-black/20 transition-all duration-500 hover:px-4 hover:bg-black/[0.03]">
              <span className="md:col-span-1 text-xs font-semibold tracking-widest pt-2 text-black/50">{d.n}</span>
              <h3 className="md:col-span-5 text-3xl md:text-5xl font-bold tracking-tight">{d.title}</h3>
              <div className="tags md:col-span-6 flex flex-wrap gap-x-5 gap-y-1 items-center text-sm md:text-base text-black/45 font-medium">
                {d.tags.map((t) => (
                  <span key={t}>{t}</span>
                ))}
              </div>
            </div>
          </Reveal>
        ))}
      </div>
    </section>
  );
}

function Strength() {
  return (
    <section id="strength" className="bg-black text-[#f6f5f1] px-5 md:px-10 py-24 md:py-40 rounded-t-[28px] md:rounded-t-[48px]">
      <Reveal>
        <h2 className="text-5xl md:text-[9vw] font-extrabold tracking-[-0.045em] leading-[0.95] mb-16 md:mb-28">
          PRODUCTION
          <br />
          STRENGTH
        </h2>
      </Reveal>
      <div className="grid md:grid-cols-2 gap-x-16 gap-y-14">
        {strengths.map((s, i) => (
          <Reveal key={s.t} delay={i * 90}>
            <div className="border-t border-white/25 pt-6">
              <span className="text-xs tracking-[0.3em] text-white/50 font-semibold">0{i + 1}</span>
              <h3 className="text-2xl md:text-3xl font-semibold tracking-tight mt-3 mb-4">{s.t}</h3>
              <p className="text-white/60 leading-relaxed max-w-md">{s.d}</p>
            </div>
          </Reveal>
        ))}
      </div>
    </section>
  );
}

function Company() {
  const rows: [string, ReactNode][] = [
    ["COMPANY", "UZU Inc."],
    ["FOUNDED", "August 6, 2024"],
    ["ADDRESS", "4F Kabutocho Dai-6 Hayama Building, 17-2 Nihonbashi Kabutocho, Chuo-ku, Tokyo 103-0026, Japan"],
    ["TEL", <a key="t" href="tel:+818056086317" className="underline underline-offset-4 hover:no-underline">+8180-5608-6317</a>],
    ["MAIL", <a key="m" href="mailto:contact@nzn.co.jp" className="underline underline-offset-4 hover:no-underline">contact@nzn.co.jp</a>],
  ];
  return (
    <section id="company" className="bg-[#f6f5f1] px-5 md:px-10 py-24 md:py-40 -mt-px">
      <Reveal>
        <h2 className="text-5xl md:text-8xl font-extrabold tracking-[-0.04em] mb-12 md:mb-20">Company</h2>
      </Reveal>
      <dl className="border-t border-black/20">
        {rows.map(([k, v], i) => (
          <Reveal key={k} delay={i * 50}>
            <div className="grid md:grid-cols-12 gap-2 md:gap-8 py-6 border-b border-black/20">
              <dt className="md:col-span-3 text-xs tracking-[0.3em] font-semibold pt-1 text-black/50">{k}</dt>
              <dd className="md:col-span-9 text-lg md:text-2xl font-medium tracking-tight">{v}</dd>
            </div>
          </Reveal>
        ))}
      </dl>
    </section>
  );
}

function Contact() {
  return (
    <section id="contact" className="relative overflow-hidden bg-black text-[#f6f5f1] px-5 md:px-10 py-28 md:py-44 text-center">
      <div className="absolute inset-0 flex items-center justify-center pointer-events-none opacity-70">
        <div className="vortex w-[140vmin] h-[140vmin] rounded-full" style={{ animationDuration: "40s" }} />
      </div>
      <div className="relative">
        <Reveal>
          <p className="text-xs tracking-[0.3em] uppercase font-semibold mb-8">Let's make something</p>
          <a
            href="mailto:contact@nzn.co.jp"
            className="inline-block text-[11vw] md:text-[8vw] font-extrabold tracking-[-0.045em] leading-none hover:italic transition-all"
          >
            Get in touch →
          </a>
          <p className="mt-8 text-white/70">contact@nzn.co.jp</p>
        </Reveal>
      </div>
    </section>
  );
}

function Footer() {
  return (
    <footer className="bg-black text-white/60 px-5 md:px-10 py-8 flex flex-col md:flex-row gap-3 justify-between text-xs tracking-wide border-t border-white/10">
      <span className="text-white text-xl font-extrabold tracking-tight">UZU</span>
      <span>Kabutocho, Nihonbashi, Chuo-ku, Tokyo</span>
      <span>© 2024–{new Date().getFullYear()} UZU Inc. All rights reserved.</span>
    </footer>
  );
}

export default function App() {
  return (
    <>
      <div className="fixed top-0 left-0 right-0 h-[3px] z-[60] spectrum-bar" />
      <Header />
      <main>
        <Hero />
        <Marquee />
        <About />
        <Spectrum />
        <Services />
        <Strength />
        <Company />
        <Contact />
      </main>
      <Footer />
    </>
  );
}
