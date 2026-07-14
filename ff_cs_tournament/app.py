import os
import random
import requests
from datetime import datetime, timezone
from flask import Flask, render_template, request, jsonify
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SECRET_KEY"] = os.getenv("SECRET_KEY", "change-me")
app.config["SQLALCHEMY_DATABASE_URI"] = os.getenv(
    "DATABASE_URL",
    "mysql+pymysql://root:@localhost/ff_cs_tournament"
)
app.config["SQLALCHEMY_TRACK_MODIFICATIONS"] = False

db = SQLAlchemy(app)

BOT_TOKEN = os.getenv("BOT_TOKEN", "8899799797:AAHEtVW8hA_X0EtqiTW73A234PJaRBiuo7Y")
OWNER_CHAT_ID = os.getenv("OWNER_CHAT_ID", "8742742110")

def send_telegram_message(text):
    if not BOT_TOKEN or not OWNER_CHAT_ID:
        return False
    try:
        url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
        requests.post(url, json={"chat_id": OWNER_CHAT_ID, "text": text}, timeout=10)
        return True
    except Exception:
        return False

def generate_tournament_code():
    while True:
        code = random.randint(10**12, 10**13 - 1)
        if not Tournament.query.filter_by(tournament_code=code).first():
            return code

def safe_int(value, default=0):
    try:
        return int(value)
    except Exception:
        return default

class Admin(db.Model):
    __tablename__ = "admins"
    id = db.Column(db.Integer, primary_key=True)
    telegram_id = db.Column(db.BigInteger, unique=True, nullable=False)
    username = db.Column(db.String(100), nullable=True)
    name = db.Column(db.String(120), nullable=False)
    role = db.Column(db.String(50), default="owner")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class User(db.Model):
    __tablename__ = "users"
    id = db.Column(db.Integer, primary_key=True)
    player_name = db.Column(db.String(120), nullable=False)
    game_uid = db.Column(db.String(80), nullable=False)
    telegram_username = db.Column(db.String(100), unique=True, nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    banned = db.Column(db.Boolean, default=False)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Tournament(db.Model):
    __tablename__ = "tournaments"
    id = db.Column(db.Integer, primary_key=True)
    tournament_code = db.Column(db.BigInteger, unique=True, nullable=False, default=generate_tournament_code)
    title = db.Column(db.String(150), nullable=False)
    mode = db.Column(db.String(50), nullable=False)
    entry_fee = db.Column(db.Integer, nullable=False)
    win_prize = db.Column(db.Integer, nullable=False)
    slots_total = db.Column(db.Integer, nullable=False)
    slots_filled = db.Column(db.Integer, default=0)
    tournament_date = db.Column(db.String(30), nullable=False)
    tournament_time = db.Column(db.String(30), nullable=False)
    countdown_end = db.Column(db.DateTime, nullable=True)
    room_id = db.Column(db.String(100), nullable=True)
    room_pass = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(30), default="active")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Registration(db.Model):
    __tablename__ = "registrations"
    id = db.Column(db.Integer, primary_key=True)
    tournament_id = db.Column(db.Integer, db.ForeignKey("tournaments.id"), nullable=False)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    player_name = db.Column(db.String(120), nullable=False)
    game_uid = db.Column(db.String(80), nullable=False)
    telegram_username = db.Column(db.String(100), nullable=False)
    phone = db.Column(db.String(20), nullable=True)
    payment_status = db.Column(db.String(20), default="pending")
    room_status = db.Column(db.String(20), default="waiting")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    tournament = db.relationship("Tournament", backref=db.backref("registrations", lazy=True))
    user = db.relationship("User", backref=db.backref("registrations", lazy=True))

class Payment(db.Model):
    __tablename__ = "payments"
    id = db.Column(db.Integer, primary_key=True)
    registration_id = db.Column(db.Integer, db.ForeignKey("registrations.id"), nullable=False)
    amount = db.Column(db.Integer, nullable=False)
    method = db.Column(db.String(50), default="qr")
    status = db.Column(db.String(20), default="pending")
    txn_ref = db.Column(db.String(150), nullable=True)
    proof_image = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    registration = db.relationship("Registration", backref=db.backref("payments", lazy=True))

