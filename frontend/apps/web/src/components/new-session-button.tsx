"use client";

import { useRouter } from "next/navigation";
import { RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { createSession, resetSession } from "@/lib/api";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";


export function NewSessionButton() {
    const router = useRouter();
    const sessionId = useDiagnosticsStore((s) => s.session.session_id);
    const applySession = useDiagnosticsStore((s) => s.applySession);
    const clearSessionData = useDiagnosticsStore((s) => s.clearSessionData);

    const handleNewSession = async () => {
        try {
            if (sessionId) {
                await resetSession(sessionId);
            }
        } catch {
            // If reset fails, we still create a fresh session and continue.
        }

        clearSessionData();
        const nextSession = await createSession();
        applySession(nextSession);
        router.replace("/diagnostics");
    };

    return (
        <Button variant="outline" onClick={handleNewSession} className="gap-2">
            <RotateCcw className="size-4" />
            New Session
        </Button>
    );
}
