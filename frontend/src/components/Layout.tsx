import { ReactNode } from "react";

const NAV = [
  { href: "#architecture", label: "Architecture" },
  { href: "#evolution", label: "Evolution" },
  { href: "#guardrails", label: "Guardrails" },
  { href: "#implementation", label: "Implementation" },
  { href: "#validation", label: "Validation" },
  { href: "#prototype", label: "Prototype" },
];

interface LayoutProps {
  children: ReactNode;
}

export default function Layout({ children }: LayoutProps) {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 font-sans antialiased">
      <header className="sticky top-0 z-50 border-b border-slate-200/80 bg-white/90 backdrop-blur-md">
        <div className="mx-auto flex max-w-5xl flex-wrap items-center justify-between gap-3 px-4 py-3 sm:px-6">
          <div className="text-sm font-semibold tracking-tight text-slate-800">
            Controlled AI · Construction intelligence
          </div>
          <nav className="flex flex-wrap items-center gap-x-4 gap-y-1 text-xs font-medium text-slate-600 sm:text-sm">
            {NAV.map(({ href, label }) => (
              <a
                key={href}
                href={href}
                className="rounded px-1 py-0.5 transition-colors hover:text-slate-900 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-400"
              >
                {label}
              </a>
            ))}
          </nav>
        </div>
      </header>
      <main className="w-full pb-20">{children}</main>
    </div>
  );
}
