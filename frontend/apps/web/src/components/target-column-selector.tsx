"use client";

import { useEffect, useState } from "react";
import { createPortal } from "react-dom";
import { motion } from "framer-motion";
import {
  Target,
  CheckCircle,
  Loader,
  Search,
  ChevronDown,
  X,
} from "lucide-react";

import {
  getDatasetColumns,
  getSession,
  setTargetColumn,
} from "@/lib/api";
import { useDiagnosticsStore } from "@/lib/diagnostics-store";

export default function TargetColumnSelector() {
  const columns = useDiagnosticsStore((s) => s.columns);
  const suggestedTarget = useDiagnosticsStore((s) => s.suggestedTarget);
  const selectedTarget = useDiagnosticsStore((s) => s.selectedTarget);
  const targetConfirmed = useDiagnosticsStore((s) => s.targetConfirmed);
  const sessionId = useDiagnosticsStore((s) => s.session.session_id);

  const setColumns = useDiagnosticsStore((s) => s.setColumns);
  const setSelectedTarget = useDiagnosticsStore((s) => s.setSelectedTarget);
  const setTargetConfirmed = useDiagnosticsStore((s) => s.setTargetConfirmed);
  const setViewState = useDiagnosticsStore((s) => s.setViewState);
  const applySession = useDiagnosticsStore((s) => s.applySession);

  const [loading, setLoading] = useState(columns.length === 0);
  const [confirming, setConfirming] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [modalOpen, setModalOpen] = useState(false);
  const [searchQuery, setSearchQuery] = useState("");

  const [fetchedForSession, setFetchedForSession] = useState<string | null>(null);

  // Fetch columns
  useEffect(() => {
    // Re-fetch if the session changed (prevents stale columns from localStorage)
    if (fetchedForSession === sessionId && columns.length > 0) {
      setLoading(false);
      return;
    }

    async function fetchColumns() {
      if (!sessionId) {
        setError("No active session.");
        setLoading(false);
        return;
      }

      setLoading(true);

      try {
        const res = await getDatasetColumns(sessionId);
        setColumns(res.columns, res.suggested_target);
        setFetchedForSession(sessionId);

        if (res.suggested_target && !selectedTarget) {
          setSelectedTarget(res.suggested_target);
        }
      } catch (err) {
        setError(err instanceof Error ? err.message : "Failed to fetch columns");
      } finally {
        setLoading(false);
      }
    }

    fetchColumns();
  }, [sessionId]); // eslint-disable-line

  const handleSelect = (col: string) => {
    setSelectedTarget(col);
    setTargetConfirmed(false);
    setModalOpen(false);
    setSearchQuery("");
  };

  const handleConfirm = async () => {
    if (!selectedTarget) return;

    setConfirming(true);
    setError(null);

    try {
      if (!sessionId) throw new Error("No active session.");

      const res = await setTargetColumn(sessionId, selectedTarget);

      if (res.valid) {
        setTargetConfirmed(true);
        setViewState("target-selected");
        const session = await getSession(sessionId);
        applySession(session);
      } else {
        setError(res.message || "Invalid target column");
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Failed to set target column");
    } finally {
      setConfirming(false);
    }
  };

  const filteredColumns = columns.filter((col) =>
    col.toLowerCase().includes(searchQuery.toLowerCase())
  );

  // Modal (Portal)
  const Modal = () =>
    createPortal(
      <div
        className="fixed inset-0 z-[99999] flex items-center justify-center p-4"
        style={{ overflow: "hidden" }}
      >
        {/* backdrop */}
        <div
          className="absolute inset-0 bg-background/80 backdrop-blur-sm"
          onClick={() => setModalOpen(false)}
        />

        {/* modal box */}
        <motion.div
          initial={{ opacity: 0, scale: 0.95, y: 10 }}
          animate={{ opacity: 1, scale: 1, y: 0 }}
          className="relative z-10 w-full max-w-md bg-card border border-border rounded-xl shadow-2xl flex flex-col"
          data-lenis-prevent
          data-lenis-prevent-wheel
          data-lenis-prevent-touch
          style={{ maxHeight: "80vh" }}
        >
          {/* Header */}
          <div className="shrink-0 flex items-center justify-between p-4 border-b border-border bg-card">
            <h3 className="text-sm font-semibold text-foreground">Select Target Column</h3>
            <button
              onClick={() => setModalOpen(false)}
              className="text-muted-foreground hover:text-foreground transition-colors"
            >
              <X className="size-4" />
            </button>
          </div>

          {/* Search - sticky inside scroll */}
          <div className="shrink-0 px-4 pt-4 pb-2 bg-card">
            <div className="relative">
              <Search className="absolute left-3 top-1/2 -translate-y-1/2 size-4 text-muted-foreground" />
              <input
                value={searchQuery}
                onChange={(e) => setSearchQuery(e.target.value)}
                placeholder="Search columns..."
                className="w-full pl-9 pr-3 py-2 text-sm font-mono bg-secondary/30 rounded-md border border-border focus:outline-none focus:border-primary/40 text-foreground placeholder:text-muted-foreground/50 transition-colors"
                autoFocus
              />
            </div>
          </div>

          {/* Scrollable list */}
          <div
            className="flex-1 min-h-0 overflow-y-auto overscroll-contain px-4 pb-4"
            style={{ maxHeight: "50vh" }}
          >
            <div className="space-y-1 pt-1">
              {filteredColumns.length === 0 ? (
                <div className="px-3 py-4 text-sm text-muted-foreground font-mono text-center bg-secondary/20 rounded-lg border border-dashed border-border">
                  No columns match "{searchQuery}"
                </div>
              ) : (
                filteredColumns.map((col) => (
                  <button
                    key={col}
                    onClick={() => handleSelect(col)}
                    className={`w-full text-left px-3 py-2.5 rounded-md cursor-pointer text-sm font-mono flex items-center justify-between transition-colors ${selectedTarget === col
                        ? "bg-primary/10 text-primary font-medium"
                        : "text-foreground hover:bg-secondary/60"
                      }`}
                  >
                    <span className="truncate">{col}</span>
                    <div className="flex items-center gap-2 shrink-0">
                      {col === suggestedTarget && (
                        <span className="text-[10px] uppercase px-1.5 py-0.5 rounded bg-primary/10 text-primary/70">
                          suggested
                        </span>
                      )}
                      {selectedTarget === col && <CheckCircle className="size-4" />}
                    </div>
                  </button>
                ))
              )}
            </div>
          </div>
        </motion.div>
      </div>,
      document.body
    );

  if (loading) {
    return (
      <motion.div
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.35 }}
        className="w-full max-w-3xl mx-auto mt-6"
      >
        <div className="rounded-xl border border-border bg-card/60 backdrop-blur p-6 flex items-center gap-4">
          <Loader className="size-5 text-primary animate-spin" />
          <span className="text-sm font-mono text-muted-foreground">
            Loading dataset columns…
          </span>
        </div>
      </motion.div>
    );
  }

  return (
    <motion.div
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ duration: 0.35, delay: 0.1 }}
      className="w-full max-w-3xl mx-auto mt-6"
    >
      <div className="rounded-xl border border-border bg-card/60 backdrop-blur p-6 shadow-sm">
        {/* Header */}
        <div className="flex items-center gap-3 mb-5">
          <div className="size-10 rounded-lg bg-primary/10 border border-primary/20 flex items-center justify-center shrink-0">
            <Target className="size-5 text-primary" />
          </div>
          <div>
            <h3 className="text-base font-semibold text-foreground">
              Select Target Column
            </h3>
            <p className="text-sm text-muted-foreground font-mono mt-0.5">
              Choose the column your model should predict.
            </p>
          </div>
        </div>

        {/* Button */}
        <div className="relative mb-4">
          <button
            type="button"
            onClick={() => setModalOpen(true)}
            disabled={targetConfirmed}
            className={`w-full flex items-center justify-between gap-3 px-4 py-3 rounded-lg border text-left transition-all duration-200 cursor-pointer ${targetConfirmed
                ? "border-emerald-500/30 bg-emerald-500/5"
                : modalOpen
                  ? "border-primary/50 bg-primary/5 ring-2 ring-primary/20"
                  : "border-border bg-secondary/30 hover:border-primary/30 hover:bg-secondary/50"
              }`}
          >
            <span
              className={`text-sm font-mono truncate ${selectedTarget
                  ? "text-foreground font-medium"
                  : "text-muted-foreground"
                }`}
            >
              {selectedTarget || "Select a column..."}
            </span>

            <div className="flex items-center gap-2 shrink-0">
              {selectedTarget && suggestedTarget === selectedTarget && (
                <span className="text-[10px] font-mono uppercase tracking-wider px-2 py-0.5 rounded-full bg-primary/10 text-primary border border-primary/20">
                  Suggested
                </span>
              )}
              {targetConfirmed ? (
                <CheckCircle className="size-4 text-emerald-500" />
              ) : (
                <ChevronDown
                  className={`size-4 text-muted-foreground transition-transform duration-200 ${modalOpen ? "rotate-180" : ""
                    }`}
                />
              )}
            </div>
          </button>
        </div>

        {/* Modal */}
        {modalOpen && <Modal />}

        {/* Error */}
        {error && <p className="text-sm text-red-400 font-mono mb-3">{error}</p>}

        {/* Confirm */}
        {targetConfirmed ? (
          <div className="flex items-center gap-2 text-sm text-emerald-500 font-medium">
            <CheckCircle className="size-4" />
            Target column set to <span className="font-mono font-bold">{selectedTarget}</span>
          </div>
        ) : (
          <button
            onClick={handleConfirm}
            disabled={!selectedTarget || confirming}
            className={`inline-flex items-center gap-2 px-5 py-2.5 rounded-lg text-sm font-medium transition-all duration-200 cursor-pointer ${!selectedTarget || confirming
                ? "bg-transparent text-muted-foreground opacity-70 cursor-not-allowed"
                : "bg-primary text-white hover:bg-primary/90 shadow-sm"
              }`}
          >
            {confirming ? (
              <>
                <Loader className="size-4 animate-spin" />
                Setting target...
              </>
            ) : (
              <>
                <Target className="size-4" />
                Confirm Target Column
              </>
            )}
          </button>
        )}
      </div>
    </motion.div>
  );
}
