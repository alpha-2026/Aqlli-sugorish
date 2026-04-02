from copy import deepcopy
from datetime import datetime, timedelta
from functools import wraps
from pathlib import Path
import random
import re
import threading
import time

from flask import Flask, abort, jsonify, redirect, request, send_from_directory, session, url_for
from flask_cors import CORS

BASE_DIR = Path(__file__).resolve().parent
STATIC_EXTENSIONS = {".html", ".js", ".css"}
WEEKDAY_LABELS = ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"]
SIMULATION_INTERVAL_SECONDS = 5
db_lock = threading.RLock()
_rng = random.Random()
USERNAME_RE = re.compile(r"^[A-Za-z0-9_.-]{3,32}$")
PROTECTED_HTML_FILES = {
    "dashboard.html",
    "o'simliklar_sahifasi.html",
    "statistika_sahifasi.html",
    "monitoring_sahifasi.html",
    "sozlamalar_sahifasi.html",
    "profil_sahifasi.html",
}
PROTECTED_PAGE_PATHS = {"/dashboard", "/plants", "/statistics", "/monitoring", "/settings", "/profile"}
PUBLIC_API_PATHS = {"/api/auth/login", "/api/auth/logout", "/api/auth/me", "/api/health"}

app = Flask(__name__)
CORS(app)
app.secret_key = "aqua-smart-local-secret"


def now_iso():
    return datetime.now().isoformat()


def clamp(value, minimum, maximum):
    return max(minimum, min(maximum, value))


def plant_icon_for_type(plant_type):
    icons = {
        "Don": "fa-solid fa-wheat-awn",
        "Sabzavot": "fa-solid fa-seedling",
        "Meva": "fa-solid fa-apple-whole",
        "Ziravor": "fa-solid fa-leaf",
        "Gul": "fa-solid fa-spa",
    }
    return icons.get(plant_type, "fa-solid fa-seedling")


def calculate_status(current, minimum, maximum):
    if current < minimum:
        return "Past namlik"
    if current > maximum:
        return "Namlik yuqori"
    return "Yaxshi"


def build_statistics_history():
    history = []
    local_rng = random.Random(42)
    for offset in range(89, -1, -1):
        current_day = datetime.now() - timedelta(days=offset)
        water = round(local_rng.uniform(12.5, 31.5), 1)
        moisture = round(local_rng.uniform(58.0, 74.0), 1)
        temperature = round(local_rng.uniform(20.0, 31.0), 1)
        cycles = local_rng.randint(1, 3)
        saved_water = round(water * local_rng.uniform(0.12, 0.22), 1)
        history.append(
            {
                "date": current_day.strftime("%Y-%m-%d"),
                "label": current_day.strftime("%d-%m"),
                "weekday": WEEKDAY_LABELS[current_day.weekday()],
                "water": water,
                "moisture": moisture,
                "temperature": temperature,
                "cycles": cycles,
                "saved_water": saved_water,
            }
        )
    return history


