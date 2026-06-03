import { motion } from "motion/react";
import { TriangleAlert, Cpu } from "lucide-react";

interface AIExplanationProps {
  explanation: string;
  anomalyScore: number;
  threshold: number;
  anomalyDetected: boolean;

  // ✅ opcional: pásalo desde status.model_version
  modelVersion?: string;
}

function fmt(n: number) {
  if (!Number.isFinite(n)) return "—";
  return n.toLocaleString(undefined, { maximumFractionDigits: 2 });
}

export function AIExplanation({
  explanation,
  anomalyScore,
  threshold,
  anomalyDetected,
  modelVersion,
}: AIExplanationProps) {
  const ratio =
    Number.isFinite(anomalyScore) && Number.isFinite(threshold) && threshold > 0
      ? anomalyScore / threshold
      : null;

  return (
    <motion.div
      initial={{ opacity: 0, x: 20 }}
      animate={{ opacity: 1, x: 0 }}
      transition={{ duration: 0.5, delay: 0.3 }}
      className="bg-white rounded-xl p-6 shadow-lg border border-gray-200 h-full"
    >
      {/* Header */}
      <div className="flex items-center gap-3 mb-6">
        <div className="bg-[#3FA9F5]/10 p-2.5 rounded-lg">
          <Cpu className="w-5 h-5 text-[#3FA9F5]" />
        </div>
        <div>
          <h3 className="text-lg text-gray-900">Explicación IA</h3>

          {/* ✅ NO hardcodear LSTM */}
          <p className="text-xs text-gray-500">
            {modelVersion ? `Modelo: ${modelVersion}` : "Modelo de detección de anomalías"}
          </p>
        </div>
      </div>

      {/* Explanation Text */}
      <div className="mb-6 p-4 bg-gradient-to-br from-blue-50 to-cyan-50 rounded-lg border border-blue-100">
        <p className="text-sm text-gray-700 leading-relaxed">{explanation}</p>
      </div>

      {/* Anomaly Detection */}
      <div className="space-y-3">
        <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
          <span className="text-sm text-gray-600">Puntaje de Anomalía:</span>
          <span className={`font-semibold ${anomalyDetected ? "text-[#E74C3C]" : "text-gray-900"}`}>
            {fmt(anomalyScore)}
          </span>
        </div>

        <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
          <span className="text-sm text-gray-600">Umbral:</span>
          <span className="font-semibold text-gray-900">{fmt(threshold)}</span>
        </div>

        {/* ✅ ayuda visual si los valores parecen “raros”: ratio vs umbral */}
        <div className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
          <span className="text-sm text-gray-600">Relación (score/umbral):</span>
          <span className="font-semibold text-gray-900">
            {ratio === null ? "—" : `${fmt(ratio)}×`}
          </span>
        </div>

        <div
          className={`flex items-center justify-between p-3 rounded-lg ${
            anomalyDetected
              ? "bg-[#E74C3C]/10 border-2 border-[#E74C3C]/30"
              : "bg-[#2ECC71]/10 border-2 border-[#2ECC71]/30"
          }`}
        >
          <div className="flex items-center gap-2">
            {anomalyDetected && <TriangleAlert className="w-4 h-4 text-[#E74C3C]" />}
            <span className="text-sm font-medium text-gray-700">Anomalía Detectada:</span>
          </div>
          <span className={`font-bold ${anomalyDetected ? "text-[#E74C3C]" : "text-[#2ECC71]"}`}>
            {anomalyDetected ? "SÍ" : "NO"}
          </span>
        </div>
      </div>

      {/* ✅ sin “precisión/f1/último entrenamiento” porque NO vienen del backend */}
      <div className="mt-6 pt-6 border-t border-gray-200">
        <p className="text-xs text-gray-500">
          Nota: el “puntaje” puede tener escalas grandes según el modelo; lo importante es su comparación contra el umbral.
        </p>
      </div>
    </motion.div>
  );
}
