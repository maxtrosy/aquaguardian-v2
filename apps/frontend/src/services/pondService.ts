// src/services/pondService.ts
import { api } from "./api";
import { getAuthToken } from "./authService";

/* =========================
   AUTH HEADER (Bearer)
========================= */

function authHeaders(): Record<string, string> {
  const auth = getAuthToken();
  if (!auth) return {};
  return { Authorization: `${auth.tokenType} ${auth.token}` };
}

/* =========================
   PONDS / STATUS / HISTORY
========================= */

export type StatusResponse = {
  pond_id: string;
  timestamp: string;
  temperature: number;
  ph: number;
  oxygen: number;
  turbidity: number;
  nitrite?: number | null;
  ammonia?: number | null;

  anomaly_score: number;
  threshold: number;
  is_anomaly: boolean;
  model_version: string;
  severity: string;
  system_state: string;

  risk_level: string;
  risk_value?: number | null;
  risk_confidence?: number | null;

  alert_level: string;
  risk_score: number;
  alert_reason: string;
  recommendations: string[];
  recommendation_priority: string;

  // opcionales (si backend los manda)
  scenario?: string | null;
  phase?: string | null;
};

export type HistoryRow = {
  timestamp: string;
  temperature: number;
  ph: number;
  oxygen: number;
  turbidity: number;
  nitrite?: number | null;
  ammonia?: number | null;
  hour_sin?: number;
  hour_cos?: number;
};

export type AlertRow = {
  timestamp: string;
  severity: string;
  anomaly_score?: number;
};

export type PondInfo = {
  pond_id: string;
  last_measurement?: string | null;
  status: "active" | "inactive";
};

// ✅ Tipar retornos explícitos
export async function getPonds(): Promise<PondInfo[]> {
  const { data } = await api.get<PondInfo[]>("/ponds", {
    headers: authHeaders(),
  });
  return Array.isArray(data) ? data : [];
}

export async function getPondStatus(pondId: string): Promise<StatusResponse> {
  const { data } = await api.get<StatusResponse>(
    `/status/${encodeURIComponent(pondId)}`,
    { headers: authHeaders() }
  );
  return data;
}

// ✅ Limitar limit (evita pedir 100000 por error)
export async function getPondHistory(
  pondId: string,
  limit = 100
): Promise<HistoryRow[]> {
  const safeLimit = Math.max(1, Math.min(limit, 1000));
  const { data } = await api.get<HistoryRow[]>(
    `/history/${encodeURIComponent(pondId)}`,
    {
      params: { limit: safeLimit },
      headers: authHeaders(),
    }
  );
  return Array.isArray(data) ? data : [];
}

export async function getPondAlerts(
  pondId: string,
  limit = 50
): Promise<AlertRow[]> {
  const safeLimit = Math.max(1, Math.min(limit, 500));
  const { data } = await api.get<AlertRow[]>(
    `/alerts/${encodeURIComponent(pondId)}`,
    {
      params: { limit: safeLimit },
      headers: authHeaders(),
    }
  );
  return Array.isArray(data) ? data : [];
}

/* =========================
        EDGE DEVICES
========================= */

export type EdgeDeviceListItem = {
  device_id: string;
  pond_id?: string | null; // "alpha"
  name: string;
  device_kind: string;
  battery_percent?: number | null;
  is_online: boolean;
};

export type EdgeDeviceDetail = EdgeDeviceListItem & {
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

export type EdgeDeviceHistoryRow = {
  ts: string; // viene como "ts" en edge_device_status_history
  battery_percent?: number | null;
  is_online?: boolean | null;
  ai_system_state?: string | null;
  ai_risk_level?: string | null;
  ai_risk_value?: number | null;
  ai_confidence?: number | null;
};

// ✅ Lista (GET /edge/devices)
export async function getEdgeDevices(): Promise<EdgeDeviceListItem[]> {
  const { data } = await api.get<EdgeDeviceListItem[]>("/edge/devices", {
    headers: authHeaders(),
  });
  return Array.isArray(data) ? data : [];
}

// ✅ Detalle (GET /edge/devices/{device_id})
export async function getEdgeDevice(deviceId: string): Promise<EdgeDeviceDetail> {
  const { data } = await api.get<EdgeDeviceDetail>(
    `/edge/devices/${encodeURIComponent(deviceId)}`,
    { headers: authHeaders() }
  );
  return data;
}

// ✅ Historial (GET /edge/devices/{device_id}/history?limit=...)
export async function getEdgeDeviceHistory(
  deviceId: string,
  limit = 200
): Promise<EdgeDeviceHistoryRow[]> {
  const safeLimit = Math.max(1, Math.min(limit, 1000));
  const { data } = await api.get<EdgeDeviceHistoryRow[]>(
    `/edge/devices/${encodeURIComponent(deviceId)}/history`,
    {
      params: { limit: safeLimit },
      headers: authHeaders(),
    }
  );
  return Array.isArray(data) ? data : [];
}

/* =========================
          SETTINGS
========================= */

export type ThresholdsConfig = {
  phMin: number;
  phMax: number;
  tempMin: number;
  tempMax: number;
  turbidityMax: number;
  oxygenMin: number;
};

export type AIConfig = {
  inferenceFrequency: number; // minutes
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
};

// ✅ GET /settings/{pond_id}
export async function getPondSettings(pondId: string): Promise<SettingsResponse> {
  const { data } = await api.get<SettingsResponse>(
    `/settings/${encodeURIComponent(pondId)}`,
    { headers: authHeaders() }
  );
  return data;
}

// ✅ PUT /settings/{pond_id}
export async function savePondSettings(
  pondId: string,
  payload: SettingsPayload
): Promise<SettingsResponse> {
  const { data } = await api.put<SettingsResponse>(
    `/settings/${encodeURIComponent(pondId)}`,
    payload,
    { headers: authHeaders() }
  );
  return data;
}

/* =========================
          PONDS CRUD
========================= */

// Opcional: si en backend manejas status "active"/"inactive",
// aquí mapeamos un boolean sencillo para el form.
export type PondCreateInput = {
  pond_id: string;
  status?: "active" | "inactive";
  // si luego agregas más campos (name, location, etc.), los pones aquí
};

export type PondUpdateInput = Partial<Omit<PondCreateInput, "pond_id">>;

// ✅ POST /ponds
export async function createPond(payload: PondCreateInput): Promise<PondInfo> {
  const { data } = await api.post<PondInfo>("/ponds", payload, {
    headers: authHeaders(),
  });
  return data;
}

// ✅ PUT /ponds/{pond_id}
export async function updatePond(
  pondId: string,
  payload: PondUpdateInput
): Promise<PondInfo> {
  const { data } = await api.put<PondInfo>(
    `/ponds/${encodeURIComponent(pondId)}`,
    payload,
    { headers: authHeaders() }
  );
  return data;
}

// ✅ DELETE /ponds/{pond_id}
export async function deletePond(pondId: string): Promise<{ ok: true }> {
  const { data } = await api.delete<{ ok: true }>(
    `/ponds/${encodeURIComponent(pondId)}`,
    { headers: authHeaders() }
  );
  return data;
}
