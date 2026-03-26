import { type ReactNode, useLayoutEffect, useRef } from "react";

type GraphNode = {
  label: string;
  nx: number;
  ny: number;
  radius: number;
};

/** Static SVG mesh — always visible even if canvas is late or blocked. */
function GraphSvgBackdrop() {
  return (
    <svg
      className="pointer-events-none absolute inset-0 h-full w-full text-cyan-400/25"
      xmlns="http://www.w3.org/2000/svg"
      viewBox="0 0 1000 750"
      preserveAspectRatio="xMidYMid slice"
      aria-hidden
    >
      <defs>
        <linearGradient id="kg-line" x1="0%" y1="0%" x2="100%" y2="100%">
          <stop offset="0%" stopColor="currentColor" stopOpacity="0.45" />
          <stop offset="100%" stopColor="currentColor" stopOpacity="0.08" />
        </linearGradient>
      </defs>
      {/* Wide graph — normalized 0–1000 coords, viewBox expands on small screens */}
      <g stroke="url(#kg-line)" strokeWidth="1.1" fill="none">
        <line x1="80" y1="280" x2="220" y2="420" />
        <line x1="80" y1="280" x2="150" y2="620" />
        <line x1="220" y1="420" x2="380" y2="240" />
        <line x1="220" y1="420" x2="520" y2="480" />
        <line x1="380" y1="240" x2="660" y2="320" />
        <line x1="520" y1="480" x2="660" y2="320" />
        <line x1="520" y1="480" x2="780" y2="420" />
        <line x1="660" y1="320" x2="880" y2="200" />
        <line x1="660" y1="320" x2="720" y2="620" />
        <line x1="720" y1="620" x2="420" y2="680" />
        <line x1="520" y1="180" x2="660" y2="320" />
      </g>
      <g fill="currentColor">
        <circle cx="80" cy="280" r="5" className="text-cyan-300/90" />
        <circle cx="220" cy="420" r="6" className="text-cyan-200" />
        <circle cx="380" cy="240" r="5" className="text-cyan-300/90" />
        <circle cx="520" cy="480" r="5" className="text-cyan-300/90" />
        <circle cx="660" cy="320" r="6" className="text-cyan-200" />
        <circle cx="780" cy="420" r="6" className="text-sky-300" />
        <circle cx="880" cy="200" r="4" className="text-cyan-400/80" />
        <circle cx="720" cy="620" r="4" className="text-cyan-400/80" />
        <circle cx="420" cy="680" r="5" className="text-cyan-300/90" />
        <circle cx="150" cy="620" r="3.5" className="text-cyan-500/70" />
        <circle cx="520" cy="180" r="3.5" className="text-cyan-500/70" />
      </g>
    </svg>
  );
}

/**
 * Full-bleed hero with an animated knowledge-graph field (mesh nodes + edges).
 */
