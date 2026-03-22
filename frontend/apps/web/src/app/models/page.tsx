"use client";

import { useEffect, useMemo, useRef, useState } from "react";
import Link from "next/link";
import type { Route } from "next";
import {
    Activity,
    AlertTriangle,
    BarChart3,
    CheckCircle2,
    Crown,
    ShieldAlert,
    Sparkles,
    Trophy,
} from "lucide-react";
import {
    canRunModel,
    getLayer5Output,
    type Layer5ModelResult,
    type Layer5OutputResponse,
    type ModelVisualizationPayload,
} from "@/lib/api";
import { LayerReportTabs } from "@/components/layer-report-tabs";
import { NewSessionButton } from "@/components/new-session-button";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";

type PageState = "loading" | "empty" | "ready";

/* ─── Palette helper ────────────────────────────────────────── */

function decisionPalette(status: string) {
    if (status === "BLOCK")
        return {
            border: "border-red-500/25",
            bg: "bg-red-500/5",
            text: "text-red-400",
            icon: ShieldAlert,
        };
    if (status === "WARNING")
        return {
            border: "border-amber-500/25",
            bg: "bg-amber-500/5",
            text: "text-amber-400",
            icon: AlertTriangle,
        };
    return {
        border: "border-emerald-500/25",
        bg: "bg-emerald-500/5",
        text: "text-emerald-400",
        icon: CheckCircle2,
    };
}

/* ─── Confusion-matrix heatmap ──────────────────────────────── */

function ConfusionMatrix({ viz }: { viz: ModelVisualizationPayload }) {
    if (!viz.matrix || !viz.labels) return null;

    const allValues = viz.matrix.flat();
    const maxVal = Math.max(...allValues, 1);

    return (
        <div className="rounded-xl border border-border bg-card/60 backdrop-blur p-7">
            <div className="flex items-center gap-2 mb-6">
                <BarChart3 className="size-5 text-primary" />
                <h2 className="text-xl font-semibold">Confusion Matrix</h2>
                <span className="ml-auto text-xs font-mono text-muted-foreground/60 uppercase tracking-widest">
                    best model
                </span>
            </div>

            <div className="overflow-x-auto">
                <table className="mx-auto border-separate border-spacing-1">
                    {/* header row: predicted labels */}
                    <thead>
                        <tr>
                            <th className="w-20" />
                            <th
                                colSpan={viz.labels.length}
                                className="text-center text-[10px] font-mono uppercase tracking-widest text-muted-foreground pb-1"
                            >
                                Predicted
                            </th>
                        </tr>
                        <tr>
                            <th className="w-20" />
                            {viz.labels.map((label) => (
                                <th
                                    key={label}
                                    className="px-3 py-1.5 text-xs font-mono text-muted-foreground text-center"
                                >
                                    {label}
                                </th>
                            ))}
                        </tr>
                    </thead>

                    <tbody>
                        {viz.matrix.map((row, rowIdx) => (
                            <tr key={viz.labels![rowIdx]}>
                                {/* row label */}
                                {rowIdx === 0 && (
                                    <td
                                        rowSpan={viz.labels!.length}
                                        className="pr-3 text-[10px] font-mono uppercase tracking-widest text-muted-foreground"
                                        style={{ writingMode: "vertical-rl", textAlign: "center" }}
                                    >
                                        Actual
                                    </td>
                                )}
                                {row.map((value, colIdx) => {
                                    const intensity = value / maxVal;
                                    const isDiagonal = rowIdx === colIdx;
                                    const bgColor = isDiagonal
                                        ? `rgba(34,197,94,${0.1 + intensity * 0.55})`
                                        : `rgba(239,68,68,${intensity * 0.45})`;

                                    return (
                                        <td
                                            key={`${rowIdx}-${colIdx}`}
                                            className="w-16 h-14 text-center text-sm font-semibold font-mono rounded-lg transition-colors"
                                            style={{ backgroundColor: bgColor }}
                                        >
                                            {value}
                                        </td>
                                    );
                                })}
                            </tr>
                        ))}
                    </tbody>
                </table>
            </div>

            <p className="text-xs text-muted-foreground/60 font-mono text-center mt-4">
                Rows = actual labels · Columns = predicted labels · Diagonal = correct predictions
            </p>
        </div>
    );
}

/* ─── Residual plot (scatter via CSS) ───────────────────────── */

