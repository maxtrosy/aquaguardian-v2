import { useEffect, useState } from "react";
import { KeyRound, LogOut, Pencil } from "lucide-react";

import { getMe, logout, updateMe, type AuthUser } from "../../services/authService";
import { getPonds } from "../../services/pondService";
import { getRoleLabel } from "../../utils/permissions";
import { initialsFor } from "./Header";
import { Button, Facts, Field, inputClass, Notice, selectClass, Sheet, Switch } from "./kit";

interface UserProfilePanelProps {
  isOpen: boolean;
  onClose: () => void;
  onLogout: () => void; // vuelve a la pantalla de acceso
  onNavigate: (path: string) => void;
}

const LANGUAGES: Record<string, string> = { es: "Español", en: "English", pt: "Português" };

const NOTIFICATION_OPTIONS = [
  ["criticalAlerts", "Alertas críticas", "Cuando un estanque entra en estado crítico."],
  ["aiPredictiveAlerts", "Avisos de riesgo", "Cuando el análisis detecta una anomalía."],
  ["emailNotifications", "Correo electrónico", "Recibir las alertas también por correo."],
  ["dashboardNotifications", "Avisos en el dashboard", "Mostrar las alertas dentro de la aplicación."],
] as const;

type PondUI = { id: string; name: string; status?: string };

