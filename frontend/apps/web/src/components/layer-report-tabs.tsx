"use client";

import { usePathname, useRouter } from "next/navigation";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";
import type { SessionState } from "@/lib/api";


const tabs = [
    { label: "Layer 1", href: "/diagnostics/layer1-report", minState: "LAYER1_DONE" as SessionState },
    { label: "Layer 2", href: "/diagnostics/layer2-report", minState: "LAYER1_DONE" as SessionState },
    { label: "Layer 3", href: "/diagnostics/layer3-report", minState: "LAYER2_DONE" as SessionState },
    { label: "Layer 4", href: "/diagnostics/layer4-report", minState: "LAYER3_DONE" as SessionState },
];

const stateRank: Record<SessionState, number> = {
    NO_SESSION: 0,
    DATA_UPLOADED: 1,
    TARGET_SELECTED: 2,
    LAYER1_DONE: 3,
    LAYER2_DONE: 4,
    LAYER3_DONE: 5,
    LAYER4_DONE: 6,
    MODEL_READY: 7,
    MODEL_EXECUTED: 8,
};


export function LayerReportTabs() {
    const router = useRouter();
    const pathname = usePathname();
    const sessionState = useDiagnosticsStore((s) => s.sessionState);

    return (
        <div className="relative bg-secondary/50 border border-primary/10 mx-auto flex w-fit items-center rounded-full py-2 px-4 gap-1">
            {tabs.map((tab) => {
                const isActive = pathname === tab.href;
                const isAllowed = stateRank[sessionState] >= stateRank[tab.minState];

                return (
                    <button
                        key={tab.href}
                        onClick={() => {
                            if (isAllowed) {
                                router.push(tab.href);
                            }
                        }}
                        disabled={!isAllowed}
                        className={[
                            "flex h-8 items-center rounded-full px-3 text-sm font-medium transition-colors",
                            isActive ? "bg-primary text-primary-foreground" : "text-muted-foreground",
                            !isAllowed ? "opacity-40 cursor-not-allowed" : "cursor-pointer hover:text-foreground",
                        ].join(" ")}
                    >
                        {tab.label}
                    </button>
                );
            })}
        </div>
    );
}
