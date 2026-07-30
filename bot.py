from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    CallbackQueryHandler, filters, ContextTypes
)
from pypdf import PdfReader
import io
import re
import os

TOKEN = "8923423247:AAFnTkB1El_sbpayH0Z0G6HQYXK63ptc_TU"
ADMIN = os.getenv("Bot_Token")
RECORDS = []

FA_DIGITS = "۰۱۲۳۴۵۶۷۸۹"
EN_DIGITS = "0123456789"

def fix_digits(s: str) -> str:
    return s.translate(str.maketrans(FA_DIGITS, EN_DIGITS))

def norm(s: str) -> str:
    if not s:
        return ""
    s = s.replace("ك", "ک").replace("ي", "ی")
    s = fix_digits(s)
    s = re.sub(r"\s+", " ", s).strip()
    return s.lower()

def is_admin(update: Update) -> bool:
    u = update.effective_user.username or ""
    return u.lower() == ADMIN.lower()

TIME_RE = re.compile(r"(\d{1,2}:\d{2})\s*تا\s*(\d{1,2}:\d{2})")

def parse_pdf(data: bytes):
    reader = PdfReader(io.BytesIO(data))
    full_text = ""
    for page in reader.pages:
        full_text += (page.extract_text() or "") + "\n"

    
    text = fix_digits(full_text).replace("ك", "ک").replace("ي", "ی")
    
    
    text = re.sub(r"(\d{1,2}:\d{2})\s*\n+\s*تا\s*\n+\s*(\d{1,2}:\d{2})", r"\1 تا \2", text)
    text = re.sub(r"(\d{1,2}:\d{2}\s*تا)\s*\n+\s*(\d{1,2}:\d{2})", r"\1 \2", text)

    lines = [l.strip() for l in text.split("\n") if l.strip()]
    recs = []
    buffer = []

    for line in lines:
        if line in ["آدرس", "ساعت قطعی برق", "ساعت", "قطعی برق", "|"]:
            continue

        m = TIME_RE.search(line)
        if m:
            time_val = f"{m.group(1)} تا {m.group(2)}"
            
            extra_addr = line.replace(m.group(0), "").replace("|", "").strip()
            if extra_addr and extra_addr not in ["آدرس", "ساعت قطعی برق"]:
                buffer.append(extra_addr)

            full_addr = " ".join(buffer).strip()
            full_addr = re.sub(r"\s+", " ", full_addr)

            if full_addr:
                recs.append({"time": time_val, "address": full_addr})
            buffer = []
        else:
            clean_l = line.replace("|", "").strip()
            if clean_l and clean_l not in ["آدرس", "ساعت قطعی برق"]:
                buffer.append(clean_l)

    return recs

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await update.message.reply_text("لطفا نام مکان مورد نظر را وارد کنید")

async def upload(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("دسترسی غیرمجاز")
        return
    await update.message.reply_text("لطفا فایل PDF زمانبندی را ارسال کنید.")

async def doc_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        return
    doc = update.message.document
    if not doc or not doc.file_name.lower().endswith(".pdf"):
        return
    f = await doc.get_file()
    b = await f.download_as_bytearray()
    global RECORDS
    RECORDS = parse_pdf(bytes(b))
    await update.message.reply_text(f"فایل با موفقیت پردازش شد.\nتعداد رکوردهای استخراج شده: {len(RECORDS)}")

async def delete_cmd(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not is_admin(update):
        await update.message.reply_text("دسترسی غیرمجاز")
        return
    kb = [[InlineKeyboardButton("🗑 حذف کل زمان‌بندی‌ها", callback_data="del_all")]]
    await update.message.reply_text(f"تعداد رکوردهای ذخیره شده: {len(RECORDS)}", reply_markup=InlineKeyboardMarkup(kb))

async def delete_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()
    if q.data == "del_all":
        global RECORDS
        RECORDS = []
        await q.edit_message_text("تمامی زمانبندی‌ها پاک شدند.")

async def search(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not RECORDS:
        await update.message.reply_text("هنوز زمانبندی تنظیم نشده است.")
        return
    query = norm(update.message.text)
    matches = [r for r in RECORDS if query in norm(r["address"])]
    if matches:
        out = "".join(f"⏰ {r['time']}\n📍 {r['address']}\n\n" for r in matches)
        await update.message.reply_text(out.strip())
    else:
        await update.message.reply_text("مکان مورد نظر یافت نشد.")

def main():
    app = ApplicationBuilder().token(TOKEN).build()
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("upload", upload))
    app.add_handler(CommandHandler("delete", delete_cmd))
    app.add_handler(MessageHandler(filters.Document.PDF, doc_handler))
    app.add_handler(CallbackQueryHandler(delete_callback, pattern="^del_all$"))
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, search))
    app.run_polling()

if __name__ == "__main__":
    main()