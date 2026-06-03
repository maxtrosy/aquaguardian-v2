import { motion } from 'motion/react';

interface AIRiskGaugeProps {
  riskValue: number; // 0-1
  riskLevel: string;
  confidence: number; // 0-100
}

export function AIRiskGauge({ riskValue, riskLevel, confidence }: AIRiskGaugeProps) {
  const percentage = Math.round(riskValue * 100);
  const circumference = 2 * Math.PI * 70; // radius = 70
  const offset = circumference - (percentage / 100) * circumference;

  // Color based on risk level
  const getColor = () => {
    if (riskValue < 0.3) return '#2ECC71';
    if (riskValue < 0.6) return '#F1C40F';
    return '#E74C3C';
  };

  const color = getColor();

  return (
    <motion.div
      initial={{ opacity: 0, scale: 0.9 }}
      animate={{ opacity: 1, scale: 1 }}
      transition={{ duration: 0.5 }}
      className="bg-white rounded-xl p-8 shadow-lg border border-gray-200"
    >
      <h3 className="text-lg text-gray-900 mb-6 flex items-center gap-2">
        <div className="w-1 h-6 bg-[#3FA9F5] rounded-full"></div>
        Predicción de Riesgo IA
      </h3>

      <div className="flex items-center justify-center">
        <div className="relative">
          {/* Background Circle */}
          <svg width="180" height="180" className="transform -rotate-90">
            <circle
              cx="90"
              cy="90"
              r="70"
              fill="none"
              stroke="#E5E7EB"
              strokeWidth="12"
            />
            {/* Progress Circle */}
            <motion.circle
              cx="90"
              cy="90"
              r="70"
              fill="none"
              stroke={color}
              strokeWidth="12"
              strokeLinecap="round"
              strokeDasharray={circumference}
              strokeDashoffset={offset}
              initial={{ strokeDashoffset: circumference }}
              animate={{ strokeDashoffset: offset }}
              transition={{ duration: 1.5, ease: "easeInOut" }}
            />
          </svg>

          {/* Center Content */}
          <div className="absolute inset-0 flex flex-col items-center justify-center">
            <motion.div
              initial={{ scale: 0 }}
              animate={{ scale: 1 }}
              transition={{ delay: 0.3, type: "spring" }}
              className="text-5xl mb-1"
              style={{ color }}
            >
              {percentage}%
            </motion.div>
            <div className="text-xs text-gray-500 uppercase tracking-wide">Nivel de Riesgo</div>
          </div>
        </div>
      </div>

      <div className="mt-8 space-y-4">
        {/* Risk Value */}
        <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
          <span className="text-sm text-gray-600">Valor de Riesgo:</span>
          <span className="text-lg" style={{ color }}>{riskValue.toFixed(2)}</span>
        </div>

        {/* Risk Level */}
        <div className="flex justify-between items-center p-3 bg-gray-50 rounded-lg">
          <span className="text-sm text-gray-600">Nivel de Riesgo:</span>
          <span 
            className="px-3 py-1 rounded-md text-sm font-semibold"
            style={{ 
              backgroundColor: `${color}20`, 
              color,
              border: `1px solid ${color}40`
            }}
          >
            {riskLevel}
          </span>
        </div>

        {/* Confidence */}
        <div className="flex justify-between items-center p-3 bg-[#3FA9F5]/5 rounded-lg border border-[#3FA9F5]/20">
          <span className="text-sm text-gray-600">Confianza:</span>
          <div className="flex items-center gap-2">
            <div className="w-24 h-2 bg-gray-200 rounded-full overflow-hidden">
              <motion.div
                initial={{ width: 0 }}
                animate={{ width: `${confidence}%` }}
                transition={{ duration: 1, delay: 0.5 }}
                className="h-full bg-[#3FA9F5] rounded-full"
              />
            </div>
            <span className="text-sm font-semibold text-[#3FA9F5]">{confidence}%</span>
          </div>
        </div>
      </div>
    </motion.div>
  );
}