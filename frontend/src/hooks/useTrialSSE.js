import { useCallback, useRef, useState } from "react";

import { useSSE } from "./useSSE";

export function useTrialSSE({ trialId, status, onError, refreshTrialStatus, refreshTranscript }) {
  const [streamingIndex, setStreamingIndex] = useState(-1);
  const streamLocalIdRef = useRef("");

  const { isStreaming, runNextStep, runStream } = useSSE();

  const handleNextStep = useCallback(async () => {
    if (!trialId || isStreaming || status?.finished) return;

    await runNextStep({
      trialId,
      onStageInfo: (data) => {
        const localId = `stream-${Date.now()}`;
        streamLocalIdRef.current = localId;
        setStreamingIndex((prev) => prev + 1);
      },
      onDone: async () => {
        setStreamingIndex(-1);
        streamLocalIdRef.current = "";
        await refreshTrialStatus(trialId);
      },
      onError: (data) => {
        setStreamingIndex(-1);
        streamLocalIdRef.current = "";
        onError(data?.message || "庭审推进失败");
      }
    });
  }, [trialId, isStreaming, runNextStep, status?.finished, refreshTrialStatus, onError]);

  const handleRiskReport = useCallback(async () => {
    if (!trialId || !status?.finished || isStreaming) return;

    await runStream({
      url: `/api/trial/${trialId}/risk_report`,
      onStageInfo: (data) => {
        const localId = `risk-${Date.now()}`;
        streamLocalIdRef.current = localId;
        setStreamingIndex((prev) => prev + 1);
      },
      onDone: async () => {
        setStreamingIndex(-1);
        streamLocalIdRef.current = "";
        await refreshTranscript(trialId);
      },
      onError: (data) => {
        setStreamingIndex(-1);
        streamLocalIdRef.current = "";
        onError(data?.message || "风险报告生成失败");
      }
    });
  }, [trialId, status?.finished, isStreaming, runStream, refreshTranscript, onError]);

  const createUtteranceForStage = useCallback((data, kind = "normal") => {
    const localId = streamLocalIdRef.current || `stream-${Date.now()}`;
    return {
      local_id: localId,
      stage: data.stage || (kind === "risk_report" ? "RISK_REPORT" : ""),
      stage_label: data.label || (kind === "risk_report" ? "诉讼风险推演报告" : ""),
      role: data.role || "judge",
      kind,
      content: "",
      token_count: 0
    };
  }, []);

  const updateUtteranceContent = useCallback((utterances, localId, content) => {
    return utterances.map((item) =>
      item.local_id === localId
        ? {
            ...item,
            content: `${item.content}${content || ""}`
          }
        : item
    );
  }, []);

  const finalizeUtterance = useCallback((utterances, localId) => {
    return utterances.map((item) =>
      item.local_id === localId
        ? {
            ...item,
            token_count: item.content.length
          }
        : item
    );
  }, []);

  return {
    isStreaming,
    streamingIndex,
    streamLocalIdRef,
    handleNextStep,
    handleRiskReport,
    createUtteranceForStage,
    updateUtteranceContent,
    finalizeUtterance
  };
}
