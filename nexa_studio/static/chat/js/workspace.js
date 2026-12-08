(() => {
  const sidebar = document.getElementById("sidebar");
  document.getElementById("sidebar-open")?.addEventListener("click", () => sidebar?.classList.add("open"));
  document.getElementById("sidebar-close")?.addEventListener("click", () => sidebar?.classList.remove("open"));
  document.addEventListener("click", (event) => {
    if (!sidebar || !sidebar.classList.contains("open")) return;
    if (window.innerWidth <= 760 && !sidebar.contains(event.target) && !event.target.closest("#sidebar-open")) sidebar.classList.remove("open");
  });
})();