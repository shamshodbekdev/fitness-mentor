UZ: dict[str, str] = {
    # language
    "lang.choose": "🌐 Tilni tanlang / Выберите язык",
    "lang.changed": "✅ Til o'zgartirildi: O'zbekcha",
    # start
    "start.greeting": (
        "Salom, <b>{name}</b>! 👋\n\n"
        "<b>{app}</b> — shaxsiy murabbiyingiz cho'ntagingizda:\n"
        "• 4 haftalik video-mashg'ulotlar dasturi\n"
        "• Kaloriya va makrolar bilan ovqatlanish rejasi\n"
        "• Sport qo'shimchalari bo'yicha qo'llanma\n\n"
        "Birinchi mashg'ulot — <b>bepul</b>. Boshlash uchun ilovani oching 👇"
    ),
    "start.open_app": "🏋️ Ilovani ochish",
    "start.menu_button": "Ilova",
    # commands
    "cmd.start": "Bosh sahifa",
    "cmd.help": "Yordam",
    "cmd.language": "Tilni o'zgartirish",
    "cmd.support": "Qo'llab-quvvatlash",
    "cmd.admin": "Admin panel",
    "bot.description": (
        "Shaxsiy fitnes murabbiy: mashg'ulot dasturlari, ovqatlanish rejasi va sport "
        "qo'shimchalari bo'yicha qo'llanma. Birinchi mashg'ulot bepul!"
    ),
    "bot.short_description": "Mashg'ulot va ovqatlanish dasturlari. Birinchi mashg'ulot bepul.",
    # help
    "help.text": (
        "<b>Qanday ishlaydi?</b>\n\n"
        "1. «Ilovani ochish» tugmasini bosing va maqsadingizni tanlang.\n"
        "2. Birinchi mashg'ulotni bepul sinab ko'ring.\n"
        "3. To'liq dastur uchun to'lovni amalga oshiring va chekni shu botga yuboring.\n"
        "4. Tasdiqlangandan so'ng barcha kontent umrbod ochiladi.\n\n"
        "/language — tilni o'zgartirish\n/support — murabbiyga yozish"
    ),
    # support
    "support.prompt": "✍️ Savolingizni yozing. Xabaringiz murabbiyga yuboriladi.",
    "support.sent": "✅ Xabaringiz yuborildi. Tez orada javob beramiz.",
    "support.reply_prefix": "💬 <b>Murabbiy javobi:</b>\n\n{text}",
    "support.cancelled": "Bekor qilindi.",
    "support.unavailable": "Hozircha qo'llab-quvvatlash mavjud emas. Keyinroq urinib ko'ring.",
    # receipt
    "receipt.prompt": (
        "🧾 To'lov chekini yuboring: <b>rasm</b> (skrinshot) yoki <b>PDF</b> fayl.\n"
        "Summa: <b>{price} so'm</b>."
    ),
    "receipt.prompt_demo": "\n\n<i>DEMO rejim: istalgan rasmni yuborishingiz mumkin.</i>",
    "receipt.cancel": "❌ Bekor qilish",
    "receipt.bad_type": "⚠️ Faqat rasm (JPG/PNG) yoki PDF fayl qabul qilinadi.",
    "receipt.too_big": "⚠️ Fayl juda katta (maksimum 10 MB).",
    "receipt.received": (
        "✅ Chek qabul qilindi! To'lov <b>tekshirilmoqda</b>.\n"
        "Odatda bu 15 daqiqagacha vaqt oladi. Natija haqida shu yerda xabar beramiz."
    ),
    "receipt.already_pending": "⏳ Sizda tekshirilayotgan to'lov bor. Iltimos, natijani kuting.",
    "receipt.already_paid": "🎉 Sizda allaqachon to'liq kirish huquqi bor!",
    "receipt.duplicate": "⚠️ Bu chek avval yuborilgan. Iltimos, yangi chek yuboring.",
    "receipt.rate_limited": "⏳ Juda ko'p urinish. Birozdan so'ng qayta urinib ko'ring.",
    # payment notifications
    "pay.approved": (
        "🎉 <b>To'lov tasdiqlandi!</b>\n\n"
        "Barcha mashg'ulotlar, ovqatlanish rejasi va Farma bo'limi endi siz uchun ochiq. "
        "Kirish — umrbod. Omad! 💪"
    ),
    "pay.rejected": (
        "❌ <b>To'lov tasdiqlanmadi.</b>\n\nSabab: {reason}\n\n"
        "Savollar bo'lsa, /support orqali yozing yoki chekni qayta yuboring."
    ),
    "pay.open_app": "📱 Ilovani ochish",
    "access.granted": "🎁 Sizga to'liq kirish huquqi berildi! Ilovani ochib, mashg'ulotlarni boshlang.",
    "access.revoked": "Kirish huquqingiz bekor qilindi. Savollar bo'lsa, /support orqali yozing.",
    # reminders
    "reminder.text": "⏰ Mashg'ulot vaqti! Bugungi rejangiz sizni kutmoqda 💪",
    "reminder.button": "▶️ Mashg'ulotni boshlash",
    # errors
    "error.generic": "😔 Nimadir xato ketdi. Iltimos, birozdan so'ng qayta urinib ko'ring.",
    "error.banned": "⛔ Hisobingiz bloklangan.",
    "error.throttled": "⏳ Iltimos, sekinroq.",
    "common.cancel": "Bekor qilish",
    # admin
    "adm.bootstrap_ok": "👑 Siz superadmin bo'ldingiz. Bootstrap kodi bekor qilindi.\n\n/admin — boshqaruv paneli",
    "adm.bootstrap_bad": "⛔ Kod noto'g'ri yoki allaqachon ishlatilgan.",
    "adm.not_admin": "⛔ Bu buyruq faqat adminlar uchun.",
    "adm.menu": "🛠 <b>Admin panel</b>\nRol: {role}\nKutilayotgan to'lovlar: <b>{pending}</b>",
    "adm.btn.stats": "📊 Statistika",
    "adm.btn.pending": "🧾 Kutilayotgan to'lovlar",
    "adm.btn.broadcast": "📣 Xabar yuborish",
    "adm.btn.find": "🔎 Foydalanuvchini topish",
    "adm.btn.web": "🌐 Web-panel",
    "adm.stats": "📊 <b>Statistika</b>\n\n👥 Foydalanuvchilar: <b>{total}</b>\n  bugun: +{today} · 7 kun: +{d7} · 30 kun: +{d30}\n💎 To'laganlar: <b>{paid}</b> (konversiya {conversion}%)\n💰 Daromad: <b>{revenue} so'm</b> (30 kun: {revenue30} so'm)\n🆓 Faol sinov foydalanuvchilari (7 kun): <b>{trial}</b>\n⏳ Kutilayotgan to'lovlar: <b>{pending}</b>",
    "adm.receipt_caption": "🧾 <b>Yangi to'lov #{id}</b> {demo}\n\n👤 {name} {username}\n🆔 <code>{tg_id}</code>\n💰 {amount} so'm\n🕒 {created}",
    "adm.approve": "✅ Tasdiqlash",
    "adm.reject": "❌ Rad etish",
    "adm.reject_reasons_title": "Rad etish sababini tanlang:",
    "adm.reason.custom": "✍️ Boshqa sabab",
    "adm.reason.back": "⬅️ Orqaga",
    "adm.reason_prompt": "✍️ To'lov #{id} uchun rad etish sababini yozing:",
    "adm.decided_approved": "\n\n✅ <b>Tasdiqlandi</b> — {admin}",
    "adm.decided_rejected": "\n\n❌ <b>Rad etildi</b> — {admin}\nSabab: {reason}",
    "adm.already_decided": "Bu to'lov allaqachon ko'rib chiqilgan.",
    "adm.no_pending": "✅ Kutilayotgan to'lovlar yo'q.",
    "adm.find_prompt": "🔎 Foydalanuvchi ID, Telegram ID yoki @username yuboring:",
    "adm.user_not_found": "Foydalanuvchi topilmadi.",
    "adm.user_card": "👤 <b>{name}</b> {username}\n🆔 ID: <code>{id}</code> · TG: <code>{tg_id}</code>\n🌐 Til: {ulang} · Ro'yxatdan: {created}\n💎 Kirish: {access}\n⛔ Bloklangan: {banned}\n🏋️ Bajarilgan mashqlar: {done}",
    "adm.grant": "🎁 Kirish berish",
    "adm.revoke": "🚫 Kirishni olish",
    "adm.ban": "⛔ Bloklash",
    "adm.unban": "♻️ Blokdan chiqarish",
    "adm.done": "✅ Bajarildi.",
    "adm.yes": "ha",
    "adm.no": "yo'q",
    "adm.no_rights": "⛔ Sizda bu amal uchun huquq yo'q.",
    "adm.bc.prompt": "📣 Yuboriladigan xabarni jo'nating (matn, rasm yoki video izoh bilan):",
    "adm.bc.button_prompt": "🔘 Tugma qo'shasizmi? <code>Matn | https://havola</code> ko'rinishida yuboring yoki «O'tkazib yuborish»ni bosing.",
    "adm.bc.skip": "⏭ O'tkazib yuborish",
    "adm.bc.bad_button": "⚠️ Format: <code>Matn | https://havola</code>",
    "adm.bc.segment_prompt": "👥 Kimlarga yuboramiz?",
    "adm.seg.all": "Hammaga",
    "adm.seg.paid": "To'laganlar",
    "adm.seg.unpaid": "To'lamaganlar",
    "adm.seg.lang_uz": "O'zbekcha",
    "adm.seg.lang_ru": "Ruscha",
    "adm.bc.preview": "👆 Oldindan ko'rish. Auditoriya: <b>{count}</b> ta foydalanuvchi.",
    "adm.bc.send": "🚀 Yuborish",
    "adm.bc.cancel": "✖️ Bekor qilish",
    "adm.bc.started": "🚀 Xabar yuborish #{id} boshlandi. Hisobot shu yerda yangilanadi.",
    "adm.bc.progress": "📣 Yuborish #{id}: {sent}/{total} · xato: {failed} · bloklagan: {blocked}",
    "adm.bc.finished": "✅ Yuborish #{id} tugadi: {sent}/{total} · xato: {failed} · bloklagan: {blocked}",
    "adm.support_in": "💬 <b>Qo'llab-quvvatlash</b>\n👤 {name} {username} · <code>{tg_id}</code>\n\n{text}\n\n<i>Javob berish uchun shu xabarga «Reply» qiling.</i>",
    "adm.support_replied": "✅ Javob yuborildi.",
    "adm.error_report": "🚨 <b>Xato</b>: {where}\n<pre>{trace}</pre>",
    "adm.reason.1": "Chek o'qilmaydi",
    "adm.reason.2": "Summa noto'g'ri",
    "adm.reason.3": "To'lov topilmadi",
    "adm.reason.4": "Chek boshqa odamga tegishli",
}
