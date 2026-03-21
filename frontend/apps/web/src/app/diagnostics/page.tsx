"use client";

import { useEffect, useRef } from "react";
import { useRouter } from "next/navigation";
import Link from "next/link";
import type { Route } from "next";
import { Activity, ArrowRight, Play } from "lucide-react";
import { AnimatePresence } from "framer-motion";
import FileUpload from "@/components/file-upload";
import TargetColumnSelector from "@/components/target-column-selector";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/status-badge";
import { NewSessionButton } from "@/components/new-session-button";
import { createSession, getSession, runAnalysis, type FileValidationResponse } from "@/lib/api";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";

export default function DiagnosticsPage() {
    const router = useRouter();
    const state = useDiagnosticsStore((s) => s.state);
    const sessionId = useDiagnosticsStore((s) => s.sessionId);
    const sessionState = useDiagnosticsStore((s) => s.sessionState);
    const uploadedFile = useDiagnosticsStore((s) => s.uploadedFile);
    const validationError = useDiagnosticsStore((s) => s.validationError);
    const analysisError = useDiagnosticsStore((s) => s.analysisError);
    const selectedTarget = useDiagnosticsStore((s) => s.selectedTarget);
    const targetConfirmed = useDiagnosticsStore((s) => s.targetConfirmed);

    const setState = useDiagnosticsStore((s) => s.setState);
    const setSessionState = useDiagnosticsStore((s) => s.setSessionState);
    const setUploadedFile = useDiagnosticsStore((s) => s.setUploadedFile);
    const setValidationError = useDiagnosticsStore((s) => s.setValidationError);
    const setAnalysisError = useDiagnosticsStore((s) => s.setAnalysisError);
    const applySession = useDiagnosticsStore((s) => s.applySession);
    const clearSessionData = useDiagnosticsStore((s) => s.clearSessionData);
    const bootstrappedRef = useRef(false);

    useEffect(() => {
        if (bootstrappedRef.current) {
            return;
        }
        bootstrappedRef.current = true;

        async function bootstrap() {
            try {
                if (sessionId) {
                    const session = await getSession(sessionId);
                    applySession(session);
                    return;
                }

                const session = await createSession();
                applySession(session);
            } catch {
                clearSessionData();
                try {
                    const session = await createSession();
                    applySession(session);
                } catch {
                    // Leave the UI reset if the backend is unavailable.
                }
            }
        }

        bootstrap();
    }, [applySession, clearSessionData, sessionId]);

    const handleFileValidated = (response: FileValidationResponse) => {
        if (!response.is_valid) {
            setValidationError(response.error || "File validation failed");
            setState("error");
            return;
        }

        setUploadedFile(response);
        setSessionState(response.state);
        setValidationError(null);
        setState("file-uploaded");
    };

    const handleUploadReset = async () => {
        clearSessionData();
        const session = await createSession();
        applySession(session);
    };

    const handleRunAnalysis = async () => {
        if (!sessionId) {
            setAnalysisError("No active session.");
            setState("error");
            return;
        }

        setState("running");
        setAnalysisError(null);

        try {
            await runAnalysis(sessionId);
            const session = await getSession(sessionId);
            applySession(session);
            setState("complete");
            router.push("/diagnostics/layer1-report");
        } catch (err) {
            setAnalysisError(err instanceof Error ? err.message : "Analysis failed");
            setState("error");
        }
    };

    const showTargetSelector =
        sessionState === "DATA_UPLOADED" ||
        sessionState === "TARGET_SELECTED" ||
        sessionState === "LAYER1_DONE" ||
        sessionState === "LAYER2_DONE" ||
        sessionState === "LAYER3_DONE" ||
        sessionState === "LAYER4_DONE" ||
        sessionState === "MODEL_READY" ||
        sessionState === "MODEL_EXECUTED";

    const showRunButton = sessionState === "TARGET_SELECTED" && targetConfirmed;

    return (
        <main className="flex-grow flex flex-col relative min-h-[calc(100vh-8rem)]">
            <div className="absolute inset-0 bg-grid-pattern pointer-events-none z-0" />

            <section className="relative z-10 flex flex-col items-center py-16 px-6">
                <div className="text-center mb-8">
                    <div className="inline-flex items-center justify-center size-14 rounded-full bg-primary/10 text-primary mb-4">
                        <Activity className="size-7" />
                    </div>
                    <h1 className="text-3xl md:text-4xl font-bold tracking-tight mb-3 text-foreground">
                        Run Diagnostics
                    </h1>
                    <p className="text-muted-foreground font-mono max-w-lg mx-auto">
                        Upload your dataset to analyze data quality, detect anomalies, and assess modeling readiness.
                    </p>
                </div>

                <div className="mb-6 flex items-center justify-center gap-3">
                    <AnimatePresence mode="wait">
                        {state === "idle" && (
                            <StatusBadge key="idle" status="info" message={`Workflow State: ${sessionState}`} />
                        )}
                        {state === "file-uploaded" && uploadedFile && (
                            <StatusBadge key="file-uploaded" status="success" message={`File validated: ${uploadedFile.filename}`} />
                        )}
                        {state === "target-selected" && selectedTarget && (
                            <StatusBadge key="target-selected" status="success" message={`Target: ${selectedTarget} - ready to analyze`} />
                        )}
                        {state === "running" && (
                            <StatusBadge key="running" status="loading" message="Running Layer 1 analysis..." />
                        )}
                        {state === "complete" && (
                            <StatusBadge key="complete" status="success" message={`Workflow State: ${sessionState}`} />
                        )}
                        {state === "error" && (validationError || analysisError) && (
                            <StatusBadge key="error" status="error" message={validationError || analysisError || "Error occurred"} />
                        )}
                    </AnimatePresence>
                    <NewSessionButton />
                </div>

                <FileUpload onFileValidated={handleFileValidated} onReset={handleUploadReset} />

                {showTargetSelector && <TargetColumnSelector />}

                {showRunButton && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Button size="lg" onClick={handleRunAnalysis} disabled={state === "running"} className="gap-2 h-12 px-8">
                            {state === "running" ? (
                                <>
                                    <span className="animate-spin">...</span>
                                    Running Analysis...
                                </>
                            ) : (
                                <>
                                    <Play className="size-5" />
                                    Run Layer 1 Analysis
                                </>
                            )}
                        </Button>
                    </div>
                )}

                {sessionState === "LAYER1_DONE" && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Link href={"/diagnostics/layer1-report" as Route}>
                            <Button size="lg" className="gap-2 h-12 px-8">
                                <ArrowRight className="size-5" />
                                Resume Layer 1
                            </Button>
                        </Link>
                    </div>
                )}

                {sessionState === "LAYER2_DONE" && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Link href={"/diagnostics/layer2-report" as Route}>
                            <Button size="lg" className="gap-2 h-12 px-8">
                                <ArrowRight className="size-5" />
                                Resume Layer 2
                            </Button>
                        </Link>
                    </div>
                )}

                {sessionState === "LAYER3_DONE" && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Link href={"/diagnostics/layer3-report" as Route}>
                            <Button size="lg" className="gap-2 h-12 px-8">
                                <ArrowRight className="size-5" />
                                Resume Layer 3
                            </Button>
                        </Link>
                    </div>
                )}

                {sessionState === "LAYER4_DONE" && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Link href={"/diagnostics/layer4-report" as Route}>
                            <Button size="lg" className="gap-2 h-12 px-8">
                                <ArrowRight className="size-5" />
                                Resume Layer 4
                            </Button>
                        </Link>
                    </div>
                )}

                <div className="mt-8 flex flex-row gap-6 opacity-50">
                    <span className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">
                        Run Id: {sessionId ? sessionId.slice(0, 8) : "none"}
                    </span>
                    <span className="text-[10px] font-mono uppercase tracking-widest text-muted-foreground">
                        Workflow State: {sessionState}
                    </span>
                </div>
            </section>
        </main>
    );
}
