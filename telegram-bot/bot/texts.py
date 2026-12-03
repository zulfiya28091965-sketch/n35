"""O'zbek tilidagi barcha bot matnlari.

Kelajakda Rus/Ingliz tillarini qo'shish uchun matnlar alohida modulda saqlanadi.
"""

from __future__ import annotations

START_TEXT = (
    "👋 <b>Ассалому алайкум!</b>\n\n"
    "Мен <b>Джалилова Зулфиянинг</b> кўп функцияли ёрдамчи ботиман:\n"
    "🤖🎙️ <b>inCruises Овозли AI Маслаҳатчиси</b> — круиз саёҳатлари, 1→2 жамғариш тизими, йўналишлар, виза ва ҳамкорлик бўйича саволингизга <b>матн ва табиий овоз билан</b> жавоб бераман! Ҳатто овозли хабар юборсангиз ҳам тушунаман.\n"
    "🎬 <b>YouTube</b>, <b>Instagram</b> ва <b>Pinterest</b> ҳаволаларидан видео ҳамда аудио (MP3) юклаб бераман.\n"
    "⭕ Тўртбурчак видеоларни <b>думалоқ видео (кружок)</b> форматига ўтказиб бераман.\n\n"
    "<b>Қандай ишлатилади?</b>\n"
    "• <b>AI маслаҳатчига савол бериш учун</b> шунчаки матн ёзинг ёки <b>овозли хабар</b> юборинг.\n"
    "• <b>Видео юклаш учун</b> YouTube, Instagram ёки Pinterest ҳаволасини юборинг.\n"
    "• <b>Думалоқ қилиш учун</b> оддий видео ташланг.\n\n"
    "🔊 Овозли жавобни ёқиш/ўчириш: /voice · Янги суҳбат: /reset · Қўлланма: /help"
)

HELP_TEXT = (
    "ℹ️ <b>Қўлланма ва имкониятлар</b>\n\n"
    "<b>1. 🤖🎙️ inCruises Овозли AI Маслаҳатчи:</b>\n"
    "• Круизлар, 1→2 тизими, Дубай/Европа/Норвегия/Швейцария/Австралия йўналишлари, виза ёки бепул круиз ҳақида матн ёки овозли хабар юборинг — бот матн ва овоз билан жавоб беради.\n"
    "• Овозли жавобни ёқиш/ўчириш: /voice\n"
    "• Янги суҳбат бошлаш: /reset\n\n"
    "<b>2. 🎬 Video ва Audio юклаш:</b>\n"
    "• <b>YouTube</b> — оддий видеолар ва Shorts (сифат ёки Audio танлайсиз).\n"
    "• <b>Instagram</b> — очиқ Reels, видео постлар ва Carousel.\n"
    "• <b>Pinterest</b> — видео ва расм пинлар (<code>pin.it</code> ҳам).\n\n"
    "<b>3. ⭕ Думалоқ видео (Video Note):</b>\n"
    "• Исталган видеони ташланг — бот уни 1:1 (480×480) думалоқ қилиб қайтаради (20 MB ва 60 сониягача)."
)

BUSY_USER_TEXT = "⏳ Oldingi so'rovingiz hali bajarilmoqda. Iltimos, tugashini kuting."
COOLDOWN_TEXT = "⏱ Biroz shoshmang — yana bir necha soniyadan keyin urinib ko'ring."
QUEUE_WAITING_TEXT = "🕒 Server band, navbatda kutyapman..."

PROBING_LINK_TEXT = "🔍 Havola tekshirilmoqda..."
DOWNLOADING_VIDEO_TEXT = "⬇️ Video yuklanmoqda..."
DOWNLOADING_AUDIO_TEXT = "🎵 Audio (MP3) tayyorlanmoqda..."
CONVERTING_ROUND_TEXT = "⭕ Video dumaloq formatga o'tkazilmoqda..."
UPLOADING_TEXT = "📤 Telegramga yuborilmoqda..."

YT_CHOOSE_FORMAT_TEXT = (
    "🎬 <b>{title}</b>\n"
    "⏱ Davomiyligi: <code>{duration}</code>\n\n"
    "Kerakli formatni tanlang:"
)

YT_NO_FORMATS_UNDER_LIMIT_TEXT = (
    "⚠️ Bu videoning barcha video sifatlari Telegram'ning 50 MB cheklovidan katta.\n"
    "Pastroq sifat mavjud emas, lekin <b>🎵 Audio (MP3)</b> sifatida yuklab olishingiz mumkin."
)

ROUND_TRIMMED_NOTICE = (
    "ℹ️ Telegram cheklovi sababli videoning dastlabki <b>60 soniyasi</b> dumaloq qilindi."
)

