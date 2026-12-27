import { useEffect, useMemo, useState } from "react";
import { BatteryFull, BatteryLow, BatteryMedium, BatteryWarning, KeyRound, Pencil, Plus, Trash2, Wifi, WifiOff } from "lucide-react";

import {
  createDeviceKey,
  deleteDevice,
  getEdgeDevice,
  getEdgeDevices,
  getPonds,
  revokeDeviceKey,
  type DeviceWithKey,
  type EdgeDeviceDetail,
  type EdgeDeviceListItem,
} from "../../services/pondService";
import { getAuthUser } from "../../services/authService";
import { formatDate, formatDateTime, formatRelativeTime } from "../../utils/date";
import { canManageDevices } from "../../utils/permissions";
import { labelOf } from "../../utils/states";
import { refreshWhileVisible } from "../../utils/polling";
import { DeviceForm, DeviceKeyModal } from "./DeviceForms";
import { Button, cx, Empty, Facts, Notice, Panel, Skeleton, Tag } from "./kit";

/** Un nodo conectado por cable no tiene bateria: reporta el voltaje que le llega. */
function Power({ percent, voltage }: { percent?: number | null; voltage?: number | null }) {
  if (typeof percent !== "number") {
    return (
      <span className="whitespace-nowrap text-sm text-soft">
        {typeof voltage === "number" ? `Alimentación ${voltage.toFixed(1)} V` : "Sin dato de batería"}
      </span>
    );
  }
  const Icon = percent > 70 ? BatteryFull : percent > 30 ? BatteryMedium : percent > 15 ? BatteryLow : BatteryWarning;
  return (
    <span
      className={cx(
        "inline-flex items-center gap-1.5 whitespace-nowrap text-sm font-semibold",
        percent > 30 ? "text-ink" : percent > 15 ? "text-warn" : "text-crit"
      )}
    >
      <Icon className="h-5 w-5" aria-hidden="true" />
      Batería {percent}%
    </span>
  );
}

/** Umbrales habituales de LoRa: el receptor pierde paquetes cerca de los -120 dBm. */
function signalText(dbm?: number | null) {
  if (typeof dbm !== "number") return "Sin dato";
  return `${dbm} dBm, ${dbm >= -100 ? "buena" : dbm >= -115 ? "regular" : "débil"}`;
}

function analysisText(device?: EdgeDeviceDetail | null) {
  if (!device?.ai_system_state) return "Sin dato";
  const value = typeof device.ai_risk_value === "number" ? `, riesgo ${device.ai_risk_value.toFixed(2)}` : "";
  return `${labelOf(device.ai_system_state)}${value}`;
}

