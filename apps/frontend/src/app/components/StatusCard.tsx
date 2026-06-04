import { motion } from 'motion/react';
import { LucideIcon } from 'lucide-react';

interface StatusCardProps {
  title: string;
  value: string;
  status: 'normal' | 'warning' | 'alert' | 'critical';
  icon: LucideIcon;
}

const statusStyles = {
  normal: {
    bg: 'bg-[#2ECC71]/10',
    border: 'border-[#2ECC71]/30',
    text: 'text-[#2ECC71]',
    iconBg: 'bg-[#2ECC71]/20',
  },
  warning: {
    bg: 'bg-[#F1C40F]/10',
    border: 'border-[#F1C40F]/30',
    text: 'text-[#F1C40F]',
    iconBg: 'bg-[#F1C40F]/20',
  },
  alert: {
    bg: 'bg-[#E74C3C]/10',
    border: 'border-[#E74C3C]/30',
    text: 'text-[#E74C3C]',
    iconBg: 'bg-[#E74C3C]/20',
  },
  critical: {
    bg: 'bg-[#E74C3C]/10',
    border: 'border-[#E74C3C]/30',
    text: 'text-[#E74C3C]',
    iconBg: 'bg-[#E74C3C]/20',
  },
};

export function StatusCard({ title, value, status, icon: Icon }: StatusCardProps) {
  const styles = statusStyles[status];

  return (
    <motion.div
      whileHover={{ y: -4, boxShadow: '0 8px 24px rgba(0, 0, 0, 0.12)' }}
      transition={{ duration: 0.2 }}
      className={`${styles.bg} ${styles.border} rounded-xl border-2 p-4 backdrop-blur-sm md:p-6`}
    >
      <div className="flex items-start justify-between mb-4">
        <p className="text-sm text-gray-600 uppercase tracking-wide">{title}</p>
        <div className={`${styles.iconBg} p-2 rounded-lg`}>
          <Icon className={`w-5 h-5 ${styles.text}`} />
        </div>
      </div>
      <div className={`break-words text-2xl ${styles.text} tracking-tight md:text-3xl`}>
        {value}
      </div>
    </motion.div>
  );
}