function ResidualPlot({ viz }: { viz: ModelVisualizationPayload }) {
    if (!viz.points || viz.points.length === 0) return null;

    const predicted = viz.points.map((p) => p.predicted);
    const residuals = viz.points.map((p) => p.residual);
    const minX = Math.min(...predicted);
    const maxX = Math.max(...predicted);
    const absMaxY = Math.max(...residuals.map(Math.abs), 0.001);

    const PLOT_W = 600;
    const PLOT_H = 300;

    return (
        <div className="rounded-xl border border-border bg-card/60 backdrop-blur p-7">
            <div className="flex items-center gap-2 mb-6">
                <BarChart3 className="size-5 text-primary" />
                <h2 className="text-xl font-semibold">Residual Plot</h2>
                <span className="ml-auto text-xs font-mono text-muted-foreground/60 uppercase tracking-widest">
                    best model
                </span>
            </div>

            <div className="overflow-x-auto flex justify-center">
                <svg
                    viewBox={`0 0 ${PLOT_W} ${PLOT_H}`}
                    className="w-full max-w-[640px]"
                    style={{ aspectRatio: `${PLOT_W}/${PLOT_H}` }}
                >
                    {/* zero line */}
                    <line
                        x1="0"
                        y1={PLOT_H / 2}
                        x2={PLOT_W}
                        y2={PLOT_H / 2}
                        stroke="currentColor"
                        strokeOpacity={0.15}
                        strokeDasharray="6 4"
                    />
                    {/* dots */}
                    {viz.points.map((pt, i) => {
                        const x = ((pt.predicted - minX) / (maxX - minX || 1)) * (PLOT_W - 24) + 12;
                        const y = PLOT_H / 2 - (pt.residual / absMaxY) * (PLOT_H / 2 - 16);
                        const isPositive = pt.residual >= 0;
                        return (
                            <circle
                                key={i}
                                cx={x}
                                cy={y}
                                r={3.5}
                                fill={isPositive ? "rgba(34,197,94,0.7)" : "rgba(239,68,68,0.7)"}
                                className="transition-all hover:r-[6]"
                            />
                        );
                    })}
                    {/* axis labels */}
                    <text x={PLOT_W / 2} y={PLOT_H - 2} textAnchor="middle" className="fill-muted-foreground text-[10px] font-mono">
                        Predicted
                    </text>
                    <text x={8} y={14} className="fill-muted-foreground text-[10px] font-mono">
                        +Residual
                    </text>
                    <text x={8} y={PLOT_H - 8} className="fill-muted-foreground text-[10px] font-mono">
                        −Residual
                    </text>
                </svg>
            </div>

            <p className="text-xs text-muted-foreground/60 font-mono text-center mt-4">
                Each dot represents a test-set observation · Green = positive residual · Red = negative residual
            </p>
        </div>
    );
}

/* ─── Metric label formatting ───────────────────────────────── */

function fmtMetric(key: string): string {
    const map: Record<string, string> = {
        accuracy: "Accuracy",
        f1_score: "F1 Score",
        rmse: "RMSE",
        r2: "R²",
        normalized_rmse: "NRMSE",
    };
    return map[key] ?? key.toUpperCase();
}

function fmtValue(key: string, value: number | string | null): string {
    if (value == null) return "—";
    if (typeof value === "string") return value;
    if (key === "accuracy" || key === "f1_score") return `${(value * 100).toFixed(1)}%`;
    return value.toFixed(4);
}

function isNumericMetric(key: string): boolean {
    return key !== "status" && key !== "baseline_rmse" && key !== "target_std";
}

/* ═══════════════════════════════════════════════════════════════
   MAIN PAGE
   ═══════════════════════════════════════════════════════════════ */

