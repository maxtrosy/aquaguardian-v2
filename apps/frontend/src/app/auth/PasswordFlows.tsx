import { useMemo, useState } from "react";
import { Activity, ArrowLeft, CheckCircle2, Droplet, Eye, EyeOff, KeyRound, Lock, Mail } from "lucide-react";

import {
  acceptInvite,
  changePassword,
  forgotPassword,
  resetPassword,
} from "../../services/authService";

type PasswordFlowKind = "accept-invite" | "forgot-password" | "reset-password" | "change-password";

type PasswordFlowScreenProps = {
  kind: PasswordFlowKind;
  onNavigate: (path: string) => void;
  onDone?: () => void;
};

export function PasswordFlowScreen({ kind, onNavigate, onDone }: PasswordFlowScreenProps) {
  const params = new URLSearchParams(window.location.search);
  const token = params.get("token") || "";
  const [email, setEmail] = useState("");
  const [currentPassword, setCurrentPassword] = useState("");
  const [password, setPassword] = useState("");
  const [confirmPassword, setConfirmPassword] = useState("");
  const [showPassword, setShowPassword] = useState(false);
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [success, setSuccess] = useState(false);

  const copy = useMemo(() => {
    if (kind === "accept-invite") {
      return {
        title: "Aceptar invitacion",
        subtitle: "Crea tu password para activar la cuenta.",
        button: "Activar cuenta",
      };
    }
    if (kind === "forgot-password") {
      return {
        title: "Recuperar password",
        subtitle: "Te enviaremos un enlace si el correo existe.",
        button: "Enviar enlace",
      };
    }
    if (kind === "reset-password") {
      return {
        title: "Restablecer password",
        subtitle: "Define un nuevo password para tu cuenta.",
        button: "Restablecer",
      };
    }
    return {
      title: "Cambiar password",
      subtitle: "Actualiza tu password de acceso.",
      button: "Guardar password",
    };
  }, [kind]);

  const needsToken = kind === "accept-invite" || kind === "reset-password";
  const needsEmail = kind === "forgot-password";
  const needsCurrent = kind === "change-password";
  const needsNewPassword = kind !== "forgot-password";

  const validate = () => {
    if (needsToken && !token) return "El enlace no incluye token.";
    if (needsEmail && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) return "Ingresa un correo valido.";
    if (needsCurrent && !currentPassword.trim()) return "Ingresa tu password actual.";
    if (needsNewPassword) {
      if (password.length < 8) return "El password debe tener al menos 8 caracteres.";
      if (password !== confirmPassword) return "Los passwords no coinciden.";
    }
    return "";
  };

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    const validation = validate();
    if (validation) {
      setMessage(validation);
      return;
    }
    setLoading(true);
    setMessage("");
    try {
      if (kind === "accept-invite") await acceptInvite(token, password);
      if (kind === "forgot-password") await forgotPassword(email.trim().toLowerCase());
      if (kind === "reset-password") await resetPassword(token, password);
      if (kind === "change-password") await changePassword(currentPassword, password);
      setSuccess(true);
      setMessage(
        kind === "forgot-password"
          ? "Si el correo existe, recibiras un enlace para continuar."
          : "Operacion completada correctamente."
      );
      onDone?.();
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || error?.message || "No se pudo completar la operacion.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="min-h-screen bg-[#0B2A4A] p-6 text-gray-900">
      <div className="mx-auto flex min-h-[calc(100vh-48px)] max-w-md flex-col justify-center">
        <div className="rounded-2xl bg-white shadow-2xl">
          <div className="rounded-t-2xl bg-gradient-to-r from-[#0B2A4A] to-[#0E3A5D] p-7 text-center text-white">
            <div className="mx-auto mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-gradient-to-br from-[#3FA9F5] to-[#2ECC71]">
              {kind === "forgot-password" ? <Mail className="h-7 w-7" /> : <KeyRound className="h-7 w-7" />}
            </div>
            <h1 className="text-2xl font-semibold">{copy.title}</h1>
            <p className="mt-2 text-sm text-white/70">{copy.subtitle}</p>
          </div>

          <form onSubmit={handleSubmit} className="space-y-4 p-7">
            {success ? (
              <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-center text-sm text-emerald-800">
                <CheckCircle2 className="mx-auto mb-2 h-8 w-8" />
                {message}
              </div>
            ) : (
              <>
                {needsEmail && (
                  <Field icon={<Mail className="h-5 w-5" />}>
                    <input
                      type="email"
                      value={email}
                      onChange={(event) => setEmail(event.target.value)}
                      placeholder="correo@empresa.com"
                      className="h-11 w-full rounded-lg border border-gray-200 pl-11 pr-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
                    />
                  </Field>
                )}

                {needsCurrent && (
                  <Field icon={<Lock className="h-5 w-5" />}>
                    <input
                      type={showPassword ? "text" : "password"}
                      value={currentPassword}
                      onChange={(event) => setCurrentPassword(event.target.value)}
                      placeholder="Password actual"
                      className="h-11 w-full rounded-lg border border-gray-200 pl-11 pr-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
                    />
                  </Field>
                )}

                {needsNewPassword && (
                  <>
                    <Field icon={<Lock className="h-5 w-5" />}>
                      <input
                        type={showPassword ? "text" : "password"}
                        value={password}
                        onChange={(event) => setPassword(event.target.value)}
                        placeholder="Nuevo password"
                        className="h-11 w-full rounded-lg border border-gray-200 pl-11 pr-11 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
                      />
                      <button
                        type="button"
                        onClick={() => setShowPassword((value) => !value)}
                        className="absolute right-3 top-1/2 -translate-y-1/2 text-gray-400 hover:text-gray-700"
                        aria-label={showPassword ? "Ocultar password" : "Mostrar password"}
                      >
                        {showPassword ? <EyeOff className="h-5 w-5" /> : <Eye className="h-5 w-5" />}
                      </button>
                    </Field>
                    <Field icon={<Lock className="h-5 w-5" />}>
                      <input
                        type={showPassword ? "text" : "password"}
                        value={confirmPassword}
                        onChange={(event) => setConfirmPassword(event.target.value)}
                        placeholder="Confirmar password"
                        className="h-11 w-full rounded-lg border border-gray-200 pl-11 pr-3 text-sm focus:border-[#3FA9F5] focus:outline-none focus:ring-4 focus:ring-[#3FA9F5]/10"
                      />
                    </Field>
                  </>
                )}

                {message && <p className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{message}</p>}

                <button
                  type="submit"
                  disabled={loading}
                  className="flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-[#3FA9F5] text-sm font-medium text-white hover:bg-[#2d94de] disabled:opacity-50"
                >
                  {loading && <Activity className="h-4 w-4 animate-spin" />}
                  {loading ? "Procesando..." : copy.button}
                </button>
              </>
            )}

            <button
              type="button"
              onClick={() => onNavigate("/")}
              className="mx-auto flex items-center justify-center gap-2 text-sm text-gray-500 hover:text-gray-900"
            >
              <ArrowLeft className="h-4 w-4" />
              Volver al login
            </button>
          </form>
        </div>

        <div className="mt-6 flex items-center justify-center gap-2 text-xs text-white/60">
          <Droplet className="h-4 w-4" />
          AquaGuardian
        </div>
      </div>
    </div>
  );
}

function Field({ children, icon }: { children: React.ReactNode; icon: React.ReactNode }) {
  return (
    <div className="relative">
      <span className="absolute left-3 top-1/2 -translate-y-1/2 text-gray-400">{icon}</span>
      {children}
    </div>
  );
}
