(function () {
  const script = document.currentScript;
  const CLIENT_ID = script.getAttribute("data-id");
  const COLOR = script.getAttribute("data-color") || "#6366f1";
  const API_BASE = script.getAttribute("data-api") || script.src.replace(/\/[^/]*$/, "").replace("/static", "");
  const POSITION = script.getAttribute("data-position") || "right";

  if (!CLIENT_ID) return;

  const VISITOR_ID_KEY = `agentdesk_vid_${CLIENT_ID}`;

  function getVisitorId() {
    let vid = localStorage.getItem(VISITOR_ID_KEY);
    if (!vid) {
      vid = "v_" + Math.random().toString(36).slice(2, 10);
      localStorage.setItem(VISITOR_ID_KEY, vid);
    }
    return vid;
  }

  const host = document.createElement("div");
  document.body.appendChild(host);
  const shadow = host.attachShadow({ mode: "closed" });

  const style = document.createElement("style");
  style.textContent = `
    *{margin:0;padding:0;box-sizing:border-box}
    :host{all:initial;font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;font-size:14px;line-height:1.5;color:#1f2937}

    .ad-bubble{
      position:fixed;bottom:20px;${POSITION}:20px;z-index:2147483647;
      width:60px;height:60px;border-radius:50%;background:${COLOR};
      cursor:pointer;display:flex;align-items:center;justify-content:center;
      box-shadow:0 4px 16px rgba(0,0,0,.2);transition:transform .2s,box-shadow .2s;
    }
    .ad-bubble:hover{transform:scale(1.08);box-shadow:0 6px 20px rgba(0,0,0,.25)}
    .ad-bubble svg{width:28px;height:28px;fill:#fff}
    .ad-bubble.ad-hidden{display:none}

    .ad-panel{
      position:fixed;bottom:90px;${POSITION}:20px;z-index:2147483647;
      width:370px;max-height:540px;border-radius:16px;overflow:hidden;
      background:#fff;box-shadow:0 8px 32px rgba(0,0,0,.15);
      display:flex;flex-direction:column;opacity:0;transform:translateY(16px) scale(.96);
      transition:opacity .25s,transform .25s;pointer-events:none;
    }
    .ad-panel.ad-open{opacity:1;transform:translateY(0) scale(1);pointer-events:auto}

    @media(max-width:500px){
      .ad-panel{width:100%;height:100%;max-height:100%;bottom:0;${POSITION}:0;border-radius:0}
      .ad-bubble{bottom:16px;${POSITION}:16px}
    }

    .ad-header{
      background:${COLOR};color:#fff;padding:16px 20px;display:flex;align-items:center;justify-content:space-between;
    }
    .ad-header-info h3{font-size:15px;font-weight:600}
    .ad-header-info p{font-size:12px;opacity:.85}
    .ad-close{background:none;border:none;color:#fff;cursor:pointer;padding:4px;opacity:.8;transition:opacity .15s}
    .ad-close:hover{opacity:1}
    .ad-close svg{width:20px;height:20px;fill:#fff}

    .ad-messages{
      flex:1;overflow-y:auto;padding:16px;display:flex;flex-direction:column;gap:8px;
      min-height:200px;max-height:360px;
    }
    @media(max-width:500px){.ad-messages{max-height:none}}

    .ad-msg{max-width:85%;padding:10px 14px;border-radius:14px;font-size:14px;line-height:1.45;word-wrap:break-word}
    .ad-msg.ad-assistant{background:#f3f4f6;color:#1f2937;align-self:flex-start;border-bottom-left-radius:4px}
    .ad-msg.ad-user{background:${COLOR};color:#fff;align-self:flex-end;border-bottom-right-radius:4px}

    .ad-typing{align-self:flex-start;background:#f3f4f6;padding:10px 18px;border-radius:14px;border-bottom-left-radius:4px;display:none;gap:4px;align-items:center}
    .ad-typing.ad-visible{display:flex}
    .ad-dot{width:7px;height:7px;border-radius:50%;background:#9ca3af;animation:ad-bounce .6s infinite alternate}
    .ad-dot:nth-child(2){animation-delay:.15s}
    .ad-dot:nth-child(3){animation-delay:.3s}
    @keyframes ad-bounce{to{opacity:.3;transform:translateY(-3px)}}

    .ad-quick-replies{display:flex;flex-wrap:wrap;gap:6px;padding:0 16px 10px}
    .ad-qr{
      background:#fff;border:1px solid ${COLOR};color:${COLOR};padding:6px 14px;
      border-radius:20px;font-size:13px;cursor:pointer;transition:background .15s,color .15s;
    }
    .ad-qr:hover{background:${COLOR};color:#fff}

    .ad-input-area{display:flex;border-top:1px solid #e5e7eb;padding:12px 16px;gap:8px;align-items:center}
    .ad-input{
      flex:1;border:1px solid #d1d5db;border-radius:10px;padding:10px 14px;font-size:14px;
      font-family:inherit;outline:none;resize:none;max-height:80px;line-height:1.4;
    }
    .ad-input:focus{border-color:${COLOR}}
    .ad-send{
      width:38px;height:38px;border-radius:50%;background:${COLOR};border:none;
      cursor:pointer;display:flex;align-items:center;justify-content:center;
      transition:opacity .15s;flex-shrink:0;
    }
    .ad-send:disabled{opacity:.4;cursor:not-allowed}
    .ad-send svg{width:18px;height:18px;fill:#fff}

    .ad-footer{text-align:center;padding:6px;font-size:11px;color:#9ca3af}
    .ad-footer a{color:#9ca3af;text-decoration:none}
    .ad-footer a:hover{color:#6b7280}
  `;
  shadow.appendChild(style);

  const container = document.createElement("div");
  container.innerHTML = `
    <div class="ad-bubble" role="button" aria-label="Open chat" tabindex="0">
      <svg viewBox="0 0 24 24"><path d="M20 2H4c-1.1 0-2 .9-2 2v18l4-4h14c1.1 0 2-.9 2-2V4c0-1.1-.9-2-2-2zm0 14H5.2L4 17.2V4h16v12z"/></svg>
    </div>
    <div class="ad-panel" role="dialog" aria-label="Chat">
      <div class="ad-header">
        <div class="ad-header-info">
          <h3 class="ad-bname"></h3>
          <p>Usually replies instantly</p>
        </div>
        <button class="ad-close" aria-label="Close chat">
          <svg viewBox="0 0 24 24"><path d="M19 6.41L17.59 5 12 10.59 6.41 5 5 6.41 10.59 12 5 17.59 6.41 19 12 13.41 17.59 19 19 17.59 13.41 12z"/></svg>
        </button>
      </div>
      <div class="ad-messages" aria-live="polite"></div>
      <div class="ad-quick-replies"></div>
      <div class="ad-input-area">
        <textarea class="ad-input" placeholder="Type a message..." rows="1" aria-label="Type a message"></textarea>
        <button class="ad-send" aria-label="Send message" disabled>
          <svg viewBox="0 0 24 24"><path d="M2.01 21L23 12 2.01 3 2 10l15 2-15 2z"/></svg>
        </button>
      </div>
      <div class="ad-footer"></div>
    </div>
  `;
  shadow.appendChild(container);

  const bubble = shadow.querySelector(".ad-bubble");
  const panel = shadow.querySelector(".ad-panel");
  const closeBtn = shadow.querySelector(".ad-close");
  const messagesEl = shadow.querySelector(".ad-messages");
  const qrContainer = shadow.querySelector(".ad-quick-replies");
  const input = shadow.querySelector(".ad-input");
  const sendBtn = shadow.querySelector(".ad-send");
  const footer = shadow.querySelector(".ad-footer");
  const bnameEl = shadow.querySelector(".ad-bname");

  let threadId = null;
  let sending = false;
  let config = null;

  function addTyping() {
    let el = shadow.querySelector(".ad-typing");
    if (!el) {
      el = document.createElement("div");
      el.className = "ad-typing";
      el.innerHTML = '<div class="ad-dot"></div><div class="ad-dot"></div><div class="ad-dot"></div>';
      messagesEl.appendChild(el);
    }
    el.classList.add("ad-visible");
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function removeTyping() {
    const el = shadow.querySelector(".ad-typing");
    if (el) el.classList.remove("ad-visible");
  }

  function addMessage(role, text) {
    const el = document.createElement("div");
    el.className = `ad-msg ad-${role}`;
    el.textContent = text;
    const typing = shadow.querySelector(".ad-typing");
    if (typing) messagesEl.insertBefore(el, typing);
    else messagesEl.appendChild(el);
    messagesEl.scrollTop = messagesEl.scrollHeight;
  }

  function showQuickReplies(replies) {
    qrContainer.innerHTML = "";
    if (!replies || !replies.length) return;
    replies.forEach(function (text) {
      const btn = document.createElement("button");
      btn.className = "ad-qr";
      btn.textContent = text;
      btn.addEventListener("click", function () {
        qrContainer.innerHTML = "";
        input.value = text;
        send();
      });
      qrContainer.appendChild(btn);
    });
  }

  async function send() {
    const msg = input.value.trim();
    if (!msg || sending) return;
    sending = true;
    sendBtn.disabled = true;
    input.value = "";
    input.style.height = "auto";
    qrContainer.innerHTML = "";

    addMessage("user", msg);
    addTyping();

    try {
      const body = { message: msg, visitor_id: getVisitorId() };
      if (threadId) body.thread_id = threadId;

      const resp = await fetch(`${API_BASE}/api/widget/${CLIENT_ID}/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify(body),
      });
      const data = await resp.json();
      removeTyping();
      addMessage("assistant", data.response);
      threadId = data.thread_id;
    } catch (e) {
      removeTyping();
      addMessage("assistant", "Sorry, something went wrong. Please try again.");
    }

    sending = false;
    sendBtn.disabled = false;
    input.focus();
  }

  input.addEventListener("input", function () {
    sendBtn.disabled = !input.value.trim();
    this.style.height = "auto";
    this.style.height = Math.min(this.scrollHeight, 80) + "px";
  });
  input.addEventListener("keydown", function (e) {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      send();
    }
  });
  sendBtn.addEventListener("click", send);

  let opened = false;

  function openPanel() {
    panel.classList.add("ad-open");
    bubble.classList.add("ad-hidden");
    input.focus();
    if (!opened && config) {
      opened = true;
      if (config.greeting) addMessage("assistant", config.greeting);
      showQuickReplies(config.quick_replies);
    }
  }

  function closePanel() {
    panel.classList.remove("ad-open");
    bubble.classList.remove("ad-hidden");
  }

  bubble.addEventListener("click", openPanel);
  bubble.addEventListener("keydown", function (e) { if (e.key === "Enter" || e.key === " ") openPanel(); });
  closeBtn.addEventListener("click", closePanel);

  fetch(`${API_BASE}/api/widget/${CLIENT_ID}/config`)
    .then(function (r) { return r.json(); })
    .then(function (data) {
      config = data;
      bnameEl.textContent = data.business_name || "Chat";
      if (data.powered_by) footer.innerHTML = '<a href="https://agentdesk.io" target="_blank" rel="noopener">Powered by AgentDesk</a>';
    })
    .catch(function () {
      config = { greeting: "Hi! How can I help?", quick_replies: [] };
      bnameEl.textContent = "Chat";
    });
})();
