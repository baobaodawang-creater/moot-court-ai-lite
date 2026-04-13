import React, { useState } from "react";

import { Button } from "./ui/button";
import { Progress } from "./ui/progress";
import { cn } from "../lib/utils";

export default function ControlBar({
  status,
  isStreaming,
  onNext,
  onHumanInput,
  onExport,
  onRiskReport,
  mode,
  demoId,
  demoOptions,
  onModeChange,
  onDemoChange,
  onCreateTrial,
  createDisabled,
  presenterMode,
  onPresenterToggle,
  isAutoPlaying,
  onStartAutoPlay,
  onPauseAutoPlay
}) {
  const total = status?.progress?.total || 14;
  const current = status?.progress?.current || 0;
  const [exportFormat, setExportFormat] = useState("pdf");

  const handleExportClick = () => {
    onExport?.(exportFormat);
  };

  return (
    <section className="mt-4 rounded-2xl border border-court-border bg-court-panel/95 p-4 shadow-panel">
      <div className="mb-4 flex flex-wrap items-end gap-3 rounded-xl border border-court-border bg-slate-900/60 p-3">
        <div className="min-w-40">
          <div className="mb-1 text-xs text-slate-400">庭审模式</div>
          <select
            className="w-full rounded-lg border border-court-border bg-slate-900 px-3 py-2 text-sm text-slate-100"
            value={mode}
            onChange={(event) => onModeChange?.(event.target.value)}
            disabled={isStreaming}
          >
            <option value="live">实时庭审（live）</option>
            <option value="replay">预录演示（replay）</option>
          </select>
        </div>

        {mode === "replay" ? (
          <div className="flex flex-wrap items-end gap-3">
            <div className="min-w-52">
              <div className="mb-1 text-xs text-slate-400">演示案例</div>
              <select
                className="w-full rounded-lg border border-court-border bg-slate-900 px-3 py-2 text-sm text-slate-100"
                value={demoId}
                onChange={(event) => onDemoChange?.(event.target.value)}
                disabled={isStreaming || !demoOptions?.length}
              >
                {(demoOptions || []).map((item) => (
                  <option key={item.demo_id} value={item.demo_id}>
                    {item.title}
                  </option>
                ))}
              </select>
            </div>

            <label className="mb-1 flex cursor-pointer items-center gap-2 rounded-lg border border-court-border px-3 py-2 text-sm text-slate-200">
              <input
                type="checkbox"
                checked={!!presenterMode}
                onChange={(event) => onPresenterToggle?.(event.target.checked)}
                className="accent-court-accent"
              />
              Presenter Mode
            </label>

            <div className="mb-1 flex items-center gap-2">
              <Button
                variant="secondary"
                onClick={onStartAutoPlay}
                disabled={isStreaming || isAutoPlaying || status?.finished || !status?.stage}
              >
                自动播放
              </Button>
              <Button variant="secondary" onClick={onPauseAutoPlay} disabled={!isAutoPlaying}>
                暂停
              </Button>
            </div>
          </div>
        ) : null}

        <Button variant="secondary" onClick={onCreateTrial} disabled={createDisabled || isStreaming}>
          创建新庭审
        </Button>
      </div>

      <div className="mb-2 flex items-center justify-between text-xs text-slate-300">
        <span>阶段进度</span>
        <span>
          {current}/{total}
        </span>
      </div>

      <Progress value={status?.progress?.percent || 0} />

      <div
        className="mt-3 grid gap-1"
        style={{ gridTemplateColumns: `repeat(${total}, minmax(0, 1fr))` }}
      >
        {Array.from({ length: total }, (_, idx) => {
          const step = idx + 1;
          return (
            <div
              key={step}
              className={cn(
                "h-2 rounded-sm",
                step <= current ? "bg-court-accent" : "bg-slate-700"
              )}
              title={`第 ${step} 步`}
            />
          );
        })}
      </div>

      <div className="mt-4 flex flex-wrap gap-3">
        <Button className="min-w-40" onClick={onNext} disabled={isStreaming || status?.finished || isAutoPlaying}>
          {isStreaming ? "庭审生成中..." : `▶ 下一步：${status?.label || "推进"}`}
        </Button>
        <Button variant="secondary" onClick={onHumanInput} disabled={isStreaming || !status?.stage}>
          ⏸ 人工接管
        </Button>
        <div className="flex items-center gap-2">
          <select
            className="rounded-lg border border-court-border bg-slate-900 px-3 py-2 text-sm text-slate-100"
            value={exportFormat}
            onChange={(event) => setExportFormat(event.target.value)}
            disabled={isStreaming || !status?.finished}
          >
            <option value="pdf">PDF 格式</option>
            <option value="docx">Word 格式</option>
          </select>
          <Button variant="secondary" onClick={handleExportClick} disabled={isStreaming || !status?.finished}>
            📥 导出笔录
          </Button>
        </div>
        <Button variant="secondary" onClick={onRiskReport} disabled={isStreaming || !status?.finished}>
          📊 风险报告
        </Button>
      </div>
    </section>
  );
}