export default function ModelsPage() {
    const sessionId = useDiagnosticsStore((s) => s.session.session_id);
    const layer4Decision = useDiagnosticsStore((s) => s.session.layer4_result?.final_decision);
    const fetchedRef = useRef(false);

    const [pageState, setPageState] = useState<PageState>("loading");
    const [data, setData] = useState<Layer5OutputResponse | null>(
        useDiagnosticsStore.getState().session.layer5_result,
    );
    const [errorMessage, setErrorMessage] = useState<string | null>(null);

    useEffect(() => {
        window.scrollTo({ top: 0, behavior: "auto" });
    }, []);

    useEffect(() => {
        if (fetchedRef.current) return;

        async function fetchModels() {
            if (!sessionId) {
                setPageState("empty");
                return;
            }
            fetchedRef.current = true;

            try {
                const state = useDiagnosticsStore.getState().session;

                if (!canRunModel(state.layer4_result?.final_decision)) {
                    setErrorMessage("Modeling is disabled due to critical data issues");
                    setPageState("empty");
                    return;
                }

                if (state.layer5_result) {
                    setData(state.layer5_result);
                    setPageState("ready");
                    return;
                }

                const persisted = await getLayer5Output(sessionId);
                setData(persisted);
                setPageState("ready");
            } catch (err) {
                setErrorMessage(
                    err instanceof Error ? err.message : "Run Layer 5 from the Layer 4 report to continue.",
                );
                setPageState("empty");
            }
        }

        void fetchModels();
    }, [sessionId]);

    const palette = useMemo(() => (data ? decisionPalette(data.status) : null), [data]);
    const metricKeys = useMemo(() => {
        if (!data?.models?.length) return [];
        return Object.keys(data.models[0]!.metrics).filter(isNumericMetric);
    }, [data]);

    /* ── Loading state ────────────────────────────────── */

    if (pageState === "loading") {
        return (
            <main className="flex-grow flex items-center justify-center min-h-[calc(100vh-8rem)]">
                <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />
                <div className="relative z-10 flex flex-col items-center gap-4">
                    <div className="size-12 rounded-full border-2 border-primary/30 border-t-primary animate-spin" />
                    <p className="text-muted-foreground font-mono text-sm tracking-wide">
                        Loading Model Evaluation Layer…
                    </p>
                </div>
            </main>
        );
    }

    /* ── Empty / error state ──────────────────────────── */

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

    /* ── Ready state ──────────────────────────────────── */

    const ToneIcon = palette!.icon;

    return (
        <main className="flex-grow flex flex-col relative min-h-[calc(100vh-8rem)]">
            <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />

            <section className="relative z-10 w-full max-w-6xl mx-auto py-14 px-8 flex flex-col gap-10">
                {/* Breadcrumb */}
                <div className="flex items-center gap-3 mb-2">
                    <Link
                        href={"/diagnostics" as Route}
                        className="text-muted-foreground hover:text-foreground transition-colors text-base font-mono"
                    >
                        Diagnostics
                    </Link>
                    <span className="text-muted-foreground/40">/</span>
                    <span className="text-base font-mono text-foreground">Model Evaluation</span>
                </div>

                {/* Tabs + new session */}
                <div className="flex justify-start">
                    <LayerReportTabs />
                </div>
                <div className="flex justify-start">
                    <NewSessionButton />
                </div>

                {/* Title block */}
                <div className="mb-1">
                    <p className="text-base font-semibold font-mono tracking-wide text-muted-foreground">
                        Layer 5 — Model Evaluation
                    </p>
                    <p className="text-sm font-mono text-muted-foreground/75 mt-0.5">
                        Fast, interpretable baseline benchmarks to show how the dataset behaves in practice.
                    </p>
                </div>

                {/* Warning banner */}
                {(layer4Decision === "WARNING" || data.warning) && (
                    <div className="rounded-xl border border-amber-500/25 bg-amber-500/5 p-5">
                        <p className="text-sm font-mono text-amber-300">
                            {data.warning ??
                                "Modeling is enabled with warnings from Layer 4. Treat these baselines as diagnostic benchmarks, not deployment-ready results."}
                        </p>
                    </div>
                )}

                {/* Status + Task badge row */}
                <div className={`rounded-xl border ${palette!.border} ${palette!.bg} p-8 flex flex-col md:flex-row md:items-center gap-6`}>
                    <div
                        className={`size-18 rounded-full ${palette!.bg} border ${palette!.border} flex items-center justify-center shrink-0`}
                    >
                        <ToneIcon className={`size-9 ${palette!.text}`} />
                    </div>
                    <div className="flex-1">
                        <p className="text-sm font-mono uppercase tracking-widest text-muted-foreground mb-2">
                            Decision Status
                        </p>
                        <h1 className={`text-4xl md:text-5xl font-bold tracking-tight ${palette!.text}`}>
                            {data.status}
                        </h1>
                    </div>
                    {data.task && (
                        <div className="rounded-xl border border-white/10 bg-black/10 px-5 py-4 text-center">
                            <p className="text-xs font-mono uppercase tracking-widest text-muted-foreground mb-1">
                                Task Type
                            </p>
                            <p className="text-2xl font-semibold capitalize">{data.task}</p>
                        </div>
                    )}
                </div>

                {/* ── Model comparison table ────────────────── */}
                <div className="rounded-xl border border-border bg-card/60 backdrop-blur p-7">
                    <div className="flex items-center gap-2 mb-5">
                        <Sparkles className="size-5 text-primary" />
                        <h2 className="text-xl font-semibold">Model Comparison</h2>
                    </div>

                    {data.models.length === 0 ? (
                        <p className="text-sm font-mono text-muted-foreground">Data not suitable for modeling.</p>
                    ) : (
                        <div className="overflow-x-auto">
                            <table className="w-full text-left">
                                <thead>
                                    <tr className="border-b border-white/10 text-xs font-mono uppercase tracking-widest text-muted-foreground">
                                        <th className="py-3 pr-4">Model</th>
                                        {metricKeys.map((key) => (
                                            <th key={key} className="py-3 pr-4">
                                                {fmtMetric(key)}
                                            </th>
                                        ))}
                                        <th className="py-3 pr-4 text-center w-20" />
                                    </tr>
                                </thead>
                                <tbody>
                                    {data.models.map((model: Layer5ModelResult) => {
                                        const isBest = model.name === data.best_model && data.best_model_valid;
                                        return (
                                            <tr
                                                key={model.name}
                                                className={`border-b border-white/5 last:border-b-0 transition-colors ${
                                                    isBest
                                                        ? "bg-emerald-500/5"
                                                        : model.status === "invalid"
                                                          ? "opacity-60"
                                                          : "hover:bg-white/[0.02]"
                                                }`}
                                            >
                                                <td className="py-4 pr-4">
                                                    <span className="text-sm font-semibold capitalize">
                                                        {model.name}
                                                    </span>
                                                </td>
                                                {metricKeys.map((key) => (
                                                    <td
                                                        key={key}
                                                        className={`py-4 pr-4 text-sm font-mono ${isBest ? "text-emerald-400 font-semibold" : "text-foreground"}`}
                                                    >
                                                        {fmtValue(key, model.metrics[key] ?? null)}
                                                    </td>
                                                ))}
                                                <td className="py-4 pr-4 text-center">
                                                     {isBest && data.best_model_valid && (
                                                         <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-emerald-500/15 text-emerald-400 text-[11px] font-mono font-semibold uppercase tracking-wider">
                                                             <Trophy className="size-3" />
                                                             Best
                                                         </span>
                                                     )}
                                                     {model.status === "invalid" && (
                                                         <span className="inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full bg-red-500/15 text-red-400 text-[11px] font-mono font-semibold uppercase tracking-wider">
                                                             Invalid
                                                         </span>
                                                     )}
                                                 </td>
                                            </tr>
                                        );
                                    })}
                                </tbody>
                            </table>
                        </div>
                    )}
                </div>

                {/* ── Best model callout ─────────────────────── */}
                {data.best_model && data.best_model_valid && (
                    <div className="rounded-xl border border-emerald-500/20 bg-emerald-500/5 p-6 flex items-center gap-4">
                        <div className="size-12 rounded-full bg-emerald-500/15 border border-emerald-500/20 flex items-center justify-center shrink-0">
                            <Crown className="size-6 text-emerald-400" />
                        </div>
                        <div>
                            <p className="text-xs font-mono uppercase tracking-widest text-muted-foreground mb-0.5">
                                Best Performing Model
                            </p>
                            <p className="text-lg font-semibold capitalize text-emerald-400">
                                {data.best_model}
                            </p>
                        </div>
                    </div>
                )}

                {/* ── All invalid warning ─────────────────────── */}
                {!data.best_model_valid && data.models.length > 0 && (
                    <div className="rounded-xl border border-red-500/25 bg-red-500/5 p-5">
                        <p className="text-sm font-mono text-red-300">
                            All models failed to beat the baseline. No model was selected as best.
                        </p>
                    </div>
                )}

                {/* ── Visualization ──────────────────────────── */}
                {data.visualization?.type === "confusion_matrix" && <ConfusionMatrix viz={data.visualization} />}
                {data.visualization?.type === "residual_plot" && <ResidualPlot viz={data.visualization} />}

                {/* ── Insight ────────────────────────────────── */}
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
