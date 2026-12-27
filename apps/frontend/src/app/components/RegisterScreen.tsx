import { useState } from "react";

import { register, saveAuthToken, saveAuthUser } from "../../services/authService";
import { AuthLayout } from "../auth/AuthLayout";
import { Button, Field, inputClass, Notice, PasswordInput } from "./kit";

interface RegisterScreenProps {
  onRegister: () => void;
  onSwitchToLogin: () => void;
}

const EMPTY = { name: "", email: "", password: "", confirm: "" };
type FormData = typeof EMPTY;

function validate(data: FormData): Partial<FormData> {
  const errors: Partial<FormData> = {};
  if (!data.name.trim()) errors.name = "Escribe tu nombre.";
  if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(data.email.trim())) {
    errors.email = "Revisa el correo: falta el formato nombre@dominio.com.";
  }
  if (data.password.length < 8) errors.password = "La contraseña debe tener al menos 8 caracteres.";
  if (data.confirm !== data.password) errors.confirm = "Las contraseñas no coinciden.";
  return errors;
}

export function RegisterScreen({ onRegister, onSwitchToLogin }: RegisterScreenProps) {
  const [data, setData] = useState(EMPTY);
  const [touched, setTouched] = useState<Partial<Record<keyof FormData, boolean>>>({});
  const [formError, setFormError] = useState("");
  const [isLoading, setIsLoading] = useState(false);

  const errors = validate(data);

  const field = (name: keyof FormData) => ({
    id: `register-${name}`,
    name,
    value: data[name],
    onChange: (event: React.ChangeEvent<HTMLInputElement>) => setData((prev) => ({ ...prev, [name]: event.target.value })),
    onBlur: () => setTouched((prev) => ({ ...prev, [name]: true })),
    "aria-invalid": Boolean(touched[name] && errors[name]),
  });
  const errorOf = (name: keyof FormData) => (touched[name] ? errors[name] : undefined);

  const handleSubmit = async (event: React.FormEvent) => {
    event.preventDefault();
    setFormError("");
    setTouched({ name: true, email: true, password: true, confirm: true });
    if (Object.keys(errors).length) return;

    setIsLoading(true);
    try {
      const { auth, user } = await register(data.name.trim(), data.email.trim().toLowerCase(), data.password);
      saveAuthToken(auth, false);
      saveAuthUser(user, false);
      onRegister();
    } catch (error: any) {
      setFormError(error.message);
    } finally {
      setIsLoading(false);
    }
  };

  return (
    <AuthLayout title="Crea tu cuenta" subtitle="Vas a poder crear tus estanques y registrar sus mediciones" wide>
      <form onSubmit={handleSubmit} noValidate className="grid gap-4 sm:grid-cols-2">
        <Field id="register-name" label="Nombre completo" error={errorOf("name")}>
          <input {...field("name")} type="text" autoComplete="name" className={inputClass} />
        </Field>
        <Field id="register-email" label="Correo electrónico" error={errorOf("email")}>
          <input {...field("email")} type="email" autoComplete="email" className={inputClass} />
        </Field>
        <Field id="register-password" label="Contraseña" hint="Al menos 8 caracteres." error={errorOf("password")}>
          <PasswordInput {...field("password")} autoComplete="new-password" />
        </Field>
        <Field id="register-confirm" label="Repite la contraseña" error={errorOf("confirm")}>
          <PasswordInput {...field("confirm")} autoComplete="new-password" />
        </Field>
        {formError && (
          <div className="sm:col-span-2">
            <Notice tone="error">{formError}</Notice>
          </div>
        )}
        <Button type="submit" variant="primary" busy={isLoading} className="mt-2 text-base sm:col-span-2">
          {isLoading ? "Creando cuenta" : "Crear cuenta"}
        </Button>
      </form>
      <p className="mt-4 flex flex-wrap items-center gap-x-1 text-sm text-soft">
        ¿Ya tienes una cuenta?
        <Button variant="quiet" className="px-2" onClick={onSwitchToLogin}>
          Iniciar sesión
        </Button>
      </p>
    </AuthLayout>
  );
}
