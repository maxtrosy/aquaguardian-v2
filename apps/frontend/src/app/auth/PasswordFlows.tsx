import { useMemo, useState } from "react";
import { ArrowLeft } from "lucide-react";

import {
  acceptInvite,
  changePassword,
  forgotPassword,
  resetPassword,
} from "../../services/authService";
import { Button, Field, inputClass, Notice, PasswordInput } from "../components/kit";
import { AuthLayout } from "./AuthLayout";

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
  const [loading, setLoading] = useState(false);
  const [message, setMessage] = useState("");
  const [success, setSuccess] = useState(false);

  const copy = useMemo(() => {
    if (kind === "accept-invite") {
      return {
        title: "Activa tu cuenta",
        subtitle: "Crea una contraseña para aceptar la invitación.",
        button: "Activar cuenta",
      };
    }
    if (kind === "forgot-password") {
      return {
        title: "Recupera tu contraseña",
        subtitle: "Te enviaremos un enlace si el correo está registrado.",
        button: "Enviar enlace",
      };
    }
    if (kind === "reset-password") {
      return {
        title: "Restablece tu contraseña",
        subtitle: "Define una contraseña nueva para tu cuenta.",
        button: "Restablecer contraseña",
      };
    }
    return {
      title: "Cambia tu contraseña",
      subtitle: "Al guardarla se cierran tus sesiones en otros dispositivos.",
      button: "Guardar contraseña",
    };
  }, [kind]);

  const needsToken = kind === "accept-invite" || kind === "reset-password";
  const needsEmail = kind === "forgot-password";
  const needsCurrent = kind === "change-password";
  const needsNewPassword = kind !== "forgot-password";

  const validate = () => {
    if (needsToken && !token) return "El enlace está incompleto. Ábrelo de nuevo desde el correo.";
    if (needsEmail && !/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(email.trim())) return "Revisa el correo: falta el formato nombre@dominio.com.";
    if (needsCurrent && !currentPassword.trim()) return "Escribe tu contraseña actual.";
    if (needsNewPassword) {
      if (password.length < 8) return "La contraseña debe tener al menos 8 caracteres.";
      if (password !== confirmPassword) return "Las contraseñas no coinciden.";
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
          ? "Si el correo está registrado, recibirás un enlace para continuar."
          : "Listo. Tu contraseña quedó guardada."
      );
      onDone?.();
    } catch (error: any) {
      setMessage(error?.response?.data?.detail || error?.message || "No se pudo completar la operación. Inténtalo de nuevo.");
    } finally {
      setLoading(false);
    }
  };

  return (
    <AuthLayout title={copy.title} subtitle={copy.subtitle}>
      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        {success ? (
          <Notice tone="ok">{message}</Notice>
        ) : (
          <>
            {needsEmail && (
              <Field id="flow-email" label="Correo electrónico">
                <input
                  id="flow-email"
                  type="email"
                  autoComplete="email"
                  value={email}
                  onChange={(event) => setEmail(event.target.value)}
                  className={inputClass}
                />
              </Field>
            )}
            {needsCurrent && (
              <Field id="flow-current" label="Contraseña actual">
                <PasswordInput
                  id="flow-current"
                  autoComplete="current-password"
                  value={currentPassword}
                  onChange={(event) => setCurrentPassword(event.target.value)}
                />
              </Field>
            )}
            {needsNewPassword && (
              <>
                <Field id="flow-new" label="Contraseña nueva" hint="Al menos 8 caracteres.">
                  <PasswordInput
                    id="flow-new"
                    autoComplete="new-password"
                    value={password}
                    onChange={(event) => setPassword(event.target.value)}
                  />
                </Field>
                <Field id="flow-confirm" label="Repite la contraseña nueva">
                  <PasswordInput
                    id="flow-confirm"
                    autoComplete="new-password"
                    value={confirmPassword}
                    onChange={(event) => setConfirmPassword(event.target.value)}
                  />
                </Field>
              </>
            )}
            {message && <Notice tone="error">{message}</Notice>}
            <Button type="submit" variant="primary" busy={loading} className="w-full text-base">
              {loading ? "Procesando" : copy.button}
            </Button>
          </>
        )}
        <Button variant="quiet" icon={ArrowLeft} className="-ml-3 px-3" onClick={() => onNavigate("/")}>
          {kind === "change-password" ? "Volver al dashboard" : "Volver al inicio de sesión"}
        </Button>
      </form>
    </AuthLayout>
  );
}
