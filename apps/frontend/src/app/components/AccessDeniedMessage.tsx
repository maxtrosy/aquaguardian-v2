import { ShieldX } from "lucide-react";

interface AccessDeniedMessageProps {
  message?: string;
  onBack?: () => void;
}

export function AccessDeniedMessage({
  message = "No tienes permisos para realizar esta acción.",
  onBack,
}: AccessDeniedMessageProps) {
  return (
    <div className="flex flex-col items-center justify-center gap-4 py-12 px-6 text-center">
      <div className="w-16 h-16 rounded-full bg-red-100 flex items-center justify-center">
        <ShieldX className="w-8 h-8 text-red-500" />
      </div>
      <div>
        <h3 className="text-lg font-semibold text-gray-900 mb-1">Acceso no permitido</h3>
        <p className="text-sm text-gray-500 max-w-xs">{message}</p>
      </div>
      {onBack && (
        <button
          onClick={onBack}
          className="px-4 py-2 text-sm text-white bg-[#3FA9F5] rounded-lg hover:bg-[#3FA9F5]/90 transition-colors"
        >
          Volver al dashboard
        </button>
      )}
    </div>
  );
}
