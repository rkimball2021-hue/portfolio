// All navigation, project notes and media links work without JavaScript.
const menu = document.getElementById("menu");
const links = document.getElementById("nav-links");
const nav = menu.closest("nav");
menu.hidden = false;
const closeMenu = () => menu.setAttribute("aria-expanded", "false");
menu.addEventListener("click", () => {
  const opening = menu.getAttribute("aria-expanded") !== "true";
  menu.setAttribute("aria-expanded", String(opening));
  if (opening) links.querySelector("a").focus({ preventScroll: true });
});
document.addEventListener("click", event => {
  if (!menu.contains(event.target)) closeMenu();
});
nav.addEventListener("focusout", event => {
  if (!nav.contains(event.relatedTarget)) closeMenu();
});
nav.addEventListener("keydown", event => {
  if (event.key === "Escape" && menu.getAttribute("aria-expanded") === "true") {
    closeMenu();
    menu.focus();
  }
});
matchMedia("(max-width: 740px)").addEventListener("change", closeMenu);

const views = document.querySelector(".options");
if (views) {
  views.hidden = false;
  const buttons = [...views.querySelectorAll("button")];
  const select = button => {
    for (const option of buttons) {
      const active = option === button;
      option.setAttribute("aria-pressed", String(active));
      const panel = document.getElementById(option.getAttribute("aria-controls"));
      panel.hidden = !active;
      if (active) panel.querySelector("img").loading = "eager";
    }
  };
  buttons.forEach((button, i) => {
    button.addEventListener("click", () => select(button));
    button.addEventListener("keydown", event => {
      if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
      event.preventDefault();
      const offset = event.key === "ArrowLeft" ? -1 : 1;
      const next = buttons[(i + buttons.length + offset) % buttons.length];
      next.focus();
      select(next);
    });
  });
}

// Preserve links to individual technical sections, including the previous site's anchors.
function revealAnchor() {
  const target = document.getElementById(location.hash.slice(1));
  if (target?.matches("details")) target.open = true;
}
revealAnchor();
window.addEventListener("hashchange", revealAnchor);

const all = document.getElementById("show-all");
if (all) {
  const more = document.getElementById("more-projects");
  const heading = document.querySelector("#projects h2");
  const label = all.querySelector("span");
  const total = label.textContent;
  const selected = heading.textContent;
  const update = () => {
    all.setAttribute("aria-expanded", String(more.open));
    label.textContent = more.open ? selected : total;
    heading.textContent = more.open ? total : selected;
  };
  all.hidden = false;
  all.addEventListener("click", () => {
    more.open = !more.open;
    update();
    document.getElementById("projects").scrollIntoView();
  });
  more.addEventListener("toggle", update);
  update();
}

const copy = document.getElementById("copy");
if (copy) {
  copy.hidden = false;
  const email = copy.previousElementSibling;
  const status = copy.nextElementSibling;
  let messageTimer;
  copy.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(email.textContent.trim());
      status.textContent = "Email copied";
    } catch {
      window.getSelection().selectAllChildren(email);
      status.textContent = "Email selected. Use your device’s Copy command.";
    }
    clearTimeout(messageTimer);
    messageTimer = setTimeout(() => { status.textContent = ""; }, 3500);
  });
}

for (const dialog of document.querySelectorAll("dialog")) {
  dialog.querySelector("[data-close]").addEventListener("click", () => dialog.close());
  dialog.addEventListener("click", event => {
    if (event.target !== dialog) return;
    const rect = dialog.getBoundingClientRect();
    if (event.clientX < rect.left || event.clientX > rect.right ||
        event.clientY < rect.top || event.clientY > rect.bottom) dialog.close();
  });
}

const demo = document.querySelector(".demo");
if (demo?.showModal) {
  const video = demo.querySelector("video");
  const trigger = document.getElementById("play");
  trigger.setAttribute("aria-haspopup", "dialog");
  trigger.addEventListener("click", event => {
    if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    demo.showModal();
    // The native controls remain available if automatic playback is blocked.
    video.play().catch(() => {});
  });
  demo.addEventListener("close", () => video.pause());
}

const viewer = document.querySelector(".viewer");
if (viewer?.showModal) {
  const sources = [...document.querySelectorAll("a.zoom")];
  const image = viewer.querySelector("img");
  const [prev, next] = viewer.querySelectorAll(".stepper button");
  let index = 0;
  const show = n => {
    index = (n + sources.length) % sources.length;
    const source = sources[index];
    image.src = source.href;
    image.alt = source.querySelector("img").alt;
    viewer.querySelector(".original").href = source.href;
    viewer.querySelector("figcaption").textContent = source.dataset.caption;
    viewer.querySelector("[role=status]").textContent = (index + 1) + " / " + sources.length;
  };
  sources.forEach((source, i) => {
    source.setAttribute("aria-haspopup", "dialog");
    source.addEventListener("click", event => {
      if (event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
      event.preventDefault();
      show(i);
      viewer.showModal();
    });
  });
  viewer.querySelector(".stepper").hidden = sources.length < 2;
  prev.addEventListener("click", () => show(index - 1));
  next.addEventListener("click", () => show(index + 1));
  viewer.addEventListener("keydown", event => {
    if (event.key === "ArrowLeft") show(index - 1);
    if (event.key === "ArrowRight") show(index + 1);
  });
}
