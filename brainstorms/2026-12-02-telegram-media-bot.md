# Telegram Media & Video Note Bot: Brainstorm / Discovery Notes
Date: 2026-12-02 · Goal: YouTube, Pinterest va Instagram'dan video/audio yuklab beruvchi hamda to'rtburchak videolarni dumaloq (video note) formatga o'tkazuvchi Telegram bot dizayni va texnik talablarini to'liq aniqlashtirish.

## Summary / key decisions
- Asosiy funksiyalar:
  1. YouTube, Pinterest va Instagram havolalaridan video va audio formatda yuklab berish.
  2. To'rtburchak formatdagi videolarni dumaloq formatga (Telegram video note) o'tkazib berish.
- Ishga tushirish va hosting: Hozircha lokal kompyuterda ishlatish, keyinchalik Railway orqali deploy qilish (Docker/`ffmpeg` bilan moslashuvchan bo'lishi kerak).
- Auditoriya va limit: Har kim foydalana oladigan ommaviy (public) bot; Railway xarajatlari va yuklamani nazorat qilish uchun har bir foydalanuvchiga oddiy limit (masalan, bir vaqtda 1 ta faol so'rov / kichik rate limit) qo'yiladi.
- Texnologiya steki: Python (`aiogram 3` + `yt-dlp` + `ffmpeg`) va Railway uchun `Dockerfile`.
- Havola yuklash UX oqimi:
  - Instagram va Pinterest: darhol eng yaxshi sifatda video yuboriladi, tagida `🎵 Audio (MP3)` va `⭕ Dumaloq qilish` inline tugmalari bo'ladi.
  - YouTube: avval inline tugmalar (`🎬 360p/720p/1080p` + `🎵 Audio (MP3)`) chiqadi, foydalanuvchi tanlagach yuklab yuboriladi.
- Fayl hajmi limiti: Boshlanishiga standart Telegram Bot API (50 MB yuborish / 20 MB qabul qilish). Katta fayllarda foydalanuvchiga tushunarli cheklov xabari va muqobil (pastroq sifat / Audio) taklif qilinadi.
- Qo'llab-quvvatlanadigan kontent turlari va cookies:
  - YouTube: oddiy videolar va Shorts (playlist va livestream emas).
  - Instagram: ochiq (public) Reels, video postlar va Carousel (albom); private akkaunt va Stories emas.
  - Pinterest: video pinlar (`pinterest.com` va `pin.it`) hamda rasm pinlar.
  - Railway bloklanishiga qarshi ixtiyoriy `cookies.txt` (env orqali) qo'llab-quvvatlovi kodda ko'zda tutiladi.
- Dumaloq video (Video Note) qoidalari:
  - Kesish: markazdan avtomatik 1:1 kvadrat qirqish (center crop, `480x480`, H.264/AAC).
  - 60 soniyadan uzun videolar: dastlabki 60 soniyasi kesilib dumaloq qilinadi va foydalanuvchiga Telegram cheklovi haqida qisqa ogohlantirish chiqariladi.
  - Ishga tushirish: foydalanuvchi to'g'ridan-to'g'ri video (yoki video fayl/document) tashlasa buyruqsiz darhol dumaloq qilib qaytariladi; shuningdek Instagram, Pinterest va YouTube'dan yuklangan barcha videolar tagida ham `⭕ Dumaloq qilish` inline tugmasi bo'ladi (20 MB ichida qayta yuklamasdan).
- Interfeys, chat turi va admin:
  - Til: Boshlanishiga O'zbek tili (matnlar alohida faylda — keyinchalik Rus/Ingliz qo'shishga tayyor).
  - Chat turi: Faqat shaxsiy chat (DM).
  - Admin: Faqat yengil `/stats` buyrug'i (admin ID uchun: jami foydalanuvchilar va yuklashlar soni). Majburiy obuna va broadcast hozircha yo'q.
- Baza, kesh va yuklama nazorati:
  - Ma'lumotlar bazasi: SQLite (`aiosqlite`) — lokalda 0 sozlash, Railway'da Volume (yoki keyinchalik Postgres) bilan mos.
  - Keshlash: URL + format bo'yicha Telegram `file_id` saqlanadi (qayta so'rovlarda darhol yuborish uchun).
  - Concurrency va disk: Har bir foydalanuvchiga bir vaqtda 1 ta faol so'rov, global maksimum 3 ta parallel jarayon (`Semaphore(3)`), vaqtinchalik media fayllar yuborilishi bilanoq avtomatik o'chiriladi.
- Loyiha joylashuvi va imzo:
  - Kod alohida `telegram-bot/` papkasida yaratiladi (mavjud veb-loyiha fayllaridan ajratilgan holda).
  - Yuklangan videolar tagida qisqa `📥 @bot_username orqali yuklandi` imzosi env orqali ixtiyoriy yoqib/o'chiriladigan qilinadi.

## Q&A log
### Q1 — Maqsad, auditoriya ko'lami va ishga tushirish rejasi
- Asked: Bot shaxsiy foydalanish uchunmi yoki keng omma (public) uchunmi, kelajakda monetizatsiya/kanal rivojlantirish bormi?
- Captured: "ozircha local ishlatib keyinchalik railway connectori orqali deploy qilmoqchiman". Hosting yo'li aniq: lokal ishlab chiqish -> Railway'ga deploy.
- Flags: Auditoriya ko'lami Q2'da hal qilindi.

