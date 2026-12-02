import os
import random
import time
import urllib.request
import urllib.parse
import json
from flask import Flask, request, jsonify, render_template_string

app = Flask(__name__)

BOT_TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
DEFAULT_CHAT_ID = os.environ.get("TELEGRAM_DEFAULT_CHAT_ID", "").strip()

BOXES = {
    "box_1": {"label": "البوكس الأول", "code": None, "expires_at": 0, "duration_min": 1},
    "box_2": {"label": "البوكس الثاني", "code": None, "expires_at": 0, "duration_min": 1},
}


def cleanup_expired_boxes(now: float | None = None) -> None:
    current = time.time() if now is None else now
    for b in BOXES.values():
        if b["code"] and current > b["expires_at"]:
            b["code"] = None
            b["expires_at"] = 0


def send_telegram_message(chat_id: str, text: str) -> tuple[bool, str]:
    if not BOT_TOKEN:
        return False, "لم يتم ضبط TELEGRAM_BOT_TOKEN في متغيرات البيئة."
    url = f"https://api.telegram.org/bot{BOT_TOKEN}/sendMessage"
    payload = urllib.parse.urlencode({
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML"
    }).encode("utf-8")

    try:
        req = urllib.request.Request(url, data=payload, method="POST")
        with urllib.request.urlopen(req, timeout=10) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            if data.get("ok"):
                return True, "تم الإرسال"
            return False, data.get("description", "تعذر الإرسال من تليجرام.")
    except Exception as e:
        return False, f"خطأ أثناء الاتصال بتليجرام: {e}"


