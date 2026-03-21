"use client";

import { useEffect, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import { createSession, getSession } from "@/lib/api";
import { getRouteForState, isValidDiagnosticsRoute, sessionStateRank } from "@/lib/diagnostics-flow";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";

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

        const validRoute = getRouteForState(currentState);
        const shouldRedirectToStateRoute =
            pathname !== validRoute &&
            (pathname !== "/diagnostics" || sessionStateRank[currentState] >= sessionStateRank.LAYER1_DONE);

        if (shouldRedirectToStateRoute) {
            router.replace(validRoute);
        }
    }, [bootStatus, currentState, pathname, router]);

    return <>{children}</>;
}
