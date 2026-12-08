(() => {
  const root = document.documentElement;
  const themeButton = document.getElementById("theme-toggle");
  const stored = localStorage.getItem("nexa-theme");
  if (stored) root.dataset.theme = stored;
  if (themeButton) {
    themeButton.addEventListener("click", () => {
      root.dataset.theme = root.dataset.theme === "dark" ? "light" : "dark";
      localStorage.setItem("nexa-theme", root.dataset.theme);
    });
  }

  const toast = (message) => {
    const el = document.getElementById("toast");
    if (!el) return;
    el.textContent = message;
    el.classList.add("show");
    clearTimeout(window.__nexaToastTimer);
    window.__nexaToastTimer = setTimeout(() => el.classList.remove("show"), 2800);
  };
  window.nexaToast = toast;

  const csrf = () => document.querySelector('input[name="csrfmiddlewaretoken"]')?.value
    || document.querySelector('meta[name="csrf-token"]')?.content || "";

  document.addEventListener("click", async (event) => {
    const rename = event.target.closest(".rename-chat");
    if (rename) {
      event.preventDefault();
      event.stopPropagation();
      const current = rename.dataset.title || "";
      const title = prompt(root.dir === "rtl" ? "نام جدید گفت‌وگو:" : "New conversation name:", current);
      if (title === null) return;
      if (!title.trim()) { toast(root.dir === "rtl" ? "نام نمی‌تواند خالی باشد." : "A name cannot be empty."); return; }
      try {
        const response = await fetch(`/chat/${rename.dataset.id}/rename/`, {
          method: "POST",
          headers: {"Content-Type": "application/json", "X-CSRFToken": csrf()},
          body: JSON.stringify({title: title.trim()})
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Rename failed.");
        location.reload();
      } catch (error) { toast(error.message); }
    }
    const del = event.target.closest(".delete-chat");
    if (del) {
      event.preventDefault();
      event.stopPropagation();
      const ok = confirm(root.dir === "rtl" ? "این گفت‌وگو و همه پیام‌های آن حذف شود؟" : "Delete this conversation and all its messages?");
      if (!ok) return;
      try {
        const response = await fetch(`/chat/${del.dataset.id}/delete/`, {
          method: "POST",
          headers: {"X-CSRFToken": csrf()}
        });
        const data = await response.json();
        if (!response.ok) throw new Error(data.error || "Delete failed.");
        location.href = data.redirect || "/";
      } catch (error) { toast(error.message); }
    }
  });
})();