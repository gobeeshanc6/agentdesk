const API = window.AGENTDESK_API || "http://localhost:8000";

const $ = (s) => document.querySelector(s);
const $$ = (s) => document.querySelectorAll(s);

let previewId = null;
let previewThread = [];
let sampleQuestions = [];

// ---- Restore cached preview ----
(async function restoreCachedPreview() {
  try {
    const cached = JSON.parse(localStorage.getItem("agentdesk_preview") || "null");
    if (!cached || !cached.id) return;
    const resp = await fetch(`${API}/api/preview/${cached.id}`);
    if (!resp.ok) { localStorage.removeItem("agentdesk_preview"); return; }
    const data = await resp.json();
    previewId = cached.id;
    sampleQuestions = [];
    openOnboarding();
    showPreview(data);
  } catch { localStorage.removeItem("agentdesk_preview"); }
})();

// ---- Hero typing animation ----
(function typeHero() {
  const el = document.getElementById("heroTitle");
  if (!el) return;
  const text = "Never miss a customer question again";
  let i = 0;
  const cursor = document.createElement("span");
  cursor.className = "cursor";
  el.appendChild(cursor);
  function tick() {
    if (i < text.length) {
      el.insertBefore(document.createTextNode(text[i]), cursor);
      i++;
      setTimeout(tick, 40 + Math.random() * 30);
    } else {
      setTimeout(() => cursor.remove(), 2000);
    }
  }
  setTimeout(tick, 400);
})();

// ---- Scroll animations ----
const observer = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (entry.isIntersecting) {
        const delay = parseInt(entry.target.dataset.delay || "0");
        setTimeout(() => entry.target.classList.add("visible"), delay);
        observer.unobserve(entry.target);
      }
    });
  },
  { threshold: 0.15 }
);
$$(".anim-on-scroll").forEach((el) => observer.observe(el));

// ---- Counter animation ----
const counterObserver = new IntersectionObserver(
  (entries) => {
    entries.forEach((entry) => {
      if (!entry.isIntersecting) return;
      const el = entry.target.querySelector(".stat-num");
      if (!el || el.dataset.counted) return;
      el.dataset.counted = "1";
      const target = parseInt(el.dataset.target);
      const suffix = el.dataset.suffix || "";
      const duration = 1200;
      const start = performance.now();
      function step(now) {
        const progress = Math.min((now - start) / duration, 1);
        const eased = 1 - Math.pow(1 - progress, 3);
        el.textContent = Math.round(target * eased) + suffix;
        if (progress < 1) requestAnimationFrame(step);
      }
      requestAnimationFrame(step);
    });
  },
  { threshold: 0.5 }
);
$$(".stat-card").forEach((el) => counterObserver.observe(el));

// ---- Navbar hide on scroll ----
let lastScroll = 0;
window.addEventListener("scroll", () => {
  const nav = document.getElementById("nav");
  const y = window.scrollY;
  if (y > 80 && y > lastScroll) nav.classList.add("nav-hidden");
  else nav.classList.remove("nav-hidden");
  lastScroll = y;
});

// ---- Example tabs ----
$$(".tab").forEach((tab) => {
  tab.addEventListener("click", () => {
    $$(".tab").forEach((t) => t.classList.remove("active"));
    tab.classList.add("active");
    $$(".example-panel").forEach((p) => p.classList.remove("active"));
    const panel = document.querySelector(
      `.example-panel[data-panel="${tab.dataset.tab}"]`
    );
    if (panel) panel.classList.add("active");
  });
});

// ---- Forms ----
$("#heroForm").addEventListener("submit", (e) => {
  e.preventDefault();
  startOnboarding($("#heroUrl").value.trim());
});
$("#footerForm").addEventListener("submit", (e) => {
  e.preventDefault();
  startOnboarding($("#footerUrl").value.trim());
});
$("#onboardingClose").addEventListener("click", closeOnboarding);

// ---- Onboarding flow ----

function openOnboarding() {
  $("#onboarding").style.display = "flex";
  document.body.style.overflow = "hidden";
}

function closeOnboarding() {
  $("#onboarding").style.display = "none";
  document.body.style.overflow = "";
}

