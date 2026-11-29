// Modal de detalle de un regalo: imagen a la izquierda, detalles a la derecha.
// Lo instalan las páginas que muestran tarjetas de regalos; el clic en una
// tarjeta abre el modal, y la imagen del modal dispara el visor ampliado.

const LIMITE_NOTAS_CARD = 90; // caracteres visibles en la tarjeta
const LIMITE_NOMBRE_CARD = 40;
const LIMITE_TOTAL = 2000; // techo general del texto completo en el modal

const recortar = (texto, max) =>
  texto.length > max ? texto.slice(0, max - 1) + "…" : texto;

const PLACEHOLDER =
  "data:image/svg+xml," +
  encodeURIComponent(
    `<svg xmlns="http://www.w3.org/2000/svg" width="400" height="400"><rect width="400" height="400" fill="#f3e9d8"/><text x="200" y="235" font-size="120" text-anchor="middle">🎁</text></svg>`
  );

export function instalarModalRegalo() {
  if (document.getElementById("modal-regalo")) return;

  const modal = document.createElement("div");
  modal.id = "modal-regalo";
  modal.className = "modal-regalo oculto";
  modal.innerHTML = `
    <div class="modal-tarjeta">
      <button type="button" class="modal-cerrar" aria-label="Cerrar">✕</button>
      <div class="modal-cuerpo">
        <img class="modal-imagen" alt="Imagen del regalo" />
        <div class="modal-detalles">
          <h3 class="modal-nombre"></h3>
          <p class="modal-precio"></p>
          <p class="modal-notas"></p>
          <a class="modal-enlace" target="_blank" rel="noopener noreferrer">Ver en tienda ↗</a>
        </div>
      </div>
    </div>
  `;
  document.body.appendChild(modal);

  const cerrar = () => modal.classList.add("oculto");
  modal.addEventListener("click", (e) => {
    if (e.target === modal) cerrar(); // clic fuera de la tarjeta
  });
  modal.querySelector(".modal-cerrar").addEventListener("click", cerrar);
  document.addEventListener("keydown", (e) => {
    if (e.key === "Escape") cerrar();
  });

  // La imagen del modal es clicable: abre el visor ampliado de la página
  modal.querySelector(".modal-imagen").addEventListener("click", () => {
    const src = modal.querySelector(".modal-imagen").getAttribute("src");
    document.dispatchEvent(new CustomEvent("ampliar-imagen", { detail: src }));
  });
}

export function abrirModalRegalo(item) {
  instalarModalRegalo();
  const modal = document.getElementById("modal-regalo");

  modal.querySelector(".modal-imagen").src = item.image_url || PLACEHOLDER;

  const notas = recortar(item.notes || "Sin detalles adicionales.", LIMITE_TOTAL);
  modal.querySelector(".modal-nombre").textContent = item.name;
  modal.querySelector(".modal-precio").textContent = item.price_hint
    ? `Precio de referencia: ${item.price_hint}`
    : "";
  modal.querySelector(".modal-notas").textContent = notas;

  const enlace = modal.querySelector(".modal-enlace");
  if (item.amazon_url) {
    enlace.href = item.amazon_url;
    enlace.style.display = "inline-block";
  } else {
    enlace.style.display = "none";
  }

  modal.classList.remove("oculto");
}

/* Textos recortados para las tarjetas (el completo vive en el modal) */
export const textoTarjeta = {
  nombre: (t) => recortar(t, LIMITE_NOMBRE_CARD),
  notas: (t) => recortar(t, LIMITE_NOTAS_CARD),
};
