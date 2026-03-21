"use client";

import { AnimatedTabs } from "@/components/animated-tabs";


export function LayerReportTabs() {
    return (
        <AnimatedTabs
            tabs={[
                { label: "Layer 1", href: "/diagnostics/layer1-report" },
                { label: "Layer 2", href: "/diagnostics/layer2-report" },
                { label: "Layer 3", href: "/diagnostics/layer3-report" },
            ]}
        />
    );
}
