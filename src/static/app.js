"use strict";

const statsCreated = document.getElementById("stats-created");
const statsDestroyed = document.getElementById("stats-destroyed");
const createSection = document.getElementById("create-section");
const resultSection = document.getElementById("result-section");
const secretForm = document.getElementById("secret-form");
const contentInput = document.getElementById("content");
const charCount = document.getElementById("char-count");
const maxViewsSelect = document.getElementById("max-views");
const ttlSelect = document.getElementById("ttl-minutes");
const passphraseInput = document.getElementById("passphrase");
const formError = document.getElementById("form-error");
const submitBtn = document.getElementById("submit-btn");
const shareUrlInput = document.getElementById("share-url");
const copyBtn = document.getElementById("copy-btn");
const resultMeta = document.getElementById("result-meta");
const newNoteBtn = document.getElementById("new-note-btn");

async function loadStats() {
  try {
    const res = await fetch("/api/stats");
    if (!res.ok) return;
    const data = await res.json();
    statsCreated.textContent = String(data.total_created ?? 0);
    statsDestroyed.textContent = String(data.total_destroyed ?? 0);
  } catch {
    // İstatistikler yüklenemezse form akışı kesilmeden devam eder.
  }
}

function showError(message) {
  formError.textContent = message;
  formError.classList.remove("hidden");
}

function hideError() {
  formError.classList.add("hidden");
  formError.textContent = "";
}

contentInput.addEventListener("input", () => {
  charCount.textContent = `${contentInput.value.length} / 10000`;
});

secretForm.addEventListener("submit", async (event) => {
  event.preventDefault();
  hideError();

  const content = contentInput.value;
  if (!content.trim()) {
    showError("Lütfen boş olmayan bir gizli not girin.");
    return;
  }

  submitBtn.disabled = true;
  submitBtn.textContent = "Oluşturuluyor...";

  const payload = {
    content,
    max_views: Number(maxViewsSelect.value),
    ttl_minutes: Number(ttlSelect.value),
    passphrase: passphraseInput.value || null,
  };

  try {
    const res = await fetch("/api/secrets", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    });

    const data = await res.json().catch(() => ({}));
    if (!res.ok) {
      const msg = typeof data.detail === "string"
        ? data.detail
        : "Not oluşturulamadı. Lütfen girdiğiniz bilgileri kontrol edin.";
      showError(msg);
      return;
    }

    shareUrlInput.value = data.share_url;
    const expiresLabel = new Date(data.expires_at).toLocaleString("tr-TR");
    const passLabel = data.requires_passphrase ? "Parola korumalı" : "Parola yok";
    resultMeta.textContent = `Okunma hakkı: ${data.remaining_views} · Son geçerlilik: ${expiresLabel} · ${passLabel}`;

    createSection.classList.add("hidden");
    resultSection.classList.remove("hidden");
    copyBtn.textContent = "Kopyala";
    await loadStats();
  } catch {
    showError("Sunucuya bağlanılamadı. Lütfen tekrar deneyin.");
  } finally {
    submitBtn.disabled = false;
    submitBtn.textContent = "Şifreli Link Oluştur";
  }
});

copyBtn.addEventListener("click", async () => {
  try {
    await navigator.clipboard.writeText(shareUrlInput.value);
    copyBtn.textContent = "Kopyalandı";
  } catch {
    shareUrlInput.focus();
    shareUrlInput.select();
    copyBtn.textContent = "Seçildi (Ctrl+C)";
  }
});

newNoteBtn.addEventListener("click", () => {
  secretForm.reset();
  charCount.textContent = "0 / 10000";
  hideError();
  resultSection.classList.add("hidden");
  createSection.classList.remove("hidden");
});

void loadStats();
