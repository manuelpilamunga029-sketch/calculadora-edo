// Botón "Desde una foto": la IA lee la ecuación de una imagen y la escribe en el campo.
import { useRef, useState } from "react";
import { URL_IA } from "./config.js";

const LADO_MAXIMO = 1280;   // píxeles: suficiente para leer, liviano para enviar

// Reduce la foto y la convierte a JPEG en base64 (sin el prefijo "data:...").
async function prepararImagen(archivo) {
  const bitmap = await createImageBitmap(archivo);
  const escala = Math.min(1, LADO_MAXIMO / Math.max(bitmap.width, bitmap.height));
  const lienzo = document.createElement("canvas");
  lienzo.width = Math.round(bitmap.width * escala);
  lienzo.height = Math.round(bitmap.height * escala);
  const ctx = lienzo.getContext("2d");
  ctx.fillStyle = "#fff";                       // fondo blanco para PNG con transparencia
  ctx.fillRect(0, 0, lienzo.width, lienzo.height);
  ctx.drawImage(bitmap, 0, 0, lienzo.width, lienzo.height);
  const dataUrl = lienzo.toDataURL("image/jpeg", 0.85);
  return dataUrl.slice(dataUrl.indexOf(",") + 1);
}

export default function FotoEcuacion({ alLeer, deshabilitado }) {
  const entrada = useRef(null);
  const [estado, setEstado] = useState({ leyendo: false, aviso: "", error: "" });

  if (!URL_IA) return null;

  async function alElegir(e) {
    const archivo = e.target.files?.[0];
    e.target.value = "";                         // permite elegir la misma foto otra vez
    if (!archivo) return;
    if (!archivo.type.startsWith("image/")) {
      setEstado({ leyendo: false, aviso: "", error: "Elige una imagen (JPG o PNG)." });
      return;
    }
    if (!navigator.onLine) {
      setEstado({ leyendo: false, aviso: "", error: "Leer fotos necesita internet." });
      return;
    }
    setEstado({ leyendo: true, aviso: "", error: "" });
    try {
      const imagen = await prepararImagen(archivo);
      const r = await fetch(`${URL_IA.replace(/\/$/, "")}/leer-foto`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ tipo: "image/jpeg", imagen }),
        signal: AbortSignal.timeout(45000),
      });
      const datos = await r.json().catch(() => ({}));
      if (!r.ok) throw new Error(datos.error || "No pude leer la foto.");
      if (!datos.encontrada) {
        setEstado({ leyendo: false, aviso: "", error: datos.nota || "No encontré una ecuación en la foto." });
        return;
      }
      alLeer(datos.ecuacion, datos.condicion);
      setEstado({
        leyendo: false, error: "",
        aviso: "Revisa que la ecuación esté bien escrita antes de resolver." + (datos.nota ? ` ${datos.nota}` : ""),
      });
    } catch (err) {
      setEstado({
        leyendo: false, aviso: "",
        error: err.name === "TimeoutError" ? "La lectura tardó demasiado. Intenta otra vez."
             : err.message === "Failed to fetch" ? "No pude conectar. Revisa tu conexión."
             : err.message,
      });
    }
  }

  return (
    <div className="foto">
      <input ref={entrada} type="file" accept="image/*" onChange={alElegir} hidden />
      <button type="button" className="boton-foto" disabled={deshabilitado || estado.leyendo}
        onClick={() => entrada.current?.click()}>
        {estado.leyendo ? "Leyendo la foto…" : "📷 Desde una foto"}
      </button>
      {estado.aviso && <p className="aviso-foto">{estado.aviso}</p>}
      {estado.error && <p className="error-foto">{estado.error}</p>}
    </div>
  );
}
