"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import type { Route } from "next";
import { Activity, AlertTriangle, CheckCircle2, ShieldAlert } from "lucide-react";
import { getLayer4Output, getSession, runLayer4, type Layer4OutputResponse } from "@/lib/api";
import { LayerReportTabs } from "@/components/layer-report-tabs";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";
import { NewSessionButton } from "@/components/new-session-button";

type PageState = "loading" | "empty" | "ready";

export default function Layer4ReportPage() {
    const sessionId = useDiagnosticsStore((s) => s.sessionId);
    const storedLayer4 = useDiagnosticsStore((s) => s.layer4Result);
    const setLayer4Result = useDiagnosticsStore((s) => s.setLayer4Result);
    const applySession = useDiagnosticsStore((s) => s.applySession);

    const [pageState, setPageState] = useState<PageState>("loading");
    const [data, setData] = useState<Layer4OutputResponse | null>(storedLayer4);
    const [errorMessage, setErrorMessage] = useState<string | null>(null);

    useEffect(() => {
        window.scrollTo({ top: 0, behavior: "auto" });
    }, []);

    useEffect(() => {
        async function fetchReport() {
            if (!sessionId) {
                setPageState("empty");
                return;
            }

            if (storedLayer4) {
                setData(storedLayer4);
                setPageState("ready");
                return;
            }

            try {
                const session = await getSession(sessionId);
                applySession(session);
                const persisted = await getLayer4Output(sessionId);
                setLayer4Result(persisted);
                setData(persisted);
                setPageState("ready");
                return;
            } catch {
                // Fall through to on-demand generation.
            }

            try {
                const generated = await runLayer4(sessionId);
                setLayer4Result(generated);
                setData(generated);
                setPageState("ready");
            } catch (err) {
                setErrorMessage(err instanceof Error ? err.message : "Failed to generate Layer 4 decision");
                setPageState("empty");
            }
        }

        fetchReport();
    }, [applySession, sessionId, setLayer4Result, storedLayer4]);

    if (pageState === "loading") {
        return (
            <main className="flex-grow flex items-center justify-center min-h-[calc(100vh-8rem)]">
                <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />
                <div className="relative z-10 flex flex-col items-center gap-4">
                    <div className="size-12 rounded-full border-2 border-primary/30 border-t-primary animate-spin" />
                    <p className="text-muted-foreground font-mono text-sm tracking-wide">
                        Loading Layer 4 Decision...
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
                        <h2 className="text-xl font-semibold mb-2">No Layer 4 decision available.</h2>
                        <p className="text-muted-foreground font-mono text-sm">
                            {errorMessage || "Evaluate readiness from the Layer 3 report to continue."}
                        </p>
                    </div>
                    <Link
                        href={"/diagnostics/layer3-report" as Route}
                        className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-primary text-white text-sm font-medium hover:bg-primary/90 transition-colors"
                    >
                        Back to Layer 3
                    </Link>
                </div>
            </main>
        );
    }

    const palette = decisionPalette(data.final_decision);
    const DecisionIcon = palette.icon;

    return (
        <main className="flex-grow flex flex-col relative min-h-[calc(100vh-8rem)]">
            <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />

            <section className="relative z-10 w-full max-w-5xl mx-auto py-14 px-8 flex flex-col gap-10">
                <div className="flex items-center gap-3 mb-2">
                    <Link href={"/diagnostics" as Route} className="text-muted-foreground hover:text-foreground transition-colors text-base font-mono">
                        Diagnostics
                    </Link>
                    <span className="text-muted-foreground/40">/</span>
                    <span className="text-base font-mono text-foreground">Layer 4 Report</span>
                </div>

                <div className="flex justify-start">
                    <LayerReportTabs />
                </div>

                <div className="flex justify-start">
                    <NewSessionButton />
                </div>

                <div className="mb-1">
                    <p className="text-base font-semibold font-mono tracking-wide text-muted-foreground">
                        Layer 4 - Final Readiness Decision
                    </p>
                    <p className="text-sm font-mono text-muted-foreground/75 mt-0.5">
                        A deterministic final decision on whether the dataset is ready for modelling.
                    </p>
                </div>

                <div className={`rounded-xl border ${palette.border} ${palette.bg} p-8 flex flex-col md:flex-row md:items-center gap-6`}>
                    <div className={`size-18 rounded-full ${palette.badgeBg} border ${palette.border} flex items-center justify-center shrink-0`}>
                        <DecisionIcon className={`size-9 ${palette.text}`} />
                    </div>
                    <div className="flex-1">
                        <p className="text-sm font-mono uppercase tracking-widest text-muted-foreground mb-2">
                            Final Decision
                        </p>
                        <h2 className={`text-4xl md:text-5xl font-bold tracking-tight ${palette.text}`}>
                            {data.final_decision}
                        </h2>
                    </div>
                    <div className="rounded-xl border border-white/10 bg-black/10 px-5 py-4">
                        <p className="text-xs font-mono uppercase tracking-widest text-muted-foreground">Confidence</p>
                        <p className="text-2xl font-semibold mt-1 capitalize">{data.confidence}</p>
                    </div>
                </div>

                <div className="rounded-xl border border-border bg-card/60 backdrop-blur p-7">
                    <div className="flex items-center gap-2 mb-5">
                        <AlertTriangle className="size-5 text-primary" />
                        <h3 className="text-xl font-semibold">Reasoning</h3>
                    </div>
                    <div className="space-y-3">
                        {data.reasoning.length === 0 ? (
                            <p className="text-sm font-mono text-muted-foreground">
                                No reasoning points were available.
                            </p>
                        ) : (
                            data.reasoning.map((item, index) => (
                                <div key={`${item}-${index}`} className="rounded-lg border border-white/5 bg-black/10 px-4 py-3">
                                    <p className="text-sm font-mono text-foreground">{item}</p>
                                </div>
                            ))
                        )}
                    </div>
                </div>

                <div className="h-8" />
            </section>
        </main>
    );
}

function decisionPalette(decision: Layer4OutputResponse["final_decision"]) {
    if (decision === "BLOCK") {
        return {
            border: "border-red-500/25",
            bg: "bg-red-500/5",
            text: "text-red-400",
            badgeBg: "bg-red-500/15",
            icon: ShieldAlert,
        };
    }

    if (decision === "WARNING") {
        return {
            border: "border-amber-500/25",
            bg: "bg-amber-500/5",
            text: "text-amber-400",
            badgeBg: "bg-amber-500/15",
            icon: AlertTriangle,
        };
    }

    return {
        border: "border-emerald-500/25",
        bg: "bg-emerald-500/5",
        text: "text-emerald-400",
        badgeBg: "bg-emerald-500/15",
        icon: CheckCircle2,
    };
}
