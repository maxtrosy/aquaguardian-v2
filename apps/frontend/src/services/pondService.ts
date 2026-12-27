// src/services/pondService.ts
import { api } from "./api";

export type PondStatus = "normal" | "warning" | "critical";
export type Severity = "normal" | "low" | "medium" | "high";
export type AlertStatus = "active" | "resolved";
export type DeviceStatus = "online" | "offline";

export type PondInfo = {
  id: string;
  pond_id: string;
  name: string;
  location: string;
  status: PondStatus;
  last_update: string;
  last_measurement?: string | null;
  system_state?: string;
  operational_status?: "active" | "inactive";
};

/** Los parametros de una lectura. `null` es "no se midio", que no es cero. */
export type Parameters = {
  temperature: number | null;
  ph: number | null;
  oxygen: number | null;
  turbidity: number | null;
  nitrite: number | null;
  ammonia: number | null;
};

export type Measurement = Parameters & {
  id: string;
  pond_id: string;
  /** Sensor que la envio; null si la escribio una persona. */
  device_id: string | null;
  timestamp: string;
  created_at: string;
  dissolved_oxygen: number | null;
  score: number;
  anomaly_score: number;
  threshold: number;
  is_anomaly: boolean;
  severity: Severity;
  status: PondStatus;
  model_version: string;
  system_state?: string;
  risk_level?: string;
  risk_value?: number | null;
  risk_confidence?: number | null;
  alert_level?: string;
  risk_score?: number;
  alert_reason?: string;
  recommendations?: string[];
  recommendation_priority?: string;
  hour_sin?: number;
  hour_cos?: number;
};

export type StatusResponse = Measurement &
  PondInfo & {
    recommendations: string[];
    alert_reason: string;
    alert_level: string;
    risk_level: string;
    risk_score: number;
    recommendation_priority: string;
    scenario?: string | null;
    phase?: string | null;
  };

export type HistoryRow = Measurement;

export type SeriesRow = Parameters & { timestamp: string };

/** Lecturas de un periodo. `rows` trae menos que `total` cuando no caben en una grafica. */
export type Series = { total: number; rows: SeriesRow[] };

export type AlertCause = { text: string; advice: string; source: "limits" | "forecast" | "probe" };

export type AlertOutcome = "attended" | "false_alarm";

export type AlertRow = {
  id: string;
  pond_id: string;
  title: string;
  message: string;
  severity: Severity;
  status: AlertStatus;
  resolved: boolean;
  created_at: string;
  timestamp: string;
  recommendations: string[];
  anomaly_score?: number | null;
  score?: number | null;
  /** Lecturas que cayeron en esta alerta mientras estuvo abierta. */
  occurrences: number;
  resolved_at: string | null;
  resolved_by: string | null;
  /** Como termino, segun quien la cerro. */
  outcome: AlertOutcome | null;
  /** Todo lo detectado mientras sigue abierta; el titulo solo dice lo mas grave. */
  causes: AlertCause[];
};

export type Device = {
  id: string;
  device_id: string;
  pond_id: string;
  name: string;
  status: DeviceStatus;
  last_seen: string | null;
  battery: number | null;
  battery_percent?: number | null;
  voltage: number | null;
  signal_dbm: number | null;
  has_key: boolean;
  /** Los ultimos cuatro caracteres de la clave, para reconocerla. */
  key_hint: string | null;
  key_created_at: string | null;
  is_online: boolean;
  device_kind: string;
  hardware?: string | null;
  firmware?: string | null;
  location?: string | null;
  notes?: string | null;
  last_sync_at?: string | null;
  last_seen_at?: string | null;
  ai_system_state?: string | null;
  ai_risk_level?: string | null;
  ai_risk_value?: number | null;
  ai_confidence?: number | null;
};

export type EdgeDeviceListItem = Device;
export type EdgeDeviceDetail = Device;

export type EdgeDeviceHistoryRow = {
  ts: string;
  battery_percent?: number | null;
  is_online?: boolean | null;
  ai_system_state?: string | null;
  ai_risk_level?: string | null;
  ai_risk_value?: number | null;
  ai_confidence?: number | null;
};

export type ThresholdsConfig = {
  phMin: number;
  phMax: number;
  tempMin: number;
  tempMax: number;
  turbidityMax: number;
  oxygenMin: number;
};

export type AIConfig = {
  inferenceFrequency: number;
};

export type NotificationConfig = {
  autoAlerts: boolean;
  emailNotifications: boolean;
};

export type SettingsPayload = {
  thresholds: ThresholdsConfig;
  aiConfig: AIConfig;
  notifications: NotificationConfig;
};

