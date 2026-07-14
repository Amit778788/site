import os
import csv
import io
import requests
from telegram import Update, InlineKeyboardButton, InlineKeyboardMarkup, InputFile
from telegram.ext import Application, CommandHandler, CallbackQueryHandler, MessageHandler, filters, ContextTypes

BOT_TOKEN = os.getenv("BOT_TOKEN", "8899799797:AAHEtVW8hA_X0EtqiTW73A234PJaRBiuo7Y")
OWNER_ID = int(os.getenv("OWNER_ID", "8742742110"))
API_BASE = os.getenv("API_BASE", "http://127.0.0.1:5000")

state = {}

def owner_only(user_id: int) -> bool:
    return user_id == OWNER_ID

def api_get(path):
    return requests.get(f"{API_BASE}{path}", timeout=10)

def api_post(path, payload=None):
    if payload is None:
        return requests.post(f"{API_BASE}{path}", timeout=10)
    return requests.post(f"{API_BASE}{path}", json=payload, timeout=10)

def owner_menu():
    return InlineKeyboardMarkup([
        [InlineKeyboardButton("➕ Add Tournament", callback_data="add_tournament")],
        [InlineKeyboardButton("✏️ Edit Tournament", callback_data="edit_tournament")],
        [InlineKeyboardButton("🗑 Delete Tournament", callback_data="delete_tournament")],
        [InlineKeyboardButton("💳 Approve Payment", callback_data="approve_payment"),
         InlineKeyboardButton("❌ Reject Payment", callback_data="reject_payment")],
        [InlineKeyboardButton("🚪 Set Room ID/Pass", callback_data="set_room")],
        [InlineKeyboardButton("🏆 Add Winner", callback_data="add_winner"),
         InlineKeyboardButton("🧾 Delete Winner", callback_data="delete_winner")],
        [InlineKeyboardButton("📜 Edit Rules", callback_data="edit_rules")],
        [InlineKeyboardButton("📣 Broadcast", callback_data="broadcast")],
        [InlineKeyboardButton("🔧 Maintenance", callback_data="maintenance")],
        [InlineKeyboardButton("📊 Stats", callback_data="stats"),
         InlineKeyboardButton("📁 Export CSV", callback_data="export_csv")],
        [InlineKeyboardButton("🚫 Ban User", callback_data="ban_user"),
         InlineKeyboardButton("✅ Unban User", callback_data="unban_user")],
    ])

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if not owner_only(update.effective_user.id):
        await update.message.reply_text("⛔ Ye bot website owner panel ke liye hai.")
        return
    await update.message.reply_text(
        "👑 Owner Panel\nSelect an option below:",
        reply_markup=owner_menu()
    )

async def panel(update: Update, context: ContextTypes.DEFAULT_TYPE):
    await start(update, context)

async def on_callback(update: Update, context: ContextTypes.DEFAULT_TYPE):
    q = update.callback_query
    await q.answer()

    uid = q.from_user.id
    if not owner_only(uid):
        await q.edit_message_text("Not allowed")
        return

    action = q.data

    if action == "stats":
        try:
            tournaments = api_get("/api/tournaments").json()
            text = f"📊 Live Stats\nTotal Active Tournaments: {len(tournaments)}"
            await q.edit_message_text(text, reply_markup=owner_menu())
        except Exception as e:
            await q.edit_message_text(f"❌ Error: {e}", reply_markup=owner_menu())
        return

    if action == "export_csv":
        try:
            tournaments = api_get("/api/tournaments").json()
            buf = io.StringIO()
            writer = csv.writer(buf)
            writer.writerow(["id", "tournament_code", "title", "mode", "entry_fee", "win_prize", "slots_total", "slots_filled", "date", "time", "status"])
            for t in tournaments:
                writer.writerow([
                    t.get("id"),
                    t.get("tournament_code"),
                    t.get("title"),
                    t.get("mode"),
                    t.get("entry_fee"),
                    t.get("win_prize"),
                    t.get("slots_total"),
                    t.get("slots_filled"),
                    t.get("tournament_date", ""),
                    t.get("tournament_time", ""),
                    t.get("status", "")
                ])
            data = io.BytesIO(buf.getvalue().encode("utf-8"))
            data.name = "tournaments.csv"
            await q.message.reply_document(document=InputFile(data), caption="📁 CSV file ready")
        except Exception as e:
            await q.edit_message_text(f"❌ Export failed: {e}", reply_markup=owner_menu())
        return

    state[uid] = action
    prompts = {
        "add_tournament": "📝 Add Tournament\nSend:\n`Title | Mode | Entry Fee | Win Prize | Total Slots | Date | Time | Countdown ISO(optional)`",
        "edit_tournament": "✏️ Edit Tournament\nSend:\n`Tourney ID | Title | Mode | Entry Fee | Win Prize | Total Slots | Date | Time | Status`",
        "delete_tournament": "🗑 Delete Tournament\nSend only Tournament ID",
        "approve_payment": "💳 Approve Payment\nSend Payment ID",
        "reject_payment": "❌ Reject Payment\nSend Payment ID",
        "set_room": "🚪 Set Room ID/Pass\nSend:\n`Tourney ID | Room ID | Password`",
        "add_winner": "🏆 Add Winner\nSend:\n`Tourney ID | Player Name | Game UID | Prize Money | Image(optional)`",
        "delete_winner": "🧾 Delete Winner\nSend Winner ID",
        "edit_rules": "📜 Edit Rules\nSend new rules text",
        "broadcast": "📣 Broadcast\nSend message text",
        "maintenance": "🔧 Maintenance\nSend `on` or `off`",
        "ban_user": "🚫 Ban User\nSend:\n`Telegram Username | Reason(optional)`",
        "unban_user": "✅ Unban User\nSend Telegram Username",
    }
    await q.edit_message_text(prompts.get(action, "Send data:"), reply_markup=owner_menu())