function showStep(stepId) {
  $$(".onboarding-step").forEach((el) => (el.style.display = "none"));
  $(stepId).style.display = "";
}

async function startOnboarding(url) {
  if (!url) return;
  openOnboarding();
  showStep("#stepScrape");

  const titles = [
    "Connecting to your website...",
    "Reading your pages...",
    "Extracting services & prices...",
    "Learning your hours...",
    "Building your AI assistant...",
  ];
  const barStops = [8, 25, 50, 72, 90];

  $("#scrapeUrl").textContent = url;
  const bar = $("#scrapeBarFill");
  const steps = $$("#scrapeSteps .scrape-step");
  const titleEl = $("#scrapeTitle");

  bar.style.width = "0%";
  steps.forEach((s) => s.classList.remove("active", "done"));

  let stepIdx = 0;
  function advanceStep() {
    if (stepIdx > 0) {
      steps[stepIdx - 1].classList.remove("active");
      steps[stepIdx - 1].classList.add("done");
      const icon = steps[stepIdx - 1].querySelector(".scrape-step-icon");
      icon.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M20 6L9 17l-5-5"/></svg>';
    }
    if (stepIdx < steps.length) {
      steps[stepIdx].classList.add("active");
      titleEl.textContent = titles[stepIdx];
      bar.style.width = barStops[stepIdx] + "%";
    }
    stepIdx++;
  }

  advanceStep();
  const timer = setInterval(() => {
    if (stepIdx < steps.length) advanceStep();
  }, 2800);

  try {
    const resp = await fetch(`${API}/api/scrape`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ url }),
    });

    clearInterval(timer);

    steps.forEach((s, i) => {
      s.classList.remove("active");
      s.classList.add("done");
      const icon = s.querySelector(".scrape-step-icon");
      icon.innerHTML = '<svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5"><path d="M20 6L9 17l-5-5"/></svg>';
    });
    bar.style.width = "100%";
    titleEl.textContent = "All done!";
    $("#scrapeIcon").style.animation = "none";

    if (!resp.ok) {
      const err = await resp.json().catch(() => ({}));
      alert(err.detail || "Could not scrape this website. Please try again.");
      closeOnboarding();
      return;
    }

    const data = await resp.json();
    previewId = data.preview_id;
    sampleQuestions = data.sample_questions || [];
    localStorage.setItem("agentdesk_preview", JSON.stringify({ id: previewId }));

    await new Promise((r) => setTimeout(r, 600));
    showPreview(data);
  } catch (e) {
    clearInterval(timer);
    alert("Something went wrong. Please try again.");
    closeOnboarding();
  }
}

let previewColour = "#1c1917";

function showPreview(data) {
  showStep("#stepPreview");
  $("#previewName").textContent = data.business_name;
  $("#previewChatName").textContent = data.business_name;

  const greeting = `Hi! I'm the ${data.business_name} assistant. Ask me anything about the business.`;
  $("#filterGreeting").value = greeting;

  updateChatHeaderColour(previewColour);

  previewThread = [];
  $("#previewMessages").innerHTML = "";
  addPreviewMsg("assistant", greeting);

  const qr = $("#previewQR");
  qr.innerHTML = "";
  sampleQuestions.slice(0, 4).forEach((q) => {
    const btn = document.createElement("button");
    btn.textContent = q;
    btn.addEventListener("click", () => {
      qr.innerHTML = "";
      sendPreviewChat(q);
    });
    qr.appendChild(btn);
  });
}

function hexToRgb(hex) {
  const r = parseInt(hex.slice(1, 3), 16);
  const g = parseInt(hex.slice(3, 5), 16);
  const b = parseInt(hex.slice(5, 7), 16);
  return { r, g, b };
}

function updateChatHeaderColour(colour) {
  const header = $("#previewChatHeader");
  if (header) header.style.background = colour;
  $$(".preview-msg.user").forEach((el) => (el.style.background = colour));
  const { r, g, b } = hexToRgb(colour);
  const msgs = $("#previewMessages");
  if (msgs) msgs.style.background = `rgba(${r}, ${g}, ${b}, 0.04)`;
  const chat = $(".preview-chat");
  if (chat) chat.style.borderColor = `rgba(${r}, ${g}, ${b}, 0.2)`;
}

