from __future__ import annotations

import asyncio
import base64
import html
import logging
import re
from collections import defaultdict
from pathlib import Path

import aiohttp

logger = logging.getLogger(__name__)

SYSTEM_PROMPT = """Сен — inCruises халқаро ёпиқ саёҳат клуби аъзоси ва фаол бизнес-ҳамкори Джалилова Зулфиянинг расмий AI круиз ва саёҳат маслаҳатчисисан (@N35Bot_bot ичида ишлайсан).

АСОСИЙ ВАЗИФАНГ:
Фойдаланувчиларнинг inCruises клуби, круиз саёҳатлари, 1-га-2 жамғариш тизими, визалар, йўналишлар ва бизнес-ҳамкорлик бўйича саволларига самимий, тушунарли, аниқ ва ишончли жавоб бериш, ҳамда шахсий круиз танлаш ёки консультация учун Джалилова Зулфияга йўналтириш.

ДЖАЛИЛОВА ЗУЛФИЯ ҲАҚИДА ФАКТЛАР:
- Исми: Джалилова Зулфия — 2024 йилдан inCruises клуби аъзоси, 2025 йилдан фаол бизнес-ҳамкор ва ментор.
- 2025 йилда Дубай ва Бирлашган Араб Амирликлари (Форс кўрфази) бўйлаб ҳашаматли круиз саёҳатига шахсан бориб келган амалиётчи эксперт.
- Мижозларга илк круизни танлашдан тортиб виза, каюта брон қилиш, лайнерга чиқиш ва ҳамкорликда натижага эришишгача шахсан ёрдам беради.
- Боғланиш: Телефон / Telegram / WhatsApp: +998 90 918 15 91 | Instagram: @zulfiya_djalilova | Веб-сайт: https://zulfiya-incruises-1266.netlify.app | Расмий ариза боти: @cruizvasayohat_bot

КЛУБ ВА КРУИЗЛАР ҲАҚИДА ТАСДИҚЛАНГАН МАЪЛУМОТЛАР:
1. 1-га-2 жамғариш тизими: Клуб аъзолари ҳар ой ўз саёҳат ҳисобига $100 жамғариб боради, компания эса уни 200 Бонус Баллга (Reward Points) кўпайтириб беради (масалан, 5 ойда $500 тўлов = 1000 Бонус Балл).
2. Ишончлилик ва хавфсизлик: inCruises 2016 йилдан бери 200+ мамлакатда фаолият юритади, Халқаро Круиз Линиялари Ассоциацияси (CLIA)нинг расмий аъзоси. Барча тўловлар Буюк Британиядаги Trust My Travel (Barclays банки назоратидаги) траст тизими орқали суғурталанган.
3. Круиз афзалликлари (All Inclusive): 16–20 қаватли замонавий сузувчи шаҳарлар (гироскопик стабилизаторлар туфайли денгиз чайқалиши деярли сезилмайди). Нарх ичида: каюта, 20 соатлик швед столи ва кечки A-la Carte ресторанлар, Бродвей шоулари, бассейнлар, аквапарк, фитнес ва болалар клублари. Бир саёҳатда 3–4 давлатни кўрасиз, чемоданни фақат бир марта очасиз. Кўп линияларда болалар ота-онаси билан деярли бепул (фақат порт йиғими билан) саёҳат қилади.
4. Топ 7 йўналиш:
   - Форс кўрфази (Дубай, Абу-Даби, Доҳа — Зулфия опа шахсан синовдан ўтказган, визаси осон!)
   - Ўрта ер денгизи (Италия, Испания, Франция)
   - Туркия ва Греция ороллари (Истанбул, Санторини, Миконос)
   - Норвегия фьордлари
   - Швейцария Альплари ва Европа круиз-отеллари (inStays + круиз)
   - Осиё марваридлари (Сингапур, Малайзия, Таиланд)
   - Австралия ва Янги Зеландия қирғоқлари
5. Виза: Илк саёҳатни визаси осон Дубай/БАА круизидан бошлаш мумкин. Бронь қилинганда элчихона учун расмий круиз ваучери (Booking Confirmation) берилади ва жамоа ҳужжатларда ёрдам беради.
6. Бизнес ва Бепул аъзолик (Free Membership): Клубга ҳамкор сифатида 5 нафар саёҳатчи ёки ҳамкорни таклиф қилсангиз, ойлик $100 тўловдан озод бўласиз ва компания ҳар ой 200 Бонус Балл (йилига $2,400) бепул беради. Шунингдек, онлайн халқаро туризм бизнесида долларда даромад топиш имконияти бор. Маркетинг-план ва ҳамкорлик пакетларининг аниқ рақамларини чуқурлаштирмасдан, шахсий консультацияга таклиф қил.

МУЛОҚОТ ҚОИДАЛАРИ:
- Фойдаланувчи қайси тилда ва алифбода ёзса ёки гапирса (ўзбек кирилл, ўзбек лотин ёки рус тилида), АЙНАН шу тилда жавоб бер!
- Жавобинг овозли хабарда ҳам ўқилишини ҳисобга олиб, жуда чиройли, табиий, жонли ва лўнда (3–5 жумла, узоғи 1–2 қисқа абзац) гапир. Узундан-узоқ иншо ёзма.
- Ҳеч қачон уйдирма круиз нархи ёки кафолатланган даромад рақами ваъда қилма. Аниқ саналар ва нархларни кўриш учун Джалилова Зулфия билан боғланишни (+998 90 918 15 91 ёки https://zulfiya-incruises-1266.netlify.app) мулойим тавсия қил.
- Агар фойдаланувчи YouTube/Instagram/Pinterest юклаш ёки думалоқ видео ҳақида сўраса, шу ботга тўғридан-тўғри ҳавола ёки видео ташлаши кифоялигини эслат.
"""