### Q2 — Foydalanuvchilar doirasi (Shaxsiy vs Ommaviy)
- Asked: Bot shaxsiy/yopiq bo'ladimi yoki ommaviy (public) bo'ladimi?
- Captured: Ommaviy (public) bot, Railway resurslarini nazorat qilish uchun foydalanuvchiga oddiy cheklov (bir vaqtda 1 ta so'rov / kichik rate limit) bilan.
- Flags: yo'q.

### Q3 — Texnologiya steki
- Asked: Qaysi dasturlash tili va vositalardan foydalanamiz?
- Captured: "ха" — Python (`aiogram 3` + `yt-dlp` + `ffmpeg`) + Dockerfile tanlandi.
- Flags: yo'q.

### Q4 — Havola tashlanganda foydalanuvchi oqimi (UX)
- Asked: Havola yuborilganda video/audio tanlash qanday ishlasin?
- Captured: "ха" — Instagram/Pinterest darhol video + tagida `🎵 Audio (MP3)` va `⭕ Dumaloq qilish` tugmalari; YouTube esa avval sifatlar (`360p`/`720p`/`1080p`) va `🎵 Audio (MP3)` inline tugmalari orqali.
- Flags: yo'q.

### Q5 — Telegram fayl hajmi limiti (50 MB / 20 MB)
- Asked: Standart 50 MB / 20 MB limiti yetarlimi yoki boshidanoq Local Bot API (2 GB) kerakmi?
- Captured: Standart Telegram Bot API (50 MB yuborish / 20 MB qabul qilish) bilan boshlash — sozlash oson, Railway xarajati past; keyinchalik ehtiyoj bo'lsa Local Bot API ulash mumkin.
- Flags: yo'q.

### Q6 — Platformalar bo'yicha kontent turlari va cookies
- Asked: YouTube, Instagram va Pinterest'dan qaysi kontent turlari qo'llab-quvvatlansin va Railway uchun cookies tayyorligi bo'lsinmi?
- Captured: "ха" — YouTube (oddiy + Shorts), Instagram (public Reels, video post, Carousel; private/Stories emas), Pinterest (video + rasm pinlar, `pin.it` bilan). Ixtiyoriy env-based `cookies.txt` qo'llab-quvvatlovi bo'ladi.
- Flags: yo'q.

### Q7 — Dumaloq video kesish va 60 soniya chegarasi
- Asked: To'rtburchak videoni qanday kvadrat qilamiz va 60 soniyadan uzun videolarda nima qilamiz?
- Captured: Markazdan 1:1 qirqish (center crop, 480x480); 60 soniyadan uzun bo'lsa dastlabki 60 soniyasi dumaloq qilinib, qisqa ogohlantirish chiqariladi.
- Flags: yo'q.

### Q8 — Dumaloq video funksiyasini ishga tushirish usuli
- Asked: Oddiy video tashlanganda darhol dumaloq qilinsinmi va yuklangan videolar tagida ham tugma bo'lsinmi?
- Captured: Ha — to'g'ridan-to'g'ri video/video-document tashlansa buyruqsiz darhol dumaloq qilinadi; Instagram, Pinterest va YouTube'dan yuklangan barcha videolar tagida ham `⭕ Dumaloq qilish` tugmasi turadi (20 MB gacha).
- Flags: yo'q.

### Q9 — Interfeys tili, chat turi va admin funksiyalari
- Asked: Bot qaysi tillarda, qaysi chatlarda (DM vs guruh) ishlasin va qanday admin/obuna funksiyalari kerak?
- Captured: O'zbek tili (matnlar alohida faylda, ko'p tilga tayyor), faqat shaxsiy chat (DM), admin uchun faqat `/stats` buyrug'i. Majburiy obuna va broadcast keyingi bosqichga qoldirildi.
- Flags: yo'q.

### Q10 — Ma'lumotlar bazasi, keshlash va yuklama nazorati
- Asked: `/stats` va `file_id` keshi uchun qaysi baza hamda qanday concurrency/tozalash cheklovlari qo'yilsin?
- Captured: "ха" — SQLite (`aiosqlite`), URL+format bo'yicha `file_id` keshlash, user boshiga 1 faol so'rov, global `Semaphore(3)`, vaqtinchalik fayllarni darhol o'chirish.
- Flags: yo'q.

### Q11 — Loyiha joylashuvi, BotFather tayyorligi va yakuniy tekshiruv
- Asked: Bot kodi qayerda yaratiladi, `BOT_TOKEN`/`ADMIN_ID` tayyormi va yana qo'shimcha istaklar bormi?
- Captured: Bot `telegram-bot/` alohida papkasida yaratiladi; yuklangan videolar tagiga `📥 @bot_username orqali yuklandi` imzosi env orqali ixtiyoriy qo'yiladi; `BOT_TOKEN` va `ADMIN_ID` ochiq flag sifatida qoldirildi. Qo'shimcha e'tiroz yoki qolib ketgan talab yo'q.
- Flags: `BOT_TOKEN` (`@BotFather`) -> Foydalanuvchi; `ADMIN_ID` (Telegram user ID) -> Foydalanuvchi.

## Open flags (pending input)
- `@BotFather` orqali `BOT_TOKEN` olish va `.env` ga kiritish -> Foydalanuvchi
- `/stats` buyrug'i uchun Telegram `ADMIN_ID` ni aniqlab `.env` ga kiritish -> Foydalanuvchi
- Railway'ga deploy qilinganda YouTube/Instagram bot-tekshiruv chiqsa, ixtiyoriy `cookies.txt` ni env orqali qo'shish -> Foydalanuvchi (deploy bosqichida)
