import {
  ADMIN_PHONE_LAST9,
  tgApi,
  getAdminChatIds,
  addAdminChatId,
  getLeadFromStore,
  formatTashkentTime,
  escapeHtml,
} from "./_bot-utils.mjs";

const MAIN_KEYBOARD_UZ = {
  keyboard: [
    [{ text: "📱 Телефон рақамни тасдиқлаш / Контакт улашиш", request_contact: true }],
    [{ text: "🛳️ Клуб ва 1→2 тизими ҳақида" }, { text: "🌍 Топ 7 круиз йўналишлари" }],
    [{ text: "🎁 Бепул круиз ва Бизнес-ҳамкорлик" }, { text: "👩‍💼 Зулфия Джалилова билан боғланиш" }],
    [{ text: "🇷🇺 Русский язык" }, { text: "🇺🇿 Ўзбек тили" }],
  ],
  resize_keyboard: true,
};

const MAIN_KEYBOARD_RU = {
  keyboard: [
    [{ text: "📱 Подтвердить номер телефона / Поделиться контактом", request_contact: true }],
    [{ text: "🛳️ О клубе и системе 1→2" }, { text: "🌍 Топ-7 направлений круизов" }],
    [{ text: "🎁 Бесплатный круиз и Партнёрство" }, { text: "👩‍💼 Связаться с Зульфией Джалиловой" }],
    [{ text: "🇺🇿 Ўзбек тили" }, { text: "🇷🇺 Русский язык" }],
  ],
  resize_keyboard: true,
};

