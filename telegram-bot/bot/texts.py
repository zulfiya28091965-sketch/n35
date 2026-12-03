"""O'zbek tilidagi barcha bot matnlari.

Kelajakda Rus/Ingliz tillarini qo'shish uchun matnlar alohida modulda saqlanadi.
"""

from __future__ import annotations

START_TEXT = (
    "👋 <b>Salom!</b>\n\n"
    "Men sizga quyidagilarda yordam beraman:\n"
    "🎬 <b>YouTube</b>, <b>Instagram</b> va <b>Pinterest</b> havolalaridan video hamda audio (MP3) yuklab berish.\n"
    "⭕ Oddiy to'rtburchak videolarni <b>dumaloq video (krujok)</b> formatiga o'tkazib berish.\n\n"
    "<b>Qanday ishlatiladi?</b>\n"
    "• Shunchaki YouTube, Instagram yoki Pinterest havolasini yuboring.\n"
    "• Yoki dumaloq qilmoqchi bo'lgan videoni to'g'ridan-to'g'ri shu yerga tashlang.\n\n"
    "Qo'shimcha ma'lumot uchun /help buyrug'ini yuboring."
)

HELP_TEXT = (
    "ℹ️ <b>Qo'llanma va cheklovlar</b>\n\n"
    "<b>1. Video va Audio yuklash:</b>\n"
    "• <b>YouTube</b> — oddiy videolar va Shorts (avval sifat yoki Audio tanlaysiz).\n"
    "• <b>Instagram</b> — ochiq (public) Reels, video postlar va Carousel.\n"
    "• <b>Pinterest</b> — video va rasm pinlar (<code>pin.it</code> havolalari ham).\n\n"
    "<b>2. Dumaloq video (Video Note):</b>\n"
    "• Istalgan videoni to'g'ridan-to'g'ri yuboring — bot uni avtomatik 1:1 (480×480) dumaloq qilib qaytaradi.\n"
    "• Yuklab berilgan videolar tagidagi <b>⭕ Dumaloq qilish</b> tugmasidan ham foydalanishingiz mumkin.\n\n"
    "<b>Cheklovlar (Telegram Bot API):</b>\n"
    "• Bot yuboradigan fayl hajmi: maksimum <b>50 MB</b>.\n"
    "• Dumaloq qilish uchun yuboriladigan video hajmi: maksimum <b>20 MB</b>.\n"
    "• Dumaloq video davomiyligi: maksimum <b>60 soniya</b> (uzunroq bo'lsa dastlabki 60 soniyasi kesiladi)."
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

STATS_TEXT = (
    "📊 <b>Bot statistikasi</b>\n\n"
    "👥 Jami foydalanuvchilar: <b>{users_count}</b>\n"
    "📥 Jami bajarilgan so'rovlar: <b>{total_jobs}</b>\n"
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
