import React, { useMemo } from "react";

import { Button } from "./ui/button";
import { Dialog } from "./ui/dialog";

function formatSize(size) {
  if (size < 1024) return `${size} B`;
  if (size < 1024 * 1024) return `${(size / 1024).toFixed(1)} KB`;
  return `${(size / 1024 / 1024).toFixed(2)} MB`;
}

export default function ImportCaseDialog({
  open,
  files,
  loading,
  onClose,
  onPickFiles,
  onRemoveFile,
  onDropFiles,
  onParse
}) {
  const totalSize = useMemo(() => files.reduce((sum, f) => sum + f.size, 0), [files]);

  return (
    <Dialog open={open} title="📂 导入案卷" onClose={loading ? undefined : onClose}>
      <div className="space-y-3">
        <div
          className="rounded-xl border border-dashed border-court-border bg-slate-900/70 p-4 text-center"
          onDragOver={(e) => {
            e.preventDefault();
          }}
          onDrop={(e) => {
            e.preventDefault();
            onDropFiles(Array.from(e.dataTransfer.files || []));
          }}
        >
          <p className="text-sm text-slate-200">拖拽文件到这里，或点击下方按钮选择文件</p>
          <p className="mt-1 text-xs text-slate-400">支持 PDF / DOCX / 图片 / 文本，可多选</p>
          <div className="mt-3">
            <label className="inline-flex cursor-pointer rounded-lg bg-slate-700 px-3 py-2 text-xs text-slate-100 hover:bg-slate-600">
              选择文件
              <input
                type="file"
                multiple
                className="hidden"
                onChange={(e) => onPickFiles(Array.from(e.target.files || []))}
              />
            </label>
          </div>
        </div>

        <div className="max-h-52 overflow-y-auto rounded-xl border border-court-border bg-slate-900/70 p-3">
          {files.length === 0 ? (
            <p className="text-xs text-slate-400">尚未选择文件</p>
          ) : (
            <div className="space-y-2">
              {files.map((file, idx) => (
                <div key={`${file.name}-${idx}`} className="flex items-center justify-between rounded-lg bg-slate-800 px-3 py-2">
                  <div>
                    <div className="text-xs text-slate-100">{file.name}</div>
                    <div className="text-[11px] text-slate-400">{formatSize(file.size)}</div>
                  </div>
                  <button
                    type="button"
                    className="text-xs text-red-300 hover:text-red-200"
                    onClick={() => onRemoveFile(idx)}
                    disabled={loading}
                  >
                    移除
                  </button>
                </div>
              ))}
            </div>
          )}
        </div>

        <div className="flex items-center justify-between">
          <div className="text-xs text-slate-400">已选 {files.length} 个文件，总大小 {formatSize(totalSize)}</div>
          <div className="flex gap-2">
            <Button variant="secondary" onClick={onClose} disabled={loading}>
              取消
            </Button>
            <Button onClick={onParse} disabled={loading || files.length === 0}>
              {loading ? "AI 正在分析案卷..." : "开始解析"}
            </Button>
          </div>
        </div>

        {loading ? (
          <div className="rounded-lg border border-yellow-500/40 bg-yellow-900/20 px-3 py-2 text-xs text-yellow-100">
            <span className="inline-block h-2 w-2 animate-ping rounded-full bg-yellow-300" />
            <span className="ml-2">AI 正在分析案卷，请稍候...</span>
          </div>
        ) : null}
      </div>
    </Dialog>
  );
}
