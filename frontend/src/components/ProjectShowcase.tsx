import type { ReactNode } from "react";
import KnowledgeGraphHero from "./KnowledgeGraphHero";

const architectureStages = [
  {
    title: "Documents",
    lines: ["Construction agreements, exhibits, correspondence, and workflow artifacts in heterogeneous formats."],
  },
  {
    title: "Extraction",
    lines: [
      "LLM-assisted segmentation with structured parsing for clause-level units and fields.",
      "Outputs are typed candidates—not final truth—until downstream control gates pass.",
    ],
  },
  {
    title: "Alignment",
    lines: [
      "Mapping to standards, categories, and a maintained taxonomy / ontology slice.",
      "Normalization bridges vendor-specific language to comparable structured representations.",
    ],
  },
  {
    title: "KPI reasoning",
    lines: [
      "Clauses linked to project KPIs with explicit impact logic and constraint rules.",
      "Reasoning stays bounded: rules and mappings define what can be inferred where.",
    ],
  },
  {
    title: "Outputs",
    lines: [
      "Discrepancy detection vs reference standards, structured recommendations, audit-friendly traces.",
      "Explainable analysis: which clause, which rule, which KPI path produced a given conclusion.",
    ],
  },
];

const evolution = [
  {
    v: "v1",
    title: "Clause extraction",
    detail:
      "Segment contracts into clause units with basic metadata. Established a foundation for anything downstream—without claiming full semantic fidelity yet.",
  },
  {
    v: "v2",
    title: "Taxonomy & normalization",
    detail:
      "Introduced a clause taxonomy and normalization pass so categories were stable across documents and teams could compare like-with-like.",
  },
  {
    v: "v3",
    title: "Standards alignment & discrepancy detection",
    detail:
      "Compared aligned clauses to reference standards, surfaced gaps and conflicts, and fed structured remediation candidates into review—not raw text dumps.",
  },
  {
    v: "v4",
    title: "KPI-linked reasoning",
    detail:
      "Connected clauses to macro project KPIs with explicit weighting and contribution logic so prioritization reflected engineering impact, not only retrieval rank.",
  },
  {
    v: "v5",
    title: "Robustness & validation",
    detail:
      "Layered validation, confidence signals, and evaluation harnesses (retrieval, classification, end-to-end probes). Shifted from demos to measured behavior.",
  },
];

function SectionTitle({
  id,
  eyebrow,
  title,
  children,
}: {
  id: string;
  eyebrow?: string;
  title: string;
  children?: ReactNode;
}) {
  return (
    <div id={id} className="scroll-mt-28">
      {eyebrow && (
        <p className="mb-2 text-xs font-semibold uppercase tracking-widest text-slate-500">{eyebrow}</p>
      )}
      <h2 className="font-serif text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">{title}</h2>
      {children && <div className="mt-3 text-slate-600">{children}</div>}
    </div>
  );
}

function CodeBlock({ title, code }: { title: string; code: string }) {
  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-slate-950 shadow-sm">
      <div className="border-b border-slate-800 px-4 py-2 text-xs font-medium text-slate-400">{title}</div>
      <pre className="overflow-x-auto p-4 text-xs leading-relaxed text-slate-100 sm:text-sm">
        <code>{code}</code>
      </pre>
    </div>
  );
}