def build_default_db():
    sensors = {
        "soil_moisture": 68.0,
        "temperature": 24.2,
        "water_used": 187.4,
        "humidity": 55.0,
        "light_level": 820,
        "last_updated": now_iso(),
    }
    return {
        "system": {
            "status": True,
            "auto_mode": True,
            "created_at": now_iso(),
            "device_id": "ASM-2026-TP04",
            "firmware_version": "v2.4.1",
            "last_firmware_update": "2026-03-29",
            "ip_address": "192.168.1.105",
        },
        "sensors": sensors,
        "irrigation": {
            "next_time": "18:00",
            "next_date": "Bugun",
            "amount": 3.2,
            "duration": 25,
            "is_active": False,
            "run_id": 0,
            "schedule": [
                {"id": 1, "time": "06:00", "days": ["Du", "Ch", "Ju"], "amount": 2.5, "active": True},
                {"id": 2, "time": "18:00", "days": ["Du", "Se", "Ch", "Pa", "Ju", "Sh", "Ya"], "amount": 3.2, "active": True},
            ],
        },
        "statistics_history": build_statistics_history(),
        "live_history": [],
        "plants": [
            {"id": 1, "name": "Bug'doy", "type": "Don", "zone": "A", "area": 4.5, "moisture_min": 60, "moisture_max": 78, "moisture": 68.0, "temperature": 24.0, "status": "Yaxshi", "icon_class": plant_icon_for_type("Don"), "updated_at": now_iso()},
            {"id": 2, "name": "Pomidor", "type": "Sabzavot", "zone": "B", "area": 3.2, "moisture_min": 67, "moisture_max": 84, "moisture": 71.0, "temperature": 24.5, "status": "Yaxshi", "icon_class": plant_icon_for_type("Sabzavot"), "updated_at": now_iso()},
            {"id": 3, "name": "Bodring", "type": "Sabzavot", "zone": "C", "area": 2.7, "moisture_min": 65, "moisture_max": 82, "moisture": 62.0, "temperature": 23.8, "status": "Past namlik", "icon_class": plant_icon_for_type("Sabzavot"), "updated_at": now_iso()},
            {"id": 4, "name": "Rayhon", "type": "Ziravor", "zone": "D", "area": 1.3, "moisture_min": 58, "moisture_max": 76, "moisture": 70.0, "temperature": 24.8, "status": "Yaxshi", "icon_class": plant_icon_for_type("Ziravor"), "updated_at": now_iso()},
        ],
        "notifications": [{"id": 1, "message": "Tizim ishga tayyor.", "level": "success", "timestamp": datetime.now().strftime("%H:%M"), "read": False}],
        "history": [{"id": 1, "action": "Tizim ishga tushdi", "details": "Backend tayyor holatga keltirildi", "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")}],
        "users": [
            {"id": 1, "username": "admin", "name": "Sardorbek Xudoyberdiyev", "email": "sardorbek@example.com", "phone": "+998 90 123 45 67", "address": "Termiz, Surxondaryo viloyati", "location": "Termiz, Surxondaryo", "role": "Fermer", "verified": True, "member_since": "2025", "joined_at": "2025-02-12", "two_factor_enabled": True, "password": "Aqua2026!", "achievements": ["Birinchi sug'orish", "100 kunlik foydalanuvchi", "Suv tejamkor"]},
        ],
        "settings": {"language": "uz", "timezone": "Asia/Tashkent", "notifications_enabled": True, "auto_irrigation": True, "weather_integration": True, "moisture_threshold": 55, "irrigation_duration": 25, "irrigation_mode": "automatic", "max_daily_water": 50},
    }


db = build_default_db()


def public_user(user):
    return {key: value for key, value in user.items() if key != "password"}


def get_current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    return next((user for user in db["users"] if user["id"] == user_id), None)


def is_authenticated():
    return get_current_user() is not None


def authenticate_user(login, password):
    normalized_login = (login or "").strip().lower()
    for user in db["users"]:
        if normalized_login in {user.get("username", "").lower(), user.get("email", "").lower()} and user["password"] == password:
            return user
    return None


def sanitize_username(username):
    return (username or "").strip()


def login_required_api(handler):
    @wraps(handler)
    def wrapped(*args, **kwargs):
        if not is_authenticated():
            return jsonify({"success": False, "message": "Tizimga kirish talab qilinadi"}), 401
        return handler(*args, **kwargs)

    return wrapped


def add_history(action, details=""):
    db["history"].insert(0, {"id": len(db["history"]) + 1, "action": action, "details": details, "timestamp": datetime.now().strftime("%Y-%m-%d %H:%M:%S")})
    db["history"] = db["history"][:100]


def add_notification(message, level="info"):
    db["notifications"].insert(0, {"id": len(db["notifications"]) + 1, "message": message, "level": level, "timestamp": datetime.now().strftime("%H:%M"), "read": False})
    db["notifications"] = db["notifications"][:50]


def update_plants_from_sensors():
    sensor_moisture = db["sensors"]["soil_moisture"]
    sensor_temperature = db["sensors"]["temperature"]
    for index, plant in enumerate(db["plants"]):
        variation = (index - 1.5) * 1.7
        plant["moisture"] = round(clamp(sensor_moisture + variation, 20, 95), 1)
        plant["temperature"] = round(clamp(sensor_temperature + (index - 1.5) * 0.4, 10, 45), 1)
        plant["status"] = calculate_status(plant["moisture"], plant["moisture_min"], plant["moisture_max"])
        plant["updated_at"] = now_iso()


def append_live_snapshot():
    db["live_history"].append({"label": datetime.now().strftime("%H:%M"), "moisture": round(db["sensors"]["soil_moisture"], 1), "temperature": round(db["sensors"]["temperature"], 1)})
    db["live_history"] = db["live_history"][-12:]


