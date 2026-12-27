// Los sensores reportan cada varios minutos: preguntar mas seguido no trae nada nuevo.
const REFRESH_MS = 15_000;

/**
 * Repite `refresh` mientras la pestaña esta a la vista, y una vez mas al volver a ella.
 * En segundo plano no pregunta nada, asi la base de datos puede descansar.
 * Devuelve la funcion que lo detiene.
 */
export function refreshWhileVisible(refresh: () => void): () => void {
  const run = () => {
    if (!document.hidden) refresh();
  };
  const id = window.setInterval(run, REFRESH_MS);
  document.addEventListener("visibilitychange", run);
  return () => {
    window.clearInterval(id);
    document.removeEventListener("visibilitychange", run);
  };
}
