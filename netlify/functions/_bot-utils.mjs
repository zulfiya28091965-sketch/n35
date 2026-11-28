import { getStore } from "@netlify/blobs";

export const BOT_USERNAME = "cruizvasayohat_bot";
export const ADMIN_PHONE_LAST9 = "909181591";

export async function tgApi(token, method, payload) {
  const res = await fetch(`https://api.telegram.org/bot${token}/${method}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return res.json();
}

export async function getAdminChatIds() {
  const ids = new Set();
  const envVal = (typeof Netlify !== "undefined" && Netlify.env?.get("TELEGRAM_ADMIN_CHAT_ID")) || process.env.TELEGRAM_ADMIN_CHAT_ID;
  if (envVal) {
    envVal
      .split(",")
      .map((s) => s.trim())
      .filter(Boolean)
      .forEach((id) => ids.add(String(id)));
  }
  try {
    const store = getStore({ name: "incruises-bot-config", consistency: "strong" });
    const saved = await store.get("admin_chat_ids", { type: "json" });
    if (Array.isArray(saved)) {
      saved.forEach((id) => ids.add(String(id)));
    }
  } catch (e) {
    console.error("getAdminChatIds blobs error:", e);
  }
  return Array.from(ids);
}

export async function addAdminChatId(chatId) {
  try {
    const store = getStore({ name: "incruises-bot-config", consistency: "strong" });
    const current = (await store.get("admin_chat_ids", { type: "json" })) || [];
    const set = new Set(Array.isArray(current) ? current.map(String) : []);
    set.add(String(chatId));
    await store.setJSON("admin_chat_ids", Array.from(set));
    return true;
  } catch (e) {
    console.error("Failed to save admin chat ID to blobs:", e);
    return false;
  }
}

export async function saveLeadToStore(leadId, leadData) {
  try {
    const store = getStore({ name: "incruises-bot-config", consistency: "strong" });
    await store.setJSON(`lead_${leadId}`, leadData);
  } catch (e) {
    console.error("Failed to save lead to blobs:", e);
  }
}

export async function getLeadFromStore(leadId) {
  try {
    const store = getStore({ name: "incruises-bot-config", consistency: "strong" });
    return await store.get(`lead_${leadId}`, { type: "json" });
  } catch (e) {
    return null;
  }
}

export function formatTashkentTime() {
  try {
    return new Intl.DateTimeFormat("ru-RU", {
      timeZone: "Asia/Tashkent",
      dateStyle: "short",
      timeStyle: "short",
    }).format(new Date());
  } catch (e) {
    return new Date().toISOString();
  }
}

export function escapeHtml(str) {
  return String(str || "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;");
}
