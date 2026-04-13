import { useCallback, useEffect, useRef, useState } from "react";

import CasePanel from "./components/CasePanel";
import ControlBar from "./components/ControlBar";
import CourtRoom from "./components/CourtRoom";
import InfoPanel from "./components/InfoPanel";
import ImportCaseDialog from "./components/ImportCaseDialog";
import { Button } from "./components/ui/button";
import { Dialog } from "./components/ui/dialog";
import { Textarea } from "./components/ui/textarea";
import { useSSE } from "./hooks/useSSE";

async function fetchJSON(url, options = {}) {
  const response = await fetch(url, {
    headers: {
      "Content-Type": "application/json",
      ...(options.headers || {})
    },
    ...options
  });

  if (!response.ok) {
    const message = `请求失败：${response.status}`;
    throw new Error(message);
  }
  return response.json();
}

export default function App() {
  const AUTO_PLAY_INTERVAL_MS = 2500;

  const [cases, setCases] = useState([]);
  const [replayDemos, setReplayDemos] = useState([]);
  const [selectedCase, setSelectedCase] = useState("");
  const [caseDetail, setCaseDetail] = useState(null);

  const [trialId, setTrialId] = useState("");
  const [status, setStatus] = useState(null);
  const [utterances, setUtterances] = useState([]);

  const [activeTab, setActiveTab] = useState("overview");
  const [humanOpen, setHumanOpen] = useState(false);
  const [humanText, setHumanText] = useState("");
  const [importOpen, setImportOpen] = useState(false);
  const [importFiles, setImportFiles] = useState([]);
  const [importing, setImporting] = useState(false);

  const [booting, setBooting] = useState(true);
  const [error, setError] = useState("");
  const [trialMode, setTrialMode] = useState("live");
  const [replayDemoId, setReplayDemoId] = useState("");
  const [presenterMode, setPresenterMode] = useState(false);
  const [isAutoPlaying, setIsAutoPlaying] = useState(false);

  const [streamingIndex, setStreamingIndex] = useState(-1);
  const streamLocalIdRef = useRef("");
  const statusRef = useRef(null);
  const autoPlayRef = useRef(false);

  const { isStreaming, runNextStep, runStream } = useSSE();

  useEffect(() => {
    statusRef.current = status;
  }, [status]);

  const loadCases = useCallback(async () => {
    const caseList = await fetchJSON("/api/cases");
    setCases(caseList);
    return caseList;
  }, []);

  const loadReplayDemos = useCallback(async () => {
    const list = await fetchJSON("/api/replays");
    setReplayDemos(Array.isArray(list) ? list : []);
    return Array.isArray(list) ? list : [];
  }, []);

  const refreshTrialStatus = useCallback(async (id) => {
    const data = await fetchJSON(`/api/trial/${id}/status`);
    setStatus(data);
    return data;
  }, []);

  const refreshTranscript = useCallback(async (id) => {
    const data = await fetchJSON(`/api/trial/${id}/transcript`);
    setUtterances(data);
    return data;
  }, []);

  const bootstrapTrial = useCallback(
    async (caseName, options = {}) => {
      if (!caseName) return;
      setBooting(true);
      setError("");

      try {
        const mode = options.mode || "live";
        const demoId = options.demoId || replayDemoId || replayDemos[0]?.demo_id || "";
        const createPayload = {
          case_name: caseName,
          evidence_rounds: 2,
          mode
        };
        if (mode === "replay") {
          createPayload.demo_id = demoId;
        }

        const [detail, created] = await Promise.all([
          fetchJSON(`/api/cases/${caseName}`),
          fetchJSON("/api/trial/create", {
            method: "POST",
            body: JSON.stringify(createPayload)
          })
        ]);

        const newTrialId = created.trial_id;
        setCaseDetail(detail);
        setTrialId(newTrialId);
        setSelectedCase(caseName);
        setUtterances([]);
        setStreamingIndex(-1);
        streamLocalIdRef.current = "";

        await Promise.all([refreshTrialStatus(newTrialId), refreshTranscript(newTrialId)]);
      } catch (e) {
        setError(e.message || "创建庭审失败");
      } finally {
        setBooting(false);
      }
    },
    [refreshTrialStatus, refreshTranscript, replayDemoId, replayDemos]
  );

  useEffect(() => {
    async function init() {
      setBooting(true);
      setError("");
      try {
        const caseList = await loadCases();

        if (caseList.length === 0) {
          setError("后端没有可用案件，请先在 backend/cases 下准备案件目录");
          setBooting(false);
          return;
        }

        try {
          const demos = await loadReplayDemos();
          if (demos.length > 0) {
            setReplayDemoId(demos[0].demo_id);
          }
        } catch {
          setReplayDemos([]);
        }

        await bootstrapTrial(caseList[0], { mode: "live" });
      } catch (e) {
        setError(e.message || "初始化失败，请检查后端是否启动");
        setBooting(false);
      }
    }

    init();
  }, [bootstrapTrial, loadCases, loadReplayDemos]);

  const handleNextStep = useCallback(async () => {
    if (!trialId || isStreaming || status?.finished) return;
    setError("");

    await runNextStep({
      trialId,
      onStageInfo: (data) => {
        const localId = `stream-${Date.now()}`;
        streamLocalIdRef.current = localId;
        setUtterances((prev) => {
          const next = [
            ...prev,
            {
              local_id: localId,
              stage: data.stage,
              stage_label: data.label,
              role: data.role,
              content: "",
              token_count: 0
            }
          ];
          setStreamingIndex(next.length - 1);
          return next;
        });

        setStatus((prev) => ({
          ...(prev || {}),
          stage: data.stage,
          role: data.role,
          label: data.label
        }));
      },
      onToken: (data) => {
        const localId = streamLocalIdRef.current;
        setUtterances((prev) =>
          prev.map((item) =>
            item.local_id === localId
              ? {
                  ...item,
                  content: `${item.content}${data.content || ""}`
                }
              : item
          )
        );
      },
      onDone: async () => {
        const localId = streamLocalIdRef.current;
        setUtterances((prev) =>
          prev.map((item) =>
            item.local_id === localId
              ? {
                  ...item,
                  token_count: item.content.length
                }
              : item
          )
        );
        setStreamingIndex(-1);
        streamLocalIdRef.current = "";

        await refreshTrialStatus(trialId);
      },
      onError: (data) => {
        setStreamingIndex(-1);
        streamLocalIdRef.current = "";
        setError(data?.message || "庭审推进失败");
      }
    });
  }, [trialId, isStreaming, runNextStep, status?.finished, refreshTrialStatus]);

  const handleCaseChange = useCallback(
    async (caseName) => {
      if (!caseName || caseName === selectedCase) return;
      await bootstrapTrial(caseName, { mode: trialMode, demoId: replayDemoId });
    },
    [bootstrapTrial, replayDemoId, selectedCase, trialMode]
  );

  const submitHumanInput = useCallback(async () => {
    if (!trialId || !humanText.trim()) return;
    try {
      await fetchJSON(`/api/trial/${trialId}/human_input`, {
        method: "POST",
        body: JSON.stringify({ role: "human", content: humanText.trim() })
      });

      setHumanOpen(false);
      setHumanText("");
      await refreshTranscript(trialId);
      await refreshTrialStatus(trialId);
    } catch (e) {
      setError(e.message || "人工接管提交失败");
    }
  }, [trialId, humanText, refreshTrialStatus, refreshTranscript]);

  const appendImportFiles = useCallback((incoming) => {
    if (!incoming || incoming.length === 0) return;
    const accepted = incoming.filter((f) => f && f.name);
    setImportFiles((prev) => [...prev, ...accepted]);
  }, []);

  const removeImportFile = useCallback((index) => {
    setImportFiles((prev) => prev.filter((_, i) => i !== index));
  }, []);

  const handleImportParse = useCallback(async () => {
    if (importFiles.length === 0 || importing) return;
    setImporting(true);
    setError("");
    try {
      const formData = new FormData();
      importFiles.forEach((file) => {
        formData.append("files", file);
      });

      const response = await fetch("/api/cases/import", {
        method: "POST",
        body: formData
      });
      if (!response.ok) {
        const data = await response.json().catch(() => ({}));
        throw new Error(data.detail || `导入失败：${response.status}`);
      }
      const data = await response.json();
      const importedCaseName = data.case_name;

      await loadCases();
      await bootstrapTrial(importedCaseName, { mode: trialMode, demoId: replayDemoId });
      setImportFiles([]);
      setImportOpen(false);
    } catch (e) {
      setError(e.message || "案卷导入失败");
    } finally {
      setImporting(false);
    }
  }, [importFiles, importing, loadCases, bootstrapTrial, replayDemoId, trialMode]);

  const handleCreateTrialWithCurrentMode = useCallback(async () => {
    const caseName = selectedCase || cases[0];
    if (!caseName) return;
    await bootstrapTrial(caseName, { mode: trialMode, demoId: replayDemoId });
  }, [bootstrapTrial, cases, replayDemoId, selectedCase, trialMode]);

  useEffect(() => {
    if (!replayDemos.length) return;
    const exists = replayDemos.some((item) => item.demo_id === replayDemoId);
    if (!exists) {
      setReplayDemoId(replayDemos[0].demo_id);
    }
  }, [replayDemos, replayDemoId]);

  useEffect(() => {
    if (trialMode !== "replay" && presenterMode) {
      setPresenterMode(false);
    }
  }, [presenterMode, trialMode]);

  useEffect(() => {
    if (trialMode !== "replay" && isAutoPlaying) {
      autoPlayRef.current = false;
      setIsAutoPlaying(false);
    }
  }, [isAutoPlaying, trialMode]);

  const handleExport = useCallback(async (format = "pdf") => {
    if (!trialId || !status?.finished) return;
    try {
      const response = await fetch(`/api/trial/${trialId}/export?format=${format}`, { method: "GET" });
      if (!response.ok) {
        throw new Error(`导出失败：${response.status}`);
      }
      const blob = await response.blob();
      const blobUrl = URL.createObjectURL(blob);
      const a = document.createElement("a");
      a.href = blobUrl;
      const extension = format.toLowerCase() === "docx" ? "docx" : "pdf";
      a.download = `庭审笔录_${trialId.slice(0, 8)}.${extension}`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(blobUrl);
    } catch (e) {
      setError(e.message || "导出失败");
    }
  }, [trialId, status?.finished]);

  const handleRiskReport = useCallback(async () => {
    if (!trialId || !status?.finished || isStreaming) return;
    setError("");

    await runStream({
      url: `/api/trial/${trialId}/risk_report`,
      onStageInfo: (data) => {
        const localId = `risk-${Date.now()}`;
        streamLocalIdRef.current = localId;
        setUtterances((prev) => {
          const next = [
            ...prev,
            {
              local_id: localId,
              stage: data.stage || "RISK_REPORT",
              stage_label: data.label || "诉讼风险推演报告",
              role: data.role || "judge",
              kind: "risk_report",
              content: "",
              token_count: 0
            }
          ];
          setStreamingIndex(next.length - 1);
          return next;
        });
      },
      onToken: (data) => {
        const localId = streamLocalIdRef.current;
        setUtterances((prev) =>
          prev.map((item) =>
            item.local_id === localId
              ? {
                  ...item,
                  content: `${item.content}${data.content || ""}`
                }
              : item
          )
        );
      },
      onDone: async () => {
        const localId = streamLocalIdRef.current;
        setUtterances((prev) =>
          prev.map((item) =>
            item.local_id === localId
              ? {
                  ...item,
                  token_count: item.content.length
                }
              : item
          )
        );
        setStreamingIndex(-1);
        streamLocalIdRef.current = "";

        await refreshTranscript(trialId);
      },
      onError: (data) => {
        setStreamingIndex(-1);
        streamLocalIdRef.current = "";
        setError(data?.message || "风险报告生成失败");
      }
    });
  }, [trialId, status?.finished, isStreaming, runStream, refreshTranscript]);

  const delay = useCallback((ms) => new Promise((resolve) => setTimeout(resolve, ms)), []);

  const startAutoPlay = useCallback(async () => {
    if (trialMode !== "replay") return;
    if (isAutoPlaying || isStreaming) return;
    if (!trialId || statusRef.current?.finished) return;

    setError("");
    autoPlayRef.current = true;
    setIsAutoPlaying(true);

    while (autoPlayRef.current) {
      const beforeStage = statusRef.current?.stage;
      if (!beforeStage || statusRef.current?.finished) break;

      await handleNextStep();

      if (!autoPlayRef.current) break;
      const afterStatus = statusRef.current;
      if (afterStatus?.finished) break;
      if (afterStatus?.stage === beforeStage) break;

      await delay(AUTO_PLAY_INTERVAL_MS);
    }

    autoPlayRef.current = false;
    setIsAutoPlaying(false);
  }, [AUTO_PLAY_INTERVAL_MS, delay, handleNextStep, isAutoPlaying, isStreaming, trialId, trialMode]);

  const pauseAutoPlay = useCallback(() => {
    autoPlayRef.current = false;
    setIsAutoPlaying(false);
  }, []);

  const effectiveMode = status?.mode || trialMode;
  const effectiveDemoId = status?.demo_id || (effectiveMode === "replay" ? replayDemoId : "");
  const modeLabel = effectiveMode === "replay" ? "预录演示" : "实时庭审";
  const demoLabel = replayDemos.find((item) => item.demo_id === effectiveDemoId)?.title || effectiveDemoId || "-";

  return (
    <main className="min-h-screen px-3 py-3 md:px-5 md:py-5">
      <div className="mx-auto w-full max-w-[1800px]">
        <header className="mb-4 rounded-2xl border border-court-border bg-court-panel/95 px-4 py-3 shadow-panel">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-lg font-bold tracking-wide text-slate-100">⚖️ AI 模拟法庭 · 民事庭审系统</h1>
              <p className="text-xs text-slate-400">三角色回合制庭审 | 深色庄重法庭主题</p>
            </div>
            <div className="text-xs text-slate-400">
              {presenterMode ? null : (
                <div>
                  当前庭审 ID：<span className="font-mono text-slate-200">{trialId || "创建中"}</span>
                </div>
              )}
              <div className="mt-1">
                当前模式：<span className="text-slate-200">{modeLabel}</span>
                {effectiveMode === "replay" ? (
                  <span className="ml-2 text-slate-300">| 演示：{demoLabel}</span>
                ) : null}
              </div>
            </div>
          </div>
          {error ? (
            <div className="mt-3 rounded-lg border border-red-500/40 bg-red-900/30 px-3 py-2 text-sm text-red-200">
              {error}
            </div>
          ) : null}
        </header>

        <section className="grid grid-cols-1 gap-4 lg:grid-cols-[1.1fr_1.8fr_1fr]">
          <CasePanel
            cases={cases}
            selectedCase={selectedCase}
            onCaseChange={handleCaseChange}
            tab={activeTab}
            onTabChange={setActiveTab}
            caseDetail={caseDetail}
            onOpenImport={() => setImportOpen(true)}
            presenterMode={presenterMode}
          />

          <CourtRoom utterances={utterances} streamingIndex={streamingIndex} />

          <InfoPanel status={status} utterances={utterances} presenterMode={presenterMode} />
        </section>

        <ControlBar
          status={status}
          isStreaming={isStreaming || booting}
          mode={trialMode}
          demoId={replayDemoId}
          demoOptions={replayDemos}
          onModeChange={setTrialMode}
          onDemoChange={setReplayDemoId}
          onCreateTrial={handleCreateTrialWithCurrentMode}
          createDisabled={!selectedCase || booting || (trialMode === "replay" && !replayDemoId)}
          presenterMode={presenterMode}
          onPresenterToggle={setPresenterMode}
          isAutoPlaying={isAutoPlaying}
          onStartAutoPlay={startAutoPlay}
          onPauseAutoPlay={pauseAutoPlay}
          onNext={handleNextStep}
          onHumanInput={() => setHumanOpen(true)}
          onExport={handleExport}
          onRiskReport={handleRiskReport}
        />
      </div>

      <Dialog open={humanOpen} title="人工接管输入" onClose={() => setHumanOpen(false)}>
        <div className="space-y-3">
          <p className="text-sm text-slate-300">请输入你要追加到当前阶段的发言内容：</p>
          <Textarea
            rows={8}
            placeholder="请输入人工陈述内容..."
            value={humanText}
            onChange={(event) => setHumanText(event.target.value)}
          />
          <div className="flex gap-2">
            <Button variant="secondary" onClick={() => setHumanOpen(false)}>
              取消
            </Button>
            <Button onClick={submitHumanInput} disabled={!humanText.trim()}>
              提交到庭审记录
            </Button>
          </div>
        </div>
      </Dialog>

      <ImportCaseDialog
        open={importOpen}
        files={importFiles}
        loading={importing}
        onClose={() => {
          if (importing) return;
          setImportOpen(false);
        }}
        onPickFiles={appendImportFiles}
        onDropFiles={appendImportFiles}
        onRemoveFile={removeImportFile}
        onParse={handleImportParse}
      />
    </main>
  );
}
