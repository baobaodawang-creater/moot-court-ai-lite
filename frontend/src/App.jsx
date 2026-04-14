import AnalyticsPanel from "./components/AnalyticsPanel";
import CasePanel from "./components/CasePanel";
import ControlBar from "./components/ControlBar";
import CourtRoom from "./components/CourtRoom";
import InfoPanel from "./components/InfoPanel";
import ImportCaseDialog from "./components/ImportCaseDialog";
import { Button } from "./components/ui/button";
import { Dialog } from "./components/ui/dialog";
import { Textarea } from "./components/ui/textarea";
import { useExport } from "./hooks/useExport";
import { useTrialControl } from "./hooks/useTrialControl";

export default function App() {
  const trialControl = useTrialControl();
  const { handleExport } = useExport({
    trialId: trialControl.trialId,
    status: trialControl.status,
    onError: (msg) => console.error(msg)
  });

  const {
    cases,
    selectedCase,
    caseDetail,
    trialId,
    status,
    utterances,
    activeTab,
    setActiveTab,
    humanOpen,
    setHumanOpen,
    humanText,
    setHumanText,
    importOpen,
    setImportOpen,
    importFiles,
    importing,
    analyticsOpen,
    setAnalyticsOpen,
    booting,
    error,
    trialMode,
    setTrialMode,
    replayDemoId,
    setReplayDemoId,
    presenterMode,
    setPresenterMode,
    isAutoPlaying,
    streamingIndex,
    isStreaming,
    handleNextStep,
    handleCaseChange,
    submitHumanInput,
    appendImportFiles,
    removeImportFile,
    handleImportParse,
    handleCreateTrialWithCurrentMode,
    handleRiskReport,
    startAutoPlay,
    pauseAutoPlay,
    modeLabel,
    demoLabel
  } = trialControl;

  return (
    <main className="min-h-screen px-3 py-3 md:px-5 md:py-5">
      <div className="mx-auto w-full max-w-[1800px]">
        <header className="mb-4 rounded-2xl border border-court-border bg-court-panel/95 px-4 py-3 shadow-panel">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h1 className="text-lg font-bold tracking-wide text-slate-100">⚖️ AI 模拟法庭 · 民事庭审系统</h1>
              <p className="text-xs text-slate-400">三角色回合制庭审 | 深色庄重法庭主题</p>
            </div>
            <div className="flex items-center gap-3">
              <div className="text-xs text-slate-400">
                {presenterMode ? null : (
                  <div>
                    当前庭审 ID：<span className="font-mono text-slate-200">{trialId || "创建中"}</span>
                  </div>
                )}
                <div className="mt-1">
                  当前模式：<span className="text-slate-200">{modeLabel}</span>
                  {status?.mode === "replay" ? (
                    <span className="ml-2 text-slate-300">| 演示：{demoLabel}</span>
                  ) : null}
                </div>
              </div>
              <Button
                variant="secondary"
                onClick={() => setAnalyticsOpen(true)}
                disabled={!trialId}
              >
                统计分析
              </Button>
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
          demoOptions={trialControl.replayDemos}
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

      <AnalyticsPanel
        trialId={trialId}
        visible={analyticsOpen}
        onClose={() => setAnalyticsOpen(false)}
      />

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
