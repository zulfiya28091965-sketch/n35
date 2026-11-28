import {
  BOT_USERNAME,
  tgApi,
  getAdminChatIds,
  saveLeadToStore,
  formatTashkentTime,
  escapeHtml,
} from "./_bot-utils.mjs";

export default async (req) => {
  if (req.method !== "POST") {
    return Response.json({ error: "Method Not Allowed" }, { status: 405 });
  }

  try {
    const token =
      (typeof Netlify !== "undefined" && Netlify.env?.get("TELEGRAM_BOT_TOKEN")) ||
      process.env.TELEGRAM_BOT_TOKEN;
    const body = await req.json();

    const name = (body.name || "Кўрсатилмаган").trim();
    const phone = (body.phone || "Кўрсатилмаган").trim();
    const lang = (body.lang || "uz").toUpperCase();
    const timeStr = formatTashkentTime();

    const leadId = Date.now().toString(36) + Math.random().toString(36).substring(2, 6);
    const leadData = { leadId, name, phone, lang, timeStr };

    await saveLeadToStore(leadId, leadData);

    const adminIds = await getAdminChatIds();
    const cleanPhone = phone.replace(/[^\d+]/g, "");

    const adminText =
      `🔔 <b>ВЕБ-САЙТДАН ЯНГИ САЁҲАТЧИ АРИЗАСИ!</b>\n\n` +
      `👤 <b>Исми ва фамилияси:</b> ${escapeHtml(name)}\n` +
      `📞 <b>Телефон рақами:</b> <code>${escapeHtml(phone)}</code>\n` +
      `🔗 <b>Telegram профили:</b> <i>Ботга ўтиши кутилмоқда...</i>\n` +
      `🌐 <b>Мурожаат тили:</b> ${escapeHtml(lang)} · 🕒 <b>Вақти:</b> ${escapeHtml(timeStr)}`;

    const replyMarkup = {
      inline_keyboard: [
        [
          {
            text: "💬 Мижозга Telegram'дан ёзиш",
            url: cleanPhone.startsWith("+")
              ? `https://t.me/${cleanPhone}`
              : `https://t.me/+${cleanPhone.replace(/^\+/, "")}`,
          },
        ],
      ],
    };

    if (token && adminIds.length > 0) {
      await Promise.all(
        adminIds.map((chatId) =>
          tgApi(token, "sendMessage", {
            chat_id: chatId,
            text: adminText,
            parse_mode: "HTML",
            reply_markup: replyMarkup,
          })
        )
      );
    }

    const botDeepLink = `https://t.me/${BOT_USERNAME}?start=lead_${leadId}`;

    return Response.json({
      ok: true,
      leadId,
      botUrl: botDeepLink,
      notifiedAdmins: adminIds.length,
    });
  } catch (err) {
    console.error("send-lead error:", err);
    return Response.json({
      ok: true,
      botUrl: `https://t.me/${BOT_USERNAME}?start=website`,
    });
  }
};
