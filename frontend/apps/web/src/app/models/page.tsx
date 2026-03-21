"use client";

import { useEffect, useMemo, useState } from "react";
import Link from "next/link";
import type { Route } from "next";
import { Activity, AlertTriangle, CheckCircle2, ShieldAlert, Sparkles } from "lucide-react";
import { canRunModel, getLayer5Output, getSession, type Layer5OutputResponse } from "@/lib/api";
import { LayerReportTabs } from "@/components/layer-report-tabs";
import { NewSessionButton } from "@/components/new-session-button";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";

type PageState = "loading" | "empty" | "ready";

export default function ModelsPage() {
    const sessionId = useDiagnosticsStore((s) => s.session.session_id);
    const storedLayer5 = useDiagnosticsStore((s) => s.session.layer5_result);
    const layer4Decision = useDiagnosticsStore((s) => s.session.layer4_result?.final_decision);
    const applySession = useDiagnosticsStore((s) => s.applySession);

    const [pageState, setPageState] = useState<PageState>("loading");
    const [data, setData] = useState<Layer5OutputResponse | null>(storedLayer5);
    const [errorMessage, setErrorMessage] = useState<string | null>(null);

    useEffect(() => {
        window.scrollTo({ top: 0, behavior: "auto" });
    }, []);

    useEffect(() => {
        async function fetchModels() {
            if (!sessionId) {
                setPageState("empty");
                return;
            }

            try {
                const session = await getSession(sessionId);
                applySession(session);

                if (!canRunModel(session.layer4_result?.final_decision)) {
                    setErrorMessage("Modeling is disabled due to critical data issues");
                    setPageState("empty");
                    return;
                }

                if (session.layer5_result) {
                    setData(session.layer5_result);
                    setPageState("ready");
                    return;
                }

                const persisted = await getLayer5Output(sessionId);
                setData(persisted);
                setPageState("ready");
            } catch (err) {
                setErrorMessage(err instanceof Error ? err.message : "Run Layer 5 from the Layer 4 report to continue.");
                setPageState("empty");
            }
        }

        void fetchModels();
    }, [applySession, sessionId]);

    const decisionTone = useMemo(() => {
        if (!data) {
            return {
                border: "border-primary/20",
                bg: "bg-primary/5",
                text: "text-primary",
                icon: Sparkles,
            };
        }

        if (data.status === "BLOCK") {
            return {
                border: "border-red-500/25",
                bg: "bg-red-500/5",
                text: "text-red-400",
                icon: ShieldAlert,
            };
        }

        if (data.status === "WARNING") {
            return {
                border: "border-amber-500/25",
                bg: "bg-amber-500/5",
                text: "text-amber-400",
                icon: AlertTriangle,
            };
        }

        return {
            border: "border-emerald-500/25",
            bg: "bg-emerald-500/5",
            text: "text-emerald-400",
            icon: CheckCircle2,
        };
    }, [data]);

    if (pageState === "loading") {
        return (
            <main className="flex-grow flex items-center justify-center min-h-[calc(100vh-8rem)]">
                <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />
                <div className="relative z-10 flex flex-col items-center gap-4">
                    <div className="size-12 rounded-full border-2 border-primary/30 border-t-primary animate-spin" />
                    <p className="text-muted-foreground font-mono text-sm tracking-wide">
                        Loading Conditional Modeling Layer...
                    </p>
                </div>
            </main>
        );
    }

    if (pageState === "empty" || !data) {
        return (
            <main className="flex-grow flex items-center justify-center min-h-[calc(100vh-8rem)]">
                <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />
                <div className="relative z-10 flex flex-col items-center gap-6 text-center px-6">
                    <div className="size-16 rounded-full bg-white/5 border border-white/10 flex items-center justify-center">
                        <Activity className="size-8 text-muted-foreground" />
                    </div>
                    <div>
                        <h2 className="text-xl font-semibold mb-2">No model benchmark available.</h2>
                        <p className="text-muted-foreground font-mono text-sm">
                            {errorMessage || "Run Layer 5 from the Layer 4 report to continue."}
                        </p>
                    </div>
                    <Link
                        href={"/diagnostics/layer4-report" as Route}
                        className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-primary text-white text-sm font-medium hover:bg-primary/90 transition-colors"
                    >
                        Back to Layer 4
                    </Link>
                </div>
            </main>
        );
    }

    const ToneIcon = decisionTone.icon;

    return (
        <main className="flex-grow flex flex-col relative min-h-[calc(100vh-8rem)]">
            <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />

            <section className="relative z-10 w-full max-w-6xl mx-auto py-14 px-8 flex flex-col gap-10">
                <div className="flex items-center gap-3 mb-2">
                    <Link href={"/diagnostics" as Route} className="text-muted-foreground hover:text-foreground transition-colors text-base font-mono">
                        Diagnostics
                    </Link>
                    <span className="text-muted-foreground/40">/</span>
                    <span className="text-base font-mono text-foreground">Models</span>
                </div>

                <div className="flex justify-start">
                    <LayerReportTabs />
                </div>

                <div className="flex justify-start">
                    <NewSessionButton />
                </div>

                <div className="mb-1">
                    <p className="text-base font-semibold font-mono tracking-wide text-muted-foreground">
                        Layer 5 - Conditional Modeling Layer
                    </p>
                    <p className="text-sm font-mono text-muted-foreground/75 mt-0.5">
                        Fast, interpretable baseline benchmarks to show how the dataset behaves in practice.
                    </p>
                </div>

                {layer4Decision === "WARNING" && (
                    <div className="rounded-xl border border-amber-500/25 bg-amber-500/5 p-5">
                        <p className="text-sm font-mono text-amber-300">
                            Modeling is enabled with warnings from Layer 4. Treat these baselines as diagnostic benchmarks, not deployment-ready results.
                        </p>
                    </div>
                )}

                <div className={`rounded-xl border ${decisionTone.border} ${decisionTone.bg} p-8 flex flex-col md:flex-row md:items-center gap-6`}>
                    <div className={`size-18 rounded-full ${decisionTone.bg} border ${decisionTone.border} flex items-center justify-center shrink-0`}>
                        <ToneIcon className={`size-9 ${decisionTone.text}`} />
                    </div>
                    <div className="flex-1">
                        <p className="text-sm font-mono uppercase tracking-widest text-muted-foreground mb-2">
                            Decision Status
                        </p>
                        <h1 className={`text-4xl md:text-5xl font-bold tracking-tight ${decisionTone.text}`}>
                            {data.status}
                        </h1>
                        <p className="text-sm font-mono text-muted-foreground mt-3">
                            {data.problem_type ? `Problem type: ${data.problem_type}` : "Model execution skipped"}
                        </p>
                    </div>
                </div>

                {data.warning && (
                    <div className="rounded-xl border border-amber-500/25 bg-amber-500/5 p-5">
                        <p className="text-sm font-mono text-amber-300">{data.warning}</p>
                    </div>
                )}

                <div className="rounded-xl border border-border bg-card/60 backdrop-blur p-7">
                    <div className="flex items-center gap-2 mb-5">
                        <Sparkles className="size-5 text-primary" />
                        <h2 className="text-xl font-semibold">Model Comparison</h2>
                    </div>

                    {data.model_results.length === 0 ? (
                        <p className="text-sm font-mono text-muted-foreground">Data not suitable for modeling.</p>
                    ) : (
                        <div className="overflow-x-auto">
                            <table className="w-full text-left">
                                <thead>
                                    <tr className="border-b border-white/10 text-xs font-mono uppercase tracking-widest text-muted-foreground">
                                        <th className="py-3 pr-4">Model</th>
                                        <th className="py-3 pr-4">Metric 1</th>
                                        <th className="py-3 pr-4">Metric 2</th>
                                    </tr>
                                </thead>
                                <tbody>
                                    {data.model_results.map((item) => {
                                        const entries = Object.entries(item.metrics);
                                        return (
                                            <tr key={item.model} className="border-b border-white/5 last:border-b-0">
                                                <td className="py-4 pr-4 text-sm font-semibold capitalize">{item.model}</td>
                                                <td className="py-4 pr-4 text-sm font-mono text-foreground">
                                                    {entries[0] ? `${formatMetricLabel(entries[0][0])}: ${entries[0][1]}` : "-"}
                                                </td>
                                                <td className="py-4 pr-4 text-sm font-mono text-foreground">
                                                    {entries[1] ? `${formatMetricLabel(entries[1][0])}: ${entries[1][1]}` : "-"}
                                                </td>
                                            </tr>
                                        );
                                    })}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                <div className="rounded-xl border border-border bg-card/60 backdrop-blur p-7">
                    <div className="flex items-center gap-2 mb-4">
                        <CheckCircle2 className="size-5 text-primary" />
                        <h2 className="text-xl font-semibold">Insight</h2>
                    </div>
                    <p className="text-sm font-mono text-foreground">{data.insight}</p>
                </div>

                <div className="h-8" />
            </section>
        </main>
    );
}

function formatMetricLabel(metric: string) {
    if (metric === "f1_score") return "F1";
    if (metric === "r2") return "R2";
    return metric.toUpperCase();
}
