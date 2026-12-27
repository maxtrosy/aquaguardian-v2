/** Traduce los errores de la API a una frase que se puede mostrar tal cual. */

const MESSAGES: Record<string, string> = {
  "Invalid credentials": "El correo o la contraseña no coinciden.",
  "Account is inactive": "Esta cuenta está desactivada. Habla con el administrador.",
  "Session expired": "Tu sesión se cerró. Inicia sesión de nuevo.",
  "Missing authorization token": "Inicia sesión para continuar.",
  "Invalid authorization token": "Tu sesión se cerró. Inicia sesión de nuevo.",
  "Invalid current password": "La contraseña actual no es correcta.",
  "Invalid or expired invitation token": "La invitación venció o ya se usó. Pide que te la reenvíen.",
  "Invalid or expired reset token": "El enlace venció o ya se usó. Pide uno nuevo.",
  "Self registration is disabled": "El registro está cerrado. Pide una invitación al administrador.",

  "User already exists": "Ya existe una cuenta con ese correo.",
  "User not found": "Ese usuario no existe.",
  "User or pond not found": "Ese usuario o ese estanque no existe.",
  "Pond assignment not found": "Ese estanque ya no estaba asignado.",
  "Use activate, deactivate or invite to change the account status":
    "El estado de la cuenta se cambia desde el detalle del usuario.",
  "The user must accept the invitation first": "Primero tiene que aceptar la invitación. Puedes reenviarla.",
  "The account is closed. Activate it first": "La cuenta está cerrada. Actívala primero.",
  "Admin cannot delete itself": "No puedes eliminar tu propia cuenta.",
  "Admin cannot disable itself": "No puedes desactivar tu propia cuenta.",
  "Cannot delete the only active admin": "Es el único administrador activo: no se puede eliminar.",
  "Cannot disable the only active admin": "Es el único administrador activo: no se puede desactivar.",
  "Cannot demote the only active admin": "Es el único administrador activo: no se le puede cambiar el rol.",

  "Pond not found": "Ese estanque no existe o no tienes acceso.",
  "Pond already exists": "Ya existe un estanque con ese ID. Usa otro.",
  "Alert not found": "Esa alerta ya no existe.",
  "Device not found": "Ese dispositivo ya no existe.",
  "Device does not belong to this pond": "Ese dispositivo es de otro estanque.",
  "Device already exists": "Ya existe un sensor con ese ID. Usa otro.",
  "Reading already saved": "Esa lectura ya estaba guardada.",
  "You only have read access to this pond": "Solo puedes consultar este estanque.",
  "Write access not allowed for this role": "Tu rol solo permite consultar.",
  "Admin access required": "Necesitas rol de administrador.",
  "ph_min must be lower than ph_max": "El pH mínimo tiene que ser menor que el máximo.",
  "temperature_min must be lower than temperature_max": "La temperatura mínima tiene que ser menor que la máxima.",
};

// Los 422 llegan como una lista con el campo que fallo.
const FIELDS: Record<string, string> = {
  pond_id: "Revisa el ID: usa letras, números, puntos o guiones, sin espacios y hasta 64 caracteres.",
  device_id: "Revisa el ID: usa letras, números, puntos o guiones, sin espacios y hasta 64 caracteres.",
  email: "Revisa el correo: falta el formato nombre@dominio.com.",
  password: "La contraseña necesita entre 8 y 72 caracteres.",
  new_password: "La contraseña necesita entre 8 y 72 caracteres.",
  name: "Escribe un nombre de hasta 120 caracteres.",
};

type ValidationItem = { loc?: (string | number)[] };

export function describeApiError(error: any): string {
  const response = error?.response;
  if (!response) return "No se pudo conectar con el servidor. Revisa tu conexión e inténtalo de nuevo.";

  const { status, headers, data } = response;
  if (status === 429) {
    const minutes = Math.ceil(Number(headers?.["retry-after"] ?? 60) / 60);
    return `Demasiados intentos. Espera ${minutes === 1 ? "1 minuto" : `${minutes} minutos`} y vuelve a intentarlo.`;
  }

  const detail = data?.detail;
  if (Array.isArray(detail)) {
    const field = String((detail[0] as ValidationItem)?.loc?.at(-1) ?? "");
    return FIELDS[field] ?? (field ? `Revisa el campo ${field}.` : "Revisa los datos.");
  }
  if (typeof detail === "string" && MESSAGES[detail]) return MESSAGES[detail];
  if (status === 503) return "No se pudo enviar el correo, así que no se guardó ningún cambio. Inténtalo más tarde.";
  if (status >= 500) {
    const code = data?.request_id ? ` Si vuelve a pasar, este es el código del error: ${data.request_id}` : "";
    return `El servidor tuvo un problema. Inténtalo de nuevo en un momento.${code}`;
  }
  return "No se pudo completar la operación. Inténtalo de nuevo.";
}
