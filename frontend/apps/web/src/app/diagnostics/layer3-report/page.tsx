"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import type { Route } from "next";
import { Activity, AlertTriangle, ArrowRight, ShieldAlert, ShieldCheck, Wrench } from "lucide-react";
import { getLayer3Output, getSession, runLayer3, runLayer4, type Layer3OutputResponse, type Layer3Recommendation } from "@/lib/api";
import { LayerReportTabs } from "@/components/layer-report-tabs";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";
import { NewSessionButton } from "@/components/new-session-button";
import { Button } from "@/components/ui/button";

type PageState = "loading" | "empty" | "ready";

export default function Layer3ReportPage() {
    const router = useRouter();
    const sessionId = useDiagnosticsStore((s) => s.sessionId);
    const storedLayer3 = useDiagnosticsStore((s) => s.layer3Result);
    const setLayer3Result = useDiagnosticsStore((s) => s.setLayer3Result);
    const setLayer4Result = useDiagnosticsStore((s) => s.setLayer4Result);
    const applySession = useDiagnosticsStore((s) => s.applySession);

    const [pageState, setPageState] = useState<PageState>("loading");
    const [data, setData] = useState<Layer3OutputResponse | null>(storedLayer3);
    const [errorMessage, setErrorMessage] = useState<string | null>(null);
    const [layer4Loading, setLayer4Loading] = useState(false);
    const [layer4Error, setLayer4Error] = useState<string | null>(null);

    useEffect(() => {
        window.scrollTo({ top: 0, behavior: "auto" });
    }, []);

    useEffect(() => {
        async function fetchReport() {
            if (!sessionId) {
                setPageState("empty");
                return;
            }

            if (storedLayer3) {
                setData(storedLayer3);
                setPageState("ready");
                return;
            }

            try {
                const session = await getSession(sessionId);
                applySession(session);
                const persisted = await getLayer3Output(sessionId);
                setLayer3Result(persisted);
                setData(persisted);
                setPageState("ready");
                return;
            } catch {
                // Fall through to on-demand generation.
            }

            try {
                const generated = await runLayer3(sessionId);
                setLayer3Result(generated);
                setData(generated);
                setPageState("ready");
            } catch (err) {
                setErrorMessage(err instanceof Error ? err.message : "Failed to generate Layer 3 recommendations");
                setPageState("empty");
            }
        }

        fetchReport();
    }, [applySession, sessionId, setLayer3Result, storedLayer3]);

    const grouped = useMemo(() => {
        const recommendations = data?.recommendations ?? [];
        return {
            critical: recommendations.filter((item) => item.severity.toUpperCase() === "CRITICAL"),
            warning: recommendations.filter((item) => item.severity.toUpperCase() === "WARNING"),
            safe: recommendations.filter((item) => item.severity.toUpperCase() === "SAFE"),
        };
    }, [data]);

    const totalCount = grouped.critical.length + grouped.warning.length + grouped.safe.length;

    const handleEvaluateReadiness = async () => {
        if (!sessionId) {
            setLayer4Error("No active session.");
            return;
        }

        setLayer4Loading(true);
        setLayer4Error(null);

        try {
            const result = await runLayer4(sessionId);
            setLayer4Result(result);
            const session = await getSession(sessionId);
            applySession(session);
            router.push("/diagnostics/layer4-report");
        } catch (err) {
            setLayer4Error(err instanceof Error ? err.message : "Failed to evaluate readiness");
        } finally {
            setLayer4Loading(false);
        }
    };

    if (pageState === "loading") {
        return (
            <main className="flex-grow flex items-center justify-center min-h-[calc(100vh-8rem)]">
                <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />
                <div className="relative z-10 flex flex-col items-center gap-4">
                    <div className="size-12 rounded-full border-2 border-primary/30 border-t-primary animate-spin" />
                    <p className="text-muted-foreground font-mono text-sm tracking-wide">
                        Loading Layer 3 Recommendations...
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
                        <h2 className="text-xl font-semibold mb-2">No Layer 3 recommendations available.</h2>
                        <p className="text-muted-foreground font-mono text-sm">
                            {errorMessage || "Generate Layer 3 from the Layer 2 report to continue."}
                        </p>
                    </div>
                    <Link
                        href={"/diagnostics/layer2-report" as Route}
                        className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-primary text-white text-sm font-medium hover:bg-primary/90 transition-colors"
                    >
                        Back to Layer 2
                    </Link>
                </div>
            </main>
        );
    }

    return (
        <main className="flex-grow flex flex-col relative min-h-[calc(100vh-8rem)]">
            <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />

            <section className="relative z-10 w-full max-w-6xl mx-auto py-14 px-8 flex flex-col gap-10">
                <div className="flex items-center gap-3 mb-2">
                    <Link href={"/diagnostics" as Route} className="text-muted-foreground hover:text-foreground transition-colors text-base font-mono">
                        Diagnostics
                    </Link>
                    <span className="text-muted-foreground/40">/</span>
                    <span className="text-base font-mono text-foreground">Layer 3 Report</span>
                </div>

                <div className="flex justify-start">
                    <LayerReportTabs />
                </div>

                <div className="flex justify-start">
                    <NewSessionButton />
                </div>

                <div className="mb-1">
                    <p className="text-base font-semibold font-mono tracking-wide text-muted-foreground">
                        Layer 3 - Actionable Fix Recommendations
                    </p>
                    <p className="text-sm font-mono text-muted-foreground/75 mt-0.5">
                        Minimal, explainable next actions derived from the earlier diagnostic layers.
                    </p>
                </div>

                <div className="rounded-xl border border-primary/20 bg-card/60 backdrop-blur p-7 flex items-center gap-6">
                    <div className="size-16 rounded-full bg-primary/10 border border-primary/20 flex items-center justify-center shrink-0">
                        <Wrench className="size-8 text-primary" />
                    </div>
                    <div>
                        <p className="text-sm font-mono uppercase tracking-widest text-muted-foreground mb-1">
                            Recommendation Summary
                        </p>
                        <h2 className="text-3xl md:text-4xl font-bold tracking-tight text-foreground">
                            {totalCount} Actions
                        </h2>
                    </div>
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-5">
                    <SummaryCard label="Total" value={String(totalCount)} accent="text-primary" />
                    <SummaryCard label="Critical" value={String(grouped.critical.length)} accent="text-red-400" />
                    <SummaryCard label="Recommended" value={String(grouped.warning.length)} accent="text-amber-400" />
                    <SummaryCard label="Optional" value={String(grouped.safe.length)} accent="text-emerald-400" />
                </div>

                <RecommendationSection
                    title="Critical Actions"
                    badgeCount={grouped.critical.length}
                    icon={<ShieldAlert className="size-6 text-red-400" />}
                    emptyText="No must-fix actions were generated."
                    items={grouped.critical}
                    severity="critical"
                />

                <RecommendationSection
                    title="Recommended Actions"
                    badgeCount={grouped.warning.length}
                    icon={<AlertTriangle className="size-6 text-amber-400" />}
                    emptyText="No recommended actions were generated."
                    items={grouped.warning}
                    severity="warning"
                />

                <RecommendationSection
                    title="Optional Improvements"
                    badgeCount={grouped.safe.length}
                    icon={<ShieldCheck className="size-6 text-emerald-400" />}
                    emptyText="No optional improvements were generated."
                    items={grouped.safe}
                    severity="safe"
                />

                <div className="rounded-xl border border-primary/20 bg-card/60 backdrop-blur p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                    <div>
                        <p className="text-sm font-mono uppercase tracking-widest text-muted-foreground mb-1">
                            Decision Layer
                        </p>
                        <h3 className="text-xl font-semibold">Evaluate Readiness</h3>
                        <p className="text-sm text-muted-foreground font-mono mt-1">
                            Produce the final readiness decision using Layer 1, Layer 2, and Layer 3 outputs.
                        </p>
                        {layer4Error && (
                            <p className="text-sm text-red-400 font-mono mt-3">{layer4Error}</p>
                        )}
                    </div>
                    <Button
                        size="lg"
                        onClick={handleEvaluateReadiness}
                        disabled={layer4Loading || !sessionId || !data}
                        className="gap-2 h-12 px-8"
                    >
                        <ArrowRight className="size-4" />
                        {layer4Loading ? "Evaluating..." : "Evaluate Readiness"}
                    </Button>
                </div>

                <div className="h-8" />
            </section>
        </main>
    );
}