def refresh_next_irrigation():
    now = datetime.now()
    candidates = []
    for schedule in db["irrigation"]["schedule"]:
        if not schedule.get("active", True):
            continue
        try:
            hour, minute = map(int, schedule["time"].split(":"))
        except (TypeError, ValueError):
            continue
        for day_offset in range(0, 8):
            candidate_day = now + timedelta(days=day_offset)
            if WEEKDAY_LABELS[candidate_day.weekday()] not in schedule.get("days", []):
                continue
            candidate = candidate_day.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if candidate <= now:
                continue
            candidates.append((candidate, schedule))
            break
    if not candidates:
        db["irrigation"]["next_time"] = "--:--"
        db["irrigation"]["next_date"] = "Jadval yo'q"
        return
    next_datetime, schedule = min(candidates, key=lambda item: item[0])
    db["irrigation"]["next_time"] = next_datetime.strftime("%H:%M")
    db["irrigation"]["next_date"] = "Bugun" if next_datetime.date() == now.date() else ("Ertaga" if next_datetime.date() == (now + timedelta(days=1)).date() else next_datetime.strftime("%d.%m.%Y"))
    db["irrigation"]["amount"] = round(schedule.get("amount", db["irrigation"]["amount"]), 1)


def start_irrigation_internal(duration=25, reason="manual"):
    duration = int(duration)
    if not db["system"]["status"] or db["irrigation"]["is_active"]:
        return False
    db["irrigation"]["is_active"] = True
    db["irrigation"]["duration"] = duration
    db["irrigation"]["run_id"] += 1
    run_id = db["irrigation"]["run_id"]
    add_history("Sug'orish boshlandi", f"Sabab: {reason}, muddat: {duration} daqiqa")
    add_notification(f"Sug'orish boshlandi ({duration} daqiqa)", "success")

    def stop_after():
        time.sleep(duration * 60)
        with db_lock:
            if db["irrigation"]["run_id"] != run_id:
                return
            db["irrigation"]["is_active"] = False
            add_history("Sug'orish tugadi", f"Muddat: {duration} daqiqa")
            add_notification("Sug'orish yakunlandi", "info")

    threading.Thread(target=stop_after, daemon=True).start()
    return True


def stop_irrigation_internal(reason):
    if not db["irrigation"]["is_active"]:
        return False
    db["irrigation"]["run_id"] += 1
    db["irrigation"]["is_active"] = False
    add_history("Sug'orish to'xtatildi", reason)
    add_notification("Sug'orish to'xtatildi", "warning")
    return True


def build_weekly_dashboard_data():
    return {record["weekday"]: record["water"] for record in db["statistics_history"][-7:]}


def build_statistics(period):
    period = period if period in {7, 30, 90} else 30
    current = deepcopy(db["statistics_history"][-period:])
    previous = deepcopy(db["statistics_history"][-period * 2:-period]) if len(db["statistics_history"]) >= period * 2 else []
    total_water = round(sum(item["water"] for item in current), 1)
    avg_moisture = round(sum(item["moisture"] for item in current) / len(current), 1)
    peak_day = max(current, key=lambda item: item["water"])
    cycle_count = sum(item["cycles"] for item in current)
    previous_total = round(sum(item["water"] for item in previous), 1) if previous else total_water
    return {
        "period": period,
        "summary": {
            "total_water": total_water,
            "avg_moisture": avg_moisture,
            "peak_water": peak_day["water"],
            "peak_date": peak_day["label"],
            "cycle_count": cycle_count,
            "avg_daily_cycles": round(cycle_count / period, 1),
            "water_saved": round(sum(item["saved_water"] for item in current), 1),
            "water_change_percent": round(((total_water - previous_total) / previous_total) * 100, 1) if previous_total else 0.0,
        },
        "series": {"labels": [item["label"] for item in current], "water": [item["water"] for item in current], "moisture": [item["moisture"] for item in current], "temperature": [item["temperature"] for item in current]},
    }


def build_profile_statistics():
    latest_month = deepcopy(db["statistics_history"][-30:])
    healthy_plants = sum(1 for plant in db["plants"] if plant["status"] == "Yaxshi")
    return {
        "active_plants": len(db["plants"]),
        "water_saved": round(sum(item["saved_water"] for item in latest_month), 1),
        "efficiency": round((healthy_plants / max(len(db["plants"]), 1)) * 100),
        "cycle_count": sum(item["cycles"] for item in db["statistics_history"][-7:]),
    }


