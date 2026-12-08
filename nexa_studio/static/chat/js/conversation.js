(() => {
  const thread = document.getElementById("chat-thread");
  const form = document.getElementById("chat-form");
  const input = document.getElementById("chat-input");
  if (!thread || !form || !input) return;

  let activeModelId = document.querySelector(".chat-model-pill.selected")?.dataset.modelId || "";
  let activeModelName = document.querySelector(".chat-model-pill.selected")?.dataset.modelName || "Assistant";
  const csrf = () => form.querySelector('input[name="csrfmiddlewaretoken"]')?.value || "";

  document.querySelectorAll(".chat-model-pill").forEach(button => {
    button.addEventListener("click", () => {
      document.querySelectorAll(".chat-model-pill").forEach(item => item.classList.remove("selected"));
      button.classList.add("selected");
      activeModelId = button.dataset.modelId;
      activeModelName = button.dataset.modelName;
      const badge = document.querySelector(".model-badge");
      if (badge) badge.textContent = activeModelName;
    });
  });

  const escapeHtml = (value) => value.replace(/[&<>"']/g, ch => ({
    "&":"&amp;", "<":"&lt;", ">":"&gt;", '"':"&quot;", "'":"&#39;"
  }[ch]));
  const addMessage = (role, text, label) => {
    const article = document.createElement("article");
    article.className = `chat-message ${role === "user" ? "from-user" : "from-assistant"}`;
    const name = document.createElement("div");
    name.className = "message-label";
    name.textContent = label;
    const bubble = document.createElement("div");
    bubble.className = "message-bubble";
    bubble.innerHTML = escapeHtml(text).replace(/\n/g, "<br>");
    article.append(name, bubble);
    thread.appendChild(article);
    thread.scrollTop = thread.scrollHeight;
    return article;
  };

  input.addEventListener("input", () => {
    input.style.height = "auto";
    input.style.height = Math.min(input.scrollHeight, 180) + "px";
  });
  input.addEventListener("keydown", event => {
    if (event.key === "Enter" && !event.shiftKey) {
      event.preventDefault();
      form.requestSubmit();
    }
  });

  form.addEventListener("submit", async event => {
    event.preventDefault();
    const message = input.value.trim();
    if (!message) return;
    input.value = "";
    input.style.height = "auto";
    const empty = thread.querySelector(".thread-empty");
    if (empty) empty.remove();
    addMessage("user", message, document.documentElement.dir === "rtl" ? "شما" : "You");
    const waiting = addMessage("assistant", "…", activeModelName);
    waiting.querySelector(".message-bubble").classList.add("typing-bubble");
    const sendButton = form.querySelector(".send-button");
    sendButton.disabled = true;
    try {
      const response = await fetch(thread.dataset.sendUrl, {
        method: "POST",
        headers: {"Content-Type": "application/json", "X-CSRFToken": csrf()},
        body: JSON.stringify({message, model_id: activeModelId})
      });
      const data = await response.json();
      if (!response.ok) throw new Error(data.error || "The request failed.");
      waiting.querySelector(".message-bubble").textContent = data.reply;
      waiting.querySelector(".message-bubble").classList.remove("typing-bubble");
      const title = document.getElementById("active-title");
      if (title && data.title) title.textContent = data.title;
      document.title = `${data.title || "Conversation"} — Nexa`;
      const sideTitle = document.querySelector(`.conversation-item a[href="${location.pathname}"] .conversation-title`);
      if (sideTitle && data.title) sideTitle.textContent = data.title;
    } catch (error) {
      waiting.remove();
      addMessage("assistant", error.message, document.documentElement.dir === "rtl" ? "خطا" : "Notice");
    } finally {
      sendButton.disabled = false;
      input.focus();
    }
  });
  thread.scrollTop = thread.scrollHeight;
})();