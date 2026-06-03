import { useEffect, useMemo, useRef, useState } from "react";
import { motion, AnimatePresence } from "motion/react";
import { X, User, Mail, Lock, Eye, EyeOff, Check, Bell, Shield, LogOut, Camera } from "lucide-react";

// ✅ usa tus servicios reales
import { getMe, updateMe, logout, type AuthUser } from "../../services/authService";
import { getPonds } from "../../services/pondService";

interface UserProfilePanelProps {
  isOpen: boolean;
  onClose: () => void;
  onLogout: () => void; // callback para volver a login screen
}

type PondUI = { id: string; name: string; status?: string };

const ROLE_LABEL: Record<string, string> = {
  admin: "Administrador",
  owner: "Propietario",
  technician: "Técnico",
  viewer: "Visualizador",
  operator: "Operador",
  observer: "Observador",
  supervisor: "Supervisor",
};

export function UserProfilePanel({ isOpen, onClose, onLogout }: UserProfilePanelProps) {
  const [isEditing, setIsEditing] = useState(false);
  const [showCurrentPassword, setShowCurrentPassword] = useState(false);
  const [showNewPassword, setShowNewPassword] = useState(false);
  const [showConfirmPassword, setShowConfirmPassword] = useState(false);
  const [isSaving, setIsSaving] = useState(false);
  const [showPondSelector, setShowPondSelector] = useState(false);

  // ✅ backend user real
  const [me, setMe] = useState<AuthUser | null>(null);

  // ✅ ponds reales
  const [ponds, setPonds] = useState<PondUI[]>([]);
  const [selectedPondId, setSelectedPondId] = useState<string | null>(null);

  // avatar local (si subes foto local, no se persiste en backend)
  const [avatarUrlLocal, setAvatarUrlLocal] = useState<string | null>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);

  const [profileData, setProfileData] = useState({
    fullName: "",
    role: "",
    organization: "",
    email: "",
    language: "es",
  });

  const [passwordData, setPasswordData] = useState({ current: "", new: "", confirm: "" });

  const [notifications, setNotifications] = useState({
    criticalAlerts: true,
    aiPredictiveAlerts: true,
    emailNotifications: true,
    dashboardNotifications: true,
  });

  const canChangePassword = me?.provider === "password";

  const avatarToShow = avatarUrlLocal || me?.picture_url || null;

  const selectedPondName = useMemo(() => {
    if (!selectedPondId) return "";
    const p = ponds.find((x) => x.id === selectedPondId);
    return p?.name ?? "";
  }, [ponds, selectedPondId]);

  const getInitials = (name: string) => {
    const n = (name || "").trim();
    if (!n) return "AG";
    const parts = n.split(/\s+/);
    if (parts.length >= 2) return (parts[0][0] + parts[1][0]).toUpperCase();
    return n.substring(0, 2).toUpperCase();
  };

  // ✅ Carga real al abrir
  useEffect(() => {
    if (!isOpen) return;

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
        role: ROLE_LABEL[meResp.role] ?? meResp.role ?? "Operador",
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
        role: ROLE_LABEL[updated.role] ?? updated.role,
        email: updated.email,
        language: updated.language,
      }));

      alert("Perfil actualizado correctamente");
    } catch (e) {
      console.error(e);
      alert("No se pudo actualizar el perfil");
    } finally {
      setIsSaving(false);
    }
  };

  const handleChangePassword = () => {
    if (!canChangePassword) {
      alert("La gestion de contrasena estara disponible en la siguiente fase del backend.");
      return;
    }
    // Tu backend aún NO tiene endpoint de change password.
    // Si luego lo agregas, aquí haces el call.
    alert("Falta implementar endpoint backend para cambiar contraseña.");
    setPasswordData({ current: "", new: "", confirm: "" });
  };

  const handleChangePond = async (pondId: string) => {
    const pond = ponds.find((p) => p.id === pondId);
    if (!pond || !me) return;

    setSelectedPondId(pondId);
    setProfileData((prev) => ({ ...prev, organization: pond.name }));
    setShowPondSelector(false);

    // ✅ persistir selección en preferences_json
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

  const handlePhotoUpload = (event: React.ChangeEvent<HTMLInputElement>) => {
    const file = event.target.files?.[0];
    if (!file) return;

    const reader = new FileReader();
    reader.onloadend = () => setAvatarUrlLocal(reader.result as string);
    reader.readAsDataURL(file);
  };

  const handleLogout = async () => {
    try {
      await logout(); // POST /auth/logout + limpia local
    } finally {
      onLogout(); // tu navegación a login
    }
  };

  return (
    <AnimatePresence>
      {isOpen && (
        <>
          <motion.div
            initial={{ opacity: 0 }} animate={{ opacity: 1 }} exit={{ opacity: 0 }}
            onClick={onClose}
            className="fixed inset-0 bg-black/40 backdrop-blur-sm z-40"
          />

          <motion.div
            initial={{ x: "100%" }} animate={{ x: 0 }} exit={{ x: "100%" }}
            transition={{ type: "spring", damping: 25, stiffness: 200 }}
            className="fixed right-0 top-0 h-screen w-full md:w-[500px] bg-white shadow-2xl z-50 overflow-y-auto"
          >
            {/* Header */}
            <div className="sticky top-0 bg-gradient-to-r from-[#0B2A4A] to-[#0E3A5D] p-6 z-10">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-xl text-white">Perfil de Usuario</h2>
                <button onClick={onClose} className="p-2 hover:bg-white/10 rounded-lg transition-colors">
                  <X className="w-5 h-5 text-white" />
                </button>
              </div>

              <div className="flex items-center gap-4">
                <div className="relative group">
                  <div className="w-20 h-20 bg-gradient-to-br from-[#3FA9F5] to-[#2ECC71] rounded-full flex items-center justify-center text-white text-2xl font-semibold overflow-hidden">
                    {avatarToShow ? (
                      <img src={avatarToShow} alt="Avatar" className="w-full h-full object-cover" />
                    ) : (
                      getInitials(profileData.fullName || profileData.email)
                    )}
                  </div>
                  <button
                    onClick={() => fileInputRef.current?.click()}
                    className="absolute inset-0 bg-black/50 rounded-full flex items-center justify-center opacity-0 group-hover:opacity-100 transition-opacity cursor-pointer"
                  >
                    <Camera className="w-6 h-6 text-white" />
                  </button>
                  <input
                    ref={fileInputRef}
                    type="file"
                    accept="image/*"
                    onChange={handlePhotoUpload}
                    className="hidden"
                  />
                </div>

                <div>
                  <h3 className="text-white text-lg">{profileData.fullName || "Usuario"}</h3>
                  <p className="text-white/70 text-sm">{profileData.role}</p>
                  <p className="text-white/50 text-xs mt-1">{profileData.email}</p>
                </div>
              </div>
            </div>

            {/* Content */}
            <div className="p-6 space-y-6">
              {/* Personal Information */}
              <div>
                <div className="flex items-center justify-between mb-4">
                  <h3 className="text-lg text-gray-900 flex items-center gap-2">
                    <User className="w-5 h-5 text-[#3FA9F5]" />
                    Información Personal
                  </h3>

                  {!isEditing ? (
                    <button
                      onClick={() => setIsEditing(true)}
                      className="px-4 py-1.5 text-sm text-white bg-[#3FA9F5] rounded-lg hover:bg-[#3FA9F5]/90 transition-colors"
                    >
                      Editar
                    </button>
                  ) : (
                    <button
                      onClick={() => setIsEditing(false)}
                      className="px-4 py-1.5 text-sm text-gray-700 bg-gray-200 rounded-lg hover:bg-gray-300 transition-colors"
                    >
                      Cancelar
                    </button>
                  )}
                </div>

                <div className="space-y-4">
                  {/* Full Name */}
                  <div>
                    <label className="block text-xs text-gray-500 uppercase mb-1 font-medium">Nombre Completo</label>
                    {isEditing ? (
                      <input
                        type="text"
                        value={profileData.fullName}
                        onChange={(e) => setProfileData({ ...profileData, fullName: e.target.value })}
                        className="w-full px-3 py-2 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-[#3FA9F5] transition-colors"
                      />
                    ) : (
                      <p className="text-gray-900 px-3 py-2 bg-gray-50 rounded-lg">{profileData.fullName}</p>
                    )}
                  </div>

                  {/* Role */}
                  <div>
                    <label className="block text-xs text-gray-500 uppercase mb-1 font-medium">Cargo / Rol Operativo</label>
                    <p className="text-gray-900 px-3 py-2 bg-gray-50 rounded-lg">{profileData.role}</p>
                  </div>

                  {/* Organization / Pond */}
                  <div>
                    <label className="block text-xs text-gray-500 uppercase mb-1 font-medium">
                      Organización / Estanque Asignado
                    </label>

                    <button
                      onClick={() => setShowPondSelector((v) => !v)}
                      className="w-full text-left text-gray-900 px-3 py-2 bg-gray-50 rounded-lg hover:bg-gray-100 transition-colors"
                    >
                      {profileData.organization || selectedPondName || "Selecciona un estanque"}
                    </button>

                    {showPondSelector && (
                      <div className="mt-2 border border-gray-200 rounded-lg overflow-hidden">
                        {ponds.map((p) => (
                          <button
                            key={p.id}
                            onClick={() => handleChangePond(p.id)}
                            className={`w-full text-left px-3 py-2 text-sm hover:bg-gray-50 flex items-center justify-between ${
                              selectedPondId === p.id ? "bg-[#3FA9F5]/10" : "bg-white"
                            }`}
                          >
                            <span className="text-gray-900">{p.name}</span>
                            <span className="text-xs text-gray-500">{p.status ?? "active"}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>

                  {/* Email */}
                  <div>
                    <label className="block text-xs text-gray-500 uppercase mb-1 font-medium">Correo Electrónico</label>
                    <div className="flex items-center gap-2 px-3 py-2 bg-gray-50 rounded-lg">
                      <Mail className="w-4 h-4 text-gray-400" />
                      <p className="text-gray-600 text-sm">{profileData.email}</p>
                    </div>
                  </div>

                  {/* Language */}
                  <div>
                    <label className="block text-xs text-gray-500 uppercase mb-1 font-medium">Idioma</label>
                    {isEditing ? (
                      <select
                        value={profileData.language}
                        onChange={(e) => setProfileData({ ...profileData, language: e.target.value })}
                        className="w-full px-3 py-2 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-[#3FA9F5] transition-colors"
                      >
                        <option value="es">Español</option>
                        <option value="en">English</option>
                        <option value="pt">Português</option>
                      </select>
                    ) : (
                      <p className="text-gray-900 px-3 py-2 bg-gray-50 rounded-lg">
                        {profileData.language === "en" ? "English" : profileData.language === "pt" ? "Português" : "Español"}
                      </p>
                    )}
                  </div>
                </div>

                {isEditing && (
                  <button
                    onClick={handleSaveProfile}
                    disabled={isSaving}
                    className="w-full mt-4 px-4 py-3 bg-[#3FA9F5] text-white rounded-lg hover:bg-[#3FA9F5]/90 transition-all shadow-md hover:shadow-lg disabled:opacity-50 font-medium"
                  >
                    {isSaving ? (
                      <div className="flex items-center justify-center gap-2">
                        <div className="w-4 h-4 border-2 border-white/30 border-t-white rounded-full animate-spin"></div>
                        Guardando...
                      </div>
                    ) : (
                      "Guardar Cambios"
                    )}
                  </button>
                )}
              </div>

              {/* Security */}
              <div className="pt-6 border-t border-gray-200">
                <h3 className="text-lg text-gray-900 flex items-center gap-2 mb-4">
                  <Lock className="w-5 h-5 text-[#3FA9F5]" />
                  Seguridad
                </h3>

                {!canChangePassword ? (
                  <div className="p-3 bg-gray-50 rounded-lg text-sm text-gray-700">
                    La gestion de contrasena estara disponible en la siguiente fase del backend.
                  </div>
                ) : (
                  <div className="space-y-3">
                    {/* Current Password */}
                    <div>
                      <label className="block text-xs text-gray-500 uppercase mb-1 font-medium">Contraseña Actual</label>
                      <div className="relative">
                        <input
                          type={showCurrentPassword ? "text" : "password"}
                          value={passwordData.current}
                          onChange={(e) => setPasswordData({ ...passwordData, current: e.target.value })}
                          className="w-full px-3 py-2 pr-10 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-[#3FA9F5] transition-colors"
                          placeholder="••••••••"
                        />
                        <button
                          type="button"
                          onClick={() => setShowCurrentPassword(!showCurrentPassword)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                        >
                          {showCurrentPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                        </button>
                      </div>
                    </div>

                    {/* New Password */}
                    <div>
                      <label className="block text-xs text-gray-500 uppercase mb-1 font-medium">Nueva Contraseña</label>
                      <div className="relative">
                        <input
                          type={showNewPassword ? "text" : "password"}
                          value={passwordData.new}
                          onChange={(e) => setPasswordData({ ...passwordData, new: e.target.value })}
                          className="w-full px-3 py-2 pr-10 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-[#3FA9F5] transition-colors"
                          placeholder="••••••••"
                        />
                        <button
                          type="button"
                          onClick={() => setShowNewPassword(!showNewPassword)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                        >
                          {showNewPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                        </button>
                      </div>

                      {passwordData.new && (
                        <div className="mt-2 space-y-1">
                          <div className={`text-xs flex items-center gap-1 ${passwordData.new.length >= 8 ? "text-[#2ECC71]" : "text-gray-400"}`}>
                            {passwordData.new.length >= 8 ? <Check className="w-3 h-3" /> : <X className="w-3 h-3" />}
                            Al menos 8 caracteres
                          </div>
                        </div>
                      )}
                    </div>

                    {/* Confirm Password */}
                    <div>
                      <label className="block text-xs text-gray-500 uppercase mb-1 font-medium">Confirmar Contraseña</label>
                      <div className="relative">
                        <input
                          type={showConfirmPassword ? "text" : "password"}
                          value={passwordData.confirm}
                          onChange={(e) => setPasswordData({ ...passwordData, confirm: e.target.value })}
                          className="w-full px-3 py-2 pr-10 border-2 border-gray-200 rounded-lg focus:outline-none focus:border-[#3FA9F5] transition-colors"
                          placeholder="••••••••"
                        />
                        <button
                          type="button"
                          onClick={() => setShowConfirmPassword(!showConfirmPassword)}
                          className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-600"
                        >
                          {showConfirmPassword ? <EyeOff className="w-4 h-4" /> : <Eye className="w-4 h-4" />}
                        </button>
                      </div>
                    </div>

                    <button
                      onClick={handleChangePassword}
                      className="w-full px-4 py-3 bg-[#0E3A5D] text-white rounded-lg hover:bg-[#0B2A4A] transition-colors shadow-md font-medium"
                    >
                      Actualizar Contraseña
                    </button>
                  </div>
                )}
              </div>

              {/* Preferences */}
              <div className="pt-6 border-t border-gray-200">
                <h3 className="text-lg text-gray-900 flex items-center gap-2 mb-4">
                  <Bell className="w-5 h-5 text-[#3FA9F5]" />
                  Preferencias de Notificaciones
                </h3>

                <div className="space-y-3">
                  {[
                    ["criticalAlerts", "Alertas Críticas", "Recibir notificaciones de eventos críticos"],
                    ["aiPredictiveAlerts", "Alertas Predictivas IA", "Predicciones de riesgo del modelo LSTM"],
                    ["emailNotifications", "Notificaciones por Email", "Recibir alertas por correo electrónico"],
                    ["dashboardNotifications", "Notificaciones en Dashboard", "Mostrar alertas en el dashboard"],
                  ].map(([key, title, desc]) => (
                    <div key={key} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
                      <div>
                        <p className="text-sm text-gray-900 font-medium">{title}</p>
                        <p className="text-xs text-gray-500">{desc}</p>
                      </div>
                      <label className="relative inline-flex items-center cursor-pointer">
                        <input
                          type="checkbox"
                          checked={(notifications as any)[key]}
                          onChange={(e) => setNotifications({ ...notifications, [key]: e.target.checked } as any)}
                          className="sr-only peer"
                        />
                        <div className="w-11 h-6 bg-gray-300 peer-focus:outline-none peer-focus:ring-4 peer-focus:ring-[#3FA9F5]/20 rounded-full peer peer-checked:after:translate-x-full peer-checked:after:border-white after:content-[''] after:absolute after:top-[2px] after:start-[2px] after:bg-white after:border-gray-300 after:border after:rounded-full after:h-5 after:w-5 after:transition-all peer-checked:bg-[#3FA9F5]"></div>
                      </label>
                    </div>
                  ))}
                </div>

                {/* opcional: botón para persistir toggles sin entrar en "Editar" */}
                <button
                  onClick={handleSaveProfile}
                  className="w-full mt-3 px-4 py-3 bg-[#3FA9F5] text-white rounded-lg hover:bg-[#3FA9F5]/90 transition-colors shadow-md font-medium"
                >
                  Guardar Preferencias
                </button>
              </div>

              {/* System Information */}
              <div className="pt-6 border-t border-gray-200">
                <h3 className="text-lg text-gray-900 flex items-center gap-2 mb-4">
                  <Shield className="w-5 h-5 text-[#3FA9F5]" />
                  Información del Sistema
                </h3>

                <div className="space-y-3 bg-gray-50 p-4 rounded-lg">
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Proveedor</span>
                    <span className="text-sm text-gray-900 font-medium">{me?.provider ?? "-"}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Rol Activo</span>
                    <span className="text-sm text-[#3FA9F5] font-medium">{profileData.role}</span>
                  </div>
                  <div className="flex items-center justify-between">
                    <span className="text-sm text-gray-600">Estanque</span>
                    <span className="text-sm text-gray-900 font-medium">{profileData.organization}</span>
                  </div>
                </div>
              </div>

              {/* Actions */}
              <div className="pt-6 border-t border-gray-200 space-y-3">
                <button
                  onClick={handleLogout}
                  className="w-full px-4 py-3 bg-[#E74C3C] text-white rounded-lg hover:bg-[#E74C3C]/90 transition-colors flex items-center justify-center gap-2 shadow-lg font-medium"
                >
                  <LogOut className="w-5 h-5" />
                  Cerrar Sesión
                </button>
              </div>
            </div>
          </motion.div>
        </>
      )}
    </AnimatePresence>
  );
}