def build_monitoring_payload():
    return {
        "timestamp": now_iso(),
        "system_on": db["system"]["status"],
        "irrigation_active": db["irrigation"]["is_active"],
        "sensors": deepcopy(db["sensors"]),
        "history": deepcopy(db["live_history"]),
        "devices": [
            {"id": "pump", "name": "Asosiy sug'orish nasosi", "icon_class": "fa-solid fa-faucet-drip", "status_label": "ON" if db["irrigation"]["is_active"] else "OFF", "status_kind": "success" if db["irrigation"]["is_active"] else "muted", "description": f"{db['irrigation']['amount']} L/min oqim"},
            {"id": "soil", "name": "Tuproq sensori #1", "icon_class": "fa-solid fa-droplet", "status_label": "Online" if db["system"]["status"] else "Standby", "status_kind": "success" if db["system"]["status"] else "muted", "description": "Namlik va tuproq holatini yuboradi"},
            {"id": "weather", "name": "Ob-havo moduli", "icon_class": "fa-solid fa-cloud-sun", "status_label": "Faol" if db["settings"]["weather_integration"] else "O'chirilgan", "status_kind": "success" if db["settings"]["weather_integration"] else "warning", "description": "Mahalliy prognoz integratsiyasi"},
        ],
        "alerts": [item for item in deepcopy(db["notifications"]) if item["level"] in {"warning", "error"}][:5],
    }


def next_zone_name():
    existing = {plant["zone"] for plant in db["plants"]}
    for code in "ABCDEFGHIJKLMNOPQRSTUVWXYZ":
        if code not in existing:
            return code
    return f"Z{len(db['plants']) + 1}"


def sanitize_number(value, default, cast_type=float):
    try:
        return cast_type(value)
    except (TypeError, ValueError):
        return default


def serve_frontend_file(file_name):
    file_path = (BASE_DIR / file_name).resolve()
    if file_path.parent != BASE_DIR or not file_path.exists() or file_path.suffix not in STATIC_EXTENSIONS:
        abort(404)
    return send_from_directory(BASE_DIR, file_name)


def simulate_sensors():
    while True:
        time.sleep(SIMULATION_INTERVAL_SECONDS)
        with db_lock:
            if not db["system"]["status"]:
                # Tizim OFF holatda bo'lsa, oxirgi sensor holatini saqlab turamiz.
                continue
            moisture_delta = _rng.uniform(0.4, 1.0) if db["irrigation"]["is_active"] else _rng.uniform(-1.2, 0.4)
            db["sensors"]["soil_moisture"] = round(clamp(db["sensors"]["soil_moisture"] + moisture_delta, 20, 95), 1)
            db["sensors"]["temperature"] = round(clamp(db["sensors"]["temperature"] + _rng.uniform(-0.5, 0.5), 10, 45), 1)
            db["sensors"]["humidity"] = round(clamp(db["sensors"]["humidity"] + _rng.uniform(-1.5, 1.5), 20, 90), 1)
            db["sensors"]["light_level"] = round(clamp(db["sensors"]["light_level"] + _rng.uniform(-30, 30), 100, 1200), 0)
            if db["irrigation"]["is_active"]:
                db["sensors"]["water_used"] = round(db["sensors"]["water_used"] + (db["irrigation"]["amount"] / 12), 1)
            db["sensors"]["last_updated"] = now_iso()
            update_plants_from_sensors()
            append_live_snapshot()
            if db["system"]["status"] and db["settings"]["auto_irrigation"] and db["sensors"]["soil_moisture"] < db["settings"]["moisture_threshold"] and not db["irrigation"]["is_active"]:
                start_irrigation_internal(duration=db["settings"]["irrigation_duration"], reason="auto")


update_plants_from_sensors()
for _ in range(12):
    append_live_snapshot()
refresh_next_irrigation()
threading.Thread(target=simulate_sensors, daemon=True).start()


@app.before_request
def enforce_authentication():
    if request.path.startswith("/api/"):
        if request.path not in PUBLIC_API_PATHS and not is_authenticated():
            return jsonify({"success": False, "message": "Tizimga kirish talab qilinadi"}), 401
        return None

    if request.path in {"/", "/index.html"} and is_authenticated():
        return redirect(url_for("dashboard_page"))

    if request.path in PROTECTED_PAGE_PATHS and not is_authenticated():
        return redirect(url_for("home"))

    requested_file = request.path.lstrip("/")
    if requested_file in PROTECTED_HTML_FILES and not is_authenticated():
        return redirect(url_for("home"))
    return None


