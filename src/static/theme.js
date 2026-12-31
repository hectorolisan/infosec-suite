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
  document.getElementById("theme").addEventListener("click", () => {
    const dark = root.classList.toggle("dark");
    try {
      localStorage.setItem("theme", dark ? "dark" : "light");
    } catch {
      // storage blocked: only the preference is lost
    }
  });
});
