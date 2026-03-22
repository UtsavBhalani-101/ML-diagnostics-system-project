"use client";

import { Activity, ArrowRight, Play } from "lucide-react";
import { AnimatePresence } from "framer-motion";
import FileUpload from "@/components/file-upload";
import TargetColumnSelector from "@/components/target-column-selector";
import { Button } from "@/components/ui/button";
import { StatusBadge } from "@/components/status-badge";
import { NewSessionButton } from "@/components/new-session-button";
import { getSession, resetSession, type FileValidationResponse } from "@/lib/api";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";
import { useLayerTransition } from "@/hooks/use-layer-transition";

export default function DiagnosticsPage() {
    const viewState = useDiagnosticsStore((s) => s.viewState);
    const sessionId = useDiagnosticsStore((s) => s.session.session_id);
    const sessionState = useDiagnosticsStore((s) => s.session.current_state);
    const uploadedFile = useDiagnosticsStore((s) => s.uploadedFile);
    const validationError = useDiagnosticsStore((s) => s.validationError);
    const analysisError = useDiagnosticsStore((s) => s.analysisError);
    const selectedTarget = useDiagnosticsStore((s) => s.selectedTarget);
    const targetConfirmed = useDiagnosticsStore((s) => s.targetConfirmed);

    const setViewState = useDiagnosticsStore((s) => s.setViewState);
    const setUploadedFile = useDiagnosticsStore((s) => s.setUploadedFile);
    const setValidationError = useDiagnosticsStore((s) => s.setValidationError);
    const setAnalysisError = useDiagnosticsStore((s) => s.setAnalysisError);
    const applySession = useDiagnosticsStore((s) => s.applySession);
    const setColumns = useDiagnosticsStore((s) => s.setColumns);
    const setSelectedTarget = useDiagnosticsStore((s) => s.setSelectedTarget);
    const setTargetConfirmed = useDiagnosticsStore((s) => s.setTargetConfirmed);
    const { transitionToLayer } = useLayerTransition();

    const handleFileValidated = (response: FileValidationResponse) => {
        if (!response.is_valid) {
            setValidationError(response.error || "File validation failed");
            setViewState("error");
            return;
        }

        // Clear stale columns/target from previous upload so they are re-fetched
        setColumns([], "");
        setSelectedTarget(null);
        setTargetConfirmed(false);

        setUploadedFile(response);
        setValidationError(null);
        setViewState("file-uploaded");
        void getSession(response.session_id).then(applySession).catch(() => undefined);
    };

    const handleRunAnalysis = async () => {
        if (!sessionId) {
            setAnalysisError("No active session.");
            setViewState("error");
            return;
        }

        setViewState("running");
        setAnalysisError(null);

        try {
            await transitionToLayer("layer1", { execute: true });
            setViewState("complete");
        } catch (err) {
            setAnalysisError(err instanceof Error ? err.message : "Analysis failed");
            setViewState("error");
        }
    };

    const handleUploadReset = async () => {
        if (!sessionId) {
            return;
        }

        try {
            // Clear stale columns/target before resetting
            setColumns([], "");
            setSelectedTarget(null);
            setTargetConfirmed(false);

            const session = await resetSession(sessionId);
            applySession(session);
        } catch {
            setValidationError("Failed to reset the current session.");
            setViewState("error");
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
                        {viewState === "idle" && (
                            <StatusBadge key="idle" status="info" message={`Workflow State: ${sessionState}`} />
                        )}
                        {viewState === "file-uploaded" && uploadedFile && (
                            <StatusBadge key="file-uploaded" status="success" message={`File validated: ${uploadedFile.filename}`} />
                        )}
                        {viewState === "target-selected" && selectedTarget && (
                            <StatusBadge key="target-selected" status="success" message={`Target: ${selectedTarget} - ready to analyze`} />
                        )}
                        {viewState === "running" && (
                            <StatusBadge key="running" status="loading" message="Running Layer 1 analysis..." />
                        )}
                        {viewState === "complete" && (
                            <StatusBadge key="complete" status="success" message={`Workflow State: ${sessionState}`} />
                        )}
                        {viewState === "error" && (validationError || analysisError) && (
                            <StatusBadge key="error" status="error" message={validationError || analysisError || "Error occurred"} />
                        )}
                    </AnimatePresence>
                    <NewSessionButton />
                </div>

                <FileUpload onFileValidated={handleFileValidated} onReset={handleUploadReset} />

                {showTargetSelector && <TargetColumnSelector />}

                {showRunButton && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Button size="lg" onClick={handleRunAnalysis} disabled={viewState === "running"} className="gap-2 h-12 px-8">
                            {viewState === "running" ? (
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
                        <Button size="lg" className="gap-2 h-12 px-8" onClick={() => void transitionToLayer("layer1")}>
                            <ArrowRight className="size-5" />
                            Resume Layer 1
                        </Button>
                    </div>
                )}

                {sessionState === "LAYER2_DONE" && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Button size="lg" className="gap-2 h-12 px-8" onClick={() => void transitionToLayer("layer2")}>
                            <ArrowRight className="size-5" />
                            Resume Layer 2
                        </Button>
                    </div>
                )}

                {sessionState === "LAYER3_DONE" && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Button size="lg" className="gap-2 h-12 px-8" onClick={() => void transitionToLayer("layer3")}>
                            <ArrowRight className="size-5" />
                            Resume Layer 3
                        </Button>
                    </div>
                )}

                {sessionState === "LAYER4_DONE" && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Button size="lg" className="gap-2 h-12 px-8" onClick={() => void transitionToLayer("layer4")}>
                            <ArrowRight className="size-5" />
                            Resume Layer 4
                        </Button>
                    </div>
                )}

                {sessionState === "MODEL_EXECUTED" && (
                    <div className="mt-8 flex flex-col items-center gap-4">
                        <Button size="lg" className="gap-2 h-12 px-8" onClick={() => void transitionToLayer("models")}>
                            <ArrowRight className="size-5" />
                            Resume Models
                        </Button>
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