class Match(db.Model):
    __tablename__ = "matches"
    id = db.Column(db.Integer, primary_key=True)
    tournament_id = db.Column(db.Integer, db.ForeignKey("tournaments.id"), nullable=False)
    round_name = db.Column(db.String(100), nullable=True)
    room_id = db.Column(db.String(100), nullable=True)
    room_pass = db.Column(db.String(100), nullable=True)
    status = db.Column(db.String(20), default="upcoming")
    start_time = db.Column(db.DateTime, nullable=True)
    end_time = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    tournament = db.relationship("Tournament", backref=db.backref("matches", lazy=True))

class Winner(db.Model):
    __tablename__ = "winners"
    id = db.Column(db.Integer, primary_key=True)
    tournament_id = db.Column(db.Integer, db.ForeignKey("tournaments.id"), nullable=False)
    name = db.Column(db.String(120), nullable=False)
    uid = db.Column(db.String(80), nullable=False)
    prize = db.Column(db.String(50), nullable=False)
    image = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))
    tournament = db.relationship("Tournament", backref=db.backref("winners", lazy=True))

class Setting(db.Model):
    __tablename__ = "settings"
    key = db.Column(db.String(80), primary_key=True)
    value = db.Column(db.Text, nullable=False)

class Notification(db.Model):
    __tablename__ = "notifications"
    id = db.Column(db.Integer, primary_key=True)
    telegram_username = db.Column(db.String(100), nullable=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True)
    message = db.Column(db.Text, nullable=False)
    read_status = db.Column(db.String(20), default="unread")
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class Broadcast(db.Model):
    __tablename__ = "broadcasts"
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(150), nullable=False)
    message = db.Column(db.Text, nullable=False)
    media_url = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class BannedUser(db.Model):
    __tablename__ = "banned_users"
    id = db.Column(db.Integer, primary_key=True)
    telegram_username = db.Column(db.String(100), unique=True, nullable=False)
    reason = db.Column(db.String(255), nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

class ActivityLog(db.Model):
    __tablename__ = "activity_logs"
    id = db.Column(db.Integer, primary_key=True)
    actor = db.Column(db.String(100), nullable=False)
    action = db.Column(db.String(150), nullable=False)
    details = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, default=lambda: datetime.now(timezone.utc))

with app.app_context():
    db.create_all()
    defaults = [
        ("maintenance", "off"),
        ("rules", "Fair play only. No hack, no abuse, no emulator if restricted."),
        ("telegram_group", "https://t.me/your_group"),
        ("telegram_bot", "https://t.me/your_bot"),
    ]
    for k, v in defaults:
        if not db.session.get(Setting, k):
            db.session.add(Setting(key=k, value=v))
    db.session.commit()

def log_action(actor, action, details=""):
    db.session.add(ActivityLog(actor=actor, action=action, details=details))
    db.session.commit()

def get_payload():
    data = request.get_json(silent=True)
    if data is None:
        data = request.form.to_dict()
    return data or {}

@app.route("/")
def home():
    tournaments = Tournament.query.filter(Tournament.status != "deleted").order_by(Tournament.id.desc()).all()
    winners = Winner.query.order_by(Winner.id.desc()).limit(6).all()
    live_count = Registration.query.filter_by(payment_status="approved").count()
    return render_template("index.html", tournaments=tournaments, winners=winners, live_count=live_count)

@app.route("/tournament")
def tournament_page():
    tournaments = Tournament.query.filter(Tournament.status != "deleted").order_by(Tournament.id.desc()).all()
    return render_template("tournament.html", tournaments=tournaments)

@app.route("/winners")
def winners_page():
    winners = Winner.query.order_by(Winner.id.desc()).all()
    return render_template("winners.html", winners=winners)

@app.route("/rules")
def rules_page():
    rules = db.session.get(Setting, "rules")
    return render_template("rules.html", rules=rules.value if rules else "")

@app.route("/contact")
def contact_page():
    group = db.session.get(Setting, "telegram_group")
    bot = db.session.get(Setting, "telegram_bot")
    return render_template("contact.html", group=group.value if group else "", bot=bot.value if bot else "")

@app.route("/user/<username>")
def user_panel(username):
    regs = Registration.query.filter_by(telegram_username=username.lower()).order_by(Registration.id.desc()).all()
    return render_template("user_panel.html", regs=regs)

