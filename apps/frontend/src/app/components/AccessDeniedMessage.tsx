import { Button, Empty, Panel } from "./kit";

interface AccessDeniedMessageProps {
  message?: string;
  onBack?: () => void;
}

export function AccessDeniedMessage({
  message = "No tienes permisos para realizar esta acción.",
  onBack,
}: AccessDeniedMessageProps) {
  return (
    <Panel flush>
      <Empty
        title="No puedes ver esta página"
        hint={message}
        action={onBack && <Button onClick={onBack}>Volver</Button>}
      />
    </Panel>
  );
}