@app.route("/")
def home():
    return serve_frontend_file("index.html")


@app.route("/dashboard")
def dashboard_page():
    return serve_frontend_file("dashboard.html")


@app.route("/plants")
def plants_page():
    return serve_frontend_file("o'simliklar_sahifasi.html")


@app.route("/statistics")
def statistics_page():
    return serve_frontend_file("statistika_sahifasi.html")


@app.route("/monitoring")
def monitoring_page():
    return serve_frontend_file("monitoring_sahifasi.html")


@app.route("/settings")
def settings_page():
    return serve_frontend_file("sozlamalar_sahifasi.html")


@app.route("/profile")
def profile_page():
    return serve_frontend_file("profil_sahifasi.html")


@app.route("/<path:file_name>")
def static_files(file_name):
    if file_name.startswith("api/"):
        abort(404)
    return serve_frontend_file(file_name)


@app.route("/api/auth/login", methods=["POST"])
def auth_login():
    data = request.get_json(silent=True) or {}
    with db_lock:
        user = authenticate_user(data.get("login"), data.get("password"))
        if not user:
            return jsonify({"success": False, "message": "Login yoki parol noto'g'ri"}), 401
        session["user_id"] = user["id"]
        add_history("Tizimga kirildi", f"Foydalanuvchi: {user['username']}")
        return jsonify({"success": True, "user": public_user(user), "redirect": url_for("dashboard_page")})


@app.route("/api/auth/logout", methods=["POST"])
def auth_logout():
    user = get_current_user()
    if user:
        with db_lock:
            add_history("Tizimdan chiqildi", f"Foydalanuvchi: {user['username']}")
    session.clear()
    return jsonify({"success": True, "redirect": url_for("home")})


@app.route("/api/auth/me", methods=["GET"])
def auth_me():
    user = get_current_user()
    return jsonify({"authenticated": bool(user), "user": public_user(user) if user else None})


@app.route("/api/dashboard", methods=["GET"])
def get_dashboard():
    with db_lock:
        refresh_next_irrigation()
        return jsonify({"system": deepcopy(db["system"]), "sensors": deepcopy(db["sensors"]), "irrigation": deepcopy(db["irrigation"]), "weekly_data": build_weekly_dashboard_data(), "notifications_count": sum(1 for item in db["notifications"] if not item["read"]), "plants_count": len(db["plants"])})


@app.route("/api/system/toggle", methods=["POST"])
def toggle_system():
    with db_lock:
        db["system"]["status"] = not db["system"]["status"]
        if not db["system"]["status"]:
            stop_irrigation_internal("Tizim o'chirildi")
        status = "ON" if db["system"]["status"] else "OFF"
        add_history(f"Tizim {status} qilindi")
        add_notification(f"Tizim {status} holatiga o'tdi", "info")
        return jsonify({"success": True, "status": db["system"]["status"], "message": f"Tizim {status}"})


@app.route("/api/system/status", methods=["GET"])
def get_system_status():
    with db_lock:
        return jsonify(deepcopy(db["system"]))


@app.route("/api/sensors", methods=["GET"])
def get_sensors():
    with db_lock:
        return jsonify(deepcopy(db["sensors"]))


@app.route("/api/sensors/update", methods=["POST"])
def update_sensors():
    data = request.get_json(silent=True) or {}
    with db_lock:
        for key in ["soil_moisture", "temperature", "water_used", "humidity", "light_level"]:
            if key in data:
                db["sensors"][key] = sanitize_number(data[key], db["sensors"][key], float)
        db["sensors"]["last_updated"] = now_iso()
        update_plants_from_sensors()
        append_live_snapshot()
        return jsonify({"success": True, "sensors": deepcopy(db["sensors"])})


@app.route("/api/irrigation/start", methods=["POST"])
def start_irrigation():
    data = request.get_json(silent=True) or {}
    duration = sanitize_number(data.get("duration"), db["settings"]["irrigation_duration"], int)
    with db_lock:
        if not db["system"]["status"]:
            return jsonify({"success": False, "message": "Tizim o'chirilgan!"}), 400
        if db["irrigation"]["is_active"]:
            return jsonify({"success": False, "message": "Sug'orish allaqachon faol!"}), 400
        start_irrigation_internal(duration=duration, reason="manual")
        return jsonify({"success": True, "message": f"Sug'orish boshlandi ({duration} daqiqa)", "active": True})