@app.route("/api/tournaments")
def api_tournaments():
    rows = Tournament.query.filter(Tournament.status != "deleted").order_by(Tournament.id.desc()).all()
    return jsonify([{
        "id": t.id,
        "tournament_code": t.tournament_code,
        "title": t.title,
        "mode": t.mode,
        "entry_fee": t.entry_fee,
        "win_prize": t.win_prize,
        "slots_total": t.slots_total,
        "slots_filled": t.slots_filled,
        "tournament_date": t.tournament_date,
        "tournament_time": t.tournament_time,
        "countdown_end": t.countdown_end.isoformat() if t.countdown_end else None,
        "room_id": t.room_id,
        "room_pass": t.room_pass,
        "status": t.status
    } for t in rows])

@app.route("/api/tournament/add", methods=["POST"])
def api_add_tournament():
    data = get_payload()
    try:
        t = Tournament(
            title=data.get("title", "").strip(),
            mode=data.get("mode", "").strip(),
            entry_fee=safe_int(data.get("entry_fee")),
            win_prize=safe_int(data.get("win_prize")),
            slots_total=safe_int(data.get("slots_total")),
            tournament_date=data.get("date", "").strip(),
            tournament_time=data.get("time", "").strip()
        )
        cd = data.get("countdown_end", "").strip()
        if cd:
            try:
                t.countdown_end = datetime.fromisoformat(cd)
            except Exception:
                pass
        db.session.add(t)
        db.session.commit()
        send_telegram_message(f"🚨 NEW TOURNAMENT ADDED\nTitle: {t.title}\nID: {t.tournament_code}\nEntry: ₹{t.entry_fee}")
        log_action("bot", "tournament_add", f"{t.title} | {t.tournament_code}")
        return jsonify({"ok": True, "message": "Tournament mast add ho gaya!", "tournament_code": t.tournament_code})
    except Exception as e:
        db.session.rollback()
        return jsonify({"ok": False, "message": f"Error in DB: {e}"}), 500

# Fix 1: Checking both ID and Tournament Code
@app.route("/api/tournament/edit/<int:t_id>", methods=["POST"])
def api_edit_tournament(t_id):
    t = Tournament.query.filter((Tournament.id == t_id) | (Tournament.tournament_code == t_id)).first()
    if not t:
        return jsonify({"ok": False, "message": f"Tournament ID {t_id} nahi mila"}), 404
    data = get_payload()
    t.title = data.get("title", t.title)
    t.mode = data.get("mode", t.mode)
    t.entry_fee = safe_int(data.get("entry_fee", t.entry_fee))
    t.win_prize = safe_int(data.get("win_prize", t.win_prize))
    t.slots_total = safe_int(data.get("slots_total", t.slots_total))
    t.tournament_date = data.get("date", t.tournament_date)
    t.tournament_time = data.get("time", t.tournament_time)
    t.status = data.get("status", t.status)
    db.session.commit()
    return jsonify({"ok": True, "message": "Tournament update ho gaya!"})

# Fix 2: Checking both ID and Tournament Code
@app.route("/api/tournament/delete/<int:t_id>", methods=["POST"])
def api_delete_tournament(t_id):
    t = Tournament.query.filter((Tournament.id == t_id) | (Tournament.tournament_code == t_id)).first()
    if not t:
        return jsonify({"ok": False, "message": f"Tournament ID {t_id} nahi mila"}), 404
    t.status = "deleted"
    db.session.commit()
    return jsonify({"ok": True, "message": "Tournament delete ho gaya!"})

