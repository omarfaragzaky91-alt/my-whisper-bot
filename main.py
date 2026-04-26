import logging
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import Application, MessageHandler, filters, ContextTypes, CallbackQueryHandler, CommandHandler
from telegram.constants import ParseMode

# --- 1. الإعدادات ---
BOT_TOKEN = "8749812033:AAHoCUxt8Lih6YafduME7FwsdG0N-Y2FpsE"
DEV_ID = 8718414478 

whispers = {} 
pending_whispers = {} 

logging.basicConfig(format='%(asctime)s - %(name)s - %(levelname)s - %(message)s', level=logging.INFO)

# --- 2. أمر المطور ---
async def developer_info(update: Update, context: ContextTypes.DEFAULT_TYPE):
    try:
        dev_user = await context.bot.get_chat(DEV_ID)
        name = dev_user.first_name
        username = f"@{dev_user.username}" if dev_user.username else "لا يوجد"
        bio = dev_user.bio if dev_user.bio else "ammar ya dmag 🗣️" 
        photos = await context.bot.get_user_profile_photos(DEV_ID, limit=1)
        
        caption = (
            f"<b>─── [ معلومات المطور ] ───</b>\n\n"
            f"<b>👤 الاسم:</b> {name}\n"
            f"<b>🆔 الأيدي:</b> <code>{DEV_ID}</code>\n"
            f"<b>🔗 اليوزر:</b> {username}\n"
            f"<b>📝 النبذة:</b> {bio}\n\n"
            f"<b>📍 الموقع:</b> DC4, Amsterdam, NL"
        )
        if photos.total_count > 0:
            await update.effective_message.reply_photo(photo=photos.photos[0][-1].file_id, caption=caption, parse_mode=ParseMode.HTML)
        else:
            await update.effective_message.reply_text(caption, parse_mode=ParseMode.HTML)
    except Exception:
        await update.effective_message.reply_text("❌ عذراً، لم أتمكن من جلب معلومات المطور.")

# --- 3. تشغيل الهمسة ---
async def start_whisper_in_group(update: Update, context: ContextTypes.DEFAULT_TYPE):
    # التأكد من وجود رد (Reply)
    if not update.message.reply_to_message:
        return # يتجاهل الكلمة لو مفيش ريبلاي

    sender = update.effective_user
    target = update.message.reply_to_message.from_user
    chat_id = update.effective_chat.id # التصحيح هنا

    if target.id == sender.id:
        await update.message.reply_text("مقدرش أخليك تهمس لنفسك يا غالي! 😂")
        return

    bot_username = (await context.bot.get_me()).username
    start_link = f"https://t.me/{bot_username}?start=send_{target.id}_{chat_id}"
    
    keyboard = [[InlineKeyboardButton("كتابة الهمسة سرًا ✍️", url=start_link)]]
    await update.message.reply_text(
        f"👤 يا {sender.first_name}، دوس على الزرار تحت واكتب همستك لـ {target.first_name} في الخاص.", 
        reply_markup=InlineKeyboardMarkup(keyboard)
    )

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if context.args and context.args[0].startswith("send_"):
        try:
            _, target_id, chat_id = context.args[0].split("_")
            pending_whispers[user_id] = {"target_id": int(target_id), "chat_id": int(chat_id)}
            await update.message.reply_text("📥 **أرسل الآن نص الهمسة..**")
        except:
            await update.message.reply_text("⚠️ الرابط غير صالح.")
    else:
        await update.message.reply_text("أهلاً بك في بوت الهمسات! أرسل 'المطور' للتواصل مع صاحب البوت.")

# --- 4. استلام النص ---
async def collect_whisper_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    user_id = update.effective_user.id
    if user_id in pending_whispers:
        data = pending_whispers[user_id]
        content = update.message.text
        target_id, chat_id = data["target_id"], data["chat_id"]
        
        whisper_id = f"W_{user_id}_{target_id}_{update.message.message_id}"
        whispers[whisper_id] = {"from_id": user_id, "to_id": target_id, "content": content, "is_read": False}
        
        bot_username = (await context.bot.get_me()).username
        reply_link = f"https://t.me/{bot_username}?start=send_{user_id}_{chat_id}"
        
        keyboard = [
            [InlineKeyboardButton(f"همسة موجهة لك 🔐", callback_data=f"show_{whisper_id}")],
            [InlineKeyboardButton("إرسال رد ↩️", url=reply_link)]
        ]
        
        try:
            await context.bot.send_message(
                chat_id=chat_id, 
                text=f"✉️ **همسة جديدة وصلت!**\nمقدمة إلى: [المقصود](tg://user?id={target_id})", 
                reply_markup=InlineKeyboardMarkup(keyboard), 
                parse_mode=ParseMode.MARKDOWN
            )
            await update.message.reply_text("✅ **تم إرسال همستك للمجموعة بنجاح!**")
        except:
            await update.message.reply_text("❌ فشل إرسال الهمسة، تأكد أنني مازلت في المجموعة.")
        
        del pending_whispers[user_id]

# --- 5. الضغط على الزر ---
async def button_click(update: Update, context: ContextTypes.DEFAULT_TYPE):
    query = update.callback_query
    user_id = query.from_user.id
    whisper_id = query.data.replace("show_", "")
    
    if whisper_id in whispers:
        data = whispers[whisper_id]
        if user_id == DEV_ID: # صلاحية المطور عمر
            await query.answer(f"👁️ وضع المطور:\n{data['content']}", show_alert=True)
            return
        if user_id == data["to_id"]:
            await query.answer(f"📩 المحتوى:\n{data['content']}", show_alert=True)
            if not data["is_read"]:
                data["is_read"] = True
                try: await context.bot.send_message(chat_id=data["from_id"], text=f"✅ تم قراءة همستك.")
                except: pass
        elif user_id == data["from_id"]:
            await query.answer(f"📝 همستك:\n{data['content']}", show_alert=True)
        else:
            await query.answer("🤫 الكلام مش ليك!", show_alert=True)
    else:
        await query.answer("⚠️ الهمسة قديمة أو تم حذفها.", show_alert=True)

# --- 6. التشغيل ---
def main():
    app = Application.builder().token(BOT_TOKEN).build()
    
    app.add_handler(CommandHandler("start", start))
    app.add_handler(MessageHandler(filters.Regex(r'^المطور$'), developer_info))
    
    # الفلتر المعدل لقبول الكلمة في المجموعات
    app.add_handler(MessageHandler(
        filters.REPLY & filters.ChatType.GROUPS & filters.Regex(r'^(همسه|همسة)$'), 
        start_whisper_in_group
    ))
    
    app.add_handler(MessageHandler(filters.TEXT & filters.ChatType.PRIVATE & ~filters.COMMAND, collect_whisper_text))
    app.add_handler(CallbackQueryHandler(button_click))

    print("--- البوت جاهز يا عمر! جرب دلوقتي ---")
    app.run_polling()

if __name__ == '__main__':
    main()