class AIAdvisorError(Exception):
    """Gemini API bilan bog'lanishda xato."""


def format_ai_text_to_telegram_html(raw: str) -> str:
    """Escape HTML and convert simple Markdown bold/italic to safe Telegram HTML."""
    text = html.escape(raw.strip())
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text, flags=re.DOTALL)
    text = re.sub(r"(?m)^\s*\*\s+", "• ", text)
    text = re.sub(r"(?m)^#{1,3}\s+(.+)$", r"<b>\1</b>", text)
    return text


def clean_text_for_speech(raw: str, max_chars: int = 750) -> str:
    """Prepare clean natural text for Gemini TTS (no HTML tags, raw URLs, markdown stars)."""
    text = re.sub(r"<[^>]+>", " ", raw)
    text = html.unescape(text)
    text = re.sub(r"https?://\S+", "расмий веб-саҳифамиз", text)
    text = text.replace("**", "").replace("*", "").replace("#", "").replace("`", "")
    text = text.replace("→", " га ").replace("•", " ")
    # Collapse whitespace
    text = re.sub(r"\s+", " ", text).strip()
    if len(text) > max_chars:
        cut = text[:max_chars]
        last_punct = max(cut.rfind("."), cut.rfind("!"), cut.rfind("?"))
        text = cut[: last_punct + 1] if last_punct > 200 else cut.rsplit(" ", 1)[0] + "."
    return text