async def on_text(update: Update, context: ContextTypes.DEFAULT_TYPE):
    uid = update.effective_user.id
    text = update.message.text.strip()

    if not owner_only(uid):
        return

    action = state.get(uid)
    if not action:
        await update.message.reply_text("Use /panel or buttons first.")
        return

    try:
        if action == "add_tournament":
            parts = [p.strip() for p in text.split("|")]
            if len(parts) < 7:
                raise ValueError("Format: Title | Mode | Entry Fee | Win Prize | Total Slots | Date | Time | Countdown ISO(optional)")
            payload = {
                "title": parts[0],
                "mode": parts[1],
                "entry_fee": parts[2],
                "win_prize": parts[3],
                "slots_total": parts[4],
                "date": parts[5],
                "time": parts[6],
                "countdown_end": parts[7] if len(parts) > 7 else ""
            }
            r = api_post("/api/tournament/add", payload)
            await update.message.reply_text(r.json().get("message", "Added"), reply_markup=owner_menu())

        elif action == "edit_tournament":
            parts = [p.strip() for p in text.split("|")]
            if len(parts) < 9:
                raise ValueError("Format: ID | Title | Mode | Entry Fee | Win Prize | Total Slots | Date | Time | Status")
            payload = {
                "title": parts[1],
                "mode": parts[2],
                "entry_fee": parts[3],
                "win_prize": parts[4],
                "slots_total": parts[5],
                "date": parts[6],
                "time": parts[7],
                "status": parts[8]
            }
            r = api_post(f"/api/tournament/edit/{parts[0]}", payload)
            await update.message.reply_text(r.json().get("message", "Updated"), reply_markup=owner_menu())

        elif action == "delete_tournament":
            r = api_post(f"/api/tournament/delete/{text}")
            await update.message.reply_text(r.json().get("message", "Deleted"), reply_markup=owner_menu())

        elif action == "approve_payment":
            r = api_post(f"/api/payment/approve/{text}")
            await update.message.reply_text(r.json().get("message", "Approved"), reply_markup=owner_menu())

        elif action == "reject_payment":
            r = api_post(f"/api/payment/reject/{text}")
            await update.message.reply_text(r.json().get("message", "Rejected"), reply_markup=owner_menu())

        elif action == "set_room":
            parts = [p.strip() for p in text.split("|")]
            if len(parts) < 3:
                raise ValueError("Format: Tourney ID | Room ID | Password")
            r = api_post(f"/api/room/{parts[0]}", {"room_id": parts[1], "room_pass": parts[2]})
            await update.message.reply_text(r.json().get("message", "Room updated"), reply_markup=owner_menu())

        elif action == "add_winner":
            parts = [p.strip() for p in text.split("|")]
            if len(parts) < 4:
                raise ValueError("Format: Tourney ID | Player Name | Game UID | Prize Money | Image(optional)")
            payload = {
                "tournament_id": parts[0],
                "name": parts[1],
                "uid": parts[2],
                "prize": parts[3],
                "image": parts[4] if len(parts) > 4 else ""
            }
            r = api_post("/api/winner", payload)
            await update.message.reply_text(r.json().get("message", "Winner added"), reply_markup=owner_menu())

        elif action == "delete_winner":
            r = api_post(f"/api/winner/delete/{text}")
            await update.message.reply_text(r.json().get("message", "Winner deleted"), reply_markup=owner_menu())

        elif action == "edit_rules":
            r = api_post("/api/rules", {"rules": text})
            await update.message.reply_text(r.json().get("message", "Rules updated"), reply_markup=owner_menu())

        elif action == "broadcast":
            r = api_post("/api/broadcast", {"title": "Admin Update", "message": text})
            await update.message.reply_text(r.json().get("message", "Broadcast sent"), reply_markup=owner_menu())

        elif action == "maintenance":
            val = "on" if text.lower() == "on" else "off"
            r = api_post("/api/maintenance", {"value": val})
            await update.message.reply_text(r.json().get("message", "Maintenance updated"), reply_markup=owner_menu())

        elif action == "ban_user":
            parts = [p.strip() for p in text.split("|")]
            payload = {"telegram_username": parts[0], "reason": parts[1] if len(parts) > 1 else "No reason"}
            r = api_post("/api/ban", payload)
            await update.message.reply_text(r.json().get("message", "Banned"), reply_markup=owner_menu())

        elif action == "unban_user":
            r = api_post("/api/unban", {"telegram_username": text})
            await update.message.reply_text(r.json().get("message", "Unbanned"), reply_markup=owner_menu())

    except Exception as e:
        await update.message.reply_text(f"❌ Error: {e}", reply_markup=owner_menu())
    finally:
        state.pop(uid, None)

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    pass

if __name__ == "__main__":
    application = Application.builder().token(BOT_TOKEN).build()
    application.add_handler(CommandHandler("start", start))
    application.add_handler(CommandHandler("panel", panel))
    application.add_handler(CallbackQueryHandler(on_callback))
    application.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, on_text))
    application.run_polling()