@app.route("/api/irrigation/stop", methods=["POST"])
def stop_irrigation():
    with db_lock:
        if not db["irrigation"]["is_active"]:
            return jsonify({"success": False, "message": "Sug'orish faol emas!"}), 400
        stop_irrigation_internal("Qo'lda to'xtatildi")
        return jsonify({"success": True, "message": "Sug'orish to'xtatildi"})


@app.route("/api/irrigation/status", methods=["GET"])
def irrigation_status():
    with db_lock:
        refresh_next_irrigation()
        return jsonify(deepcopy(db["irrigation"]))


@app.route("/api/irrigation/schedule", methods=["GET"])
def get_schedule():
    with db_lock:
        return jsonify(deepcopy(db["irrigation"]["schedule"]))


@app.route("/api/plants", methods=["GET"])
def get_plants():
    with db_lock:
        return jsonify(deepcopy(db["plants"]))


@app.route("/api/plants/<int:plant_id>", methods=["GET"])
def get_plant(plant_id):
    with db_lock:
        plant = next((item for item in db["plants"] if item["id"] == plant_id), None)
        if plant:
            return jsonify(deepcopy(plant))
    return jsonify({"error": "O'simlik topilmadi"}), 404


@app.route("/api/plants", methods=["POST"])
def add_plant():
    data = request.get_json(silent=True) or {}
    moisture_target = sanitize_number(data.get("moisture"), 65, int)
    plant_type = data.get("type", "Sabzavot")
    with db_lock:
        new_plant = {
            "id": max((plant["id"] for plant in db["plants"]), default=0) + 1,
            "name": data.get("name", "Yangi o'simlik").strip() or "Yangi o'simlik",
            "type": plant_type,
            "zone": data.get("zone", next_zone_name()),
            "area": round(sanitize_number(data.get("area"), 1.0, float), 1),
            "moisture_min": clamp(moisture_target - 8, 20, 90),
            "moisture_max": clamp(moisture_target + 8, 30, 95),
            "moisture": round(db["sensors"]["soil_moisture"], 1),
            "temperature": round(db["sensors"]["temperature"], 1),
            "status": calculate_status(db["sensors"]["soil_moisture"], moisture_target - 8, moisture_target + 8),
            "icon_class": plant_icon_for_type(plant_type),
            "updated_at": now_iso(),
        }
        db["plants"].append(new_plant)
        add_history(f"Yangi o'simlik qo'shildi: {new_plant['name']}")
        add_notification(f"{new_plant['name']} ro'yxatga qo'shildi", "success")
        return jsonify({"success": True, "plant": deepcopy(new_plant)}), 201


@app.route("/api/statistics/overview", methods=["GET"])
def get_statistics_overview():
    period = request.args.get("period", default=30, type=int)
    with db_lock:
        return jsonify(build_statistics(period))


@app.route("/api/statistics/history", methods=["GET"])
def get_history():
    page = request.args.get("page", 1, type=int)
    per_page = request.args.get("per_page", 20, type=int)
    with db_lock:
        start = (page - 1) * per_page
        end = start + per_page
        return jsonify({"history": deepcopy(db["history"][start:end]), "total": len(db["history"]), "page": page, "per_page": per_page})


@app.route("/api/monitoring/live", methods=["GET"])
def get_live_data():
    with db_lock:
        return jsonify(build_monitoring_payload())


@app.route("/api/settings/page", methods=["GET"])
def get_settings_page():
    with db_lock:
        return jsonify({"settings": deepcopy(db["settings"]), "system": deepcopy(db["system"]), "security": {"two_factor_enabled": db["users"][0]["two_factor_enabled"]}})


@app.route("/api/settings", methods=["GET"])
def get_settings():
    with db_lock:
        return jsonify(deepcopy(db["settings"]))


