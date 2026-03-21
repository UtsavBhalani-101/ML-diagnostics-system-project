"use client";

import { ThemeProvider } from "./theme-provider";
import { Toaster } from "./ui/sonner";
import { DiagnosticsSessionProvider } from "./diagnostics-session-provider";

export default function Providers({ children }: { children: React.ReactNode }) {
  return (
    <ThemeProvider attribute="class" defaultTheme="system" enableSystem disableTransitionOnChange>
      <DiagnosticsSessionProvider>{children}</DiagnosticsSessionProvider>
      <Toaster richColors />
    </ThemeProvider>
  );
}