export default async (req) => {
  if (req.method !== "POST") {
    return new Response("inCruises Telegram Bot Webhook is active.");
  }

  const token =
    (typeof Netlify !== "undefined" && Netlify.env?.get("TELEGRAM_BOT_TOKEN")) ||
    process.env.TELEGRAM_BOT_TOKEN;
  if (!token) {
    return new Response("Missing TELEGRAM_BOT_TOKEN", { status: 500 });
  }

  try {
    const update = await req.json();
    const msg = update.message;
    if (!msg || !msg.chat) {
      return new Response("OK");
    }

    const chatId = msg.chat.id;
    const from = msg.from || {};
    const fullName = [from.first_name, from.last_name].filter(Boolean).join(" ") || "Саёҳатчи";
    const username = from.username ? `@${from.username}` : "username йўқ";
    const text = (msg.text || "").trim();
    const lowerText = text.toLowerCase();
    const timeStr = formatTashkentTime();

    // Агар ҳали бирорта ҳам админ рўйхатдан ўтмаган бўлса ва Зулфия деган исм ёки "админ" сўзи бўлса, дарҳол админ қиламиз
    const existingAdmins = await getAdminChatIds();
    const isAdminCommand =
      lowerText === "/admin" ||
      lowerText === "admin" ||
      lowerText === "админ" ||
      lowerText === "/админ" ||
      lowerText.includes("админ");

    if (isAdminCommand || (existingAdmins.length === 0 && fullName.toLowerCase().includes("zulfiya")) || (existingAdmins.length === 0 && fullName.toLowerCase().includes("зульфия"))) {
      await addAdminChatId(chatId);
    }

    if (isAdminCommand) {
      await tgApi(token, "sendMessage", {
        chat_id: chatId,
        parse_mode: "HTML",
        text:
          `✅ <b>Табриклаймиз, Зулфия опа!</b>\n\n` +
          `Сизнинг Telegram аккаунтингиз (ID: <code>${chatId}</code>) бот админи сифатида муваффақиятли уланди!\n\n` +
          `Энди веб-сайтдан ва ушбу ботдан келадиган барча янги саёҳатчилар анкетаси автоматик тарзда шу ерга келиб тушади.`,
        reply_markup: MAIN_KEYBOARD_UZ,
      });
      return new Response("OK");
    }

    // 2. Мижоз контакт (телефон рақам) улашганда
    if (msg.contact) {
      const phone = msg.contact.phone_number || "";
      const cleanDigits = phone.replace(/\D/g, "");

      if (cleanDigits.endsWith(ADMIN_PHONE_LAST9)) {
        await addAdminChatId(chatId);
        await tgApi(token, "sendMessage", {
          chat_id: chatId,
          parse_mode: "HTML",
          text:
            `✅ <b>Зулфия опа, рақамингиз тасдиқланди!</b>\n` +
            `Сиз бот админи сифатида сақландингиз (ID: <code>${chatId}</code>). Барча янги саёҳатчи аризалари шу ерга юборилади!`,
          reply_markup: MAIN_KEYBOARD_UZ,
        });
      } else {
        await tgApi(token, "sendMessage", {
          chat_id: chatId,
          parse_mode: "HTML",
          text:
            `✅ <b>Раҳмат, ${escapeHtml(fullName)}!</b>\n\n` +
            `Телефон рақамингиз (<code>${escapeHtml(phone)}</code>) қабул қилинди. Круиз экспертимиз <b>Джалилова Зулфия</b> тез орада сиз билан боғланиб, ёпиқ клуб нархлари ва 1→2 жамғариш режасини тушунтириб берадилар! 🛳️`,
          reply_markup: MAIN_KEYBOARD_UZ,
        });
      }

      await notifyAdmins(token, {
        title: "📱 МИЖОЗ БОТДА ТЕЛЕФОН РАҚАМИНИ ТАСДИҚЛАДИ!",
        name: fullName,
        phone: phone.startsWith("+") ? phone : `+${phone}`,
        username,
        userId: from.id,
        lang: from.language_code === "ru" ? "РУ" : "ЎЗ",
        timeStr,
      });

      return new Response("OK");
    }

    // 3. /start ёки "старт" буйруғи
    if (lowerText.startsWith("/start") || lowerText === "старт" || lowerText === "start") {
      const parts = text.split(" ");
      const param = parts[1] || "";
      let leadInfo = null;

      if (param.startsWith("lead_")) {
        const leadId = param.replace("lead_", "");
        leadInfo = await getLeadFromStore(leadId);
      }

      const welcomeText =
        `⚓ <b>Ассалому алайкум, ${escapeHtml(fullName)}!</b>\n\n` +
        `<b>inCruises Халқаро Ёпиқ Саёҳат Клуби</b> аъзоси ва фаол бизнес-ҳамкори <b>Джалилова Зулфиянинг</b> расмий ёрдамчи ботига хуш келибсиз!\n\n` +
        (leadInfo
          ? `✅ <b>Веб-сайтда қолдирган аризангиз қабул қилинди:</b>\n` +
            `• Исмингиз: <b>${escapeHtml(leadInfo.name)}</b>\n` +
            `• Рақамингиз: <b>${escapeHtml(leadInfo.phone)}</b>\n\n`
          : "") +
        `👇 Пастдаги меню орқали ўзингизни қизиқтирган бўлимни танланг ёки <b>«📱 Телефон рақамни тасдиқлаш»</b> тугмасини босинг:`;

      await tgApi(token, "sendMessage", {
        chat_id: chatId,
        parse_mode: "HTML",
        text: welcomeText,
        reply_markup: MAIN_KEYBOARD_UZ,
      });

      await notifyAdmins(token, {
        title: leadInfo
          ? "🚀 ЯНГИ САЁҲАТЧИ ВЕБ-САЙТДАН ТЕЛЕГРАМ БОТГА ҚЎШИЛДИ!"
          : "🔔 БОТГА ЯНГИ САЁҲАТЧИ КИРДИ (/start)!",
        name: leadInfo ? `${leadInfo.name} (${fullName})` : fullName,
        phone: leadInfo ? leadInfo.phone : "Ҳали рақам улашмади (Telegram профили очиқ)",
        username,
        userId: from.id,
        lang: leadInfo ? leadInfo.lang : from.language_code === "ru" ? "РУ" : "ЎЗ",
        timeStr,
      });

      return new Response("OK");
    }

    // 4. Меню тугмаларига жавоблар
    if (text.includes("Русский язык")) {
      await tgApi(token, "sendMessage", {
        chat_id: chatId,
        parse_mode: "HTML",
        text:
          `⚓ <b>Добро пожаловать, ${escapeHtml(fullName)}!</b>\n\n` +
          `Вы в официальном боте-помощнике <b>Зульфии Джалиловой</b> — члена и активного бизнес-партнёра международного круизного клуба <b>inCruises</b>.\n\n` +
          `Выберите нужный раздел в меню ниже или нажмите кнопку <b>«📱 Подтвердить номер телефона»</b>:`,
        reply_markup: MAIN_KEYBOARD_RU,
      });
      return new Response("OK");
    }

    if (text.includes("Ўзбек тили")) {
      await tgApi(token, "sendMessage", {
        chat_id: chatId,
        parse_mode: "HTML",
        text: `🇺🇿 Ўзбек тили танланди. Қуйидаги менюдан фойдаланинг:`,
        reply_markup: MAIN_KEYBOARD_UZ,
      });
      return new Response("OK");
    }

    if (text.includes("1→2") || text.includes("Клуб")) {
      const isRu = text.includes("О клубе");
      const reply = isRu
        ? `🛳️ <b>Что такое inCruises и система 1→2?</b>\n\n` +
          `• <b>inCruises</b> — международный закрытый круизный клуб (официальный член CLIA), объединяющий более 21,000 маршрутов на лайнерах MSC, Costa, Royal Caribbean, Norwegian и отели inStays.\n` +
          `• <b>Система 1→2:</b> Вы откладываете на свой отпуск по <b>$100 в месяц</b>, а компания удваивает каждый ваш взнос до <b>200 Бонусных Баллов (Reward Points)</b>!\n` +
          `• <b>Безопасность:</b> Все платежи застрахованы британской системой <b>Trust My Travel</b> (Barclays).\n\n` +
          `👩‍💼 <b>Зульфия Джалилова</b> (в клубе с 2024 г., в 2025 г. лично прошла круиз по Дубаю и ОАЭ) поможет вам выбрать и забронировать идеальный маршрут!`
        : `🛳️ <b>inCruises ва 1→2 тизими нима?</b>\n\n` +
          `• <b>inCruises</b> — 200+ мамлакатда ишлайдиган халқаро ёпиқ круиз клуби (CLIA расмий аъзоси). Базада 21,000+ круиз (MSC, Costa, Royal Caribbean, Norwegian) ва inStays отеллари мавжуд.\n` +
          `• <b>1→2 тизими:</b> Сиз саёҳат ҳисобингизга ойига <b>$100</b> жамғариб борасиз, компания эса уни <b>200 Бонус Баллга</b> кўпайтириб беради!\n` +
          `• <b>Кафолат:</b> Барча тўловлар Буюк Британиянинг <b>Trust My Travel</b> тизими томонидан суғурталанган.\n\n` +
          `👩‍💼 <b>Джалилова Зулфия</b> (2024 йилдан клуб аъзоси, 2025 йилда Дубай ва БАА круизига шахсан бориб келган эксперт) сизга илк круизингизни танлашда шахсан ёрдам беради!`;

      await tgApi(token, "sendMessage", { chat_id: chatId, parse_mode: "HTML", text: reply });
      return new Response("OK");
    }

    if (text.includes("Топ 7") || text.includes("Топ-7")) {
      const isRu = text.includes("Топ-7");
      const reply = isRu
        ? `🌍 <b>Топ-7 популярных круизных направлений клуба:</b>\n\n` +
          `1️⃣ <b>Персидский залив (Дубай, Абу-Даби, Доха)</b> — <i>лично проверено Зульфией Джалиловой!</i>\n` +
          `2️⃣ <b>Средиземноморье</b> (Италия, Испания, Франция)\n` +
          `3️⃣ <b>Турция и острова Греции</b> (Стамбул, Санторини, Миконос)\n` +
          `4️⃣ <b>Норвежские фьорды</b> и водопады\n` +
          `5️⃣ <b>Швейцарские Альпы</b> и курорты Европы (inStays + круиз)\n` +
          `6️⃣ <b>Жемчужины Азии</b> (Сингапур, Малайзия, Таиланд)\n` +
          `7️⃣ <b>Берега Австралии</b> и Новой Зеландии\n\n` +
          `✍️ Поделитесь номером телефона через кнопку ниже, чтобы получить цены и даты!`
        : `🌍 <b>Клубнинг Топ 7 машҳур круиз ва саёҳат йўналишлари:</b>\n\n` +
          `1️⃣ <b>Форс кўрфази (Дубай, Абу-Даби, Доҳа)</b> — <i>⭐ Зулфия Джалилова шахсан синовдан ўтказган маршрут!</i>\n` +
          `2️⃣ <b>Ўрта ер денгизи</b> (Италия, Испания, Франция)\n` +
          `3️⃣ <b>Туркия ва Греция ороллари</b> (Истанбул, Санторини, Миконос)\n` +
          `4️⃣ <b>Норвегия фьордлари</b> ва шимолий шаршаралар\n` +
          `5️⃣ <b>Швейцария Альплари</b> ва Европа круиз-отеллари (inStays)\n` +
          `6️⃣ <b>Осиё марваридлари</b> (Сингапур, Малайзия, Таиланд)\n` +
          `7️⃣ <b>Австралия ва Янги Зеландия</b> қирғоқлари\n\n` +
          `✍️ «📱 Телефон рақамни тасдиқлаш» тугмасини босинг ва Зулфия опа сизга нарх ва саналарни юборадилар!`;

      await tgApi(token, "sendMessage", { chat_id: chatId, parse_mode: "HTML", text: reply });
      return new Response("OK");
    }

    if (text.includes("Бепул круиз") || text.includes("Бесплатный круиз")) {
      const isRu = text.includes("Бесплатный круиз");
      const reply = isRu
        ? `🎁 <b>Бесплатное Членство (Free Membership) и Онлайн-Бизнес:</b>\n\n` +
          `1️⃣ <b>Путешествуйте бесплатно:</b> Пригласите в клуб всего 5 путешественников или партнёров, и вы освобождаетесь от взноса $100/мес — компания сама начисляет вам по <b>200 Бонусных Баллов каждый месяц ($2,400 в год) в подарок!</b>\n` +
          `2️⃣ <b>Доход в долларах:</b> Стройте команду онлайн из любой точки мира и получайте бонусы и пассивный доход на международную карту при личном наставничестве Зульфии Джалиловой.`
        : `🎁 <b>Бепул Аъзолик (Free Membership) ва Бизнес-Ҳамкорлик:</b>\n\n` +
          `1️⃣ <b>Компания ҳисобидан бепул круизлар:</b> Клубга ҳамкор сифатида атиги 5 нафар саёҳатчи ёки ҳамкорни таклиф қилсангиз, ойлик $100 тўловдан озод бўласиз — компания эса ҳар ой сизга <b>200 Бонус Балл (йилига $2,400) бепул</b> тушириб беради!\n` +
          `2️⃣ <b>Онлайн даромад:</b> Зулфия Джалилова менторлигида жамоа қуриб, халқаро туризм бизнесида АҚШ долларида даромад топинг.`;

      await tgApi(token, "sendMessage", { chat_id: chatId, parse_mode: "HTML", text: reply });
      return new Response("OK");
    }

    if (text.includes("Зулфия Джалилова") || text.includes("Зульфией Джалиловой")) {
      const reply =
        `👩‍💼 <b>Джалилова Зулфия — Круиз Эксперти ва inCruises Ҳамкори</b>\n\n` +
        `📞 <b>Телефон / Telegram / WhatsApp:</b> +998 90 918 15 91\n` +
        `📸 <b>Instagram:</b> <a href="https://instagram.com/zulfiya_djalilova">@zulfiya_djalilova</a>\n` +
        `🌐 <b>Веб-сайт:</b> <a href="https://zulfiya-incruises-1266.netlify.app">zulfiya-incruises-1266.netlify.app</a>\n\n` +
        `✍️ Шунингдек, саволингизни ёки телефон рақамингизни тўғридан-тўғри шу бот ичига ёзиб юборишингиз мумкин — хабарингиз дарҳол Зулфия опага боради!`;

      await tgApi(token, "sendMessage", {
        chat_id: chatId,
        parse_mode: "HTML",
        text: reply,
        disable_web_page_preview: true,
      });
      return new Response("OK");
    }

    // 5. Эркин матн ёки рақам ёзса
    await tgApi(token, "sendMessage", {
      chat_id: chatId,
      parse_mode: "HTML",
      text:
        `✅ <b>Хабарингиз Зулфия Джалиловага етказилди!</b>\n` +
        `Тез орада сиз билан боғланамиз. Агар ҳали рақамингизни улашмаган бўлсангиз, пастдаги <b>«📱 Телефон рақамни тасдиқлаш»</b> тугмасини босиб қўйинг.`,
    });

    await notifyAdmins(token, {
      title: "💬 МИЖОЗДАН БОТ ИЧИДА ЯНГИ МУРОЖААТ!",
      name: fullName,
      phone: text,
      username,
      userId: from.id,
      lang: from.language_code === "ru" ? "РУ" : "ЎЗ",
      timeStr,
    });

    return new Response("OK");
  } catch (err) {
    console.error("telegram-bot webhook error:", err);
    return new Response("OK");
  }
};