ALREADY_ROUND_TEXT = "⭕ Bu video allaqachon dumaloq (video note) formatida!"

UNSUPPORTED_LINK_TEXT = (
    "❌ Bu havola qo'llab-quvvatlanmaydi.\n"
    "Hozircha faqat <b>YouTube</b>, <b>Instagram</b> va <b>Pinterest</b> havolalari ishlaydi."
)

UNSUPPORTED_PLAYLIST_TEXT = (
    "⚠️ Playlistlar qo'llab-quvvatlanmaydi. Iltimos, bitta video havolasini yuboring."
)

UNSUPPORTED_LIVE_TEXT = "⚠️ Jonli efir (livestream) videolarni yuklab bo'lmaydi."

INSTAGRAM_PRIVATE_OR_STORIES_TEXT = (
    "🔒 Yopiq (private) akkauntlar va Instagram Stories qo'llab-quvvatlanmaydi.\n"
    "Iltimos, ochiq Reels yoki post havolasini yuboring."
)

FILE_TOO_LARGE_UPLOAD_TEXT = (
    "⚠️ Fayl hajmi <b>50 MB</b> dan katta (Telegram bot cheklovi).\n"
    "Pastroq sifatni tanlang yoki <b>🎵 Audio (MP3)</b> formatini yuklab oling."
)

FILE_TOO_LARGE_DOWNLOAD_TEXT = (
    "⚠️ Yuborilgan video hajmi <b>20 MB</b> dan katta.\n"
    "Telegram cheklovi sababli bot maksimum 20 MB gacha bo'lgan videolarni dumaloq qila oladi. "
    "Iltimos, qisqaroq yoki kichikroq video yuboring."
)

LINK_EXPIRED_TEXT = "⌛ Bu tugmaning muddati tugagan. Iltimos, havolani qayta yuboring."

GENERIC_ERROR_TEXT = (
    "❌ Yuklab olishda xatolik yuz berdi. Havola to'g'ri va ochiq ekanini tekshirib, qayta urinib ko'ring."
)

ROUND_ERROR_TEXT = (
    "❌ Videoni dumaloq formatga o'tkazishda xatolik yuz berdi. Boshqa video bilan urinib ko'ring."
)

NOT_A_VIDEO_OR_LINK_TEXT = (
    "👋 Menga <b>YouTube</b>, <b>Instagram</b> yoki <b>Pinterest</b> havolasini yuboring "
    "yoki dumaloq qilish uchun oddiy <b>video</b> tashlang."
)

BTN_AUDIO = "🎵 Audio (MP3)"
BTN_ROUND = "⭕ Dumaloq qilish"

AI_RESET_TEXT = "🔄 Суҳбат хотираси тозаланди! Круизлар ёки inCruises бўйича янги саволингизни беришингиз мумкин."
VOICE_ENABLED_TEXT = "🔊 <b>Овозли жавоб ёқилди!</b> Энди AI маслаҳатчи жавобларни табиий овоз билан ҳам юборади."
VOICE_DISABLED_TEXT = "🔇 <b>Овозли жавоб ўчирилди.</b> Энди AI маслаҳатчи фақат матн билан жавоб беради. Қайта ёқиш учун: /voice"
AI_ERROR_TEXT = (
    "⚠️ AI маслаҳатчи ҳозир вақтинча банд. Бир неча сониядан сўнг яна уриниб кўринг "
    "ёки Джалилова Зулфия билан бевосита боғланинг: <b>+998 90 918 15 91</b>"
)

STATS_TEXT = (
    "📊 <b>Bot statistikasi</b>\n\n"
    "👥 Jami foydalanuvchilar: <b>{users_count}</b>\n"
    "📥 Jami bajarilgan so'rovlar: <b>{total_jobs}</b>\n"
    "   • 🤖 AI savol-javob: <b>{ai_jobs}</b>\n"
    "   • YouTube: <b>{youtube_jobs}</b>\n"
    "   • Instagram: <b>{instagram_jobs}</b>\n"
    "   • Pinterest: <b>{pinterest_jobs}</b>\n"
    "   • Dumaloq video: <b>{round_jobs}</b>\n"
    "💾 Keshdagi fayllar (file_id): <b>{cache_count}</b>\n"
    "⚙️ Hozir faol jarayonlar: <b>{active_jobs}</b> / {max_jobs}"
)


def format_signature(show_signature: bool, bot_username: str | None, template: str | None) -> str:
    if not show_signature:
        return ""
    if template:
        return f"\n\n{template}"
    if bot_username:
        return f"\n\n📥 @{bot_username} orqali yuklandi"
    return ""