// Filter pill toggle
$$(".filter-pills").forEach((group) => {
  group.querySelectorAll(".pill").forEach((pill) => {
    pill.addEventListener("click", () => {
      group.querySelectorAll(".pill").forEach((p) => p.classList.remove("active"));
      pill.classList.add("active");
    });
  });
});

// Colour dot toggle
$$("#colourOptions .colour-dot").forEach((dot) => {
  dot.addEventListener("click", () => {
    $$("#colourOptions .colour-dot").forEach((d) => d.classList.remove("active"));
    dot.classList.add("active");
    previewColour = dot.dataset.colour;
    updateChatHeaderColour(previewColour);
  });
});

// Apply filters
$("#applyFilters").addEventListener("click", async () => {
  if (!previewId) return;

  const tone = document.querySelector('.filter-pills[data-filter="tone"] .pill.active')?.dataset.value || "friendly";
  const length = document.querySelector('.filter-pills[data-filter="length"] .pill.active')?.dataset.value || "concise";
  const escalation = document.querySelector('.filter-pills[data-filter="escalation"] .pill.active')?.dataset.value || "medium";
  const greeting = $("#filterGreeting").value.trim();

  const btn = $("#applyFilters");
  btn.textContent = "Applying...";
  btn.disabled = true;

  try {
    await fetch(`${API}/api/preview/${previewId}/update`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ tone, response_length: length, escalation_sensitivity: escalation, greeting, widget_colour: previewColour }),
    });

    previewThread = [];
    $("#previewMessages").innerHTML = "";
    addPreviewMsg("assistant", greeting || `Hi! How can I help you today?`);

    btn.textContent = "Applied!";
    setTimeout(() => { btn.textContent = "Apply changes"; btn.disabled = false; }, 1500);
  } catch (e) {
    btn.textContent = "Apply changes";
    btn.disabled = false;
  }
});

function addPreviewMsg(role, text) {
  const el = document.createElement("div");
  el.className = `preview-msg ${role}`;
  el.textContent = text;
  if (role === "user") el.style.background = previewColour;
  $("#previewMessages").appendChild(el);
  $("#previewMessages").scrollTop = $("#previewMessages").scrollHeight;
}

async function sendPreviewChat(msg) {
  if (!msg || !previewId) return;
  addPreviewMsg("user", msg);
  previewThread.push({ role: "user", content: msg });
  $("#previewInput").value = "";

  const dots = document.createElement("div");
  dots.className = "preview-msg assistant";
  dots.textContent = "...";
  dots.id = "previewTyping";
  $("#previewMessages").appendChild(dots);
  $("#previewMessages").scrollTop = $("#previewMessages").scrollHeight;

  try {
    const resp = await fetch(`${API}/api/preview/${previewId}/chat`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ message: msg, thread: previewThread }),
    });
    const data = await resp.json();
    const typing = document.getElementById("previewTyping");
    if (typing) typing.remove();
    addPreviewMsg("assistant", data.response);
    previewThread.push({ role: "assistant", content: data.response });
  } catch (e) {
    const typing = document.getElementById("previewTyping");
    if (typing) typing.remove();
    addPreviewMsg("assistant", "Sorry, something went wrong. Try again.");
  }
}

$("#previewSend").addEventListener("click", () =>
  sendPreviewChat($("#previewInput").value.trim())
);
$("#previewInput").addEventListener("keydown", (e) => {
  if (e.key === "Enter") sendPreviewChat(e.target.value.trim());
});


// ---- Activate ----
$("#activateBtn").addEventListener("click", () => showStep("#stepBooking"));