async function notifyAdmins(token, info) {
  const adminIds = await getAdminChatIds();
  if (!adminIds.length) return;

  const msgText =
    `${info.title}\n\n` +
    `👤 <b>Исми ва фамилияси:</b> ${escapeHtml(info.name)}\n` +
    `📞 <b>Телефон рақами:</b> <code>${escapeHtml(info.phone)}</code>\n` +
    `🔗 <b>Telegram профили:</b> ${escapeHtml(info.username)} (<a href="tg://user?id=${info.userId}">Профилни очиш</a>)\n` +
    `🌐 <b>Тили:</b> ${escapeHtml(info.lang)} · 🕒 <b>Вақти:</b> ${escapeHtml(info.timeStr)}`;

  const inlineBtnUrl =
    info.username && info.username.startsWith("@")
      ? `https://t.me/${info.username.slice(1)}`
      : `tg://user?id=${info.userId}`;

  const replyMarkup = {
    inline_keyboard: [
      [
        {
          text: "💬 Мижозга Telegram'дан ёзиш",
          url: inlineBtnUrl,
        },
      ],
    ],
  };

  await Promise.all(
    adminIds.map((adminId) =>
      tgApi(token, "sendMessage", {
        chat_id: adminId,
        text: msgText,
        parse_mode: "HTML",
        reply_markup: replyMarkup,
      })
    )
  );
}
