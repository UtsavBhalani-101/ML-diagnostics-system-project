"use client";

import { AlertTriangle, Fingerprint, Lock, Cpu, Server } from "lucide-react";

export default function DocsPage() {
  return (
    <main className="flex-grow flex flex-col relative min-h-screen bg-background">
      <div className="absolute inset-0 bg-grid-pattern pointer-events-none opacity-20" />

      <section className="relative z-10 flex flex-col py-20 px-6 max-w-5xl mx-auto w-full">
        <div className="mb-12 border-b border-border pb-8">
          <h1 className="text-4xl font-bold tracking-tight mb-4 text-foreground font-mono uppercase">
            Documentation
          </h1>
          <p className="text-base text-muted-foreground font-mono">
            Core concepts, architecture design, and technical policies of the Engine.
          </p>
        </div>

        {/* 1. Core Principles */}
        <div className="mb-16">
          <h2 className="text-2xl font-semibold mb-6 text-foreground flex items-center gap-2">
            <Lock className="size-5 text-primary" /> Philosophy & Policy
          </h2>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
            <div className="bg-card/40 border border-border p-5 rounded-lg">
              <h3 className="font-mono text-sm font-semibold mb-2">Diagnostic-First</h3>
              <p className="text-sm text-muted-foreground">Modeling isn't a default step. It is earned through passing structural health checks.</p>
            </div>
            <div className="bg-card/40 border border-border p-5 rounded-lg">
              <h3 className="font-mono text-sm font-semibold mb-2">Idempotent Session Flow</h3>
              <p className="text-sm text-muted-foreground">State operations are sequential. One active dataset per locked diagnostic session flow.</p>
            </div>
            <div className="bg-card/40 border border-border p-5 rounded-lg">
              <h3 className="font-mono text-sm font-semibold mb-2">Centralized Decision</h3>
              <p className="text-sm text-muted-foreground">Components extract insights independently, but execution constraints are determined universally at Layer 4.</p>
            </div>
          </div>
        </div>

        {/* 2. Layer Analysis */}
        <div className="mb-16">
          <h2 className="text-2xl font-semibold mb-6 text-foreground flex items-center gap-2">
            <Server className="size-5 text-primary" /> Multi-Layer Diagnostics
          </h2>
          <div className="space-y-4">
            <div className="border border-border bg-card/30 p-5 rounded-xl">
              <div className="flex justify-between items-center mb-2">
                <h3 className="text-base font-semibold">Layer 1: Global Heuristics</h3>
                <span className="text-xs px-2 py-1 bg-secondary rounded text-muted-foreground font-mono">/run-analysis</span>
              </div>
              <p className="text-sm text-muted-foreground mb-3">Checks for general structural decay across the complete matrix.</p>
              <ul className="text-sm font-mono text-foreground/80 space-y-1 list-disc list-inside">
                <li>Shape constraints and memory bloat.</li>
                <li>Global duplicate row density vs cardinality thresholds.</li>
                <li>Degenerate features (constants and massive missingness).</li>
              </ul>
            </div>

            <div className="border border-border bg-card/30 p-5 rounded-xl">
              <div className="flex justify-between items-center mb-2">
                <h3 className="text-base font-semibold">Layer 2: Granular Operations</h3>
                <span className="text-xs px-2 py-1 bg-secondary rounded text-muted-foreground font-mono">/diagnostics/layer2</span>
              </div>
              <p className="text-sm text-muted-foreground mb-3">Target-isolating feature checks iterating specific DType pipelines.</p>
              <ul className="text-sm font-mono text-foreground/80 space-y-1 list-disc list-inside">
                <li>Numeric boundary mapping and statistical distributions.</li>
                <li>Z-Score based outlier ratios (Phase B constraints).</li>
                <li>Categorical imbalances.</li>
              </ul>
            </div>
          </div>
        </div>

        {/* 3. Synthesis */}
        <div>
          <h2 className="text-2xl font-semibold mb-6 text-foreground flex items-center gap-2">
            <Cpu className="size-5 text-primary" /> Verdict Execution Context
          </h2>
          <div className="bg-red-500/5 border border-red-500/20 rounded-xl p-5 mb-4">
             <div className="flex items-center gap-2 text-red-400 mb-2">
               <AlertTriangle className="size-4" />
               <span className="font-bold text-sm">BLOCK (Critical Error)</span>
             </div>
             <p className="text-sm text-muted-foreground">Engine detects extreme signal degradation (e.g. &gt;95% empty dataset). Baseline execution automatically blocked to prevent GPU/Memory wastage.</p>
          </div>

          <div className="bg-yellow-500/5 border border-yellow-500/20 rounded-xl p-5 mb-4">
             <div className="flex items-center gap-2 text-yellow-500 mb-2">
               <Fingerprint className="size-4" />
               <span className="font-bold text-sm">WARNING (Constrained Execution)</span>
             </div>
             <p className="text-sm text-muted-foreground">Minor missingness or outlier imbalances detected. Layer 5 resolves this internally via limited imputer cascades or simple tree algorithms.</p>
          </div>
        </div>
      </section>
    </main>
  );
}