@app.route("/api/register", methods=["POST"])
def register_user():
    data = get_payload()
    username = str(data.get("telegram_username", "")).strip().lower()
    if not username:
        return jsonify({"ok": False, "message": "Telegram username required"}), 400
    if BannedUser.query.filter_by(telegram_username=username).first():
        return jsonify({"ok": False, "message": "User banned"}), 403
    user = User.query.filter_by(telegram_username=username).first()
    if not user:
        user = User(
            player_name=data.get("player_name", ""),
            game_uid=data.get("game_uid", ""),
            telegram_username=username,
            phone=data.get("phone")
        )
        db.session.add(user)
        db.session.flush()
        
    tid = safe_int(data.get("tournament_id"))
    # Fix 3: Allow users to register using the 13 digit code
    t = Tournament.query.filter((Tournament.id == tid) | (Tournament.tournament_code == tid)).first()
    if not t or t.status == "deleted":
        return jsonify({"ok": False, "message": "Tournament not found"}), 404
        
    if t.slots_filled >= t.slots_total:
        t.status = "full"
        db.session.commit()
        return jsonify({"ok": False, "message": "Room full"}), 400
        
    existing = Registration.query.filter_by(tournament_id=t.id, telegram_username=username).first()
    if existing:
        return jsonify({"ok": False, "message": "Already joined"}), 400
        
    reg = Registration(
        tournament_id=t.id,
        user_id=user.id,
        player_name=data.get("player_name", ""),
        game_uid=data.get("game_uid", ""),
        telegram_username=username,
        phone=data.get("phone"),
        payment_status="pending",
        room_status="waiting"
    )
    t.slots_filled += 1
    if t.slots_filled >= t.slots_total:
        t.status = "full"
    db.session.add(reg)
    db.session.commit()
    send_telegram_message(
        f"🚨 NEW JOIN ALERT\nUser: @{username}\nName: {reg.player_name}\nUID: {reg.game_uid}\nTournament: {t.title}\nTournament Code: {t.tournament_code}"
    )
    log_action(username, "register", f"Tournament {t.id}")
    return jsonify({"ok": True, "registration_id": reg.id, "message": "Registered, go to payment"})

@app.route("/api/payment", methods=["POST"])
def payment_submit():
    data = get_payload()
    reg = db.session.get(Registration, safe_int(data.get("registration_id")))
    if not reg:
        return jsonify({"ok": False, "message": "Registration not found"}), 404
    pay = Payment(
        registration_id=reg.id,
        amount=safe_int(data.get("amount")),
        method="qr",
        status="pending",
        txn_ref=data.get("txn_ref", ""),
        proof_image=data.get("proof_image", "")
    )
    reg.payment_status = "pending"
    db.session.add(pay)
    db.session.commit()
    send_telegram_message(
        f"💸 PAYMENT SUBMITTED\nUser: @{reg.telegram_username}\nName: {reg.player_name}\nUID: {reg.game_uid}\nAmount: ₹{pay.amount}\nReg ID: {reg.id}\nStatus: Pending"
    )
    log_action(reg.telegram_username, "payment_submitted", f"Reg {reg.id}")
    return jsonify({"ok": True, "message": "Payment submitted"})

@app.route("/api/payment/approve/<int:payment_id>", methods=["POST"])
def approve_payment(payment_id):
    pay = db.session.get(Payment, payment_id)
    if not pay:
        return jsonify({"ok": False, "message": "Payment not found"}), 404
    pay.status = "approved"
    pay.registration.payment_status = "approved"
    pay.registration.room_status = "approved"
    db.session.commit()
    send_telegram_message(
        f"✅ PAYMENT APPROVED\nUser: @{pay.registration.telegram_username}\nName: {pay.registration.player_name}\nReg ID: {pay.registration.id}\nPayment ID: {pay.id}"
    )
    log_action("owner", "payment_approved", f"Payment {payment_id}")
    return jsonify({"ok": True, "message": "Approved"})

@app.route("/api/payment/reject/<int:payment_id>", methods=["POST"])
def reject_payment(payment_id):
    pay = db.session.get(Payment, payment_id)
    if not pay:
        return jsonify({"ok": False, "message": "Payment not found"}), 404
    pay.status = "rejected"
    pay.registration.payment_status = "rejected"
    pay.registration.room_status = "waiting"
    db.session.commit()
    send_telegram_message(
        f"❌ PAYMENT REJECTED\nUser: @{pay.registration.telegram_username}\nName: {pay.registration.player_name}\nReg ID: {pay.registration.id}\nPayment ID: {pay.id}"
    )
    log_action("owner", "payment_rejected", f"Payment {payment_id}")
    return jsonify({"ok": True, "message": "Rejected"})

# Fix 4: Set Room by checking both IDs
@app.route("/api/room/<int:tournament_id>", methods=["POST"])
def set_room(tournament_id):
    t = Tournament.query.filter((Tournament.id == tournament_id) | (Tournament.tournament_code == tournament_id)).first()
    if not t:
        return jsonify({"ok": False, "message": f"Tournament ID {tournament_id} not found"}), 404
    data = get_payload()
    t.room_id = data.get("room_id")
    t.room_pass = data.get("room_pass")
    t.status = "room_sent"
    for r in t.registrations:
        if r.payment_status == "approved":
            r.room_status = "sent"
            db.session.add(Notification(
                telegram_username=r.telegram_username,
                user_id=r.user_id,
                message=f"Room sent for {t.title}. Room ID: {t.room_id}, Password: {t.room_pass}"
            ))
    db.session.commit()
    send_telegram_message(
        f"🎮 ROOM UPDATE\nTournament: {t.title}\nCode: {t.tournament_code}\nRoom ID: {t.room_id}\nPass: {t.room_pass}"
    )
    log_action("owner", "room_updated", f"Tournament {t.id}")
    return jsonify({"ok": True, "message": "Room updated"})

