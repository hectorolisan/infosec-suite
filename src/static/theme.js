// loaded in <head> without defer: sets the mode before the first paint
function storedMode() {
  try {
    return localStorage.getItem("theme");
  } catch {
    return null;
  }
}

const root = document.documentElement;
const mode = storedMode() ?? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light");
root.classList.toggle("dark", mode === "dark");

document.addEventListener("DOMContentLoaded", () => {
  const button = document.getElementById("theme");
  const setLabel = () => {
    button.ariaLabel = root.classList.contains("dark") ? "Activar modo claro" : "Activar modo oscuro";
  };
  setLabel();
  button.addEventListener("click", () => {
    const dark = root.classList.toggle("dark");
    setLabel();
    try {
      localStorage.setItem("theme", dark ? "dark" : "light");
    } catch {
      // storage blocked: only the preference is lost
    }
  });
});