HTML_PAGE = """<!DOCTYPE html>
<html lang="ar" dir="rtl">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>الصندوق الذكي لتسليم الطرود</title>
  <style>
    * { box-sizing: border-box; font-family: "Segoe UI", Tahoma, Arial, sans-serif; }
    body {
      margin: 0;
      min-height: 100vh;
      background: radial-gradient(circle at top, #0c2238 0%, #06101c 100%);
      color: #e6f1ff;
      display: flex;
      justify-content: center;
      align-items: center;
      padding: 24px 14px;
    }
    .card {
      width: 100%;
      max-width: 560px;
      background: rgba(11, 25, 43, 0.94);
      border: 1px solid rgba(56, 189, 248, 0.22);
      border-radius: 18px;
      padding: 24px;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.55);
    }
    .top-bar {
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
      gap: 12px;
      margin-bottom: 18px;
    }
    h1 {
      margin: 0;
      font-size: 1.55rem;
      color: #38bdf8;
    }
    .subtitle {
      margin: 4px 0 0;
      color: #94a3b8;
      font-size: 0.92rem;
    }
    .status-badge {
      background: rgba(16, 185, 129, 0.16);
      color: #34d399;
      border: 1px solid rgba(16, 185, 129, 0.4);
      padding: 6px 12px;
      border-radius: 999px;
      font-size: 0.85rem;
      font-weight: 600;
      white-space: nowrap;
    }
    .section-title {
      font-size: 1rem;
      font-weight: 700;
      margin: 18px 0 10px;
      color: #f1f5f9;
    }
    .hint-code {
      color: #38bdf8;
      font-size: 0.85rem;
      font-family: monospace;
      margin-bottom: 8px;
      display: block;
      text-align: left;
    }
    .boxes-grid {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 12px;
    }
    .box-option {
      background: #0d1f36;
      border: 1.5px solid #1e3a5f;
      border-radius: 12px;
      padding: 14px;
      cursor: pointer;
      transition: 0.2s;
    }
    .box-option.active {
      border-color: #38bdf8;
      background: rgba(14, 165, 233, 0.14);
    }
    .box-option.locked {
      border-color: rgba(245, 158, 11, 0.55);
      background: rgba(120, 53, 15, 0.22);
    }
    .box-header {
      display: flex;
      justify-content: space-between;
      align-items: center;
      margin-bottom: 6px;
      gap: 6px;
    }
    .box-name { font-weight: 700; font-size: 1.05rem; }
    .pill {
      font-size: 0.75rem;
      padding: 2px 8px;
      border-radius: 999px;
      background: rgba(148, 163, 184, 0.18);
      color: #cbd5e1;
      white-space: nowrap;
    }
    .pill.locked-pill {
      background: rgba(245, 158, 11, 0.22);
      color: #fbbf24;
    }
    .box-meta { font-size: 0.83rem; color: #94a3b8; line-height: 1.5; }
    .duration-inline {
      font-size: 0.85rem;
      color: #94a3b8;
      margin-bottom: 10px;
    }
    .presets {
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      margin-bottom: 14px;
    }
    .preset-btn {
      background: #0d1f36;
      color: #e2e8f0;
      border: 1px solid #1e3a5f;
      border-radius: 9px;
      padding: 8px 14px;
      cursor: pointer;
      font-weight: 600;
      transition: 0.18s;
    }
    .preset-btn.active {
      background: #0284c7;
      border-color: #38bdf8;
      color: #fff;
    }
    .slider-row {
      display: flex;
      align-items: center;
      gap: 12px;
    }
    .slider-val {
      background: #0d1f36;
      border: 1px solid #38bdf8;
      color: #38bdf8;
      padding: 8px 12px;
      border-radius: 9px;
      font-weight: 700;
      min-width: 68px;
      text-align: center;
    }
    input[type="range"] {
      flex: 1;
      accent-color: #0ea5e9;
      cursor: pointer;
    }
    .tg-box {
      margin-top: 18px;
      background: rgba(13, 31, 54, 0.85);
      border: 1px solid rgba(56, 189, 248, 0.2);
      border-radius: 14px;
      padding: 16px;
    }
    .tg-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      gap: 10px;
      flex-wrap: wrap;
      margin-bottom: 12px;
    }
    .bot-link-btn {
      background: #0284c7;
      color: #fff;
      text-decoration: none;
      padding: 7px 13px;
      border-radius: 9px;
      font-size: 0.88rem;
      font-weight: 600;
    }
    .chat-input {
      width: 100%;
      background: #071322;
      border: 1px solid #26466d;
      border-radius: 10px;
      padding: 12px 14px;
      color: #f8fafc;
      font-size: 0.98rem;
      outline: none;
    }
    .chat-input:focus { border-color: #38bdf8; }
    .tg-notes {
      margin: 10px 0 0;
      padding-right: 18px;
      color: #94a3b8;
      font-size: 0.86rem;
      line-height: 1.7;
    }
    .tg-notes a { color: #38bdf8; text-decoration: none; font-weight: 600; }
    .primary-btn {
      margin-top: 18px;
      width: 100%;
      background: linear-gradient(90deg, #0284c7, #0ea5e9);
      color: #fff;
      border: none;
      border-radius: 12px;
      padding: 14px;
      font-size: 1.05rem;
      font-weight: 700;
      cursor: pointer;
    }
    .primary-btn.btn-locked {
      background: linear-gradient(90deg, #92400e, #b45309);
      cursor: not-allowed;
    }
    .primary-btn:disabled { opacity: 0.7; cursor: not-allowed; }
    .error-msg {
      margin-top: 12px;
      background: rgba(239, 68, 68, 0.14);
      border: 1px solid rgba(239, 68, 68, 0.45);
      color: #fca5a5;
      padding: 11px 14px;
      border-radius: 10px;
      font-size: 0.92rem;
      display: none;
    }
    .result-card {
      margin-top: 18px;
      background: rgba(6, 78, 59, 0.25);
      border: 1px solid rgba(16, 185, 129, 0.45);
      border-radius: 14px;
      padding: 18px;
      display: none;
    }
    .result-top {
      display: flex;
      justify-content: space-between;
      align-items: center;
      font-size: 0.9rem;
      color: #cbd5e1;
      margin-bottom: 12px;
    }
    .timer-box {
      background: rgba(15, 23, 42, 0.75);
      border: 1px solid rgba(56, 189, 248, 0.35);
      color: #38bdf8;
      padding: 4px 10px;
      border-radius: 8px;
      font-weight: 700;
      font-family: monospace;
    }
    .otp-display {
      background: #1d4ed8;
      color: #fff;
      font-size: 2rem;
      font-weight: 800;
      letter-spacing: 10px;
      text-align: center;
      padding: 14px;
      border-radius: 10px;
      margin-bottom: 14px;
      font-family: monospace;
    }
    .keypad-box {
      background: rgba(9, 20, 36, 0.85);
      border: 1px solid rgba(148, 163, 184, 0.2);
      border-radius: 10px;
      padding: 12px;
      text-align: center;
      margin-bottom: 12px;
    }
    .keypad-cmd { font-size: 1.08rem; font-weight: 700; color: #f8fafc; }
    .keypad-cmd span { color: #38bdf8; font-family: monospace; }
    .keypad-sub { font-size: 0.85rem; color: #94a3b8; margin-top: 4px; }
    .tg-status {
      background: rgba(16, 185, 129, 0.16);
      border: 1px solid rgba(16, 185, 129, 0.35);
      color: #6ee7b7;
      padding: 10px 12px;
      border-radius: 9px;
      text-align: center;
      font-size: 0.92rem;
      margin-bottom: 12px;
    }
    .actions-row {
      display: grid;
      grid-template-columns: 1fr 1fr;
      gap: 10px;
    }
    .btn-copy {
      background: #1e293b;
      color: #f1f5f9;
      border: 1px solid #475569;
      padding: 10px;
      border-radius: 9px;
      font-weight: 700;
      cursor: pointer;
    }
    .btn-cancel {
      background: rgba(127, 29, 29, 0.45);
      color: #fecaca;
      border: 1px solid rgba(248, 113, 113, 0.45);
      padding: 10px;
      border-radius: 9px;
      font-weight: 700;
      cursor: pointer;
    }
  </style>
</head>
<body>
  <div class="card">
    <div class="top-bar">
      <div>
        <h1>الصندوق الذكي لتسليم الطرود</h1>
        <p class="subtitle">تحكم تفاعلي بالصندوقين والمدة الزمنية ورمز التحقق (OTP)</p>
      </div>
      <div class="status-badge">● متصل بالسيرفر</div>
    </div>

    <div class="section-title">1. اختر الصندوق المستهدف</div>
    <span class="hint-code" id="selectedBoxCode">box_1</span>
    <div class="boxes-grid">
      <div class="box-option active" id="opt-box_1" onclick="selectBox('box_1')">
        <div class="box-header">
          <span class="box-name">البوكس الأول</span>
          <span class="pill" id="pill-box_1">فارغ</span>
        </div>
        <div class="box-meta" id="meta-box_1">المعرف: box_1 • جاهز للاستقبال</div>
      </div>
      <div class="box-option" id="opt-box_2" onclick="selectBox('box_2')">
        <div class="box-header">
          <span class="box-name">البوكس الثاني</span>
          <span class="pill" id="pill-box_2">فارغ</span>
        </div>
        <div class="box-meta" id="meta-box_2">المعرف: box_2 • جاهز للاستقبال</div>
      </div>
    </div>

    <div class="section-title">2. حدد مدة صلاحية فتح القفل</div>
    <div class="duration-inline">يبقى الكود والصندوق فعّالين طوال المدة المحددة بالدقائق</div>

    <div class="presets">
      <button type="button" class="preset-btn active" onclick="setDurationMin(1)">1 د</button>
      <button type="button" class="preset-btn" onclick="setDurationMin(2)">2 د</button>
      <button type="button" class="preset-btn" onclick="setDurationMin(3)">3 د</button>
      <button type="button" class="preset-btn" onclick="setDurationMin(4)">4 د</button>
      <button type="button" class="preset-btn" onclick="setDurationMin(5)">5 د</button>
    </div>

    <div class="slider-row">
      <div class="slider-val" id="durationLabel">1 د</div>
      <input type="range" id="durationSlider" min="1" max="10" value="1" oninput="setDurationMin(this.value)" />
    </div>

    <div class="tg-box">
      <div class="tg-top">
        <div class="section-title" style="margin:0;">3. معرّف تليجرام المستلم (Chat ID)</div>
        <a class="bot-link-btn" href="https://t.me/SmartLockerAhmad_bot" target="_blank">افتح بوت التليجرام ↗</a>
      </div>

      <input
        type="text"
        class="chat-input"
        id="chatIdInput"
        placeholder="أدخل رقم Chat ID الخاص بك (مثال فقط: 9107579277)"
        autocomplete="off"
      />

      <ul class="tg-notes">
        <li>ادخل <a href="https://t.me/SmartLockerAhmad_bot" target="_blank">@SmartLockerAhmad_bot</a> واضغط <b>Start</b> ليرسل لك البوت رقم الـ <b>Chat ID</b> الخاص بك مباشرة.</li>
        <li>يرجى إدخال رقم الـ <b>Chat ID</b> الخاص بك هنا قبل الضغط على توليد الكود (لن يتم توليد الكود على الرقم التوضيحي أو بدون معرّف صحيح).</li>
      </ul>
    </div>

    <div class="error-msg" id="errorBox"></div>

    <button type="button" class="primary-btn" id="generateBtn" onclick="generateOtp()">
      توليد وإرسال كود OTP عبر تليجرام
    </button>

    <div class="result-card" id="resultCard">
      <div class="result-top">
        <span id="activeBoxLabel">مفعّل على: box_1</span>
        <span class="timer-box" id="countdownTimer">المتبقي: 01:00</span>
      </div>

      <div class="otp-display" id="otpCodeText">----</div>

      <div class="keypad-box">
        <div class="keypad-cmd">على لوحة مفاتيح الصندوق اكتب: <span id="keypadHint">----#</span></div>
        <div class="keypad-sub" id="keypadSubText">الكود صالح طوال فترة الاستئجار المحددة (1 دقيقة)</div>
      </div>

      <div class="tg-status" id="tgStatusText">✓ تم إرسال الكود عبر تليجرام</div>

      <div class="actions-row">
        <button type="button" class="btn-copy" onclick="copyOtp()">نسخ الكود</button>
        <button type="button" class="btn-cancel" onclick="cancelOtp()">إلغاء الكود</button>
      </div>
    </div>
  </div>

  <script>
    let selectedBox = "box_1";
    let selectedDurationMin = 1;
    let currentOtp = null;
    let timerInterval = null;
    let latestBoxesState = {};

    function showError(msg) {
      const el = document.getElementById("errorBox");
      el.textContent = msg;
      el.style.display = "block";
    }

    function clearError() {
      const el = document.getElementById("errorBox");
      el.textContent = "";
      el.style.display = "none";
    }

    function selectBox(boxId) {
      selectedBox = boxId;
      document.getElementById("selectedBoxCode").textContent = boxId;
      document.getElementById("opt-box_1").classList.toggle("active", boxId === "box_1");
      document.getElementById("opt-box_2").classList.toggle("active", boxId === "box_2");
      updateGenerateButtonForSelectedBox();
    }

    function getRemainingSec(boxObj, nowSec) {
      if (!boxObj || !boxObj.code || !boxObj.expires_at) return 0;
      return Math.max(0, Math.ceil(boxObj.expires_at - nowSec));
    }

    function formatSecondsMMSS(totalSec) {
      const safeSec = Math.max(0, Math.floor(totalSec));
      const mins = String(Math.floor(safeSec / 60)).padStart(2, "0");
      const secs = String(safeSec % 60).padStart(2, "0");
      return `${mins}:${secs}`;
    }

    function updateGenerateButtonForSelectedBox() {
      const btn = document.getElementById("generateBtn");
      const nowSec = Date.now() / 1000;
      const boxObj = latestBoxesState[selectedBox];
      const rem = getRemainingSec(boxObj, nowSec);

      if (rem > 0) {
        btn.disabled = true;
        btn.classList.add("btn-locked");
        btn.textContent = `الصندوق محجوز حالياً (${formatSecondsMMSS(rem)})`;
      } else {
        btn.disabled = false;
        btn.classList.remove("btn-locked");
        btn.textContent = "توليد وإرسال كود OTP عبر تليجرام";
      }
    }

    function setDurationMin(val) {
      const num = Math.max(1, Math.min(10, parseInt(val, 10) || 1));
      selectedDurationMin = num;
      document.getElementById("durationLabel").textContent = `${num} د`;
      document.getElementById("durationSlider").value = num;

      document.querySelectorAll(".preset-btn").forEach((btn) => {
        const btnMin = parseInt(btn.textContent, 10);
        btn.classList.toggle("active", btnMin === num);
      });
    }

    function startRentalTimer(totalSeconds) {
      if (timerInterval) clearInterval(timerInterval);
      let remaining = Math.max(1, parseInt(totalSeconds, 10) || 60);

      const updateText = () => {
        document.getElementById("countdownTimer").textContent = `المتبقي: ${formatSecondsMMSS(remaining)}`;
      };

      updateText();
      timerInterval = setInterval(() => {
        remaining -= 1;
        updateText();
        if (remaining <= 0) {
          clearInterval(timerInterval);
          timerInterval = null;
          refreshStatus();
        }
      }, 1000);
    }

    async function generateOtp() {
      clearError();
      const nowSec = Date.now() / 1000;
      const rem = getRemainingSec(latestBoxesState[selectedBox], nowSec);
      if (rem > 0) {
        showError(`هذا الصندوق محجوز حالياً ولا يمكن حجزه حتى انتهاء المدة المتبقية (${formatSecondsMMSS(rem)}).`);
        updateGenerateButtonForSelectedBox();
        return;
      }

      const rawChatId = document.getElementById("chatIdInput").value.trim();

      if (!rawChatId) {
        showError("يرجى إدخال رقم Chat ID الخاص بك من البوت أولاً قبل توليد الكود.");
        document.getElementById("chatIdInput").focus();
        return;
      }

      if (!/^-?\d+$/.test(rawChatId)) {
        showError("رقم Chat ID يجب أن يكون أرقاماً صحيحة فقط كما يرسلها البوت عند كتابة /start.");
        document.getElementById("chatIdInput").focus();
        return;
      }

      const btn = document.getElementById("generateBtn");
      btn.disabled = true;
      btn.textContent = "جاري التوليد والإرسال...";

      try {
        const res = await fetch("/api/generate-otp", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({
            box_id: selectedBox,
            duration_min: selectedDurationMin,
            duration_sec: selectedDurationMin * 60,
            chat_id: rawChatId
          })
        });
        const data = await res.json();

        if (!res.ok || !data.ok) {
          showError(data.error || "تعذر توليد الكود أو إرساله.");
          refreshStatus();
          return;
        }

        currentOtp = data.code;
        document.getElementById("activeBoxLabel").textContent = `مفعّل على: ${data.box_id}`;
        document.getElementById("otpCodeText").textContent = data.code;
        document.getElementById("keypadHint").textContent = `${data.code}#`;
        document.getElementById("keypadSubText").textContent =
          `الكود صالح طوال فترة الاستئجار المحددة (${data.duration_min} دقيقة)`;
        document.getElementById("tgStatusText").textContent =
          `✓ تم إرسال الكود عبر تليجرام إلى: ${data.chat_id}`;
        document.getElementById("resultCard").style.display = "block";

        startRentalTimer(data.duration_sec);
        await refreshStatus();
      } catch (err) {
        showError("حدث خطأ في الاتصال بالسيرفر.");
        updateGenerateButtonForSelectedBox();
      }
    }

    function copyOtp() {
      if (!currentOtp) return;
      navigator.clipboard?.writeText(currentOtp);
    }

    async function cancelOtp() {
      clearError();
      try {
        await fetch("/api/cancel-otp", {
          method: "POST",
          headers: { "Content-Type": "application/json" },
          body: JSON.stringify({ box_id: selectedBox })
        });
        if (timerInterval) clearInterval(timerInterval);
        document.getElementById("resultCard").style.display = "none";
        currentOtp = null;
        await refreshStatus();
      } catch (e) {
        showError("تعذر إلغاء الكود.");
      }
    }

    async function refreshStatus() {
      try {
        const res = await fetch("/api/status");
        const data = await res.json();
        latestBoxesState = data || {};
        const now = Date.now() / 1000;

        ["box_1", "box_2"].forEach((id) => {
          const b = latestBoxesState[id];
          const pill = document.getElementById(`pill-${id}`);
          const meta = document.getElementById(`meta-${id}`);
          const opt = document.getElementById(`opt-${id}`);
          const rem = getRemainingSec(b, now);

          if (rem > 0) {
            pill.textContent = `محجوز (${formatSecondsMMSS(rem)})`;
            pill.classList.add("locked-pill");
            opt.classList.add("locked");
            meta.textContent = `مشغول حالياً • متبقي ${formatSecondsMMSS(rem)} لانتهاء الصلاحية`;
          } else {
            pill.textContent = "فارغ";
            pill.classList.remove("locked-pill");
            opt.classList.remove("locked");
            meta.textContent = `المعرف: ${id} • جاهز للاستقبال`;
          }
        });

        updateGenerateButtonForSelectedBox();
      } catch (e) {}
    }

    refreshStatus();
    setInterval(refreshStatus, 1000);
  </script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML_PAGE)


@app.route("/api/status")
def api_status():
    cleanup_expired_boxes()
    return jsonify(BOXES)


@app.route("/api/generate-otp", methods=["POST"])
def api_generate_otp():
    now = time.time()
    cleanup_expired_boxes(now)

    payload = request.get_json(silent=True) or {}
    box_id = str(payload.get("box_id", "box_1")).strip()
    if box_id not in BOXES:
        return jsonify({"ok": False, "error": "معرّف الصندوق غير صحيح."}), 400

    active_box = BOXES[box_id]
    if active_box["code"] and now <= active_box["expires_at"]:
        remaining_sec = max(1, int(active_box["expires_at"] - now))
        return jsonify({
            "ok": False,
            "error": f"هذا الصندوق محجوز حالياً ولا يمكن حجزه حتى انتهاء المدة المتبقية ({remaining_sec} ثانية)."
        }), 409

    if "duration_min" in payload and payload.get("duration_min") is not None:
        try:
            duration_min = int(payload.get("duration_min", 1))
        except (ValueError, TypeError):
            duration_min = 1
    else:
        try:
            raw_sec = int(payload.get("duration_sec", 60))
            duration_min = max(1, round(raw_sec / 60))
        except (ValueError, TypeError):
            duration_min = 1

    duration_min = max(1, min(10, duration_min))
    duration_sec = duration_min * 60

    chat_id = str(payload.get("chat_id", "")).strip()
    if not chat_id or not chat_id.lstrip("-").isdigit():
        return jsonify({
            "ok": False,
            "error": "يرجى إدخال رقم Chat ID صحيح الخاص بك من البوت قبل توليد الكود."
        }), 400

    code = f"{random.randint(1000, 9999)}"

    BOXES[box_id]["code"] = code
    BOXES[box_id]["duration_min"] = duration_min
    BOXES[box_id]["expires_at"] = now + duration_sec

    msg = (
        f"🔐 <b>رمز التحقق للصندوق الذكي</b>\n"
        f"📦 الصندوق: <code>{box_id}</code>\n"
        f"🔑 الرمز: <b>{code}</b>\n"
        f"⏱️ مدة صلاحية الكود والحجز: <b>{duration_min} دقيقة</b>\n"
        f"⌨️ اكتب على لوحة المفاتيح: <code>{code}#</code>"
    )
    sent, err = send_telegram_message(chat_id, msg)
    if not sent:
        BOXES[box_id]["code"] = None
        BOXES[box_id]["expires_at"] = 0
        return jsonify({"ok": False, "error": err}), 500

    return jsonify({
        "ok": True,
        "box_id": box_id,
        "code": code,
        "duration_min": duration_min,
        "duration_sec": duration_sec,
        "chat_id": chat_id
    })


@app.route("/api/cancel-otp", methods=["POST"])
def api_cancel_otp():
    payload = request.get_json(silent=True) or {}
    box_id = str(payload.get("box_id", "box_1")).strip()
    if box_id in BOXES:
        BOXES[box_id]["code"] = None
        BOXES[box_id]["expires_at"] = 0
    return jsonify({"ok": True})


@app.route("/api/verify-otp", methods=["POST", "GET"])
def api_verify_otp():
    if request.method == "GET":
        box_id = str(request.args.get("box_id") or request.args.get("box") or "box_1").strip()
        entered_code = str(request.args.get("code") or request.args.get("otp") or "").replace("#", "").strip()
    else:
        payload = request.get_json(silent=True)
        if not isinstance(payload, dict):
            payload = request.form.to_dict() if request.form else {}
        box_id = str(payload.get("box_id") or payload.get("box") or "box_1").strip()
        entered_code = str(payload.get("code") or payload.get("otp") or "").replace("#", "").strip()

    now = time.time()
    box = BOXES.get(box_id)
    if not box:
        print(f"[VERIFY] unknown box_id={box_id} code={entered_code}", flush=True)
        return jsonify({"valid": False, "reason": "unknown_box"}), 404

    if box["code"] and now <= box["expires_at"] and entered_code == box["code"]:
        remaining_sec = max(1, int(box["expires_at"] - now))
        print(
            f"[VERIFY] VALID (rental stays active) box_id={box_id} code={entered_code} remaining_sec={remaining_sec}",
            flush=True,
        )
        return jsonify({
            "valid": True,
            "duration_min": box["duration_min"],
            "remaining_sec": remaining_sec
        })

    expired = bool(box["code"] and now > box["expires_at"])
    if expired:
        box["code"] = None
        box["expires_at"] = 0

    print(
        f"[VERIFY] INVALID box_id={box_id} entered={entered_code} expected={box['code']} expired={expired}",
        flush=True,
    )
    return jsonify({"valid": False})


@app.route("/telegram-webhook", methods=["POST"])
def telegram_webhook():
    update = request.get_json(silent=True) or {}
    message = update.get("message") or update.get("edited_message") or {}
    chat = message.get("chat") or {}
    chat_id = chat.get("id")
    text = (message.get("text") or "").strip()

    if chat_id and text.startswith("/start"):
        reply = (
            f"أهلاً بك في بوت <b>الصندوق الذكي لتسليم الطرود</b> 👋\n\n"
            f"رقم معرّف حسابك (<b>Chat ID</b>) هو:\n"
            f"<code>{chat_id}</code>\n\n"
            f"انسخ هذا الرقم وضعه في خانة معرّف تليجرام في صفحة التحكم لتوليد واستلام رمز التحقق (OTP)."
        )
        send_telegram_message(str(chat_id), reply)

    return jsonify({"ok": True})


if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