function SummaryCard({ label, value, accent }: { label: string; value: string; accent: string }) {
    return (
        <div className="rounded-xl border border-border bg-card/60 backdrop-blur p-6 text-center">
            <p className={`text-4xl font-bold ${accent}`}>{value}</p>
            <p className="text-sm font-mono uppercase tracking-wide text-muted-foreground mt-1.5">{label}</p>
        </div>
    );
}

function RecommendationSection({
    title,
    badgeCount,
    icon,
    emptyText,
    items,
    severity,
}: {
    title: string;
    badgeCount: number;
    icon: ReactNode;
    emptyText: string;
    items: Layer3Recommendation[];
    severity: "critical" | "warning" | "safe";
}) {
    const palette = severityPalette(severity);

    return (
        <div>
            <h3 className="text-xl font-semibold mb-5 flex items-center gap-2.5">
                {icon}
                {title}
                <span className={`text-sm font-mono px-2.5 py-0.5 rounded-full ml-1 ${palette.badgeBg} ${palette.text}`}>{badgeCount}</span>
            </h3>
            {items.length === 0 ? (
                <div className={`rounded-xl border ${palette.border} ${palette.bg} p-5 text-sm font-mono text-muted-foreground`}>
                    {emptyText}
                </div>
            ) : (
                <div className="grid gap-4">
                    {items.map((item, index) => (
                        <RecommendationCard key={`${title}-${index}`} item={item} severity={severity} />
                    ))}
                </div>
            )}
        </div>
    );
}

