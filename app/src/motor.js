// Interfaz con el Web Worker: promesas, límite de tiempo y reinicio si Python se cuelga.
import { useEffect, useRef, useState } from "react";

const LIMITE_MS = 25000;   // si una ecuación tarda más, se cancela

export function useMotor() {
  const worker = useRef(null);
  const pendientes = useRef(new Map());
  const siguienteId = useRef(1);
  const [estado, setEstado] = useState({ listo: false, texto: "Iniciando…" });

  function crear() {
    const w = new Worker(new URL("./motor.worker.js", import.meta.url), { type: "module" });
    w.onmessage = ({ data }) => {
      if (data.tipo === "progreso") return setEstado({ listo: false, texto: data.texto });
      if (data.tipo === "listo") return setEstado({ listo: true, texto: "" });
      const p = pendientes.current.get(data.id);
      if (!p) {
        if (data.tipo === "fallo") setEstado({ listo: false, texto: `Error al iniciar: ${data.texto}` });
        return;
      }
      clearTimeout(p.reloj);
      pendientes.current.delete(data.id);
      data.tipo === "fallo" ? p.rechazar(new Error(data.texto)) : p.resolver(data.datos);
    };
    w.postMessage({ tipo: "iniciar" });
    worker.current = w;
  }

  useEffect(() => {
    crear();
    return () => worker.current?.terminate();
  }, []);

  function enviar(mensaje, conLimite) {
    const id = siguienteId.current++;
    return new Promise((resolver, rechazar) => {
      const reloj = conLimite ? setTimeout(() => {
        // Python no se puede interrumpir: se descarta el worker y se carga otro.
        pendientes.current.forEach((p) => p.rechazar(new Error("tiempo")));
        pendientes.current.clear();
        worker.current.terminate();
        setEstado({ listo: false, texto: "Reiniciando el motor…" });
        crear();
      }, LIMITE_MS) : null;
      pendientes.current.set(id, { resolver, rechazar, reloj });
      worker.current.postMessage({ ...mensaje, id });
    });
  }

  return {
    ...estado,
    resolver: (ecuacion, x0, y0, metodo, dy0) => enviar({ tipo: "resolver", ecuacion, x0, y0, metodo, dy0 }, true),
    vista: (texto) => enviar({ tipo: "vista", texto }, false),
  };
}
