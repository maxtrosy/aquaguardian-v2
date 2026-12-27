import { useEffect, useState } from "react";
import { Copy } from "lucide-react";

import { createDevice, getPonds, updateDevice, type Device, type DeviceWithKey, type PondInfo } from "../../services/pondService";
import { api } from "../../services/api";
import { Button, Field, inputClass, Modal, Notice, selectClass } from "./kit";

/** Registrar un sensor nuevo, o cambiar el nombre y el estanque de uno que ya existe. */
export function DeviceForm({
  open,
  device,
  onClose,
  onSaved,
}: {
  open: boolean;
  /** Sin dispositivo, el formulario registra uno nuevo. */
  device: Device | null;
  onClose: () => void;
  onSaved: (saved: DeviceWithKey | null) => void;
}) {
  const [ponds, setPonds] = useState<PondInfo[] | null>(null);
  const [deviceId, setDeviceId] = useState("");
  const [name, setName] = useState("");
  const [pondId, setPondId] = useState("");
  const [saving, setSaving] = useState(false);
  const [err, setErr] = useState("");

  useEffect(() => {
    if (!open) return;
    let alive = true;
    setErr("");
    setDeviceId(device?.device_id ?? "");
    setName(device?.name ?? "");
    setPondId(device?.pond_id ?? "");
    getPonds()
      .then((list) => {
        if (!alive) return;
        setPonds(list);
        setPondId((prev) => prev || list[0]?.pond_id || "");
      })
      .catch((e) => alive && setErr(e.message));
    return () => {
      alive = false;
    };
  }, [open, device]);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!device && !deviceId.trim()) {
      setErr("Escribe un ID para el sensor.");
      return;
    }
    try {
      setSaving(true);
      setErr("");
      if (device) {
        await updateDevice(device.device_id, { name: name.trim() || device.device_id, pond_id: pondId });
        onSaved(null);
      } else {
        onSaved(await createDevice({ device_id: deviceId.trim(), pond_id: pondId, name: name.trim() || undefined }));
      }
    } catch (e: any) {
      setErr(e.message);
    } finally {
      setSaving(false);
    }
  };

  const noPonds = ponds !== null && ponds.length === 0;

  return (
    <Modal open={open} onClose={onClose} title={device ? "Editar sensor" : "Registrar sensor"}>
      <form onSubmit={(event) => void submit(event)} className="space-y-4">
        {err && <Notice tone="error">{err}</Notice>}
        {noPonds && <Notice>Primero crea un estanque: cada sensor mide uno.</Notice>}
        <Field id="device-id" label="ID del sensor" hint={device ? "El ID no se puede cambiar." : "Corto y único, como nodo-01 o el DevEUI del nodo."}>
          <input
            id="device-id"
            value={deviceId}
            onChange={(e) => setDeviceId(e.target.value)}
            disabled={Boolean(device)}
            placeholder="nodo-01"
            autoComplete="off"
            className={inputClass}
          />
        </Field>
        <Field id="device-name" label="Nombre">
          <input
            id="device-name"
            value={name}
            onChange={(e) => setName(e.target.value)}
            placeholder="Nodo de la poza norte"
            autoComplete="off"
            className={inputClass}
          />
        </Field>
        <Field
          id="device-pond"
          label="Estanque"
          hint={device ? "Lo que ya midió se queda en el estanque donde lo midió." : undefined}
        >
          <select id="device-pond" value={pondId} onChange={(e) => setPondId(e.target.value)} className={selectClass}>
            {(ponds ?? []).map((pond) => (
              <option key={pond.pond_id} value={pond.pond_id}>
                {pond.name || pond.pond_id}
              </option>
            ))}
          </select>
        </Field>
        <div className="flex justify-end gap-2 pt-2">
          <Button onClick={onClose}>Cancelar</Button>
          <Button type="submit" variant="primary" busy={saving} disabled={!ponds?.length}>
            {device ? "Guardar cambios" : "Registrar sensor"}
          </Button>
        </div>
      </form>
    </Modal>
  );
}

function CopyField({ id, label, value }: { id: string; label: string; value: string }) {
  const [copied, setCopied] = useState<"yes" | "no" | null>(null);

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(value);
      setCopied("yes");
    } catch {
      // Sin permiso para el portapapeles queda seleccionada para copiarla a mano.
      (document.getElementById(id) as HTMLInputElement | null)?.select();
      setCopied("no");
    }
  };

  return (
    <Field
      id={id}
      label={label}
      hint={<span aria-live="polite">{copied === "yes" ? "Copiada." : copied === "no" && "Quedó seleccionada: cópiala con el teclado."}</span>}
    >
      <div className="flex gap-2">
        <input id={id} readOnly value={value} onFocus={(e) => e.target.select()} className={`${inputClass} font-mono text-sm`} />
        <Button icon={Copy} onClick={() => void copy()}>
          Copiar
        </Button>
      </div>
    </Field>
  );
}

/** La clave recien creada. No se cierra con un toque afuera: despues no se puede volver a ver. */
export function DeviceKeyModal({ created, onClose }: { created: DeviceWithKey | null; onClose: () => void }) {
  return (
    <Modal open={created !== null} onClose={onClose} title="Clave del sensor" keepOpen>
      {created && (
        <div className="space-y-4">
          <p className="max-w-prose">
            Guárdala ahora en el gateway: no se vuelve a mostrar. Solo sirve para enviar lecturas de{" "}
            <strong>{created.device.name}</strong>. Si se pierde, crea otra y esta deja de funcionar.
          </p>
          <CopyField id="device-key" label="Clave" value={created.key} />
          <CopyField id="device-url" label="Dirección para enviar" value={`${api.defaults.baseURL}/edge/readings`} />
          <div className="flex justify-end pt-2">
            <Button variant="primary" onClick={onClose}>
              Ya la guardé
            </Button>
          </div>
        </div>
      )}
    </Modal>
  );
}
