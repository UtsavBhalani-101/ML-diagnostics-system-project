"use client";

import { useEffect, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import { createSession, getSession, type DiagnosticLayer } from "@/lib/api";
import {
    canViewLayer,
    getRouteForState,
    isValidDiagnosticsRoute,
    layerRoutes,
    sessionStateRank,
} from "@/lib/diagnostics-flow";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";

/** Map a pathname to the layer it represents (if any). */
function layerForPathname(pathname: string): DiagnosticLayer | null {
    for (const [layer, route] of Object.entries(layerRoutes)) {
        if (pathname === route) {
            return layer as DiagnosticLayer;
        }
    }
    return null;
}

export function DiagnosticsSessionProvider({ children }: { children: React.ReactNode }) {
    const router = useRouter();
    const pathname = usePathname();
    const bootStatus = useDiagnosticsStore((s) => s.bootStatus);
    const sessionId = useDiagnosticsStore((s) => s.session.session_id);
    const applySession = useDiagnosticsStore((s) => s.applySession);
    const clearSessionData = useDiagnosticsStore((s) => s.clearSessionData);
    const setBootStatus = useDiagnosticsStore((s) => s.setBootStatus);
    const startedRef = useRef(false);

    useEffect(() => {
        if (startedRef.current) {
            return;
        }
        startedRef.current = true;

        const bootstrap = async () => {
            setBootStatus("loading");
            try {
                if (sessionId) {
                    const existingSession = await getSession(sessionId);
                    applySession(existingSession);
                    setBootStatus("ready");
                    return;
                }

                const newSession = await createSession();
                applySession(newSession);
                setBootStatus("ready");
            } catch {
                clearSessionData();
                try {
                    const fallbackSession = await createSession();
                    applySession(fallbackSession);
                    setBootStatus("ready");
                } catch {
                    setBootStatus("error");
                }
            }
        };

        void bootstrap();
    }, [applySession, clearSessionData, sessionId, setBootStatus]);

    const currentState = useDiagnosticsStore((s) => s.session.current_state);

    useEffect(() => {
        if (bootStatus !== "ready" || !isValidDiagnosticsRoute(pathname)) {
            return;
        }

        // If the user is on the /diagnostics hub and has already completed Layer 1+,
        // redirect them to the route matching their latest state.
        if (pathname === "/diagnostics" && sessionStateRank[currentState] >= sessionStateRank.LAYER1_DONE) {
            router.replace(getRouteForState(currentState));
            return;
        }

        // If the user is on a specific layer route, only redirect if they are NOT
        // allowed to view that layer yet (i.e. they haven't completed it).
        // This lets users freely navigate back to earlier layers they've already completed.
        const targetLayer = layerForPathname(pathname);
        if (targetLayer && !canViewLayer(currentState, targetLayer)) {
            router.replace(getRouteForState(currentState));
        }
    }, [bootStatus, currentState, pathname, router]);

    return <>{children}</>;
}
