import { useState } from "react";

import { loginWithPassword, saveAuthToken, saveAuthUser } from "../../services/authService";
import { AuthLayout } from "../auth/AuthLayout";
import { Button, cx, Field, inputClass, Notice, PasswordInput } from "./kit";

interface LoginScreenProps {
  onLogin: () => void;
  onSwitchToRegister: () => void;
  onNavigate?: (path: string) => void;
}

const DEFAULT_EMAIL = "admin@aquaguardian.com";
const DEFAULT_PASSWORD = "aquaguardian123";

const DEMO_CREDENTIALS = [
  ["Admin", "admin@aquaguardian.com", "aquaguardian123"],
  ["Finca", "finca@aquaguardian.com", "finca12345"],
  ["Técnico", "tecnico@aquaguardian.com", "tecnico123"],
];

export function LoginScreen({ onLogin, onSwitchToRegister, onNavigate }: LoginScreenProps) {
  const [email, setEmail] = useState(DEFAULT_EMAIL);
  const [password, setPassword] = useState(DEFAULT_PASSWORD);
  const [rememberMe, setRememberMe] = useState(false);
  const [emailError, setEmailError] = useState("");
  const [passwordError, setPasswordError] = useState("");
  const [formError, setFormError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const validateEmail = (value: string) => {
    if (!value) {
      setEmailError("Escribe tu correo.");
      return false;
    }
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)) {
      setEmailError("Revisa el correo: falta el formato nombre@dominio.com.");
      return false;
    }
    setEmailError("");
    return true;
  };

  const validatePassword = (value: string) => {
    if (!value) {
      setPasswordError("Escribe tu contraseña.");
      return false;
    }
    if (value.length < 8) {
      setPasswordError("La contraseña tiene al menos 8 caracteres.");
      return false;
    }
    setPasswordError("");
    return true;
  };

  const pickCredential = (demoEmail: string, demoPassword: string) => {
    setEmail(demoEmail);
    setPassword(demoPassword);
    setEmailError("");
    setPasswordError("");
    setFormError("");
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    setFormError("");

    if (!validateEmail(email) || !validatePassword(password)) return;

    setIsLoading(true);
    try {
      const { auth, user } = await loginWithPassword(email.trim().toLowerCase(), password);
      saveAuthToken(auth, rememberMe);
      saveAuthUser(user, rememberMe);
      onLogin();
    } catch (e: any) {
      setFormError(
        e?.response?.data?.detail ||
          e?.message ||
          "No se pudo iniciar sesión. Revisa el correo y la contraseña."
      );
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <AuthLayout title="Inicia sesión" subtitle="Monitoreo de calidad del agua para acuicultura">
      <fieldset className="mb-6">
        <legend className="text-sm font-semibold text-ink">Entrar con una cuenta de demostración</legend>
        <div className="mt-1.5 grid grid-cols-3 gap-2">
          {DEMO_CREDENTIALS.map(([label, demoEmail, demoPassword]) => {
            const on = email === demoEmail;
            return (
              <button
                key={demoEmail}
                type="button"
                aria-pressed={on}
                onClick={() => pickCredential(demoEmail, demoPassword)}
                className={cx(
                  "min-h-11 rounded-control border px-2 text-sm font-semibold transition-colors",
                  on ? "border-action bg-action-tint text-action-deep" : "border-edge text-ink hover:border-ink hover:bg-ground"
                )}
              >
                {label}
              </button>
            );
          })}
        </div>
        <p className="mt-1.5 text-sm text-soft">Llena el correo y la contraseña por ti.</p>
      </fieldset>

      <form onSubmit={handleSubmit} noValidate className="space-y-4">
        <Field id="login-email" label="Correo electrónico" error={emailError}>
          <input
            id="login-email"
            type="email"
            value={email}
            onChange={(e) => {
              setEmail(e.target.value);
              if (emailError) validateEmail(e.target.value);
            }}
            onBlur={(e) => validateEmail(e.target.value)}
            aria-invalid={Boolean(emailError)}
            autoComplete="email"
            className={inputClass}
          />
        </Field>

        <Field id="login-password" label="Contraseña" error={passwordError}>
          <PasswordInput
            id="login-password"
            value={password}
            onChange={(e) => {
              setPassword(e.target.value);
              if (passwordError) validatePassword(e.target.value);
            }}
            onBlur={(e) => validatePassword(e.target.value)}
            aria-invalid={Boolean(passwordError)}
            autoComplete="current-password"
          />
        </Field>

        <div className="flex flex-wrap items-center justify-between gap-x-4">
          <label className="flex min-h-11 cursor-pointer items-center gap-2.5 text-sm text-ink">
            <input
              type="checkbox"
              checked={rememberMe}
              onChange={(e) => setRememberMe(e.target.checked)}
              className="h-5 w-5"
            />
            Recordarme
          </label>
          <Button variant="quiet" className="-mr-3 px-3" onClick={() => onNavigate?.("/forgot-password")}>
            Olvidé mi contraseña
          </Button>
        </div>

        {formError && <Notice tone="error">{formError}</Notice>}

        <Button type="submit" variant="primary" busy={isLoading} className="w-full text-base">
          {isLoading ? "Iniciando sesión" : "Iniciar sesión"}
        </Button>
      </form>

      <p className="mt-4 flex flex-wrap items-center gap-x-1 text-sm text-soft">
        ¿No tienes una cuenta?
        <Button variant="quiet" className="px-2" onClick={onSwitchToRegister}>
          Crear cuenta
        </Button>
      </p>
    </AuthLayout>
  );
}