export type SettingsResponse = SettingsPayload & {
  pond_id: string;
  updated_at: string;
  ph_min?: number;
  ph_max?: number;
  temperature_min?: number;
  temperature_max?: number;
  oxygen_min?: number;
  turbidity_max?: number;
  ammonia_max?: number;
  nitrite_max?: number;
};

export type PondCreateInput = {
  pond_id: string;
  name?: string;
  location?: string;
  status?: "active" | "inactive" | PondStatus;
};

export type PondUpdateInput = Partial<Omit<PondCreateInput, "pond_id">>;

export type MeasurementCreateInput = {
  pond_id: string;
  temperature: number;
  ph: number;
  oxygen?: number;
  dissolved_oxygen?: number;
  turbidity: number;
  nitrite?: number;
  ammonia?: number;
};

export type MeasurementCreateResponse = {
  measurement: Measurement;
  analysis: {
    score: number;
    anomaly_score: number;
    threshold: number;
    is_anomaly: boolean;
    severity: Severity;
    status: PondStatus;
    messages: string[];
    recommendations: string[];
    model_version: string;
  };
  alert: AlertRow | null;
};

export async function getPonds(): Promise<PondInfo[]> {
  const { data } = await api.get<PondInfo[]>("/ponds");
  return Array.isArray(data) ? data : [];
}

export async function createPond(payload: PondCreateInput): Promise<PondInfo> {
  const { data } = await api.post<PondInfo>("/ponds", payload);
  return data;
}

export async function getPond(pondId: string): Promise<PondInfo> {
  const { data } = await api.get<PondInfo>(`/ponds/${encodeURIComponent(pondId)}`);
  return data;
}

export async function updatePond(pondId: string, payload: PondUpdateInput): Promise<PondInfo> {
  const { data } = await api.put<PondInfo>(`/ponds/${encodeURIComponent(pondId)}`, payload);
  return data;
}

export async function deletePond(pondId: string): Promise<{ ok: true }> {
  const { data } = await api.delete<{ ok: true }>(`/ponds/${encodeURIComponent(pondId)}`);
  return data;
}

export async function getPondStatus(pondId: string): Promise<StatusResponse> {
  const { data } = await api.get<StatusResponse>(`/status/${encodeURIComponent(pondId)}`);
  return data;
}

export async function getAllStatuses(): Promise<StatusResponse[]> {
  const { data } = await api.get<StatusResponse[]>("/status");
  return Array.isArray(data) ? data : [];
}

export async function getPondHistory(pondId: string, limit = 100): Promise<HistoryRow[]> {
  const safeLimit = Math.max(1, Math.min(limit, 1000));
  const { data } = await api.get<HistoryRow[]>(`/history/${encodeURIComponent(pondId)}`, {
    params: { limit: safeLimit },
  });
  return Array.isArray(data) ? data : [];
}

export async function getPondSeries(pondId: string, hours: number, maxPoints = 1000): Promise<Series> {
  const { data } = await api.get<Series>(`/ponds/${encodeURIComponent(pondId)}/series`, {
    params: { hours, max_points: maxPoints },
  });
  return data;
}

export async function createMeasurement(payload: MeasurementCreateInput): Promise<MeasurementCreateResponse> {
  const { data } = await api.post<MeasurementCreateResponse>("/measurements", payload);
  return data;
}

export async function createData(payload: MeasurementCreateInput): Promise<MeasurementCreateResponse> {
  const { data } = await api.post<MeasurementCreateResponse>("/data", payload);
  return data;
}

export type AlertsQuery = {
  limit?: number;
  pondId?: string;
  severity?: Severity;
  resolved?: boolean;
};

/**
 * List all alerts accessible to the authenticated user (across every accessible
 * pond) by default. Pass `pondId` to filter to a single pond, plus optional
 * severity/resolved filters.
 */
export async function getAlerts(query: AlertsQuery = {}): Promise<AlertRow[]> {
  const safeLimit = Math.max(1, Math.min(query.limit ?? 200, 500));
  const params: Record<string, string | number | boolean> = { limit: safeLimit };
  if (query.pondId) params.pond_id = query.pondId;
  if (query.severity) params.severity = query.severity;
  if (typeof query.resolved === "boolean") params.resolved = query.resolved;
  const { data } = await api.get<AlertRow[]>("/alerts", { params });
  return Array.isArray(data) ? data : [];
}

export async function getAlertsByPond(pondId: string, limit = 50): Promise<AlertRow[]> {
  const safeLimit = Math.max(1, Math.min(limit, 500));
  const { data } = await api.get<AlertRow[]>(`/alerts/${encodeURIComponent(pondId)}`, {
    params: { limit: safeLimit },
  });
  return Array.isArray(data) ? data : [];
}

