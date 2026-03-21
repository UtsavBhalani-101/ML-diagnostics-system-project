"use client";

import { usePathname } from "next/navigation";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";
import { canViewLayer } from "@/lib/diagnostics-flow";
import { useLayerTransition } from "@/hooks/use-layer-transition";


const tabs = [
    { label: "Layer 1", href: "/diagnostics/layer1-report", layer: "layer1" as const },
    { label: "Layer 2", href: "/diagnostics/layer2-report", layer: "layer2" as const },
    { label: "Layer 3", href: "/diagnostics/layer3-report", layer: "layer3" as const },
    { label: "Layer 4", href: "/diagnostics/layer4-report", layer: "layer4" as const },
    { label: "Models", href: "/models", layer: "models" as const },
];


export function LayerReportTabs() {
    const pathname = usePathname();
    const sessionState = useDiagnosticsStore((s) => s.session.current_state);
    const { transitionToLayer } = useLayerTransition();

    return (
        <div className="relative bg-secondary/50 border border-primary/10 mx-auto flex w-fit items-center rounded-full py-2 px-4 gap-1">
            {tabs.map((tab) => {
                const isActive = pathname === tab.href;
                const isAllowed = canViewLayer(sessionState, tab.layer);

                return (
                    <button
                        key={tab.href}
                        onClick={() => void transitionToLayer(tab.layer)}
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
