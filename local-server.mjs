import http from "node:http";
import fs from "node:fs";
import path from "node:path";
import { fileURLToPath } from "node:url";

const __filename = fileURLToPath(import.meta.url);
const __dirname = path.dirname(__filename);

// 1. .env файлини ўқиб process.env га юклаш
const envPath = path.join(__dirname, ".env");
if (fs.existsSync(envPath)) {
  const lines = fs.readFileSync(envPath, "utf8").split(/\r?\n/);
  for (const line of lines) {
    const trimmed = line.trim();
    if (!trimmed || trimmed.startsWith("#")) continue;
    const eqIdx = trimmed.indexOf("=");
    if (eqIdx > 0) {
      const key = trimmed.slice(0, eqIdx).trim();
      const val = trimmed.slice(eqIdx + 1).trim();
      process.env[key] = val;
    }
  }
}

const MIME_TYPES = {
  ".html": "text/html; charset=utf-8",
  ".css": "text/css; charset=utf-8",
  ".js": "application/javascript; charset=utf-8",
  ".json": "application/json; charset=utf-8",
  ".png": "image/png",
  ".jpg": "image/jpeg",
  ".svg": "image/svg+xml",
};

const PORT = 8080;

const server = http.createServer(async (req, res) => {
  const urlObj = new URL(req.url, `http://127.0.0.1:${PORT}`);

  // 2. Локалда /.netlify/functions/send-lead чақирилганда .env орқали Telegram'га юбориш
  if (urlObj.pathname === "/.netlify/functions/send-lead" && req.method === "POST") {
    let rawBody = "";
    req.on("data", (chunk) => (rawBody += chunk));
    req.on("end", async () => {
      try {
        const body = JSON.parse(rawBody || "{}");
        const token = process.env.TELEGRAM_BOT_TOKEN;
        const adminId = process.env.TELEGRAM_ADMIN_CHAT_ID;
        const botUser = process.env.TELEGRAM_BOT_USERNAME || "cruizvasayohat_bot";

        const name = (body.name || "Кўрсатилмаган").trim();
        const phone = (body.phone || "Кўрсатилмаган").trim();
        const lang = (body.lang || "uz").toUpperCase();
        const timeStr = new Intl.DateTimeFormat("ru-RU", {
          timeZone: "Asia/Tashkent",
          dateStyle: "short",
          timeStyle: "short",
        }).format(new Date());

        const text =
          `🔔 <b>ЛОКАЛ ВЕБ-САЙТДАН ЯНГИ САЁҲАТЧИ АРИЗАСИ (.env орқали)!</b>\n\n` +
          `👤 <b>Исми ва фамилияси:</b> ${name}\n` +
          `📞 <b>Телефон рақами:</b> <code>${phone}</code>\n` +
          `🔗 <b>Telegram профили:</b> <i>Ботга ўтиши кутилмоқда...</i>\n` +
          `🌐 <b>Мурожаат тили:</b> ${lang} · 🕒 <b>Вақти:</b> ${timeStr}`;

        const cleanPhone = phone.replace(/[^\d+]/g, "");
        const replyMarkup = {
          inline_keyboard: [
            [
              {
                text: "💬 Мижозга Telegram'дан ёзиш",
                url: cleanPhone.startsWith("+")
                  ? `https://t.me/${cleanPhone}`
                  : `https://t.me/+${cleanPhone}`,
              },
            ],
          ],
        };

        let tgResult = null;
        if (token && adminId) {
          const tgRes = await fetch(`https://api.telegram.org/bot${token}/sendMessage`, {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({
              chat_id: adminId,
              text,
              parse_mode: "HTML",
              reply_markup: replyMarkup,
            }),
          });
          tgResult = await tgRes.json();
        }

        res.writeHead(200, { "Content-Type": "application/json" });
        res.end(
          JSON.stringify({
            ok: true,
            localEnvUsed: true,
            adminChatId: adminId,
            telegramOk: tgResult?.ok || false,
            botUrl: `https://t.me/${botUser}?start=local_test`,
          })
        );
      } catch (err) {
        res.writeHead(500, { "Content-Type": "application/json" });
        res.end(JSON.stringify({ ok: false, error: err.message }));
      }
    });
    return;
  }

  // 3. Статик файлларни (index.html, styles.css, script.js) очиб бериш
  let filePath = path.join(
    __dirname,
    urlObj.pathname === "/" ? "index.html" : urlObj.pathname
  );

  if (!fs.existsSync(filePath) || fs.statSync(filePath).isDirectory()) {
    res.writeHead(404);
    res.end("Not Found");
    return;
  }

  const ext = path.extname(filePath);
  res.writeHead(200, { "Content-Type": MIME_TYPES[ext] || "application/octet-stream" });
  fs.createReadStream(filePath).pipe(res);
});

server.listen(PORT, "127.0.0.1", () => {
  console.log(`Local server with .env running at http://127.0.0.1:${PORT}`);
});