export default function KnowledgeGraphHero({ children }: { children: ReactNode }) {
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const containerRef = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const canvas = canvasRef.current;
    const container = containerRef.current;
    if (!canvas || !container) return;

    const ctx = canvas.getContext("2d");
    if (!ctx) return;

    const reducedMotion = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

    const nodes: GraphNode[] = [
      { label: "Document", nx: 0.08, ny: 0.32, radius: 3.5 },
      { label: "Clause", nx: 0.22, ny: 0.58, radius: 4.5 },
      { label: "Taxonomy", nx: 0.38, ny: 0.28, radius: 4 },
      { label: "Standard", nx: 0.52, ny: 0.62, radius: 4 },
      { label: "Ontology", nx: 0.66, ny: 0.36, radius: 3.5 },
      { label: "KPI", nx: 0.78, ny: 0.55, radius: 5 },
      { label: "Rule", nx: 0.88, ny: 0.22, radius: 3.5 },
      { label: "Validation", nx: 0.72, ny: 0.78, radius: 3.5 },
      { label: "Output", nx: 0.42, ny: 0.82, radius: 4 },
      { label: "RAG index", nx: 0.15, ny: 0.78, radius: 3 },
      { label: "Discrepancy", nx: 0.58, ny: 0.18, radius: 3 },
    ];

    const edges: [number, number][] = [
      [0, 1],
      [0, 9],
      [1, 2],
      [1, 3],
      [2, 4],
      [3, 10],
      [4, 5],
      [5, 6],
      [6, 7],
      [7, 8],
      [1, 8],
      [3, 5],
      [9, 1],
      [10, 5],
      [4, 7],
    ];

    let raf = 0;
    const start = performance.now();

    const resize = () => {
      const dpr = Math.min(window.devicePixelRatio || 1, 2);
      const { width, height } = container.getBoundingClientRect();
      if (width < 2 || height < 2) return;
      canvas.width = Math.floor(width * dpr);
      canvas.height = Math.floor(height * dpr);
      canvas.style.width = `${width}px`;
      canvas.style.height = `${height}px`;
      ctx.setTransform(dpr, 0, 0, dpr, 0, 0);
    };

    const drawFrame = (now: number) => {
      const { width, height } = container.getBoundingClientRect();

      // Keep the loop alive until layout gives real dimensions (fixes blank canvas on first paint).
      if (width < 2 || height < 2) {
        if (!reducedMotion) raf = requestAnimationFrame(drawFrame);
        return;
      }

      const t = reducedMotion ? 0 : (now - start) / 1000;

      const padX = Math.min(48, width * 0.06);
      const padY = Math.min(40, height * 0.08);
      const innerW = width - padX * 2;
      const innerH = height - padY * 2;

      const positions = nodes.map((n, i) => {
        const bx = padX + n.nx * innerW;
        const by = padY + n.ny * innerH;
        const ox = reducedMotion ? 0 : Math.sin(t * 0.42 + i * 0.9) * (4 + (i % 3));
        const oy = reducedMotion ? 0 : Math.cos(t * 0.33 + i * 0.65) * (3 + (i % 4));
        return { x: bx + ox, y: by + oy, node: n };
      });

      const grad = ctx.createLinearGradient(0, 0, width, height);
      grad.addColorStop(0, "#020617");
      grad.addColorStop(0.45, "#0c1222");
      grad.addColorStop(1, "#020617");
      ctx.fillStyle = grad;
      ctx.fillRect(0, 0, width, height);

      const vignette = ctx.createRadialGradient(
        width * 0.5,
        height * 0.45,
        Math.min(width, height) * 0.15,
        width * 0.5,
        height * 0.5,
        Math.max(width, height) * 0.72
      );
      vignette.addColorStop(0, "rgba(2, 6, 23, 0)");
      vignette.addColorStop(1, "rgba(2, 6, 23, 0.85)");
      ctx.fillStyle = vignette;
      ctx.fillRect(0, 0, width, height);

      ctx.strokeStyle = "rgba(34, 211, 238, 0.06)";
      ctx.lineWidth = 1;
      const step = 48;
      for (let x = (t * 12) % step; x < width; x += step) {
        ctx.beginPath();
        ctx.moveTo(x, 0);
        ctx.lineTo(x, height);
        ctx.stroke();
      }
      for (let y = (-t * 10) % step; y < height; y += step) {
        ctx.beginPath();
        ctx.moveTo(0, y);
        ctx.lineTo(width, y);
        ctx.stroke();
      }

      edges.forEach(([a, b], ei) => {
        const p0 = positions[a];
        const p1 = positions[b];
        if (!p0 || !p1) return;
        const pulse = reducedMotion ? 0.18 : 0.12 + 0.08 * Math.sin(t * 1.2 + ei * 0.4);
        ctx.strokeStyle = `rgba(34, 211, 238, ${pulse})`;
        ctx.lineWidth = reducedMotion ? 1.2 : 1.2 + 0.4 * Math.sin(t * 0.8 + ei);
        ctx.beginPath();
        ctx.moveTo(p0.x, p0.y);
        ctx.lineTo(p1.x, p1.y);
        ctx.stroke();
      });

      positions.forEach(({ x, y, node }, i) => {
        const glowR = node.radius * 4.5;
        const rg = ctx.createRadialGradient(x, y, 0, x, y, glowR);
        rg.addColorStop(0, "rgba(125, 211, 252, 0.5)");
        rg.addColorStop(0.45, "rgba(34, 211, 238, 0.14)");
        rg.addColorStop(1, "rgba(34, 211, 238, 0)");
        ctx.fillStyle = rg;
        ctx.beginPath();
        ctx.arc(x, y, glowR, 0, Math.PI * 2);
        ctx.fill();

        ctx.fillStyle = reducedMotion ? "#e2e8f0" : `rgba(226, 232, 240, ${0.88 + 0.1 * Math.sin(t * 2 + i)})`;
        ctx.beginPath();
        ctx.arc(x, y, node.radius, 0, Math.PI * 2);
        ctx.fill();

        ctx.font = "600 10px DM Sans, system-ui, sans-serif";
        ctx.fillStyle = "rgba(148, 163, 184, 0.95)";
        ctx.textAlign = "center";
        ctx.textBaseline = "top";
        ctx.fillText(node.label, x, y + node.radius + 6);
      });

      if (!reducedMotion) {
        raf = requestAnimationFrame(drawFrame);
      }
    };

    const ro = new ResizeObserver(() => {
      resize();
      if (reducedMotion) {
        drawFrame(start);
      }
    });
    ro.observe(container);
    resize();

    if (reducedMotion) {
      drawFrame(start);
    } else {
      raf = requestAnimationFrame(drawFrame);
    }

    return () => {
      cancelAnimationFrame(raf);
      ro.disconnect();
    };
  }, []);

  return (
    <div
      ref={containerRef}
      className="relative isolate w-full overflow-hidden bg-slate-950"
      style={{ minHeight: "min(92vh, 720px)" }}
    >
      <div className="pointer-events-none absolute inset-0 z-0" aria-hidden>
        <GraphSvgBackdrop />
      </div>
      <canvas
        ref={canvasRef}
        className="pointer-events-none absolute inset-0 z-[1] block h-full w-full mix-blend-screen opacity-90"
        aria-hidden
      />
      <div
        className="pointer-events-none absolute inset-0 z-[2] bg-gradient-to-b from-cyan-950/15 via-transparent to-slate-950"
        aria-hidden
      />
      <div
        className="relative z-10 mx-auto flex max-w-5xl flex-col justify-center px-4 py-16 sm:px-6 sm:py-24"
        style={{ minHeight: "min(92vh, 720px)" }}
      >
        {children}
      </div>
    </div>
  );
}
