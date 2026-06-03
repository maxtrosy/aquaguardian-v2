import { motion } from 'motion/react';
import { LucideIcon, TrendingUp, TrendingDown } from 'lucide-react';

interface SensorCardProps {
  title: string;
  value: number;
  unit: string;
  icon: LucideIcon;
  status: 'normal' | 'warning' | 'critical';
  change: number; // percentage change
  historicalData?: number[];
}

const statusStyles = {
  normal: {
    border: 'border-[#2ECC71]/30',
    iconBg: 'bg-[#2ECC71]/10',
    iconColor: 'text-[#2ECC71]',
    valueColor: 'text-gray-900',
  },
  warning: {
    border: 'border-[#F1C40F]/30',
    iconBg: 'bg-[#F1C40F]/10',
    iconColor: 'text-[#F1C40F]',
    valueColor: 'text-[#F1C40F]',
  },
  critical: {
    border: 'border-[#E74C3C]/30',
    iconBg: 'bg-[#E74C3C]/10',
    iconColor: 'text-[#E74C3C]',
    valueColor: 'text-[#E74C3C]',
  },
};

export function SensorCard({ 
  title, 
  value, 
  unit, 
  icon: Icon, 
  status, 
  change,
  historicalData = []
}: SensorCardProps) {
  const styles = statusStyles[status];
  const isPositive = change >= 0;

  return (
    <motion.div
      whileHover={{ y: -2, boxShadow: '0 8px 24px rgba(0, 0, 0, 0.08)' }}
      transition={{ duration: 0.2 }}
      className={`bg-white rounded-xl p-5 shadow-sm border-2 ${styles.border}`}
    >
      {/* Header */}
      <div className="flex items-center justify-between mb-4">
        <div className={`${styles.iconBg} p-2.5 rounded-lg`}>
          <Icon className={`w-5 h-5 ${styles.iconColor}`} />
        </div>
        {status === 'critical' && (
          <motion.div
            animate={{ opacity: [1, 0.5, 1] }}
            transition={{ duration: 2, repeat: Infinity }}
            className="px-2 py-1 bg-[#E74C3C]/10 border border-[#E74C3C]/30 rounded text-xs text-[#E74C3C] font-semibold"
          >
            CRÍTICO
          </motion.div>
        )}
      </div>

      {/* Title */}
      <p className="text-sm text-gray-600 mb-2">{title}</p>

      {/* Value */}
      <div className="flex items-baseline gap-2 mb-3">
        <span className={`text-3xl ${styles.valueColor}`}>
          {value.toFixed(2)}
        </span>
        <span className="text-sm text-gray-500">{unit}</span>
      </div>

      {/* Change Indicator */}
      <div className="flex items-center gap-2">
        {isPositive ? (
          <TrendingUp className={`w-4 h-4 ${change > 0 ? 'text-[#E74C3C]' : 'text-gray-400'}`} />
        ) : (
          <TrendingDown className="w-4 h-4 text-[#2ECC71]" />
        )}
        <span className={`text-xs ${isPositive && change > 0 ? 'text-[#E74C3C]' : 'text-[#2ECC71]'}`}>
          {isPositive ? '+' : ''}{change.toFixed(1)}% vs última hora
        </span>
      </div>

      {/* Mini Chart */}
      {historicalData.length > 0 && (
        <div className="mt-4 h-12 flex items-end gap-0.5">
          {historicalData.map((point, i) => {
            const height = (point / Math.max(...historicalData)) * 100;
            return (
              <motion.div
                key={i}
                initial={{ height: 0 }}
                animate={{ height: `${height}%` }}
                transition={{ delay: i * 0.02 }}
                className={`flex-1 ${status === 'critical' ? 'bg-[#E74C3C]/30' : 'bg-[#3FA9F5]/30'} rounded-t`}
              />
            );
          })}
        </div>
      )}
    </motion.div>
  );
}
