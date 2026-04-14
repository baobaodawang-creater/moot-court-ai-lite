import { useCallback } from "react";

export function useExport({ trialId, status, onError }) {
  const handleExport = useCallback(
    async (format = "pdf") => {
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
        onError(e.message || "导出失败");
      }
    },
    [trialId, status?.finished, onError]
  );

  return {
    handleExport
  };
}
