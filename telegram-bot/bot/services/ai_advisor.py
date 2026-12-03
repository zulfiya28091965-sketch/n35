from __future__ import annotations

import html
import logging
import re
from collections import defaultdict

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
- Фойдаланувчи қайси тилда ва алифбода ёзса (ўзбек кирилл, ўзбек лотин ёки рус тилида), АЙНАН шу тил ва алифбода жавоб бер!
- Жавоблар қисқа, лўнда, Telegram'да ўқишга қулай (3–6 қисқа банд ёки 1–2 абзац) бўлсин. Узундан-узоқ иншо ёзма.
- Ҳеч қачон уйдирма круиз нархи ёки кафолатланган даромад рақами ваъда қилма. Аниқ саналар ва нархларни кўриш учун Джалилова Зулфия билан боғланишни (+998 90 918 15 91 ёки https://zulfiya-incruises-1266.netlify.app) мулойим тавсия қил.
- Агар фойдаланувчи YouTube/Instagram/Pinterest юклаш ёки думалоқ видео ҳақида сўраса, шу ботга тўғридан-тўғри ҳавола ёки видео ташлаши кифоялигини эслат.
"""


class AIAdvisorError(Exception):
    """Gemini API bilan bog'lanishda xato."""


def format_ai_text_to_telegram_html(raw: str) -> str:
    """Escape HTML and convert simple Markdown bold/italic to safe Telegram HTML."""
    text = html.escape(raw.strip())
    # **bold** -> <b>bold</b>
    text = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", text, flags=re.DOTALL)
    # Leading bullet "* " -> "• "
    text = re.sub(r"(?m)^\s*\*\s+", "• ", text)
    # Remove markdown heading hashes ### Title -> <b>Title</b>
    text = re.sub(r"(?m)^#{1,3}\s+(.+)$", r"<b>\1</b>", text)
    return text


class InCruisesAIAdvisor:
    def __init__(
        self,
        api_key: str,
        primary_model: str = "gemini-3.1-flash-lite",
        max_history_messages: int = 10,
    ) -> None:
        self.api_key = api_key.strip()
        self.primary_model = primary_model.strip() or "gemini-3.1-flash-lite"
        self.max_history_messages = max_history_messages
        self._history: dict[int, list[dict]] = defaultdict(list)
        self._session: aiohttp.ClientSession | None = None

        candidates = [
            self.primary_model,
            "gemini-3.1-flash-lite",
            "gemini-3.5-flash-lite",
            "gemini-3-flash-preview",
            "gemini-flash-latest",
        ]
        self._models: list[str] = list(dict.fromkeys(candidates))

    async def _get_session(self) -> aiohttp.ClientSession:
        if self._session is None or self._session.closed:
            timeout = aiohttp.ClientTimeout(total=35)
            self._session = aiohttp.ClientSession(timeout=timeout)
        return self._session

    async def close(self) -> None:
        if self._session is not None and not self._session.closed:
            await self._session.close()
            self._session = None

    def reset_history(self, user_id: int) -> None:
        self._history.pop(user_id, None)

    async def ask(self, user_id: int, user_message: str) -> str:
        clean_msg = user_message.strip()
        if not clean_msg:
            return ""

        history = self._history[user_id]
        contents = list(history) + [{"role": "user", "parts": [{"text": clean_msg}]}]

        payload = {
            "system_instruction": {"parts": [{"text": SYSTEM_PROMPT}]},
            "contents": contents,
            "generationConfig": {
                "temperature": 0.6,
                "maxOutputTokens": 900,
            },
        }

        session = await self._get_session()
        last_error: str = "Unknown Gemini error"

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
                            history.append({"role": "user", "parts": [{"text": clean_msg}]})
                            history.append({"role": "model", "parts": [{"text": reply_text}]})
                            if len(history) > self.max_history_messages:
                                self._history[user_id] = history[-self.max_history_messages :]
                            return format_ai_text_to_telegram_html(reply_text)
                        last_error = f"Empty candidate text from {model}"
                        continue

                    err_msg = (data.get("error") or {}).get("message", str(data)) if isinstance(data, dict) else str(data)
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

    @staticmethod
    def _extract_text(data: dict) -> str:
        candidates = data.get("candidates") or []
        if not candidates:
            return ""
        parts = (candidates[0].get("content") or {}).get("parts") or []
        chunks = [p.get("text", "") for p in parts if isinstance(p, dict) and p.get("text")]
        return "\n".join(chunks).strip()
