import { useEffect, useState } from "react";
import { getPondStatus } from "../../services/pondService";
import { AIExplanation } from "./AIExplanation";

export function AIExplanationConnected({ pondId }: { pondId: string }) {
  const [explanation, setExplanation] = useState("—");
  const [anomalyScore, setAnomalyScore] = useState(0);
  const [threshold, setThreshold] = useState(0);
  const [anomalyDetected, setAnomalyDetected] = useState(false);

  useEffect(() => {
    let alive = true;

    async function refresh() {
      if (!pondId) return;

      try {
        const s = await getPondStatus(pondId);
        if (!alive) return;

        setExplanation(s.alert_reason || "—");
        setAnomalyScore(Number(s.anomaly_score ?? 0));
        setThreshold(Number(s.threshold ?? 0));
        setAnomalyDetected(Boolean(s.is_anomaly ?? false));
      } catch {
        if (!alive) return;
        setExplanation("—");
        setAnomalyScore(0);
        setThreshold(0);
        setAnomalyDetected(false);
      }
    }

    refresh();
    const t = pondId ? setInterval(refresh, 5000) : null;

    return () => {
      alive = false;
      if (t) clearInterval(t);
    };
  }, [pondId]);

  return (
    <AIExplanation
      explanation={explanation}
      anomalyScore={anomalyScore}
      threshold={threshold}
      anomalyDetected={anomalyDetected}
    />
  );
}
