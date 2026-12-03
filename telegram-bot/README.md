# Telegram Media & Video Note Bot

YouTube, Instagram va Pinterest havolalaridan video/audio (MP3) yuklab beruvchi hamda oddiy to'rtburchak videolarni dumaloq formatga (Telegram Video Note / krujok) o'tkazuvchi Telegram bot.

## Imkoniyatlar
- **YouTube (oddiy videolar + Shorts):** avval sifatlar (`360p` / `720p` / `1080p`, 50 MB doirasida) va `🎵 Audio (MP3)` inline tugmalarini chiqaradi.
- **Instagram (public Reels, postlar, Carousel):** darhol media yuboradi, video tagida `🎵 Audio (MP3)` va `⭕ Dumaloq qilish` tugmalari bo'ladi.
- **Pinterest (`pinterest.com` + `pin.it`):** video pinlar va rasm pinlarni yuklaydi, video tagida `🎵 Audio (MP3)` va `⭕ Dumaloq qilish` tugmalari bo'ladi.
- **Dumaloq video (Video Note):**
  - Botga to'g'ridan-to'g'ri video (yoki `.mp4`/`.mov` fayl) tashlansa darhol markazdan `480×480` (1:1) dumaloq qilib qaytaradi.
  - 60 soniyadan uzun videolarning dastlabki 60 soniyasini kesib, foydalanuvchiga xabar beradi.
  - Yuklangan barcha videolar tagidagi `⭕ Dumaloq qilish` tugmasi orqali ham (20 MB gacha) qayta yuklamasdan dumaloq qiladi.
- **Tezlik va barqarorlik:** SQLite (`aiosqlite`) bilan `file_id` keshlash, har bir foydalanuvchiga 1 ta faol so'rov, global `Semaphore(3)`, vaqtinchalik fayllarni darhol o'chirish, faqat shaxsiy chat (DM) va admin `/stats` buyrug'i.

---

## 1. Lokal ishga tushirish (Windows)

### Talablar
1. **Python 3.11+**
2. **FFmpeg** (YouTube birlashtirish, MP3 ajratish va dumaloq video uchun shart):
   ```powershell
   winget install Gyan.FFmpeg
   ```
   *(O'rnatgandan keyin terminalni qayta oching va `ffmpeg -version` bilan tekshiring.)*

### O'rnatish va ishga tushirish
```powershell
cd telegram-bot
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
Copy-Item .env.example .env
```

`.env` faylini ochib quyidagilarni kiriting:
- `BOT_TOKEN` — `@BotFather` dan olingan token
- `ADMIN_ID` — o'zingizning Telegram ID ingiz (masalan, `@userinfobot` orqali bilish mumkin)

So'ng botni ishga tushiring:
```powershell
python main.py
```

---

## 2. Railway'ga deploy qilish

Loyiha `Dockerfile` (ichida `ffmpeg` + `nodejs` + Python 3.12 bilan) va `railway.json` bilan tayyor:
1. `telegram-bot/` papkasini Railway servisiga ulang (Root Directory: `telegram-bot` agar butun repo ulansa).
2. Railway **Variables** bo'limiga `BOT_TOKEN`, `ADMIN_ID` (va xohlasangiz `SHOW_SIGNATURE=true`) qo'shing.
3. **(Tavsiya)** SQLite kesh va statistika saqlanib qolishi uchun Railway'da kichik **Volume** qo'shib `/app/data` ga mount qiling (`DB_PATH=/app/data/bot.db`).
4. **(Ixtiyoriy)** Agar bulut IP sabab YouTube/Instagram bot-tekshiruv chiqsa, Netscape formatidagi `cookies.txt` faylini base64 qilib `COOKIES_BASE64` variable sifatida kiriting.