// ---- Booking ----
$("#bookCallBtn").addEventListener("click", async () => {
  const name = $("#bookingName").value.trim();
  const email = $("#bookingEmail").value.trim();
  if (!name || !email) return;

  $("#bookCallBtn").disabled = true;
  $("#bookCallBtn").textContent = "Booking...";

  try {
    const phone = $("#bookingPhone").value.trim();
    const resp = await fetch(`${API}/api/leads/book-call`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, email, phone, preview_id: previewId }),
    });
    if (!resp.ok) throw new Error("Booking failed");
    localStorage.removeItem("agentdesk_preview");
    showStep("#stepBooked");
  } catch (e) {
    alert("Something went wrong. Please try again.");
    $("#bookCallBtn").disabled = false;
    $("#bookCallBtn").textContent = "Book my free call";
  }
});

// ---- Demo widget (in hero) ----
const DEMO_BUSINESSES = [
  {
    name: "Glow Salon",
    script: [
      { role: "assistant", text: "Hi! I'm the Glow Salon assistant. How can I help you today?" },
      { role: "user", text: "How much is a balayage?" },
      { role: "assistant", text: "Balayage starts at £120 for medium length hair. Our colourist Jade specialises in balayage - would you like to book with her?" },
      { role: "user", text: "Yes please, is Saturday available?" },
      { role: "assistant", text: "Jade has slots at 10am, 1pm, and 3:30pm this Saturday. Which works best for you?" },
      { role: "user", text: "1pm is perfect" },
      { role: "assistant", text: "Lovely! I've pencilled you in for 1pm Saturday with Jade. Could I take your name and a contact number to confirm?" },
    ],
  },
  {
    name: "Bella Italia",
    script: [
      { role: "assistant", text: "Ciao! Welcome to Bella Italia. How can I help you today?" },
      { role: "user", text: "Table for 4 on Saturday night?" },
      { role: "assistant", text: "We have availability at 6pm and 8:30pm this Saturday. Which would you prefer?" },
      { role: "user", text: "8:30 please. Also, my daughter has a nut allergy" },
      { role: "assistant", text: "Thank you for letting me know - I'll flag this with our kitchen team. Could I take your name so we can make sure everything is prepared for you?" },
      { role: "user", text: "Sarah Thompson" },
      { role: "assistant", text: "All set, Sarah! Table for 4 at 8:30pm Saturday, nut allergy noted. We'll see you then!" },
    ],
  },
  {
    name: "Bright Dental",
    script: [
      { role: "assistant", text: "Hello! Welcome to Bright Dental. How can I help?" },
      { role: "user", text: "How much is a check-up?" },
      { role: "assistant", text: "A routine check-up is £55, which includes a full examination and X-rays if needed. We also offer a hygiene package at £95. Would you like to book?" },
      { role: "user", text: "Do you accept BUPA?" },
      { role: "assistant", text: "Yes, we're registered with BUPA, AXA, and Vitality. Just bring your membership details to your appointment and we'll handle the claim." },
      { role: "user", text: "Great, can I book for next week?" },
      { role: "assistant", text: "Of course! We have openings on Tuesday at 2pm, Wednesday at 10am, and Friday at 4pm. Which suits you?" },
    ],
  },
  {
    name: "FitZone Gym",
    script: [
      { role: "assistant", text: "Hey! Welcome to FitZone. What can I help you with?" },
      { role: "user", text: "What memberships do you offer?" },
      { role: "assistant", text: "We have three options - Pay As You Go at £8/visit, Monthly at £35/mo with no contract, and Annual at £299/year. All include full gym access and classes." },
      { role: "user", text: "Can I try before I commit?" },
      { role: "assistant", text: "Absolutely! We offer a free 3-day trial pass. Just pop in with photo ID and we'll get you set up. No card details needed." },
      { role: "user", text: "What classes do you have?" },
      { role: "assistant", text: "We run Spin, HIIT, Yoga, and Boxing throughout the week. Spin and HIIT are our most popular - both morning and evening sessions. All classes are included in every membership." },
    ],
  },
  {
    name: "Paws & Claws Vets",
    script: [
      { role: "assistant", text: "Hi there! Welcome to Paws & Claws. How can we help?" },
      { role: "user", text: "How much is a puppy vaccination?" },
      { role: "assistant", text: "The primary puppy vaccination course is £75, which covers two visits. We also offer a puppy wellness package at £120 including microchipping." },
      { role: "user", text: "What's included in the wellness package?" },
      { role: "assistant", text: "It covers the full vaccination course, microchipping, a health check, flea and worm treatment, and a 10% discount on your first year of booster jabs." },
      { role: "user", text: "That sounds great, can I book?" },
      { role: "assistant", text: "Of course! Could I take your name, your puppy's name and breed, and a preferred day? We have availability most mornings this week." },
    ],
  },
];