export function DevicesTab() {
  const [devices, setDevices] = useState<EdgeDeviceListItem[] | null>(null);
  const [pondNames, setPondNames] = useState<Record<string, string>>({});
  const [errMsg, setErrMsg] = useState<string | null>(null);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [detail, setDetail] = useState<EdgeDeviceDetail | null>(null);
  const [refreshKey, setRefreshKey] = useState(0);
  const [form, setForm] = useState<{ device: EdgeDeviceListItem | null } | null>(null);
  const [created, setCreated] = useState<DeviceWithKey | null>(null);
  const [busy, setBusy] = useState(false);
  const [actionErr, setActionErr] = useState<string | null>(null);
  const canManage = canManageDevices(getAuthUser());

  useEffect(() => {
    // Sin los nombres se muestra el codigo del estanque: no hace falta avisar.
    getPonds()
      .then((ponds) => setPondNames(Object.fromEntries(ponds.map((pond) => [pond.pond_id, pond.name || pond.pond_id]))))
      .catch(() => undefined);
  }, []);

  // Lista (GET /edge/devices)
  useEffect(() => {
    let alive = true;

    async function refresh() {
      try {
        const list = await getEdgeDevices();
        if (!alive) return;
        const safe = Array.isArray(list) ? list : [];
        setDevices(safe);
        setErrMsg(null);
        setSelectedId((prev) => (prev && safe.some((d) => d.device_id === prev) ? prev : safe[0]?.device_id ?? null));
      } catch (e: any) {
        if (!alive) return;
        setErrMsg(e?.response?.data?.detail || e?.message || "Error consultando dispositivos");
      }
    }

    refresh();
    const stop = refreshWhileVisible(refresh);
    return () => {
      alive = false;
      stop();
    };
  }, [refreshKey]);

  // Detalle del seleccionado (GET /edge/devices/{id})
  useEffect(() => {
    setDetail(null);
    if (!selectedId) return;
    let alive = true;

    async function refresh() {
      try {
        const data = await getEdgeDevice(selectedId!);
        if (alive) setDetail(data);
      } catch {
        if (alive) setDetail(null);
      }
    }

    refresh();
    const stop = refreshWhileVisible(refresh);
    return () => {
      alive = false;
      stop();
    };
  }, [selectedId, refreshKey]);

  const act = async (action: () => Promise<unknown>) => {
    try {
      setBusy(true);
      setActionErr(null);
      await action();
      setRefreshKey((k) => k + 1);
    } catch (e: any) {
      setActionErr(e.message);
    } finally {
      setBusy(false);
    }
  };

  const newKey = (device: EdgeDeviceListItem) => {
    if (device.has_key && !window.confirm(`¿Crear otra clave para "${device.name}"? La que usa ahora dejará de funcionar.`)) return;
    void act(async () => setCreated(await createDeviceKey(device.device_id)));
  };
  const removeKey = (device: EdgeDeviceListItem) => {
    if (!window.confirm(`¿Quitar la clave de "${device.name}"? No podrá enviar lecturas hasta que le crees otra.`)) return;
    void act(() => revokeDeviceKey(device.device_id));
  };
  const remove = (device: EdgeDeviceListItem) => {
    if (!window.confirm(`¿Eliminar el sensor "${device.name}"? Sus lecturas se conservan.`)) return;
    void act(() => deleteDevice(device.device_id));
  };

  const selected = useMemo(() => devices?.find((d) => d.device_id === selectedId) ?? null, [devices, selectedId]);

  const facts = selected && (
    <div>
      <Facts
        items={[
          { label: "ID", value: selected.device_id },
          { label: "Estanque", value: pondNames[selected.pond_id] ?? selected.pond_id },
          {
            label: "Última lectura",
            value: selected.last_seen ? `${formatRelativeTime(selected.last_seen)}, ${formatDateTime(selected.last_seen)}` : "Todavía ninguna",
          },
          { label: "Señal de radio", value: signalText(selected.signal_dbm) },
          ...(selected.voltage != null ? [{ label: "Voltaje", value: `${selected.voltage.toFixed(1)} V` }] : []),
          ...(detail?.ai_system_state ? [{ label: "Análisis del estanque", value: analysisText(detail) }] : []),
          ...(detail?.location ? [{ label: "Ubicación", value: detail.location }] : []),
          ...(detail?.hardware ? [{ label: "Hardware", value: detail.hardware }] : []),
          ...(detail?.firmware ? [{ label: "Firmware", value: detail.firmware }] : []),
          {
            label: "Clave",
            value: selected.has_key ? `Termina en ${selected.key_hint}, del ${formatDate(selected.key_created_at)}` : "Sin clave: no puede enviar",
          },
        ]}
      />
      {canManage && (
        <div className="grid grid-cols-2 gap-2 border-t border-line pt-4 sm:max-lg:flex">
          <Button icon={KeyRound} disabled={busy} onClick={() => newKey(selected)}>
            {selected.has_key ? "Nueva clave" : "Crear clave"}
          </Button>
          <Button icon={Pencil} disabled={busy} onClick={() => setForm({ device: selected })}>
            Editar
          </Button>
          {selected.has_key && (
            <Button disabled={busy} onClick={() => removeKey(selected)}>
              Quitar clave
            </Button>
          )}
          <Button variant="danger" icon={Trash2} disabled={busy} onClick={() => remove(selected)}>
            Eliminar
          </Button>
        </div>
      )}
    </div>
  );

  return (
    <div className="space-y-4">
      {canManage && (
        <div className="flex justify-end">
          <Button variant="primary" icon={Plus} onClick={() => setForm({ device: null })} className="w-full sm:w-auto">
            Registrar sensor
          </Button>
        </div>
      )}
      {errMsg && <Notice tone="error">No se pudieron cargar los dispositivos. {errMsg}</Notice>}
      {actionErr && (
        <Notice tone="error" onClose={() => setActionErr(null)}>
          {actionErr}
        </Notice>
      )}
      <div className="grid gap-5 lg:grid-cols-[minmax(0,1fr)_22rem] lg:items-start">
        <Panel flush>
          {devices === null ? (
            !errMsg && <Skeleton label="Cargando dispositivos" rows={3} />
          ) : devices.length === 0 ? (
            <Empty
              title="No hay dispositivos registrados"
              hint={
                canManage
                  ? "Registra el primero para darle su clave. Con ella el gateway envía sus lecturas."
                  : "Aquí verás la batería y la conexión de cada sensor."
              }
            />
          ) : (
            <ul className="divide-y divide-line">
              {devices.map((device) => {
                const isSelected = device.device_id === selectedId;
                return (
                  <li key={device.device_id} className={cx(isSelected && "bg-action-tint")}>
                    <button
                      type="button"
                      aria-expanded={isSelected}
                      onClick={() => setSelectedId(device.device_id)}
                      className={cx(
                        "grid w-full grid-cols-[1fr_auto] items-center gap-x-5 gap-y-2 px-4 py-3.5 text-left transition-colors sm:grid-cols-[minmax(0,1fr)_auto_8.5rem] md:px-5",
                        !isSelected && "hover:bg-ground"
                      )}
                    >
                      <span className="col-span-2 min-w-0 sm:col-span-1">
                        <span className="block font-semibold text-ink">{device.name}</span>
                        <span className="block text-sm text-soft">
                          {pondNames[device.pond_id] ?? device.pond_id}
                        </span>
                      </span>
                      <Power percent={device.battery_percent} voltage={device.voltage} />
                      {device.last_seen ? (
                        <Tag tone={device.is_online ? "ok" : "crit"} icon={device.is_online ? Wifi : WifiOff}>
                          {device.is_online ? "En línea" : "Sin conexión"}
                        </Tag>
                      ) : (
                        <Tag tone="off">Sin lecturas</Tag>
                      )}
                    </button>
                    {isSelected && <div className="border-t border-line bg-panel px-4 pb-4 pt-2 lg:hidden">{facts}</div>}
                  </li>
                );
              })}
            </ul>
          )}
        </Panel>

        {selected && (
          <aside className="hidden lg:sticky lg:top-20 lg:block">
            <Panel title={selected.name}>{facts}</Panel>
          </aside>
        )}
      </div>

      <DeviceForm
        open={form !== null}
        device={form?.device ?? null}
        onClose={() => setForm(null)}
        onSaved={(saved) => {
          setForm(null);
          setCreated(saved);
          if (saved) setSelectedId(saved.device.device_id);
          setRefreshKey((k) => k + 1);
        }}
      />
      <DeviceKeyModal created={created} onClose={() => setCreated(null)} />
    </div>
  );
}
