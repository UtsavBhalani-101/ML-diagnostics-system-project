"use client";

import { 
  Database, Target, Activity, Zap, Shield, Cpu, PlayCircle
} from "lucide-react";

export default function HowItWorksPage() {
  const steps = [
    {
      id: "DATA_UPLOADED",
      title: "Data Loading & Validation",
      icon: <Database className="size-5" />,
      desc: "Dataset is validated for shape, size, and type mapping. A session environment is created.",
    },
    {
      id: "TARGET_SELECTED",
      title: "Target Column Config",
      icon: <Target className="size-5" />,
      desc: "Target prediction variable is isolated to partition context for structural scans.",
    },
    {
      id: "LAYER_1",
      title: "Structural Triage",
      icon: <Activity className="size-5" />,
      desc: "System evaluates global metrics: extreme missingness, duplicate densities, and degenerate global constant features.",
    },
    {
      id: "LAYER_2",
      title: "Feature-Level Scans",
      icon: <Zap className="size-5" />,
      desc: "Phase A and B testing of continuous numeric paths. Capturing distributional bounds and outlier thresholds.",
    },
    {
      id: "LAYER_3",
      title: "Contextual Recommendations",
      icon: <Shield className="size-5" />,
      desc: "Concrete remediation paths are synthesized for the user based on previous anomalies.",
    },
    {
      id: "LAYER_4",
      title: "Verdict Generation",
      icon: <Cpu className="size-5" />,
      desc: "Centralized policy engine assigns an execution slip (BLOCK, WARNING, PROCEED).",
    },
    {
      id: "LAYER_5",
      title: "Conditional Modeling",
      icon: <PlayCircle className="size-5" />,
      desc: "Execution runs automatically, respecting Layer 4 boundaries and policies.",
    },
  ];

  return (
    <main className="flex-grow flex flex-col relative min-h-screen overflow-hidden">
      {/* Background Effect */}
      <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />
      <div className="absolute inset-0 flex items-center justify-center z-0">
         <div className="h-[40rem] w-[40rem] bg-indigo-500/10 blur-[120px] rounded-full pointer-events-none"></div>
      </div>

      <section className="relative z-10 flex flex-col items-center py-20 px-6 max-w-5xl mx-auto w-full">
        <div className="text-center mb-16">
          <h1 className="text-4xl md:text-5xl font-bold tracking-tight mb-4 text-foreground font-mono">
            How It Works
          </h1>
          <p className="text-base text-muted-foreground font-mono max-w-2xl mx-auto">
            A linear progression ensuring dataset validity over brute-forced ML execution.
          </p>
        </div>

        <div className="relative border-l border-primary/20 ml-4 md:ml-0 md:pl-0 w-full md:max-w-3xl space-y-12">
          {steps.map((step, idx) => (
            <div key={idx} className="relative pl-8 md:pl-0 md:flex md:items-start md:gap-8 group">
              {/* Dot mapping */}
              <div className="absolute left-[-5px] md:relative md:left-auto size-2.5 rounded-full bg-primary ring-4 ring-primary/20 md:mt-1.5 transition-all group-hover:scale-125 group-hover:ring-primary/40 shrink-0" />
              
              <div className="md:w-full bg-card/40 border border-border rounded-xl p-5 backdrop-blur-sm transition-colors hover:border-primary/50 hover:bg-card/60">
                <div className="flex items-center gap-3 mb-2">
                  <div className="p-2 bg-primary/10 rounded-lg text-primary">
                    {step.icon}
                  </div>
                  <h3 className="text-lg font-semibold text-foreground tracking-tight">{step.title}</h3>
                  <span className="ml-auto text-xs font-mono px-2 py-1 rounded bg-secondary/50 text-muted-foreground hidden sm:block">
                    {step.id}
                  </span>
                </div>
                <p className="text-sm text-foreground/70 font-mono leading-relaxed pl-12">
                  {step.desc}
                </p>
              </div>
            </div>
          ))}
        </div>
      </section>
    </main>
  );
}