function RecommendationCard({ item, severity }: { item: Layer3Recommendation; severity: "critical" | "warning" | "safe" }) {
    const palette = severityPalette(severity);

    return (
        <div className={`rounded-xl border ${palette.border} ${palette.bg} p-6`}>
            <div className="flex items-start justify-between gap-4 mb-3">
                <div className="flex-1 min-w-0">
                    <h4 className="font-semibold text-base">{item.issue}</h4>
                    <p className="text-sm text-muted-foreground font-mono mt-2">{item.recommendation}</p>
                </div>
                <div className="flex flex-col items-end gap-2 shrink-0">
                    <span className={`text-sm font-mono px-2.5 py-1 rounded-full ${palette.badgeBg} ${palette.text}`}>
                        {item.severity}
                    </span>
                    <span className="text-xs font-mono text-muted-foreground uppercase tracking-wide">
                        {item.confidence} confidence
                    </span>
                </div>
            </div>

            <div className="mt-3 grid gap-3 border-t border-white/5 pt-3 text-sm">
                <div>
                    <p className="text-muted-foreground mb-2">Source:</p>
                    <p className="font-mono text-foreground">
                        {item.source.layer} · {item.source.test}
                    </p>
                </div>

                {item.affected_columns.length > 0 && (
                    <div>
                        <p className="text-muted-foreground mb-2">Affected Columns:</p>
                        <div className="flex flex-wrap gap-2">
                            {item.affected_columns.map((column) => (
                                <span key={column} className={`text-sm font-mono px-2.5 py-1 rounded ${palette.badgeBg} ${palette.text}`}>
                                    {column}
                                </span>
                            ))}
                        </div>
                    </div>
                )}
            </div>
        </div>
    );
}

function severityPalette(severity: "critical" | "warning" | "safe") {
    if (severity === "critical") {
        return {
            border: "border-red-500/25",
            bg: "bg-red-500/5",
            text: "text-red-400",
            badgeBg: "bg-red-500/15",
        };
    }

    if (severity === "warning") {
        return {
            border: "border-amber-500/25",
            bg: "bg-amber-500/5",
            text: "text-amber-400",
            badgeBg: "bg-amber-500/15",
        };
    }

    return {
        border: "border-emerald-500/25",
        bg: "bg-emerald-500/5",
        text: "text-emerald-400",
        badgeBg: "bg-emerald-500/15",
    };
}
