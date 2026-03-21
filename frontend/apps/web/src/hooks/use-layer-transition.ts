"use client";

import { useRouter } from "next/navigation";
import {
    canRunModel,
    getSession,
    runAnalysis,
    runLayer2,
    runLayer3,
    runLayer4,
    runLayer5,
    type DiagnosticLayer,
} from "@/lib/api";
import {
    canExecuteLayer,
    canViewLayer,
    completionStateByLayer,
    executionStateByLayer,
    getRouteForState,
    layerRoutes,
} from "@/lib/diagnostics-flow";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";

export function useLayerTransition() {
    const router = useRouter();
    const sessionId = useDiagnosticsStore((s) => s.session.session_id);
    const currentState = useDiagnosticsStore((s) => s.session.current_state);
    const applySession = useDiagnosticsStore((s) => s.applySession);

    async function refreshSession() {
        if (!sessionId) {
            throw new Error("No active session.");
        }
        const session = await getSession(sessionId);
        applySession(session);
        return session;
    }

    async function transitionToLayer(targetLayer: DiagnosticLayer, options?: { execute?: boolean }) {
        if (!sessionId) {
            throw new Error("No active session.");
        }

        let session = await refreshSession();
        const latestState = session.current_state ?? session.state;

        if (options?.execute) {
            if (!canExecuteLayer(latestState, targetLayer)) {
                if (canViewLayer(latestState, targetLayer)) {
                    router.push(layerRoutes[targetLayer]);
                    return;
                }
                throw new Error(
                    `Invalid transition. ${targetLayer} can only run from ${executionStateByLayer[targetLayer]}.`
                );
            }

            if (targetLayer === "models" && !canRunModel(session.layer4_result?.final_decision)) {
                throw new Error("Modeling is disabled due to critical data issues");
            }

            if (targetLayer === "layer1") {
                await runAnalysis(sessionId);
            } else if (targetLayer === "layer2") {
                await runLayer2(sessionId);
            } else if (targetLayer === "layer3") {
                await runLayer3(sessionId);
            } else if (targetLayer === "layer4") {
                await runLayer4(sessionId);
            } else {
                await runLayer5(sessionId);
            }

            session = await refreshSession();
            const completedState = session.current_state ?? session.state;
            if (completedState !== completionStateByLayer[targetLayer]) {
                throw new Error(`Unexpected session state after running ${targetLayer}.`);
            }
            router.push(layerRoutes[targetLayer]);
            return;
        }

        if (!canViewLayer(latestState, targetLayer)) {
            router.push(getRouteForState(latestState));
            return;
        }

        router.push(layerRoutes[targetLayer]);
    }

    return {
        currentState,
        transitionToLayer,
    };
}
