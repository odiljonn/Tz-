# ================== KERAKLI KUTUBXONALAR ==================
from telegram import Update
from telegram.ext import ApplicationBuilder, CommandHandler, ContextTypes
from datetime import datetime
from apscheduler.schedulers.asyncio import AsyncIOScheduler
import random

# ================== BOT TOKEN ==================
TOKEN = ""

# ================== ADMIN ==================
ADMINS = []     #  TELEGRAM ID shaxsiy

GROUP_CHAT_ID = -517  # grupa ID

# ================== ISH VAQTLARI ==================
WORK_START = datetime.strptime("08:00", "%H:%M")

# ================== FILIALLAR ==================
branches = ["Andijon", "Bekobod", "Chortoq", "Holding"]

# ================== MOCK XODIMLAR ==================
employees = []

for i in range(1, 51):
    in_hour = random.choice(["08", "09"])
    in_minute = random.randint(0, 59)
    time_in = f"{in_hour}:{in_minute:02d}"

    out_hour = random.choice(["17", "18", "19"])
    out_minute = random.randint(0, 59)
    time_out = f"{out_hour}:{out_minute:02d}"

    employees.append({
        "person_id": i,
        "name": f"Employee {i}",
        "branch": random.choice(branches),
        "time_in": time_in if random.random() > 0.1 else None,
        "time_out": time_out if random.random() > 0.2 else None,
        "status": "ok",
        "late_reason": None
    })

# ================== STATUS LABELS ==================
STATUS_LABELS = {
    "sick": "🤒 Kasal",
    "off": "🏖 Otgul",
    "late_warned": "⚠ Ogohlantirdi"
}

# ================== HISOBOT ==================
def generate_report():
    today = datetime.now().strftime("%d.%m.%y")  # Sana formatini DD.MM.YY qilib qo'shdik
    total = len(employees)

    branch_report = {
        b: {
            "present": 0,
            "on_time": [],
            "late": [],
            "absent": [],
            "left": []
        } for b in branches
    }

    for emp in employees:
        branch = emp["branch"]

        if emp["status"] in ["sick", "off"] or emp["time_in"] is None:
            branch_report[branch]["absent"].append(
                f'{emp["name"]} ({STATUS_LABELS.get(emp["status"], "—")})'
            )
            continue

        branch_report[branch]["present"] += 1
        emp_time = datetime.strptime(emp["time_in"], "%H:%M")

        # KECH QOLGANLAR
        if emp_time > WORK_START:
            late_minutes = int((emp_time - WORK_START).total_seconds() / 60)
            reason_text = f", {emp['late_reason']}" if emp["late_reason"] else ""

            if emp["status"] == "late_warned":
                branch_report[branch]["late"].append(
                    f'{emp["name"]} ({emp["time_in"]} — {late_minutes} min ✅{reason_text})'
                )
            else:
                branch_report[branch]["late"].append(
                    f'{emp["name"]} ({emp["time_in"]} — {late_minutes} min ⚠{reason_text})'
                )
        else:
            branch_report[branch]["on_time"].append(
                f'{emp["name"]} ({emp["time_in"]})'
            )

        if emp["time_out"]:
            branch_report[branch]["left"].append(
                f'{emp["name"]} ({emp["time_out"]})'
            )

    total_present = sum(branch_report[b]["present"] for b in branches)
    percent = int((total_present / total) * 100)

    # ================== TEXT ==================
    text = f"📊 KUNLIK HISOBOT — {today}\n\n"  # Sana qo'shildi
    text += f"👥 Jami xodimlar: {total}\n"
    text += f"✅ Kelganlar: {total_present}\n\n"

    for branch in branches:
        text += f"🏢 {branch}:\n"
        text += f"   ✅ Kelganlar: {branch_report[branch]['present']}\n"

        text += "   ⏱ Vaqtida kelganlar:\n"
        text += "\n".join(f"    - {o}" for o in branch_report[branch]['on_time']) or "    - Yo‘q"
        text += "\n"

        text += "   ⏰ Kech qolganlar:\n"
        text += "\n".join(f"    - {l}" for l in branch_report[branch]['late']) or "    - Yo‘q"
        text += "\n"

        text += "   🚪 Ishdan ketganlar:\n"
        text += "\n".join(f"    - {l}" for l in branch_report[branch]['left']) or "    - Yo‘q"
        text += "\n"

        text += "   ❌ Kelmaganlar:\n"
        text += "\n".join(f"    - {a}" for a in branch_report[branch]['absent']) or "    - Yo‘q"
        text += "\n\n"

    text += f"📈 Intizom: {percent}%"
    return text

# ================== TELEGRAM KOMANDALAR ==================
async def report(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if update.effective_user.id not in ADMINS:
        await update.message.reply_text("⛔ Sizda ruxsat yo‘q")
        return
    await update.message.reply_text(generate_report())

def get_test_employee():
    return random.choice(employees)

async def boleyu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    emp = get_test_employee()
    emp["status"] = "sick"
    emp["time_in"] = None
    emp["time_out"] = None
    await update.message.reply_text("🤒 Kasal belgilandi")

async def otgul(update: Update, context: ContextTypes.DEFAULT_TYPE):
    emp = get_test_employee()
    emp["status"] = "off"
    emp["time_in"] = None
    emp["time_out"] = None
    await update.message.reply_text("🏖 Otgul belgilandi")

async def checkout(update: Update, context: ContextTypes.DEFAULT_TYPE):
    emp = get_test_employee()
    emp["time_out"] = datetime.now().strftime("%H:%M")
    await update.message.reply_text("🚪 Ishdan chiqish qayd etildi")

# ================== OPASZDYVAYU ==================
async def opazdyvayu(update: Update, context: ContextTypes.DEFAULT_TYPE):
    if len(context.args) < 3:
        await update.message.reply_text(
            "⚠ To‘g‘ri yozish:\n/opazdyvayu <ID> <minut> <Sabab>"
        )
        return

    emp_id = int(context.args[0])
    minutes = context.args[1]
    reason = " ".join(context.args[2:])

    emp = next((e for e in employees if e["person_id"] == emp_id), None)
    if not emp:
        await update.message.reply_text("❌ Xodim topilmadi")
        return

    emp["status"] = "late_warned"
    emp["late_reason"] = f"{minutes} min — {reason}"

    await update.message.reply_text(
        f"⚠ Kech qolish belgilandi\n"
        f"👤 {emp['name']}\n"
        f"⏱ {minutes} minut\n"
        f"📝 Sabab: {reason}"
    )

# ================== BOT ==================
app = ApplicationBuilder().token(TOKEN).build()

app.add_handler(CommandHandler("report", report))
app.add_handler(CommandHandler("boleyu", boleyu))
app.add_handler(CommandHandler("otgul", otgul))
app.add_handler(CommandHandler("checkout", checkout))
app.add_handler(CommandHandler("opazdyvayu", opazdyvayu))

# ================== AUTO REPORT 10:00 ==================
scheduler = AsyncIOScheduler()

async def auto_report():
    for admin_id in ADMINS:
        await app.bot.send_message(chat_id=admin_id, text=generate_report())

scheduler.add_job(auto_report, "cron", hour=10, minute=0)
scheduler.start()

print("🤖 Bot ishga tushdi...")
app.run_polling()