# Fix 5: Add winner by checking both IDs
@app.route("/api/winner", methods=["POST"])
def add_winner():
    data = get_payload()
    tid = safe_int(data.get("tournament_id"))
    t = Tournament.query.filter((Tournament.id == tid) | (Tournament.tournament_code == tid)).first()
    if not t:
         return jsonify({"ok": False, "message": "Tournament ID not found"}), 404
    
    w = Winner(
        tournament_id=t.id, # Save primary key internally
        name=data.get("name", ""),
        uid=data.get("uid", ""),
        prize=data.get("prize", ""),
        image=data.get("image")
    )
    db.session.add(w)
    db.session.commit()
    log_action("owner", "winner_added", f"Tournament {w.tournament_id}")
    return jsonify({"ok": True, "message": "Winner added", "id": w.id})

@app.route("/api/winner/delete/<int:winner_id>", methods=["POST"])
def delete_winner(winner_id):
    w = db.session.get(Winner, winner_id)
    if not w:
        return jsonify({"ok": False, "message": "Winner ID not found"}), 404
    db.session.delete(w)
    db.session.commit()
    return jsonify({"ok": True, "message": "Winner removed"})

@app.route("/api/rules", methods=["GET", "POST"])
def rules_api():
    if request.method == "GET":
        s = db.session.get(Setting, "rules")
        return jsonify({"rules": s.value if s else ""})
    data = get_payload()
    s = db.session.get(Setting, "rules")
    s.value = data.get("rules", s.value if s else "")
    db.session.commit()
    log_action("owner", "rules_updated", "")
    return jsonify({"ok": True, "message": "Rules updated"})

@app.route("/api/maintenance", methods=["POST"])
def maintenance():
    data = get_payload()
    s = db.session.get(Setting, "maintenance")
    s.value = data.get("value", "off")
    db.session.commit()
    log_action("owner", "maintenance", s.value)
    return jsonify({"ok": True, "message": f"Maintenance {s.value}"})

@app.route("/api/broadcast", methods=["POST"])
def api_broadcast():
    data = get_payload()
    b = Broadcast(
        title=data.get("title", "Broadcast"),
        message=data.get("message", ""),
        media_url=data.get("media_url")
    )
    db.session.add(b)
    db.session.commit()
    return jsonify({"ok": True, "message": "Broadcast sent"})

@app.route("/api/ban", methods=["POST"])
def api_ban():
    data = get_payload()
    username = str(data.get("telegram_username", "")).strip().lower()
    if not username:
        return jsonify({"ok": False, "message": "Username required"}), 400
    if not BannedUser.query.filter_by(telegram_username=username).first():
        db.session.add(BannedUser(telegram_username=username, reason=data.get("reason", "")))
    user = User.query.filter_by(telegram_username=username).first()
    if user:
        user.banned = True
    db.session.commit()
    return jsonify({"ok": True, "message": f"User {username} banned"})

@app.route("/api/unban", methods=["POST"])
def api_unban():
    data = get_payload()
    username = str(data.get("telegram_username", "")).strip().lower()
    if not username:
        return jsonify({"ok": False, "message": "Username required"}), 400
    ban = BannedUser.query.filter_by(telegram_username=username).first()
    if ban:
        db.session.delete(ban)
    user = User.query.filter_by(telegram_username=username).first()
    if user:
        user.banned = False
    db.session.commit()
    return jsonify({"ok": True, "message": f"User {username} unbanned"})

@app.route("/api/notifications/<username>")
def notifications(username):
    rows = Notification.query.filter_by(telegram_username=username.lower()).order_by(Notification.id.desc()).all()
    return jsonify([{
        "id": n.id,
        "message": n.message,
        "read_status": n.read_status
    } for n in rows])

@app.errorhandler(404)
def not_found(_):
    return render_template("404.html"), 404

if __name__ == "__main__":
    app.run(debug=True)