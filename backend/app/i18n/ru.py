RU: dict[str, str] = {
    # language
    "lang.choose": "🌐 Tilni tanlang / Выберите язык",
    "lang.changed": "✅ Язык изменён: Русский",
    # start
    "start.greeting": (
        "Привет, <b>{name}</b>! 👋\n\n"
        "<b>{app}</b> — персональный тренер у вас в кармане:\n"
        "• 4-недельная программа видеотренировок\n"
        "• План питания с калориями и БЖУ\n"
        "• Гид по спортивным добавкам\n\n"
        "Первая тренировка — <b>бесплатно</b>. Откройте приложение, чтобы начать 👇"
    ),
    "start.open_app": "🏋️ Открыть приложение",
    "start.menu_button": "Приложение",
    # commands
    "cmd.start": "Главная",
    "cmd.help": "Помощь",
    "cmd.language": "Сменить язык",
    "cmd.support": "Поддержка",
    "cmd.admin": "Админ-панель",
    "cmd.panel": "Админ-панель (внутри Telegram)",
    "bot.description": (
        "Персональный фитнес-тренер: программы тренировок, план питания и гид по "
        "спортивным добавкам. Первая тренировка бесплатно!"
    ),
    "bot.short_description": "Программы тренировок и питания. Первая тренировка бесплатно.",
    # help
    "help.text": (
        "<b>Как это работает?</b>\n\n"
        "1. Нажмите «Открыть приложение» и выберите цель.\n"
        "2. Попробуйте первую тренировку бесплатно.\n"
        "3. Для полной программы оплатите и отправьте чек в этот бот.\n"
        "4. После подтверждения весь контент открывается навсегда.\n\n"
        "/language — сменить язык\n/support — написать тренеру"
    ),
    # support
    "support.prompt": "✍️ Напишите ваш вопрос. Сообщение будет отправлено тренеру.",
    "support.sent": "✅ Сообщение отправлено. Скоро ответим.",
    "support.reply_prefix": "💬 <b>Ответ тренера:</b>\n\n{text}",
    "support.cancelled": "Отменено.",
    "support.unavailable": "Поддержка сейчас недоступна. Попробуйте позже.",
    # receipt
    "receipt.prompt": (
        "🧾 Отправьте чек об оплате: <b>фото</b> (скриншот) или <b>PDF</b>-файл.\n"
        "Сумма: <b>{price} сум</b>."
    ),
    "receipt.prompt_demo": "\n\n<i>DEMO-режим: можно отправить любое изображение.</i>",
    "receipt.cancel": "❌ Отмена",
    "receipt.bad_type": "⚠️ Принимаются только изображения (JPG/PNG) или PDF.",
    "receipt.too_big": "⚠️ Файл слишком большой (максимум 10 МБ).",
    "receipt.received": (
        "✅ Чек получен! Оплата <b>проверяется</b>.\n"
        "Обычно это занимает до 15 минут. Мы сообщим результат здесь."
    ),
    "receipt.already_pending": "⏳ У вас уже есть платёж на проверке. Пожалуйста, дождитесь результата.",
    "receipt.already_paid": "🎉 У вас уже есть полный доступ!",
    "receipt.duplicate": "⚠️ Этот чек уже отправлялся. Пожалуйста, отправьте новый.",
    "receipt.rate_limited": "⏳ Слишком много попыток. Попробуйте чуть позже.",
    # payment notifications
    "pay.approved": (
        "🎉 <b>Оплата подтверждена!</b>\n\n"
        "Все тренировки, план питания и раздел «Фарма» теперь открыты. "
        "Доступ — навсегда. Удачи! 💪"
    ),
    "pay.rejected": (
        "❌ <b>Оплата не подтверждена.</b>\n\nПричина: {reason}\n\n"
        "Если есть вопросы, напишите в /support или отправьте чек повторно."
    ),
    "pay.open_app": "📱 Открыть приложение",
    "access.granted": "🎁 Вам открыт полный доступ! Откройте приложение и начните тренировки.",
    "access.revoked": "Ваш доступ был отозван. Если есть вопросы, напишите в /support.",
    # reminders
    "reminder.text": "⏰ Время тренировки! Ваш план на сегодня ждёт 💪",
    "reminder.button": "▶️ Начать тренировку",
    # errors
    "error.generic": "😔 Что-то пошло не так. Пожалуйста, попробуйте позже.",
    "error.banned": "⛔ Ваш аккаунт заблокирован.",
    "error.throttled": "⏳ Пожалуйста, помедленнее.",
    "common.cancel": "Отмена",
    # admin
    "adm.bootstrap_ok": "👑 Вы стали суперадмином. Bootstrap-код аннулирован.\n\n/admin — панель управления",
    "adm.bootstrap_bad": "⛔ Неверный или уже использованный код.",
    "adm.not_admin": "⛔ Команда доступна только администраторам.",
    "adm.menu": "🛠 <b>Админ-панель</b>\nРоль: {role}\nПлатежей на проверке: <b>{pending}</b>",
    "adm.btn.stats": "📊 Статистика",
    "adm.btn.pending": "🧾 Платежи на проверке",
    "adm.btn.broadcast": "📣 Рассылка",
    "adm.btn.find": "🔎 Найти пользователя",
    "adm.btn.web": "🌐 Веб-панель",
    "adm.btn.panel": "🛠 Открыть панель",
    "adm.panel": "🛠 <b>Админ-панель</b>\nРоль: {role} · Платежей на проверке: <b>{pending}</b>\n\nПанель откроется прямо здесь, в Telegram. Пароль не нужен.",
    "adm.stats": "📊 <b>Статистика</b>\n\n👥 Пользователи: <b>{total}</b>\n  сегодня: +{today} · 7 дней: +{d7} · 30 дней: +{d30}\n💎 Оплатили: <b>{paid}</b> (конверсия {conversion}%)\n💰 Выручка: <b>{revenue} сум</b> (30 дней: {revenue30} сум)\n🆓 Активные на пробном (7 дней): <b>{trial}</b>\n⏳ Платежей на проверке: <b>{pending}</b>",
    "adm.receipt_caption": "🧾 <b>Новый платёж #{id}</b> {demo}\n\n👤 {name} {username}\n🆔 <code>{tg_id}</code>\n💰 {amount} сум\n🕒 {created}",
    "adm.approve": "✅ Подтвердить",
    "adm.reject": "❌ Отклонить",
    "adm.reject_reasons_title": "Выберите причину отказа:",
    "adm.reason.custom": "✍️ Другая причина",
    "adm.reason.back": "⬅️ Назад",
    "adm.reason_prompt": "✍️ Напишите причину отказа для платежа #{id}:",
    "adm.decided_approved": "\n\n✅ <b>Подтверждён</b> — {admin}",
    "adm.decided_rejected": "\n\n❌ <b>Отклонён</b> — {admin}\nПричина: {reason}",
    "adm.already_decided": "Этот платёж уже обработан.",
    "adm.no_pending": "✅ Платежей на проверке нет.",
    "adm.find_prompt": "🔎 Отправьте ID, Telegram ID или @username пользователя:",
    "adm.user_not_found": "Пользователь не найден.",
    "adm.user_card": "👤 <b>{name}</b> {username}\n🆔 ID: <code>{id}</code> · TG: <code>{tg_id}</code>\n🌐 Язык: {ulang} · Регистрация: {created}\n💎 Доступ: {access}\n⛔ Заблокирован: {banned}\n🏋️ Выполнено упражнений: {done}",
    "adm.grant": "🎁 Выдать доступ",
    "adm.revoke": "🚫 Забрать доступ",
    "adm.ban": "⛔ Заблокировать",
    "adm.unban": "♻️ Разблокировать",
    "adm.done": "✅ Готово.",
    "adm.yes": "да",
    "adm.no": "нет",
    "adm.no_rights": "⛔ У вас нет прав на это действие.",
    "adm.bc.prompt": "📣 Отправьте сообщение для рассылки (текст, фото или видео с подписью):",
    "adm.bc.button_prompt": "🔘 Добавить кнопку? Отправьте <code>Текст | https://ссылка</code> или нажмите «Пропустить».",
    "adm.bc.skip": "⏭ Пропустить",
    "adm.bc.bad_button": "⚠️ Формат: <code>Текст | https://ссылка</code>",
    "adm.bc.segment_prompt": "👥 Кому отправляем?",
    "adm.seg.all": "Всем",
    "adm.seg.paid": "Оплатившим",
    "adm.seg.unpaid": "Не оплатившим",
    "adm.seg.lang_uz": "Узбекский",
    "adm.seg.lang_ru": "Русский",
    "adm.bc.preview": "👆 Предпросмотр. Аудитория: <b>{count}</b> пользователей.",
    "adm.bc.send": "🚀 Отправить",
    "adm.bc.cancel": "✖️ Отмена",
    "adm.bc.started": "🚀 Рассылка #{id} запущена. Отчёт будет обновляться здесь.",
    "adm.bc.progress": "📣 Рассылка #{id}: {sent}/{total} · ошибки: {failed} · заблокировали: {blocked}",
    "adm.bc.finished": "✅ Рассылка #{id} завершена: {sent}/{total} · ошибки: {failed} · заблокировали: {blocked}",
    "adm.support_in": "💬 <b>Поддержка</b>\n👤 {name} {username} · <code>{tg_id}</code>\n\n{text}\n\n<i>Чтобы ответить, сделайте «Reply» на это сообщение.</i>",
    "adm.support_replied": "✅ Ответ отправлен.",
    "adm.error_report": "🚨 <b>Ошибка</b>: {where}\n<pre>{trace}</pre>",
    "adm.reason.1": "Чек не читается",
    "adm.reason.2": "Неверная сумма",
    "adm.reason.3": "Платёж не найден",
    "adm.reason.4": "Чек принадлежит другому человеку",
}
