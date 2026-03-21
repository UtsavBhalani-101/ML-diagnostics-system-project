"use client";

import { useEffect, useMemo, useState, type ReactNode } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import type { Route } from "next";
import {
    Activity,
    AlertTriangle,
    GitBranch,
    ShieldAlert,
    ShieldCheck,
    Sigma,
    Target,
} from "lucide-react";
import {
    getLayer1Output,
    getLayer2Output,
    getSession,
    runLayer2,
    runLayer3,
    type Layer1FinalOutput,
    type Layer2OutputResponse,
    type Layer2PhaseAGroup,
    type Layer2PhaseATestResult,
    type Layer2PhaseBItem,
} from "@/lib/api";
import { LayerReportTabs } from "@/components/layer-report-tabs";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";
import { Button } from "@/components/ui/button";
import { NewSessionButton } from "@/components/new-session-button";

type PageState = "loading" | "empty" | "ready";

export default function Layer2ReportPage() {
    const router = useRouter();
    const sessionId = useDiagnosticsStore((s) => s.sessionId);
    const storedLayer2 = useDiagnosticsStore((s) => s.layer2Result);
    const setLayer2Result = useDiagnosticsStore((s) => s.setLayer2Result);
    const setLayer3Result = useDiagnosticsStore((s) => s.setLayer3Result);
    const applySession = useDiagnosticsStore((s) => s.applySession);

    const [pageState, setPageState] = useState<PageState>("loading");
    const [data, setData] = useState<Layer2OutputResponse | null>(storedLayer2);
    const [layer1Output, setLayer1Output] = useState<Layer1FinalOutput | null>(null);
    const [errorMessage, setErrorMessage] = useState<string | null>(null);

    useEffect(() => {
        window.scrollTo({ top: 0, behavior: "auto" });
    }, []);
    const [layer3Loading, setLayer3Loading] = useState(false);
    const [layer3Error, setLayer3Error] = useState<string | null>(null);

    useEffect(() => {
        async function fetchReports() {
            if (!sessionId) {
                setPageState("empty");
                return;
            }

            try {
                const session = await getSession(sessionId);
                applySession(session);
                const layer1 = await getLayer1Output(sessionId);
                setLayer1Output(layer1.final_output);
            } catch {
                setLayer1Output(null);
            }

            if (storedLayer2) {
                setData(storedLayer2);
                setPageState("ready");
                return;
            }

            try {
                const persisted = await getLayer2Output(sessionId);
                setLayer2Result(persisted);
                setData(persisted);
                setPageState("ready");
                return;
            } catch {
                // Fall through to on-demand execution below.
            }

            try {
                const result = await runLayer2(sessionId);
                setLayer2Result(result);
                setData(result);
                setPageState("ready");
            } catch (err) {
                setErrorMessage(err instanceof Error ? err.message : "Failed to run Layer 2 diagnostics");
                setPageState("empty");
            }
        }

        fetchReports();
    }, [applySession, sessionId, setLayer2Result, storedLayer2]);

    const handleGenerateLayer3 = async () => {
        if (!layer1Output || !data) {
            setLayer3Error("Layer 3 requires both Layer 1 and Layer 2 reports.");
            return;
        }

        if (!sessionId) {
            setLayer3Error("No active session.");
            return;
        }

        setLayer3Loading(true);
        setLayer3Error(null);

        try {
            const result = await runLayer3(sessionId);
            setLayer3Result(result);
            const session = await getSession(sessionId);
            applySession(session);
            router.push("/diagnostics/layer3-report");
        } catch (err) {
            setLayer3Error(err instanceof Error ? err.message : "Failed to generate Layer 3 recommendations");
        } finally {
            setLayer3Loading(false);
        }
    };

    const statusColor = (s: string) => {
        const value = s.toUpperCase();
        if (value === "CRITICAL") {
            return { bg: "bg-red-500/10", border: "border-red-500/30", text: "text-red-400", dot: "bg-red-500" };
        }
        if (value === "WARNING") {
            return { bg: "bg-amber-500/10", border: "border-amber-500/30", text: "text-amber-400", dot: "bg-amber-500" };
        }
        return { bg: "bg-emerald-500/10", border: "border-emerald-500/30", text: "text-emerald-400", dot: "bg-emerald-500" };
    };

    const summaryCounts = useMemo(() => {
        if (!data) {
            return { total: 0, critical: 0, warning: 0, safe: 0 };
        }

        return {
            total: data.summary.critical.length + data.summary.warning.length + data.summary.safe.length,
            critical: data.summary.critical.length,
            warning: data.summary.warning.length,
            safe: data.summary.safe.length,
        };
    }, [data]);

    if (pageState === "loading") {
        return (
            <main className="flex-grow flex items-center justify-center min-h-[calc(100vh-8rem)]">
                <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />
                <div className="relative z-10 flex flex-col items-center gap-4">
                    <div className="size-12 rounded-full border-2 border-primary/30 border-t-primary animate-spin" />
                    <p className="text-muted-foreground font-mono text-sm tracking-wide">
                        Loading Layer 2 Diagnostics Report...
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
                        <h2 className="text-xl font-semibold mb-2">No Layer 2 report available.</h2>
                        <p className="text-muted-foreground font-mono text-sm">
                            {errorMessage || "Run Layer 2 from the Layer 1 report to continue."}
                        </p>
                    </div>
                    <Link
                        href={"/diagnostics/layer1-report" as Route}
                        className="inline-flex items-center gap-2 px-6 py-2.5 rounded-lg bg-primary text-white text-sm font-medium hover:bg-primary/90 transition-colors"
                    >
                        Back to Layer 1
                    </Link>
                </div>
            </main>
        );
    }

    const overall = statusColor(data.overall_status);
    const layer1Critical = layer1Output?.overall_status?.toUpperCase() === "CRITICAL";

    return (
        <main className="flex-grow flex flex-col relative min-h-[calc(100vh-8rem)]">
            <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />

            <section className="relative z-10 w-full max-w-6xl mx-auto py-14 px-8 flex flex-col gap-10">
                <div className="flex items-center gap-3 mb-2">
                    <Link href={"/diagnostics" as Route} className="text-muted-foreground hover:text-foreground transition-colors text-base font-mono">
                        Diagnostics
                    </Link>
                    <span className="text-muted-foreground/40">/</span>
                    <span className="text-base font-mono text-foreground">Layer 2 Report</span>
                </div>

                <div className="flex justify-start">
                    <LayerReportTabs />
                </div>

                <div className="flex justify-start">
                    <NewSessionButton />
                </div>

                <div className="mb-1">
                    <p className="text-base font-semibold font-mono tracking-wide text-muted-foreground">
                        Layer 2 - Feature-Level Diagnostics
                    </p>
                    <p className="text-sm font-mono text-muted-foreground/75 mt-0.5">
                        Per-column checks and relationship-level signals.
                    </p>
                </div>

                {layer1Critical && (
                    <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-5">
                        <div className="flex items-start gap-3">
                            <AlertTriangle className="size-5 text-amber-400 mt-0.5 shrink-0" />
                            <div>
                                <p className="font-semibold text-amber-300">Layer 2 results may be unreliable due to structural issues.</p>
                                <p className="text-sm text-muted-foreground font-mono mt-1">
                                    Layer 1 is currently CRITICAL, so feature-level findings should be interpreted with caution.
                                </p>
                            </div>
                        </div>
                    </div>
                )}

                <div className={`rounded-xl border ${overall.border} ${overall.bg} p-7 flex items-center gap-6`}>
                    <div className={`size-16 rounded-full ${overall.bg} border ${overall.border} flex items-center justify-center shrink-0`}>
                        {data.overall_status.toUpperCase() === "SAFE" ? (
                            <ShieldCheck className={`size-8 ${overall.text}`} />
                        ) : (
                            <ShieldAlert className={`size-8 ${overall.text}`} />
                        )}
                    </div>
                    <div>
                        <p className="text-sm font-mono uppercase tracking-widest text-muted-foreground mb-1">
                            Overall Feature Risk
                        </p>
                        <h2 className={`text-3xl md:text-4xl font-bold tracking-tight ${overall.text}`}>
                            {data.overall_status.toUpperCase()}
                        </h2>
                    </div>
                    <div className={`ml-auto size-3.5 rounded-full ${overall.dot} animate-pulse`} />
                </div>

                <div className="grid grid-cols-2 md:grid-cols-4 gap-5">
                    <SummaryCard label="Total Findings" value={String(summaryCounts.total)} accent="text-primary" />
                    <SummaryCard label="Critical" value={String(summaryCounts.critical)} accent="text-red-400" />
                    <SummaryCard label="Warning" value={String(summaryCounts.warning)} accent="text-amber-400" />
                    <SummaryCard label="Safe" value={String(summaryCounts.safe)} accent="text-emerald-400" />
                </div>

                <div className="space-y-6">
                    <SectionHeader
                        icon={<Sigma className="size-6 text-primary" />}
                        title="Phase A - Column Diagnostics"
                        subtitle="Column-wise checks grouped by dtype."
                    />

                    <PhaseAGroup title="Numeric" columns={data.phase_a.numeric} />
                    <PhaseAGroup title="Categorical" columns={data.phase_a.categorical} />
                </div>

                <div className="space-y-6">
                    <SectionHeader
                        icon={<GitBranch className="size-6 text-primary" />}
                        title="Phase B - Relationships"
                        subtitle="Inter-feature and feature-target relationships."
                    />

                    <PhaseBSection
                        title="Feature Relationships"
                        emptyText="No strong correlated feature pairs detected."
                        items={data.phase_b.feature_feature}
                    />

                    <PhaseBSection
                        title="Feature-Target Relationships"
                        emptyText="No strong feature-target associations detected."
                        items={data.phase_b.feature_target}
                    />
                </div>

                <div className="rounded-xl border border-primary/20 bg-card/60 backdrop-blur p-6 flex flex-col md:flex-row md:items-center md:justify-between gap-4">
                    <div>
                        <p className="text-sm font-mono uppercase tracking-widest text-muted-foreground mb-1">
                            Next Layer
                        </p>
                        <h3 className="text-xl font-semibold">Generate Fix Recommendations</h3>
                        <p className="text-sm text-muted-foreground font-mono mt-1">
                            Convert detected issues into minimal, statistically grounded action suggestions.
                        </p>
                        {layer3Error && (
                            <p className="text-sm text-red-400 font-mono mt-3">{layer3Error}</p>
                        )}
                    </div>
                    <Button
                        size="lg"
                        onClick={handleGenerateLayer3}
                        disabled={layer3Loading || !layer1Output || !data || !sessionId}
                        className="gap-2 h-12 px-8"
                    >
                        {layer3Loading ? "Generating Layer 3..." : "Generate Fix Recommendations"}
                    </Button>
                </div>
                <div className="h-8" />
            </section>
        </main>
    );
}

