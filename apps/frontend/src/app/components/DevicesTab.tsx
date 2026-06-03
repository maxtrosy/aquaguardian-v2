import { useEffect, useMemo, useState } from "react";
import { motion } from "motion/react";
import { Cpu, Battery, Wifi, WifiOff, MapPin, Calendar } from "lucide-react";

// 👇 viene del mismo servicio donde ya pegaste Edge + Ponds
import {
  getEdgeDevices,
  getEdgeDevice,
  type EdgeDeviceListItem,
  type EdgeDeviceDetail,
} from "../../services/pondService";

function formatDate(ts?: string | null) {
  if (!ts) return "—";
  const d = new Date(ts);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString();
}

function formatAIFromDevice(d?: EdgeDeviceDetail | null) {
  if (!d) return "—";
  const st = d.ai_system_state ?? "—";
  const rl = d.ai_risk_level ?? "—";
  const rv =
    typeof d.ai_risk_value === "number" ? d.ai_risk_value.toFixed(2) : "—";
  return `${st} - ${rl} (${rv})`;
}

export function DevicesTab() {
  const [devices, setDevices] = useState<EdgeDeviceListItem[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState<string | null>(null);
  const [selectedDetail, setSelectedDetail] = useState<EdgeDeviceDetail | null>(
    null
  );

  const getBatteryColor = (battery: number) => {
    if (battery > 70) return "#2ECC71";
    if (battery > 30) return "#F1C40F";
    return "#E74C3C";
  };

  const selectedListItem = useMemo(() => {
    if (!selectedDeviceId) return null;
    return devices.find((d) => d.device_id === selectedDeviceId) ?? null;
  }, [devices, selectedDeviceId]);

  // 1) Polling lista de dispositivos (GET /edge/devices)
  useEffect(() => {
    let alive = true;

    async function refreshList() {
      try {
        const list = await getEdgeDevices();
        if (!alive) return;

        const safe = Array.isArray(list) ? list : [];
        setDevices(safe);

        // auto-seleccionar si no hay seleccionado
        if (!selectedDeviceId && safe.length > 0) {
          setSelectedDeviceId(safe[0].device_id);
          return;
        }

        // si el seleccionado ya no existe, cae al primero
        if (
          selectedDeviceId &&
          safe.length > 0 &&
          !safe.some((x) => x.device_id === selectedDeviceId)
        ) {
          setSelectedDeviceId(safe[0].device_id);
        }
      } catch {
        if (!alive) return;
        setDevices([]);
      }
    }

    refreshList();
    const t = setInterval(refreshList, 5000);

    return () => {
      alive = false;
      clearInterval(t);
    };
  }, [selectedDeviceId]);

  // 2) Cargar detalle del dispositivo seleccionado (GET /edge/devices/{id})
  useEffect(() => {
    if (!selectedDeviceId) {
      setSelectedDetail(null);
      return;
    }

    let alive = true;

    async function refreshDetail() {
      try {
        const d = await getEdgeDevice(selectedDeviceId);
        if (!alive) return;
        setSelectedDetail(d);
      } catch {
        if (!alive) return;
        setSelectedDetail(null);
      }
    }

    refreshDetail();
    const t = setInterval(refreshDetail, 5000);

    return () => {
      alive = false;
      clearInterval(t);
    };
  }, [selectedDeviceId]);

  return (
    <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
      {/* LISTA */}
      <div className="lg:col-span-2 space-y-3">
        <h3 className="text-lg text-gray-900 mb-4 flex items-center gap-2">
          <div className="w-1 h-6 bg-[#3FA9F5] rounded-full"></div>
          Dispositivos Edge
        </h3>

        {devices.length === 0 ? (
          <div className="bg-white rounded-xl p-8 shadow-sm border border-gray-200 text-center">
            <Cpu className="w-10 h-10 text-gray-300 mx-auto mb-3" />
            <p className="text-gray-600">No hay dispositivos registrados.</p>
            <p className="text-xs text-gray-500 mt-1">
              (Revisa que existan filas en <span className="font-mono">edge_devices</span>)
            </p>
          </div>
        ) : (
          devices.map((device, index) => {
            const isSelected = selectedDeviceId === device.device_id;
            const battery = typeof device.battery_percent === "number" ? device.battery_percent : -1;

            return (
              <motion.div
                key={device.device_id}
                initial={{ opacity: 0, y: 20 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: index * 0.05 }}
                onClick={() => setSelectedDeviceId(device.device_id)}
                className={`bg-white rounded-xl p-4 shadow-sm border-2 cursor-pointer transition-all ${
                  isSelected
                    ? "border-[#3FA9F5] ring-4 ring-[#3FA9F5]/10"
                    : "border-gray-200 hover:border-gray-300"
                }`}
              >
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <div className="bg-gradient-to-br from-[#3FA9F5] to-[#0B2A4A] p-3 rounded-xl">
                      <Cpu className="w-6 h-6 text-white" />
                    </div>

                    <div>
                      <div className="flex items-center gap-2 mb-1 flex-wrap">
                        <h4 className="text-gray-900">{device.name}</h4>

                        <span className="text-xs text-gray-500 bg-gray-100 px-2 py-0.5 rounded">
                          {device.device_id}
                        </span>

                        <span className="text-xs text-gray-500 bg-gray-100 px-2 py-0.5 rounded">
                          pond: {device.pond_id ?? "—"}
                        </span>
                      </div>

                      <p className="text-sm text-gray-600">{device.device_kind}</p>
                    </div>
                  </div>

                  <div className="flex items-center gap-4">
                    {/* Battery */}
                    <div className="flex items-center gap-2">
                      <Battery
                        className="w-5 h-5"
                        style={{
                          color:
                            battery >= 0 ? getBatteryColor(battery) : "#9CA3AF",
                        }}
                      />
                      <span
                        className="text-sm"
                        style={{
                          color:
                            battery >= 0 ? getBatteryColor(battery) : "#6B7280",
                        }}
                      >
                        {battery >= 0 ? `${battery}%` : "—"}
                      </span>
                    </div>

                    {/* Online */}
                    <div className="flex items-center gap-2">
                      {device.is_online ? (
                        <>
                          <Wifi className="w-5 h-5 text-[#2ECC71]" />
                          <span className="text-sm text-[#2ECC71]">Online</span>
                        </>
                      ) : (
                        <>
                          <WifiOff className="w-5 h-5 text-[#E74C3C]" />
                          <span className="text-sm text-[#E74C3C]">Offline</span>
                        </>
                      )}
                    </div>
                  </div>
                </div>
              </motion.div>
            );
          })
        )}
      </div>

      {/* DETALLE */}
      <div className="lg:col-span-1">
        {selectedDeviceId ? (
          <motion.div
            initial={{ opacity: 0, x: 20 }}
            animate={{ opacity: 1, x: 0 }}
            className="bg-white rounded-xl p-6 shadow-lg border border-gray-200 sticky top-20"
          >
            <h3 className="text-lg text-gray-900 mb-6">Detalle del Dispositivo</h3>

            <div className="space-y-4">
              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">
                  ID del Dispositivo
                </p>
                <p className="text-gray-900 font-mono">{selectedDeviceId}</p>
              </div>

              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">Hardware</p>
                <p className="text-gray-900">
                  {selectedDetail?.hardware ?? "—"}
                </p>
              </div>

              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">Firmware</p>
                <p className="text-gray-900">
                  {selectedDetail?.firmware ?? "—"}
                </p>
              </div>

              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">Ubicación</p>
                <div className="flex items-center gap-2">
                  <MapPin className="w-4 h-4 text-[#3FA9F5]" />
                  <p className="text-gray-900">
                    {selectedDetail?.location ?? "—"}
                  </p>
                </div>
              </div>

              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">
                  Última Sincronización
                </p>
                <div className="flex items-center gap-2">
                  <Calendar className="w-4 h-4 text-[#3FA9F5]" />
                  <p className="text-gray-900">
                    {formatDate(selectedDetail?.last_sync_at)}
                  </p>
                </div>
              </div>

              {/* (opcional) pond */}
              <div>
                <p className="text-xs text-gray-500 uppercase mb-1">Pond</p>
                <p className="text-gray-900">
                  {selectedDetail?.pond_id ?? selectedListItem?.pond_id ?? "—"}
                </p>
              </div>

              <div className="pt-4 border-t border-gray-200">
                <h4 className="text-sm text-gray-900 mb-3 flex items-center gap-2">
                  <Cpu className="w-4 h-4 text-[#3FA9F5]" />
                  IA (desde backend)
                </h4>
                <p className="text-sm text-gray-900">
                  {formatAIFromDevice(selectedDetail)}
                </p>
              </div>
            </div>
          </motion.div>
        ) : (
          <div className="bg-white rounded-xl p-12 shadow-lg border border-gray-200 text-center sticky top-20">
            <Cpu className="w-12 h-12 text-gray-300 mx-auto mb-4" />
            <p className="text-gray-500">
              Selecciona un dispositivo para ver los detalles
            </p>
          </div>
        )}
      </div>
    </div>
  );
}
