const card = document.getElementById("my-ip");

fetch("/my-ip")
  .then((response) => (response.ok ? response.text() : Promise.reject()))
  .then((html) => {
    // the server escapes the provider's data
    card.innerHTML = html;
  })
  .catch(() => {
    card.firstElementChild.textContent = "No se ha podido consultar tu IP pública. Recarga la página para reintentarlo.";
  });