function SectionHeader({ icon, title, subtitle }: { icon: ReactNode; title: string; subtitle: string }) {
    return (
        <div>
            <h3 className="text-xl font-semibold mb-2 flex items-center gap-2.5">
                {icon}
                {title}
            </h3>
            <p className="text-sm text-muted-foreground font-mono">{subtitle}</p>
        </div>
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

function PhaseAGroup({ title, columns }: { title: string; columns: Layer2PhaseAGroup }) {
    const entries = Object.entries(columns);

    return (
        <div>
            <h4 className="text-lg font-semibold mb-4">{title}</h4>
            {entries.length === 0 ? (
                <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-5 text-sm font-mono text-muted-foreground">
                    No {title.toLowerCase()} columns were available for Layer 2 diagnostics.
                </div>
            ) : (
                <div className="grid gap-4">
                    {entries.map(([columnName, tests]) => (
                        <PhaseAColumnCard key={columnName} columnName={columnName} tests={tests} />
                    ))}
                </div>
            )}
        </div>
    );
}

function PhaseAColumnCard({
    columnName,
    tests,
}: {
    columnName: string;
    tests: Record<string, Layer2PhaseATestResult>;
}) {
    const severities = Object.values(tests).map((test) => test.severity);
    const overallSeverity = severities.includes("CRITICAL")
        ? "CRITICAL"
        : severities.includes("WARNING")
            ? "WARNING"
            : "SAFE";

    const palette = severityPalette(overallSeverity);

    return (
        <div className={`rounded-xl border ${palette.border} ${palette.bg} p-6`}>
            <div className="flex items-start justify-between gap-4 mb-4">
                <div>
                    <h5 className="text-lg font-semibold">{columnName}</h5>
                    <p className="text-sm text-muted-foreground font-mono mt-1">
                        {Object.keys(tests).length} checks
                    </p>
                </div>
                <SeverityBadge severity={overallSeverity} />
            </div>

            <div className="space-y-3">
                {Object.entries(tests).map(([testName, test]) => (
                    <div key={testName} className="rounded-lg border border-white/5 bg-black/10 p-4">
                        <div className="flex items-center justify-between gap-4">
                            <p className="font-medium">{formatLabel(testName)}</p>
                            <SeverityBadge severity={test.severity} compact />
                        </div>
                        <p className="text-sm text-muted-foreground font-mono mt-2">{test.message}</p>
                        {test.flags && test.flags.length > 0 && (
                            <div className="flex flex-wrap gap-2 mt-3">
                                {test.flags.map((flag) => (
                                    <span key={flag} className={`text-xs font-mono px-2.5 py-1 rounded ${palette.badgeBg} ${palette.text}`}>
                                        {formatLabel(flag)}
                                    </span>
                                ))}
                            </div>
                        )}
                    </div>
                ))}
            </div>
        </div>
    );
}

function PhaseBSection({ title, items, emptyText }: { title: string; items: Layer2PhaseBItem[]; emptyText: string }) {
    return (
        <div>
            <h4 className="text-lg font-semibold mb-4 flex items-center gap-2">
                <Target className="size-5 text-primary" />
                {title}
            </h4>
            {items.length === 0 ? (
                <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-5 text-sm font-mono text-muted-foreground">
                    {emptyText}
                </div>
            ) : (
                <div className="grid gap-4">
                    {items.map((item, index) => (
                        <PhaseBCard key={`${title}-${index}`} item={item} />
                    ))}
                </div>
            )}
        </div>
    );
}

function PhaseBCard({ item }: { item: Layer2PhaseBItem }) {
    const palette = severityPalette(item.severity);

    return (
        <div className={`rounded-xl border ${palette.border} ${palette.bg} p-6`}>
            <div className="flex items-start justify-between gap-4 mb-3">
                <div>
                    <h5 className="font-semibold text-base">{item.message}</h5>
                    <p className="text-sm text-muted-foreground font-mono mt-1">
                        {(item.columns ?? []).join(" x ")}
                    </p>
                </div>
                <SeverityBadge severity={item.severity} />
            </div>

            {item.flags && item.flags.length > 0 && (
                <div className="flex flex-wrap gap-2 mb-3">
                    {item.flags.map((flag) => (
                        <span key={flag} className={`text-xs font-mono px-2.5 py-1 rounded ${palette.badgeBg} ${palette.text}`}>
                            {formatLabel(flag)}
                        </span>
                    ))}
                </div>
            )}

            <div className="flex flex-wrap gap-4 text-sm font-mono text-muted-foreground">
                {item.correlation != null && (
                    <span>
                        Correlation: <span className={palette.text}>{item.correlation}</span>
                    </span>
                )}
                {item.metrics &&
                    Object.entries(item.metrics).map(([key, value]) => (
                        <span key={key}>
                            {formatLabel(key)}: <span className={palette.text}>{String(value)}</span>
                        </span>
                    ))}
            </div>
        </div>
    );
}

function SeverityBadge({ severity, compact = false }: { severity: string; compact?: boolean }) {
    const palette = severityPalette(severity);

    return (
        <span className={`font-mono uppercase tracking-wide rounded-full ${compact ? "text-xs px-2 py-1" : "text-sm px-2.5 py-1"} ${palette.badgeBg} ${palette.text}`}>
            {severity}
        </span>
    );
}

function severityPalette(severity: string) {
    const normalized = severity.toUpperCase();

    if (normalized === "CRITICAL") {
        return {
            border: "border-red-500/25",
            bg: "bg-red-500/5",
            text: "text-red-400",
            badgeBg: "bg-red-500/15",
        };
    }

    if (normalized === "WARNING") {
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

function formatLabel(value: string) {
    return value
        .replace(/_/g, " ")
        .replace(/\b\w/g, (match) => match.toUpperCase());
}