@app.route("/api/settings", methods=["PUT"])
def update_settings():
    data = request.get_json(silent=True) or {}
    with db_lock:
        for key in ["language", "timezone", "notifications_enabled", "auto_irrigation", "weather_integration", "moisture_threshold", "irrigation_duration", "irrigation_mode", "max_daily_water"]:
            if key in data:
                db["settings"][key] = data[key]
        db["system"]["auto_mode"] = bool(db["settings"]["auto_irrigation"])
        db["irrigation"]["duration"] = int(db["settings"]["irrigation_duration"])
        refresh_next_irrigation()
        add_history("Sozlamalar yangilandi")
        return jsonify({"success": True, "settings": deepcopy(db["settings"])})


@app.route("/api/profile", methods=["GET"])
def get_profile():
    with db_lock:
        return jsonify(public_user(db["users"][0]))


@app.route("/api/profile/overview", methods=["GET"])
def get_profile_overview():
    with db_lock:
        return jsonify({"user": public_user(db["users"][0]), "stats": build_profile_statistics()})


@app.route("/api/profile", methods=["PUT"])
def update_profile():
    data = request.get_json(silent=True) or {}
    with db_lock:
        if "username" in data:
            username = sanitize_username(data.get("username"))
            if not USERNAME_RE.match(username):
                return jsonify({"success": False, "message": "Login 3-32 belgi bo'lishi va faqat harf, raqam, nuqta, pastki chiziq yoki tire ishlatishi mumkin"}), 400
            existing_user = next((user for user in db["users"] if user["id"] != db["users"][0]["id"] and user.get("username", "").lower() == username.lower()), None)
            if existing_user:
                return jsonify({"success": False, "message": "Bu login band, boshqasini tanlang"}), 400
            db["users"][0]["username"] = username
        for key in ["name", "email", "phone", "address", "location", "role"]:
            if key in data:
                db["users"][0][key] = data[key]
        add_history("Profil yangilandi")
        add_notification("Profil ma'lumotlari yangilandi", "success")
        return jsonify({"success": True, "user": public_user(db["users"][0])})


@app.route("/api/profile/change-password", methods=["POST"])
def change_password():
    data = request.get_json(silent=True) or {}
    old_password = data.get("old_password", "")
    new_password = data.get("new_password", "")
    confirm_password = data.get("confirm_password", "")
    with db_lock:
        if not old_password or not new_password:
            return jsonify({"success": False, "message": "Parol kiritilmadi"}), 400
        if old_password != db["users"][0]["password"]:
            return jsonify({"success": False, "message": "Joriy parol noto'g'ri"}), 400
        if len(new_password) < 6:
            return jsonify({"success": False, "message": "Parol kamida 6 ta belgi bo'lishi kerak"}), 400
        if confirm_password and new_password != confirm_password:
            return jsonify({"success": False, "message": "Yangi parollar mos kelmadi"}), 400
        db["users"][0]["password"] = new_password
        add_history("Parol o'zgartirildi")
        return jsonify({"success": True, "message": "Parol muvaffaqiyatli o'zgartirildi"})


@app.route("/api/profile/two-factor", methods=["POST"])
def toggle_two_factor():
    with db_lock:
        db["users"][0]["two_factor_enabled"] = not db["users"][0]["two_factor_enabled"]
        status = "yoqildi" if db["users"][0]["two_factor_enabled"] else "o'chirildi"
        add_history(f"Ikki bosqichli himoya {status}")
        return jsonify({"success": True, "two_factor_enabled": db["users"][0]["two_factor_enabled"]})


@app.route("/api/notifications", methods=["GET"])
def get_notifications():
    with db_lock:
        return jsonify({"notifications": deepcopy(db["notifications"][:20]), "unread_count": sum(1 for item in db["notifications"] if not item["read"])})


@app.route("/api/health", methods=["GET"])
def health_check():
    with db_lock:
        return jsonify({"status": "ok", "version": "2.0.0", "timestamp": now_iso(), "system_on": db["system"]["status"], "uptime": "running"})


@app.errorhandler(404)
def not_found(_error):
    return jsonify({"error": "Endpoint topilmadi", "code": 404}), 404


@app.errorhandler(500)
def server_error(_error):
    return jsonify({"error": "Server xatosi", "code": 500}), 500


@app.errorhandler(405)
def method_not_allowed(_error):
    return jsonify({"error": "Bu metod ruxsat etilmagan", "code": 405}), 405


def run():
    print("Aqlli sug'orish backend ishga tushdi!")
    print("API: http://localhost:5000/api/")
    print("Health: http://localhost:5000/api/health")
    app.run(debug=False, host="0.0.0.0", port=5000)