(function initDemo() {
  const wrap = document.getElementById("demoWidget");
  if (!wrap) return;

  const biz = DEMO_BUSINESSES[Math.floor(Math.random() * DEMO_BUSINESSES.length)];

  wrap.innerHTML = `
    <div style="background:#1c1917;color:#fff;padding:14px 18px;display:flex;justify-content:space-between;align-items:center">
      <div><strong style="font-size:14px">${biz.name}</strong><br><span style="font-size:11px;opacity:.7">Usually replies instantly</span></div>
    </div>
    <div id="demoMessages" style="flex:1;padding:16px;overflow-y:auto;display:flex;flex-direction:column;gap:8px;min-height:260px;max-height:300px;background:#fafaf9"></div>
    <div id="demoQR" style="display:flex;flex-wrap:wrap;gap:6px;padding:8px 16px"></div>
    <div style="padding:10px 16px;border-top:1px solid #e7e5e4;text-align:center">
      <span style="font-size:12px;color:#a8a29e">Enter your website above to try your own AI</span>
    </div>
  `;

  const msgs = document.getElementById("demoMessages");
  const qr = document.getElementById("demoQR");

  function createDots() {
    const d = document.createElement("div");
    d.style.cssText = "align-self:flex-start;background:#e7e5e4;padding:10px 18px;border-radius:14px;border-bottom-left-radius:4px;display:flex;gap:4px;align-items:center;opacity:0;transform:translateY(6px) scale(.95);transition:opacity .2s,transform .2s";
    d.innerHTML = '<span style="width:6px;height:6px;border-radius:50%;background:#a8a29e;animation:blink .6s infinite alternate"></span><span style="width:6px;height:6px;border-radius:50%;background:#a8a29e;animation:blink .6s .15s infinite alternate"></span><span style="width:6px;height:6px;border-radius:50%;background:#a8a29e;animation:blink .6s .3s infinite alternate"></span>';
    d.className = "demo-typing";
    msgs.appendChild(d);
    requestAnimationFrame(() => { d.style.opacity = "1"; d.style.transform = "none"; });
    msgs.scrollTop = msgs.scrollHeight;
    return d;
  }

  function removeDots() {
    const d = msgs.querySelector(".demo-typing");
    if (d) { d.style.opacity = "0"; d.style.transform = "scale(.9)"; setTimeout(() => d.remove(), 150); }
  }

  function addDemoMsg(role, text) {
    removeDots();
    const el = document.createElement("div");
    el.style.cssText = `max-width:85%;padding:10px 14px;border-radius:14px;font-size:13px;line-height:1.5;word-wrap:break-word;opacity:0;transform:translateY(10px) scale(.92);transition:opacity .35s cubic-bezier(.16,1,.3,1),transform .35s cubic-bezier(.16,1,.3,1);${
      role === "user"
        ? "background:#1c1917;color:#fff;align-self:flex-end;border-bottom-right-radius:4px"
        : "background:#e7e5e4;align-self:flex-start;border-bottom-left-radius:4px"
    }`;
    el.textContent = text;
    msgs.appendChild(el);
    requestAnimationFrame(() => {
      requestAnimationFrame(() => {
        el.style.opacity = "1";
        el.style.transform = "translateY(0) scale(1)";
      });
    });
    msgs.scrollTop = msgs.scrollHeight;
  }

  let t = 400;
  biz.script.forEach((line, i) => {
    if (line.role === "assistant") {
      setTimeout(() => createDots(), t);
      t += 800;
      setTimeout(() => addDemoMsg("assistant", line.text), t);
      t += 1400;
    } else {
      setTimeout(() => addDemoMsg("user", line.text), t);
      t += 1200;
    }
  });

})();