/** Cierra la alerta, o corrige como termino si ya estaba cerrada. */
export async function resolveAlert(alertId: string, outcome: AlertOutcome): Promise<AlertRow> {
  const { data } = await api.patch<AlertRow>(`/alerts/${encodeURIComponent(alertId)}/resolve`, { outcome });
  return data;
}

export async function getDevices(): Promise<Device[]> {
  const { data } = await api.get<Device[]>("/edge/devices");
  return Array.isArray(data) ? data : [];
}

export async function getEdgeDevice(deviceId: string): Promise<EdgeDeviceDetail> {
  const { data } = await api.get<EdgeDeviceDetail>(`/edge/devices/${encodeURIComponent(deviceId)}`);
  return data;
}

/** La clave completa solo viene al crearla: despues no hay forma de volver a leerla. */
export type DeviceWithKey = { device: Device; key: string };

export async function createDevice(payload: { device_id: string; pond_id: string; name?: string }): Promise<DeviceWithKey> {
  const { data } = await api.post<DeviceWithKey>("/edge/devices", payload);
  return data;
}

export async function updateDevice(deviceId: string, payload: { name?: string; pond_id?: string }): Promise<Device> {
  const { data } = await api.patch<Device>(`/edge/devices/${encodeURIComponent(deviceId)}`, payload);
  return data;
}

export async function deleteDevice(deviceId: string): Promise<void> {
  await api.delete(`/edge/devices/${encodeURIComponent(deviceId)}`);
}

export async function createDeviceKey(deviceId: string): Promise<DeviceWithKey> {
  const { data } = await api.post<DeviceWithKey>(`/edge/devices/${encodeURIComponent(deviceId)}/key`);
  return data;
}

export async function revokeDeviceKey(deviceId: string): Promise<Device> {
  const { data } = await api.delete<Device>(`/edge/devices/${encodeURIComponent(deviceId)}/key`);
  return data;
}

export async function getEdgeDeviceHistory(deviceId: string, limit = 200): Promise<EdgeDeviceHistoryRow[]> {
  const safeLimit = Math.max(1, Math.min(limit, 1000));
  const { data } = await api.get<EdgeDeviceHistoryRow[]>(`/edge/devices/${encodeURIComponent(deviceId)}/history`, {
    params: { limit: safeLimit },
  });
  return Array.isArray(data) ? data : [];
}

export async function getSettings(pondId: string): Promise<SettingsResponse> {
  const { data } = await api.get<SettingsResponse>(`/settings/${encodeURIComponent(pondId)}`);
  return data;
}

export async function updateSettings(pondId: string, payload: SettingsPayload): Promise<SettingsResponse> {
  const { data } = await api.put<SettingsResponse>(`/settings/${encodeURIComponent(pondId)}`, payload);
  return data;
}

// ── Phase 13: hybrid settings (global defaults + per-pond effective) ─────────

export type EffectiveSettingsResponse = {
  scope: "pond";
  pond_id: string;
  global: SettingsResponse;
  override: SettingsResponse | null;
  effective: SettingsResponse;
};

export async function getGlobalSettings(): Promise<SettingsResponse> {
  const { data } = await api.get<SettingsResponse>("/settings");
  return data;
}

export async function updateGlobalSettings(payload: SettingsPayload): Promise<SettingsResponse> {
  const { data } = await api.put<SettingsResponse>("/settings", payload);
  return data;
}

export async function getEffectivePondSettings(pondId: string): Promise<EffectiveSettingsResponse> {
  const { data } = await api.get<EffectiveSettingsResponse>(`/settings/ponds/${encodeURIComponent(pondId)}`);
  return data;
}

export async function updatePondOverride(pondId: string, payload: SettingsPayload): Promise<EffectiveSettingsResponse> {
  const { data } = await api.put<EffectiveSettingsResponse>(`/settings/ponds/${encodeURIComponent(pondId)}`, payload);
  return data;
}

export async function deletePondOverride(pondId: string): Promise<EffectiveSettingsResponse> {
  const { data } = await api.delete<EffectiveSettingsResponse>(`/settings/ponds/${encodeURIComponent(pondId)}`);
  return data;
}

export async function getMlStatus() {
  const { data } = await api.get("/ml/status");
  return data;
}

export async function getMlMetadata() {
  const { data } = await api.get("/ml/metadata");
  return data;
}

export async function analyzeAnomaly(payload: MeasurementCreateInput) {
  const { data } = await api.post("/ml/anomaly", payload);
  return data;
}

export const getPondAlerts = getAlertsByPond;
export const getEdgeDevices = getDevices;
export const getPondSettings = getSettings;
export const savePondSettings = updateSettings;
