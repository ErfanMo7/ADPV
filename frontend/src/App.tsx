import Layout from "./components/Layout";
import ProjectShowcase from "./components/ProjectShowcase";
import ClauseImportanceTab from "./components/ClauseImportanceTab";

function App() {
  return (
    <Layout>
      <ProjectShowcase />

      <section
        id="prototype"
        className="mx-auto mt-24 max-w-5xl scroll-mt-28 border-t border-slate-200 px-4 pt-16 sm:px-6"
      >
        <p className="text-xs font-semibold uppercase tracking-widest text-slate-500">Working prototype</p>
        <h2 className="mt-2 font-serif text-2xl font-semibold tracking-tight text-slate-900 sm:text-3xl">
          Clause explorer &amp; KPI reasoning
        </h2>
        <p className="mt-3 max-w-2xl text-base leading-relaxed text-slate-600">
          Interactive slice of the pipeline: clause importance ranked against project KPIs, standards alignment, and
          constrained logic generation for review. Requires the local API when demoing live data.
        </p>
        <div className="mt-10">
          <ClauseImportanceTab />
        </div>
      </section>
    </Layout>
  );
}

export default App;