export function UserProfilePanel({ isOpen, onClose, onLogout, onNavigate }: UserProfilePanelProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [notice, setNotice] = useState<{ tone: "ok" | "error"; text: string } | null>(null);

  // backend user real
  const [me, setMe] = useState<AuthUser | null>(null);

  // ponds reales
  const [ponds, setPonds] = useState<PondUI[]>([]);
  const [selectedPondId, setSelectedPondId] = useState<string | null>(null);

  const [profileData, setProfileData] = useState({
    fullName: "",
    role: "",
    organization: "",
    email: "",
    language: "es",
  });

  const [notifications, setNotifications] = useState({
    criticalAlerts: true,
    aiPredictiveAlerts: true,
    emailNotifications: true,
    dashboardNotifications: true,
  });

  // Carga real al abrir
  useEffect(() => {
    if (!isOpen) return;
    setNotice(null);
    setIsEditing(false);

    (async () => {
      // 1) trae user real
      const meResp = await getMe();
      setMe(meResp);

      // 2) trae ponds reales
      const pondsResp: any[] = await getPonds();

      // normaliza keys (por si tu backend usa pond_id / pond_name)
      const pondsUi: PondUI[] = (pondsResp || []).map((p: any) => ({
        id: String(p.pond_id ?? p.id),
        name: String(p.name ?? p.pond_name ?? p.pond_id ?? p.id),
        status: p.status ? String(p.status) : "active",
      }));
      setPonds(pondsUi);

      // 3) decide pond seleccionado: preferences_json.selectedPondId o primero
      const prefSel = (meResp.preferences_json as any)?.selectedPondId as string | undefined;
      const first = pondsUi[0]?.id ?? null;
      const chosen = prefSel || first;

      setSelectedPondId(chosen);

      // 4) pinta profileData real
      setProfileData({
        fullName: meResp.full_name ?? meResp.name ?? "",
        role: getRoleLabel(meResp.role),
        organization: chosen ? (pondsUi.find((x) => x.id === chosen)?.name ?? "") : "",
        email: meResp.email ?? "",
        language: meResp.language ?? "es",
      });

      // (opcional) cargar notificaciones si las guardas en preferences_json.notifications
      const notif = (meResp.preferences_json as any)?.notifications;
      if (notif) {
        setNotifications((prev) => ({ ...prev, ...notif }));
      }
    })().catch((e) => {
      console.error(e);
      setNotice({ tone: "error", text: "No se pudo cargar tu perfil. Cierra este panel e inténtalo de nuevo." });
    });
  }, [isOpen]);

  const handleSaveProfile = async () => {
    if (!me) return;
    setIsSaving(true);
    try {
      // conserva prefs actuales + actualiza notificaciones y pond seleccionado
      const currentPrefs = (me.preferences_json ?? {}) as Record<string, any>;

      const updated = await updateMe({
        full_name: profileData.fullName,
        language: profileData.language,
        preferences_json: {
          ...currentPrefs,
          selectedPondId,
          notifications, // si quieres persistir toggles
        },
      });

      setMe(updated);
      setIsEditing(false);

      // refresca organization por si cambió pond
      setProfileData((prev) => ({
        ...prev,
        organization: selectedPondId ? (ponds.find((x) => x.id === selectedPondId)?.name ?? prev.organization) : prev.organization,
        role: getRoleLabel(updated.role),
        email: updated.email,
        language: updated.language ?? prev.language,
      }));

      setNotice({ tone: "ok", text: "Cambios guardados." });
    } catch (e) {
      console.error(e);
      setNotice({ tone: "error", text: "No se pudieron guardar los cambios. Inténtalo de nuevo." });
    } finally {
      setIsSaving(false);
    }
  };

  const handleChangePond = async (pondId: string) => {
    const pond = ponds.find((p) => p.id === pondId);
    if (!pond || !me) return;

    setSelectedPondId(pondId);
    setProfileData((prev) => ({ ...prev, organization: pond.name }));

    // persistir selección en preferences_json
    try {
      const currentPrefs = (me.preferences_json ?? {}) as Record<string, any>;
      const updated = await updateMe({
        preferences_json: { ...currentPrefs, selectedPondId: pondId, notifications },
      });
      setMe(updated);
    } catch (e) {
      console.error(e);
    }
  };

  const handleLogout = async () => {
    try {
      await logout(); // POST /auth/logout + limpia local
    } finally {
      onLogout(); // tu navegación a login
    }
  };

  return (
    <Sheet open={isOpen} onClose={onClose} label="Perfil de usuario" title="Perfil de usuario">
      <div className="divide-y divide-line px-4 md:px-5">
        <div className="flex items-center gap-3.5 py-5">
          <span className="flex h-12 w-12 shrink-0 items-center justify-center overflow-hidden rounded-full bg-action-tint text-lg font-bold text-action-deep">
            {me?.picture_url ? (
              <img src={me.picture_url} alt="" className="h-full w-full object-cover" />
            ) : (
              initialsFor(profileData.fullName || profileData.email)
            )}
          </span>
          <div className="min-w-0">
            <p className="truncate font-semibold text-ink">{profileData.fullName || "Usuario"}</p>
            <p className="truncate text-sm text-soft">{profileData.email}</p>
          </div>
        </div>

        {notice && (
          <div className="py-3">
            <Notice tone={notice.tone} onClose={() => setNotice(null)}>
              {notice.text}
            </Notice>
          </div>
        )}

        <section className="py-5">
          <div className="mb-3 flex items-center justify-between gap-3">
            <h3 className="text-lg">Datos personales</h3>
            {!isEditing && (
              <Button icon={Pencil} onClick={() => setIsEditing(true)} disabled={!me}>
                Editar
              </Button>
            )}
          </div>

          {isEditing ? (
            <div className="space-y-4">
              <Field id="profile-name" label="Nombre completo">
                <input
                  id="profile-name"
                  type="text"
                  value={profileData.fullName}
                  onChange={(e) => setProfileData({ ...profileData, fullName: e.target.value })}
                  className={inputClass}
                />
              </Field>
              <Field id="profile-language" label="Idioma">
                <select
                  id="profile-language"
                  value={profileData.language}
                  onChange={(e) => setProfileData({ ...profileData, language: e.target.value })}
                  className={selectClass}
                >
                  {Object.entries(LANGUAGES).map(([id, label]) => (
                    <option key={id} value={id}>
                      {label}
                    </option>
                  ))}
                </select>
              </Field>
              <div className="flex gap-2">
                <Button variant="primary" busy={isSaving} onClick={() => void handleSaveProfile()}>
                  Guardar cambios
                </Button>
                <Button onClick={() => setIsEditing(false)}>Cancelar</Button>
              </div>
            </div>
          ) : (
            <Facts
              items={[
                { label: "Nombre", value: profileData.fullName || "Sin dato" },
                { label: "Rol", value: profileData.role || "Sin dato" },
                { label: "Idioma", value: LANGUAGES[profileData.language] ?? profileData.language },
              ]}
            />
          )}

          <div className="mt-4">
            <Field id="profile-pond" label="Estanque principal">
              <select
                id="profile-pond"
                value={selectedPondId ?? ""}
                onChange={(e) => void handleChangePond(e.target.value)}
                disabled={!ponds.length}
                className={selectClass}
              >
                {!ponds.length && <option value="">Sin estanques</option>}
                {ponds.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            </Field>
          </div>
        </section>

        <section className="py-5">
          <h3 className="text-lg">Notificaciones</h3>
          <div className="divide-y divide-line">
            {NOTIFICATION_OPTIONS.map(([key, label, hint]) => (
              <Switch
                key={key}
                label={label}
                hint={hint}
                checked={notifications[key]}
                onChange={(on) => setNotifications({ ...notifications, [key]: on })}
              />
            ))}
          </div>
          <Button variant="primary" busy={isSaving && !isEditing} onClick={() => void handleSaveProfile()} className="mt-2">
            Guardar preferencias
          </Button>
        </section>

        <section className="flex flex-col gap-2 py-5 sm:flex-row">
          <Button
            icon={KeyRound}
            onClick={() => {
              onClose();
              onNavigate("/change-password");
            }}
          >
            Cambiar contraseña
          </Button>
          <Button variant="danger" icon={LogOut} onClick={() => void handleLogout()}>
            Cerrar sesión
          </Button>
        </section>
      </div>
    </Sheet>
  );
}