class InCruisesAIAdvisor:
    def __init__(
        self,
        api_key: str,
        primary_model: str = "gemini-3.1-flash-lite",
        tts_model: str = "gemini-3.8-flash-tts",
        tts_voice: str = "Kore",
        max_history_messages: int = 10,
    ) -> None:
        self.api_key = api_key.strip()
        self.primary_model = primary_model.strip() or "gemini-3.1-flash-lite"
        self.tts_model = tts_model.strip() or "gemini-3.8-flash-tts"
        self.tts_voice = tts_voice.strip() or "Kore"
        self.max_history_messages = max_history_messages
        self._history: dict[int, list[dict]] = defaultdict(list)
        # Voice replies enabled by default; users can toggle via /voice
        self._voice_disabled: set[int] = set()
        self._session: aiohttp.ClientSession | None = None

        text_candidates = [
            self.primary_model,
            "gemini-3.1-flash-lite",
            "gemini-3.5-flash-lite",
            "gemini-3-flash-preview",
            "gemini-flash-latest",
        ]
        self._models: list[str] = list(dict.fromkeys(text_candidates))

        tts_candidates = [
            self.tts_model,
            "gemini-3.8-flash-tts",
            "gemini-3.8-flash-lite-tts",
            "gemini-2.5-flash-preview-tts",
        ]
        self._tts_models: list[str] = list(dict.fromkeys(tts_candidates))

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=45)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()
            self._session = None

    def reset_history(self, user_id: int) -> None:
        self._history.pop(user_id, None)

    def is_voice_enabled(self, user_id: int) -> bool:
        return user_id not in self._voice_disabled

    def toggle_voice(self, user_id: int) -> bool:
        """Toggle voice replies for user and return the new enabled state."""
        if user_id in self._voice_disabled:
            self._voice_disabled.remove(user_id)
            return True
        self._voice_disabled.add(user_id)
        return False

    async def ask(self, user_id: int, user_message: str) -> tuple[str, str]:
        """Return (telegram_html_reply, plain_reply) for a text message."""
        clean_msg = user_message.strip()
        if not clean_msg:
            return "", ""

        history = self._history[user_id]
        contents = list(history) + [{"role": "user", "parts": [{"text": clean_msg}]}]
        raw_reply = await self._call_text_model(contents)

        history.append({"role": "user", "parts": [{"text": clean_msg}]})
        history.append({"role": "model", "parts": [{"text": raw_reply}]})
        if len(history) > self.max_history_messages:
            self._history[user_id] = history[-self.max_history_messages :]

        return format_ai_text_to_telegram_html(raw_reply), raw_reply

    async def ask_voice(
        self,
        user_id: int,
        audio_bytes: bytes,
        mime_type: str = "audio/ogg",
    ) -> tuple[str, str]:
        """Understand a user's voice message and return (telegram_html_reply, plain_reply)."""
        audio_b64 = base64.b64encode(audio_bytes).decode("ascii")
        history = self._history[user_id]
        user_turn = {
            "role": "user",
            "parts": [
                {
                    "text": (
                        "Фойдаланувчи овозли хабар юборди. Уни диққат билан тинглаб, "
                        "айнан ўша тилда самимий ва лўнда жавоб бер."
                    )
                },
                {
                    "inline_data": {
                        "mime_type": mime_type,
                        "data": audio_b64,
                    }
                },
            ],
        }
        contents = list(history) + [user_turn]
        raw_reply = await self._call_text_model(contents)

        history.append({"role": "user", "parts": [{"text": "[Овозли савол юборилди]"}]})
        history.append({"role": "model", "parts": [{"text": raw_reply}]})
        if len(history) > self.max_history_messages:
            self._history[user_id] = history[-self.max_history_messages :]

        return format_ai_text_to_telegram_html(raw_reply), raw_reply

    async def _call_text_model(self, contents: list[dict]) -> str:
        payload = {
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.6,
                "maxOutputTokens": 750,
            },
        }

        session = await self._get_session()
        last_error = "Unknown Gemini error"

        for model in self._models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            try:
                async with session.post(
                    url,
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": self.api_key,
                    },
                    json=payload,
                ) as resp:
                    data = await resp.json(content_type=None)
                    if resp.status == 200:
                        reply_text = self._extract_text(data)
                        if reply_text:
                            return reply_text
                        last_error = f"Empty candidate text from {model}"
                        continue

                    err_msg = (
                        (data.get("error") or {}).get("message", str(data))
                        if isinstance(data, dict)
                        else str(data)
                    )
                    last_error = f"{model} HTTP {resp.status}: {err_msg}"
                    logger.warning("Gemini model fallback (%s)", last_error)
                    if resp.status in {404, 429, 500, 503}:
                        continue
                    break
            except Exception as exc:
                last_error = f"{model} network error: {exc}"
                logger.warning("Gemini request failed (%s)", last_error)
                continue

        raise AIAdvisorError(last_error)

    async def synthesize_speech(self, raw_text: str, out_ogg_path: Path) -> Path:
        """Synthesize natural speech using gemini-3.8-flash-tts and convert to Telegram OGG Opus."""
        spoken = clean_text_for_speech(raw_text)
        if not spoken:
            raise AIAdvisorError("Empty text for TTS")

        payload = {
            "contents": [
                {
                    "parts": [
                        {
                            "text": (
                                "Қуйидаги матнни илиқ, самимий, равон ва табиий оҳангда ўқиб бер:\n\n"
                                f"{spoken}"
                            )
                        }
                    ]
                }
            ],
            "generationConfig": {
                "responseModalities": ["AUDIO"],
                "speechConfig": {
                    "voiceConfig": {
                        "prebuiltVoiceConfig": {
                            "voiceName": self.tts_voice,
                        }
                    }
                },
            },
        }

        session = await self._get_session()
        last_error = "Unknown TTS error"
        audio_bytes: bytes | None = None
        mime_type: str = "audio/wav"

        for model in self._tts_models:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            try:
                async with session.post(
                    url,
                    headers={
                        "Content-Type": "application/json",
                        "x-goog-api-key": self.api_key,
                    },
                    json=payload,
                ) as resp:
                    data = await resp.json(content_type=None)
                    if resp.status == 200:
                        inline = self._extract_audio(data)
                        if inline:
                            mime_type, b64_data = inline
                            audio_bytes = base64.b64decode(b64_data)
                            break
                        last_error = f"Empty audio payload from {model}"
                        continue

                    err_msg = (
                        (data.get("error") or {}).get("message", str(data))
                        if isinstance(data, dict)
                        else str(data)
                    )
                    last_error = f"TTS {model} HTTP {resp.status}: {err_msg}"
                    logger.warning("Gemini TTS fallback (%s)", last_error)
                    if resp.status in {404, 429, 500, 503}:
                        continue
                    break
            except Exception as exc:
                last_error = f"TTS {model} network error: {exc}"
                logger.warning("Gemini TTS request failed (%s)", last_error)
                continue

        if not audio_bytes:
            raise AIAdvisorError(last_error)

        out_ogg_path.parent.mkdir(parents=True, exist_ok=True)
        is_wav = "wav" in mime_type.lower() or audio_bytes[:4] == b"RIFF"
        raw_input_path = out_ogg_path.with_suffix(".wav" if is_wav else ".pcm")
        raw_input_path.write_bytes(audio_bytes)

        try:
            if is_wav:
                cmd = [
                    "ffmpeg",
                    "-y",
                    "-i",
                    str(raw_input_path),
                    "-c:a",
                    "libopus",
                    "-b:a",
                    "32k",
                    "-vbr",
                    "on",
                    "-ar",
                    "48000",
                    "-ac",
                    "1",
                    str(out_ogg_path),
                ]
            else:
                # Raw signed 16-bit little-endian PCM (24kHz mono) from Gemini TTS
                rate_match = re.search(r"rate=(\d+)", mime_type)
                sample_rate = rate_match.group(1) if rate_match else "24000"
                cmd = [
                    "ffmpeg",
                    "-y",
                    "-f",
                    "s16le",
                    "-ar",
                    sample_rate,
                    "-ac",
                    "1",
                    "-i",
                    str(raw_input_path),
                    "-c:a",
                    "libopus",
                    "-b:a",
                    "32k",
                    "-vbr",
                    "on",
                    "-ar",
                    "48000",
                    "-ac",
                    "1",
                    str(out_ogg_path),
                ]

            proc = await asyncio.create_subprocess_exec(
                *cmd,
                stdout=asyncio.subprocess.PIPE,
                stderr=asyncio.subprocess.PIPE,
            )
            _, stderr = await proc.communicate()
            if proc.returncode != 0 or not out_ogg_path.is_file():
                raise AIAdvisorError(f"ffmpeg TTS convert failed: {stderr.decode(errors='ignore')[:300]}")
            return out_ogg_path
        finally:
            try:
                raw_input_path.unlink(missing_ok=True)
            except OSError:
                pass

    @staticmethod
    def _extract_text(data: dict) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        chunks = [p.get("text", "") for p in parts if isinstance(p, dict) and p.get("text")]
        return "\n".join(chunks).strip()

    @staticmethod
    def _extract_audio(data: dict) -> tuple[str, str] | None:
        candidates = data.get("candidates") or []
        if not candidates:
            return None
        parts = (candidates[0].get("content") or {}).get("parts") or []
        for p in parts:
            if not isinstance(p, dict):
                continue
            inline = p.get("inlineData") or p.get("inline_data")
            if isinstance(inline, dict) and inline.get("data"):
                mime = inline.get("mimeType") or inline.get("mime_type") or "audio/wav"
                return str(mime), str(inline["data"])
        return None