export default function ProjectShowcase() {
  return (
    <>
      {/* 1. Hero — animated knowledge-graph field */}
      <section id="hero" className="scroll-mt-28">
        <KnowledgeGraphHero>
          <div className="max-w-3xl space-y-6">
            <p className="text-xs font-semibold uppercase tracking-[0.2em] text-cyan-400/90">Applied AI systems</p>
            <h1 className="font-serif text-4xl font-semibold leading-tight tracking-tight text-white sm:text-5xl sm:leading-tight">
              Controlled AI for Structured Contract Intelligence
            </h1>
            <p className="text-lg leading-relaxed text-slate-300 sm:text-xl">
              From unstructured construction documents to knowledge graphs and KPI-driven reasoning.
            </p>
            <p className="max-w-2xl text-base leading-relaxed text-slate-400">
              I design AI systems that transform complex project documents into structured, constrained, and explainable
              decision-support pipelines.
            </p>
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">
              Ontology-shaped graph · constrained extraction · traceable inference
            </p>
            <div className="flex flex-wrap gap-3 pt-2">
              <a
                href="#architecture"
                className="inline-flex items-center justify-center rounded-lg bg-cyan-400 px-5 py-2.5 text-sm font-semibold text-slate-950 transition-colors hover:bg-cyan-300 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-cyan-300"
              >
                View system architecture
              </a>
              <a
                href="#implementation"
                className="inline-flex items-center justify-center rounded-lg border border-white/20 bg-white/5 px-5 py-2.5 text-sm font-medium text-slate-100 backdrop-blur-sm transition-colors hover:border-white/30 hover:bg-white/10 focus-visible:outline focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-slate-400"
              >
                See implementation highlights
              </a>
            </div>
          </div>
        </KnowledgeGraphHero>
      </section>

      <div className="mx-auto max-w-5xl space-y-24 px-4 pt-16 sm:px-6">
      {/* 2. Problem */}
      <section className="space-y-6 rounded-2xl border border-slate-200 bg-white p-8 shadow-sm sm:p-10">
        <SectionTitle id="problem" eyebrow="Motivation" title="Why controlled structure matters" />
        <ul className="grid gap-4 text-slate-600 sm:grid-cols-2">
          <li className="rounded-lg border border-slate-100 bg-slate-50/80 p-4">
            <strong className="font-medium text-slate-800">Fragmented project data</strong>
            <span className="mt-1 block text-sm leading-relaxed">
              Contracts, exhibits, RFIs, and workflows hold overlapping truth in incompatible places—nothing aggregates
              into a single reasoning surface without structure.
            </span>
          </li>
          <li className="rounded-lg border border-slate-100 bg-slate-50/80 p-4">
            <strong className="font-medium text-slate-800">Extraction is not enough</strong>
            <span className="mt-1 block text-sm leading-relaxed">
              Many systems stop at text span retrieval. That helps search; it does not give you comparable entities,
              standards alignment, or KPI-grounded conclusions.
            </span>
          </li>
          <li className="rounded-lg border border-slate-100 bg-slate-50/80 p-4">
            <strong className="font-medium text-slate-800">LLMs need boundaries</strong>
            <span className="mt-1 block text-sm leading-relaxed">
              Unconstrained generation drifts. The hard problem is not prompting—it is enforcing schemas, rules, and
              review boundaries so outputs stay usable in engineering workflows.
            </span>
          </li>
          <li className="rounded-lg border border-slate-100 bg-slate-50/80 p-4">
            <strong className="font-medium text-slate-800">Structured reasoning is the product</strong>
            <span className="mt-1 block text-sm leading-relaxed">
              The goal is a modular pipeline: extract → align → reason under KPI logic → validate—so conclusions are
              traceable and revisable, not hallucinated narratives.
            </span>
          </li>
        </ul>
      </section>

      {/* 3. Architecture */}
      <section className="space-y-8">
        <SectionTitle
          id="architecture"
          eyebrow="Pipeline"
          title="System architecture"
        >
          <p className="max-w-2xl text-base leading-relaxed">
            End-to-end flow from raw documents to governed outputs. Each stage adds constraints the next stage can
            depend on.
          </p>
        </SectionTitle>

        <div className="relative rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
          <div className="mb-8 flex flex-wrap items-center justify-center gap-2 text-center text-sm font-medium text-slate-700 sm:gap-3">
            {["Documents", "Extraction", "Alignment", "KPI reasoning", "Outputs"].map((label, i) => (
              <span key={label} className="flex items-center gap-2">
                <span className="rounded-md bg-slate-100 px-3 py-1.5 text-slate-800">{label}</span>
                {i < 4 && <span className="hidden text-slate-400 sm:inline" aria-hidden="true">→</span>}
                {i < 4 && <span className="text-slate-400 sm:hidden">↓</span>}
              </span>
            ))}
          </div>
          <div className="grid gap-4 sm:grid-cols-2">
            {architectureStages.map((s) => (
              <div key={s.title} className="rounded-xl border border-slate-100 bg-slate-50/50 p-5">
                <h3 className="font-semibold text-slate-900">{s.title}</h3>
                <ul className="mt-2 space-y-2 text-sm leading-relaxed text-slate-600">
                  {s.lines.map((line) => (
                    <li key={line} className="flex gap-2">
                      <span className="mt-2 h-1 w-1 shrink-0 rounded-full bg-slate-400" aria-hidden />
                      <span>{line}</span>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* 4. Evolution */}
      <section className="space-y-8">
        <SectionTitle id="evolution" eyebrow="Iterations" title="How the system evolved">
          <p className="max-w-2xl text-base leading-relaxed">
            Deliberate increments: each version tightened structure, evaluation, or governance—not feature churn for
            its own sake.
          </p>
        </SectionTitle>
        <ol className="relative space-y-0 border-l border-slate-200 pl-8 sm:pl-10">
          {evolution.map((item, idx) => (
            <li key={item.v} className="relative pb-10 last:pb-0">
              <span
                className="absolute -left-[1.125rem] top-1 flex h-6 w-6 items-center justify-center rounded-full border border-slate-200 bg-white text-xs font-bold text-slate-700 sm:-left-[1.375rem] sm:h-7 sm:w-7"
                aria-hidden
              >
                {idx + 1}
              </span>
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
                <div className="flex flex-wrap items-baseline gap-2">
                  <span className="rounded bg-slate-900 px-2 py-0.5 text-xs font-semibold text-white">{item.v}</span>
                  <h3 className="font-semibold text-slate-900">{item.title}</h3>
                </div>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{item.detail}</p>
              </div>
            </li>
          ))}
        </ol>
      </section>

      {/* 5. Guardrails */}
      <section className="space-y-8 rounded-2xl border border-slate-200 bg-white p-8 shadow-sm sm:p-10">
        <SectionTitle id="guardrails" eyebrow="Trust & control" title="Controlled AI and guardrails">
          <p className="max-w-2xl text-base leading-relaxed">
            LLMs assist extraction and drafting, but the system does not treat model text as ground truth. Control lives
            in taxonomy, rules, alignment, and validation—not in a larger prompt.
          </p>
        </SectionTitle>

        <blockquote className="border-l-4 border-slate-900 pl-5 font-serif text-lg italic text-slate-800">
          Separate generation from control.
        </blockquote>

        <ul className="grid gap-3 sm:grid-cols-2">
          {[
            "Model outputs pass through clause taxonomy checks; ill-typed or out-of-vocabulary labels are flagged or routed for review.",
            "KPI mapping rules constrain inference: only registered impact paths can influence scores and rankings.",
            "Standards alignment supplies canonical structure—what “comparable” means across clauses and sources.",
            "Validation layers (schema checks, consistency probes, confidence thresholds) suppress or downgrade unstable results.",
            "Human review sits on explicit queues for high-severity discrepancies and low-confidence extractions.",
          ].map((text) => (
            <li key={text} className="flex gap-3 text-sm leading-relaxed text-slate-600">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-slate-900" aria-hidden />
              <span>{text}</span>
            </li>
          ))}
        </ul>

        <div className="rounded-xl border border-amber-200/80 bg-amber-50/50 p-5">
          <h3 className="text-sm font-semibold text-slate-900">Dynamic ontology / schema behavior</h3>
          <p className="mt-2 text-sm leading-relaxed text-slate-600">
            When new concepts appear in documents, the system maps them to existing types, normalizes surface forms, or
            proposes additions under explicit governance—schema evolution is{" "}
            <em className="not-italic font-medium text-slate-800">controlled</em>, not an unconstrained model freestyle.
          </p>
        </div>
      </section>

      {/* 6. Implementation */}
      <section className="space-y-8">
        <SectionTitle id="implementation" eyebrow="Engineering" title="Implementation highlights">
          <p className="max-w-2xl text-base leading-relaxed">
            Representative patterns from the pipeline—illustrative snippets, not a full repository dump.
          </p>
        </SectionTitle>

        <div className="space-y-6">
          <div>
            <p className="mb-3 text-sm font-medium text-slate-700">Mapping clauses to KPIs under constraints</p>
            <CodeBlock
              title="kpi_link.py (illustrative)"
              code={`def link_clause_to_kpis(clause: ClauseSpan, registry: KPIRegistry) -> KPIReasoningResult:
    """Only registered edges may contribute; unknown labels never silently propagate."""
    typed = taxonomy.normalize(clause.category)
    edges = registry.edges_for(typed, clause.standard_alignment_ids)
    contributions = {
        kpi: impact_rule.score(e, clause.metrics_hint)
        for e in edges
        for kpi in e.target_kpis
        if impact_rule.applies(e, clause)
    }
    return KPIReasoningResult(contributions, trace=build_trace(edges))`}
            />
          </div>

          <div>
            <p className="mb-3 text-sm font-medium text-slate-700">Pipeline execution (modular stages)</p>
            <CodeBlock
              title="run_pipeline (illustrative)"
              code={`pipeline = (
    DocumentIngestStage()
    >> ClauseExtractStage(llm=bounded_extractor, post_parse=structural_validator)
    >> AlignmentStage(standards_index=standards, ontology=taxonomy_snapshot)
    >> KPIReasoningStage(rules=impact_rules)
    >> OutputStage(discrepancy=diff_engine, explainer=trace_builder)
)
report = pipeline.run(doc_bundle, governance=governance_profile)`}
            />
          </div>

          <div>
            <p className="mb-3 text-sm font-medium text-slate-700">Robustness gate example</p>
            <CodeBlock
              title="validation (illustrative)"
              code={`def admit_extraction(candidate: ClauseCandidate, gate: ValidationGate) -> AdmitResult:
    if candidate.confidence < gate.floor:
        return AdmitResult.HOLD_FOR_REVIEW
    if not taxonomy.covers(candidate.proposed_labels):
        return AdmitResult.ESCALATE_ONTOLOGY
    if standards_hook inconsistent with candidate.alignment:
        return AdmitResult.REPAIR_OR_REJECT
    return AdmitResult.ACCEPT`}
            />
          </div>
        </div>
      </section>

      {/* 7. Research validation */}
      <section className="space-y-8 rounded-2xl border border-slate-200 bg-white p-8 shadow-sm sm:p-10">
        <SectionTitle id="validation" eyebrow="Evidence" title="Research validation">
          <p className="max-w-2xl text-base leading-relaxed">
            Evaluation focused on retrieval quality, classification stability, and realistic query behavior—not vanity
            demos.
          </p>
        </SectionTitle>

        <div className="grid gap-4 sm:grid-cols-2">
          <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-5">
            <h3 className="text-sm font-semibold text-slate-900">Retrieval</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Hybrid RAG improved retrieval versus a dense-only baseline by roughly <strong className="font-medium text-slate-800">2×</strong> on the internal harness;{" "}
              <strong className="font-medium text-slate-800">F1@5 ≈ 0.64</strong> vs. <strong className="font-medium text-slate-800">~0.32</strong> baseline in the same setting.
            </p>
          </div>
          <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-5">
            <h3 className="text-sm font-semibold text-slate-900">Dataset scale</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              <strong className="font-medium text-slate-800">346</strong> annotated clauses and{" "}
              <strong className="font-medium text-slate-800">23</strong> practitioner-style queries designed to stress realistic contract Q&amp;A—not toy prompts.
            </p>
          </div>
          <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-5">
            <h3 className="text-sm font-semibold text-slate-900">Clause typing</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Clause classification held near <strong className="font-medium text-slate-800">F1 ≈ 0.89</strong>, supporting stable downstream KPI and alignment steps.
            </p>
          </div>
          <div className="rounded-xl border border-slate-100 bg-slate-50/80 p-5">
            <h3 className="text-sm font-semibold text-slate-900">Code-shaped outputs</h3>
            <p className="mt-2 text-sm leading-relaxed text-slate-600">
              Logic generation was partially successful but exposed <strong className="font-medium text-slate-800">consistency and safety limits</strong>—reinforcing that reliable automation needs schemas, tests, and human gates—not raw LLM output.
            </p>
          </div>
        </div>

        <p className="text-sm font-medium text-slate-800">
          Takeaway: trustworthy applied AI in this domain is a structured, constrained, evaluated pipeline—not an
          unconstrained chat layer over PDFs.
        </p>
      </section>

      {/* 8. Professional note */}
      <section
        id="professional-note"
        className="scroll-mt-28 rounded-xl border border-slate-200 bg-slate-100/60 px-6 py-5 text-center text-sm leading-relaxed text-slate-600"
      >
        Portions of the broader system are part of ongoing research and development—including provisional patent and IP
        work. The materials here emphasize shareable architecture, evaluation results, and implementation patterns rather
        than undisclosed components.
      </section>
      </div>
    </>
  );
}
