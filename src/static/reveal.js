"use strict";

const loadingSection = document.getElementById("loading-section");
const confirmSection = document.getElementById("confirm-section");
const contentSection = document.getElementById("content-section");
const goneSection = document.getElementById("gone-section");

const confirmMeta = document.getElementById("confirm-meta");
const passphraseGroup = document.getElementById("passphrase-group");
const passphraseInput = document.getElementById("reveal-passphrase");
const revealError = document.getElementById("reveal-error");
const revealBtn = document.getElementById("reveal-btn");

const destroyBanner = document.getElementById("destroy-banner");
const secretContent = document.getElementById("secret-content");
const copyContentBtn = document.getElementById("copy-content-btn");
const goneMessage = document.getElementById("gone-message");

const sections = [loadingSection, confirmSection, contentSection, goneSection];
const pathParts = window.location.pathname.split("/").filter(Boolean);
const secretId = pathParts[0] === "s" ? pathParts[1] : "";

function showSection(target) {
  for (const section of sections) {
    section.classList.toggle("hidden", section !== target);
  }
}

function showGone(message) {
  goneMessage.textContent = message;
  showSection(goneSection);
}

async function checkStatus() {
  if (!secretId) {
    showGone("Geçersiz not bağlantısı.");
    return;
  }

  try {
    const res = await fetch(`/api/secrets/${encodeURIComponent(secretId)}/status`);
    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      showGone(data.detail || "Bu not bulunamadı veya daha önce imha edildi.");
      return;
    }

    const expiresLabel = new Date(data.expires_at).toLocaleString("tr-TR");
    confirmMeta.textContent = `Kalan okunma hakkı: ${data.remaining_views} · Son geçerlilik: ${expiresLabel}`;
    passphraseGroup.classList.toggle("hidden", !data.requires_passphrase);
    showSection(confirmSection);
  } catch {
    showGone("Sunucuya bağlanılamadı. Lütfen daha sonra tekrar deneyin.");
  }
}

async function revealSecret() {
  revealError.classList.add("hidden");
  revealError.textContent = "";
  revealBtn.disabled = true;
  revealBtn.textContent = "Açılıyor...";

  const body = { passphrase: passphraseInput.value || null };

  try {
    const res = await fetch(`/api/secrets/${encodeURIComponent(secretId)}/reveal`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(body),
    });

    const data = await res.json().catch(() => ({}));
    if (res.status === 403) {
      revealError.textContent = data.detail || "Erişim parolası hatalı veya eksik.";
      revealError.classList.remove("hidden");
      passphraseInput.focus();
      return;
    }

    if (res.status === 410) {
      showGone(data.detail || "Bu not daha önce okunup imha edildi.");
      return;
    }

    if (!res.ok) {
      revealError.textContent = data.detail || "Not görüntülenemedi.";
      revealError.classList.remove("hidden");
      return;
    }

    secretContent.textContent = data.content;
    if (data.destroyed) {
      destroyBanner.textContent = "Bu not kalıcı olarak imha edildi. Sayfayı kapattığınızda tekrar görüntülenemez.";
      destroyBanner.className = "banner banner-danger";
    } else {
      destroyBanner.textContent = `Not görüntülendi. Kalan okunma hakkı: ${data.remaining_views}`;
      destroyBanner.className = "banner banner-info";
    }
    showSection(contentSection);
  } catch {
    revealError.textContent = "Sunucuya bağlanılamadı. Lütfen tekrar deneyin.";
    revealError.classList.remove("hidden");
  } finally {
    revealBtn.disabled = false;
    revealBtn.textContent = "Notu Görüntüle";
  }
}

revealBtn.addEventListener("click", revealSecret);
passphraseInput.addEventListener("keydown", (event) => {
  if (event.key === "Enter") {
    void revealSecret();
  }
});

copyContentBtn.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(secretContent.textContent);
    copyContentBtn.textContent = "Kopyalandı";
  } catch {
    copyContentBtn.textContent = "Elle kopyalayın";
  }
});

void checkStatus();
