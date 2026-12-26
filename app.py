import os
import json
import time
import hashlib
import random
import threading
import requests
from flask import Flask, jsonify, request, render_template_string
from flask_cors import CORS

# --- CONFIGURATION ---
SOURCE_API = "https://api880.inpay88.net/api/webapi/GetNoaverageEmerdList"
OUTPUT_FILE = "wingo_30sec_history.json"
ADMIN_PASSWORD = os.environ.get("ADMIN_PASS", "Verma@9543")

app = Flask(__name__)
CORS(app)

class MastermindAPI:
    def __init__(self):
        self.session = requests.Session()
        self.latest_data = {"status": "initializing", "message": "Waiting for first sync..."}
        self.last_period = None
        self.current_prediction = "BIG 🔴"
        self.is_manual = False

    def get_raw_history(self):
        """নতুন এন্ডপয়েন্ট থেকে হিস্ট্রি ডাটা সংগ্রহ"""
        try:
            payload = {
                "pageSize": 10,
                "pageNo": 1,
                "typeId": 1,
                "language": 0
            }
            headers = {
                'Content-Type': 'application/json',
                'User-Agent': f'Mastermind-Core-v21-{random.randint(100, 999)}'
            }
            r = self.session.post(SOURCE_API, json=payload, headers=headers, timeout=5)
            return r.json().get('data', {}).get('list', [])
        except:
            return []

    def process_and_save(self):
        """ডাটা প্রসেস করে আপনার নিজস্ব JSON ফাইলে সেভ করা"""
        history_data = self.get_raw_history()

        if history_data:
            new_period = history_data[0].get('issueNumber')

            # नया राउंड शुरू होने पर ऑटो-प्रेडिक्शन जनरेट करें
            if new_period != self.last_period:
                self.last_period = new_period
                self.is_manual = False
                self.current_prediction = "BIG 🔴" if random.random() > 0.5 else "SMALL 🟢"

            output = {
                "status": "success",
                "api_owner": "Mastermind Team",
                "last_sync": time.strftime("%Y-%m-%d %H:%M:%S"),
                "current_period": new_period,
                "next_prediction": self.current_prediction,
                "mode": "MANUAL" if self.is_manual else "AUTO",
                "history": history_data
            }

            self.latest_data = output

            with open(OUTPUT_FILE, 'w') as f:
                json.dump(output, f, indent=4)

            print(f"✅ Sync Successful: {output['last_sync']} | {self.current_prediction}")
        else:
            print("❌ Failed to fetch from source")

api_worker = MastermindAPI()

def background_sync():
    print("🚀 Mastermind Middle-Man API is Running...")
    while True:
        api_worker.process_and_save()
        time.sleep(1)

# --- PUBLIC API ENDPOINT ---
@app.route("/", methods=["GET"])
def get_data():
    return jsonify(api_worker.latest_data)

# --- ADMIN PANEL HTML ---
ADMIN_HTML = """
<!DOCTYPE html>
<html lang="hi">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Mastermind Admin Panel</title>
    <style>
        body { font-family: Arial, sans-serif; background: #111827; color: #fff; display: flex; justify-content: center; align-items: center; min-height: 100vh; margin: 0; padding: 15px; }
        .box { background: #1f2937; padding: 20px; border-radius: 12px; width: 100%; max-width: 450px; text-align: center; box-shadow: 0 4px 15px rgba(0,0,0,0.5); }
        input { width: 90%; padding: 12px; margin: 10px 0; border-radius: 6px; border: 1px solid #374151; background: #111827; color: #fff; font-size: 16px; }
        button { width: 100%; padding: 12px; margin-top: 8px; border: none; border-radius: 6px; font-size: 15px; font-weight: bold; cursor: pointer; }
        .btn-login { background: #3b82f6; color: white; }
        .btn-big { background: #ef4444; color: white; }
        .btn-small { background: #10b981; color: white; }
        .btn-auto { background: #6b7280; color: white; }
        .card { background: #111827; padding: 15px; border-radius: 8px; margin: 12px 0; border: 1px solid #374151; }
        .timer { font-size: 20px; color: #facc15; font-weight: bold; margin: 5px 0; }
        .pred { font-size: 24px; font-weight: bold; margin: 6px 0; }
        table { width: 100%; border-collapse: collapse; margin-top: 10px; font-size: 13px; }
        th, td { padding: 8px 4px; border-bottom: 1px solid #374151; text-align: center; }
        th { color: #9ca3af; }
        .status-ok { color: #10b981; font-size: 12px; }
        .status-wait { color: #f59e0b; font-size: 12px; }
    </style>
</head>
<body>
<div class="box">
    <h2>🔐 Mastermind Admin</h2>
    {% if not logged_in %}
        <form method="POST">
            <input type="password" name="password" placeholder="Admin Password डालें" required>
            <button type="submit" class="btn-login">लॉगिन करें</button>
        </form>
        {% if error %}<p style="color:#ef4444;">{{ error }}</p>{% endif %}
    {% else %}
        <div id="api-status" class="status-wait">API डेटा चेक हो रहा है...</div>

        <!-- अगला प्रेडिक्शन कंट्रोल कार्ड -->
        <div class="card">
            <div>अगला राउंड (Next Period): <b id="next-period">--</b></div>
            <div class="timer">बचा हुआ समय: <span id="sec">--</span>s</div>
            <div style="margin-top:8px;">अगला प्रेडिक्शन (<span id="mode">AUTO</span>):</div>
            <div class="pred" id="pred">लोड हो रहा है...</div>
            
            <button class="btn-big" onclick="setPrediction('BIG 🔴')">BIG 🔴 सेट करें</button>
            <button class="btn-small" onclick="setPrediction('SMALL 🟢')">SMALL 🟢 सेट करें</button>
            <button class="btn-auto" onclick="setPrediction('AUTO')">ऑटो मोड (AUTO)</button>
        </div>

        <!-- API से उठे हुए लाइव रिजल्ट की टेबल -->
        <div class="card">
            <h4 style="margin: 0 0 8px 0; color: #60a5fa;">📡 API से आया ताज़ा रिजल्ट (History)</h4>
            <table>
                <thead>
                    <tr>
                        <th>Period</th>
                        <th>Number</th>
                        <th>Size</th>
                        <th>Color</th>
                    </tr>
                </thead>
                <tbody id="history-body">
                    <tr><td colspan="4">डेटा लोड हो रहा है...</td></tr>
                </tbody>
            </table>
        </div>

        <script>
            const PASS = "{{ password }}";
            function updateStatus() {
                fetch('/')
                .then(r => r.json())
                .then(data => {
                    const statusEl = document.getElementById('api-status');
                    if (data.status === 'success' && data.history && data.history.length > 0) {
                        statusEl.className = 'status-ok';
                        statusEl.innerText = '✅ API Live Synced: ' + data.last_sync;

                        // अगला पीरियड नंबर निकालना
                        const lastIssue = data.current_period;
                        document.getElementById('next-period').innerText = (BigInt(lastIssue) + 1n).toString();
                        document.getElementById('pred').innerText = data.next_prediction || '--';
                        document.getElementById('mode').innerText = data.mode || 'AUTO';

                        // पिछले 5 रिजल्ट दिखाना
                        let rows = '';
                        data.history.slice(0, 5).forEach(item => {
                            const num = parseInt(item.number);
                            const size = num >= 5 ? 'BIG 🔴' : 'SMALL 🟢';
                            rows += `<tr>
                                <td>${item.issueNumber.slice(-4)}</td>
                                <td><b>${item.number}</b></td>
                                <td>${size}</td>
                                <td>${item.colour || '-'}</td>
                            </tr>`;
                        });
                        document.getElementById('history-body').innerHTML = rows;
                    } else {
                        statusEl.className = 'status-wait';
                        statusEl.innerText = '⏳ ' + (data.message || 'Source API से डेटा नहीं मिल रहा...');
                    }
                });

                const now = new Date().getSeconds();
                const rem = 30 - (now % 30);
                document.getElementById('sec').innerText = rem;
            }

            function setPrediction(val) {
                fetch('/admin/set', {
                    method: 'POST',
                    headers: {'Content-Type': 'application/json'},
                    body: JSON.stringify({password: PASS, prediction: val})
                })
                .then(r => r.json())
                .then(res => {
                    if(res.status === 'ok') updateStatus();
                });
            }
            setInterval(updateStatus, 1000);
            updateStatus();
        </script>
    {% endif %}
</div>
</body>
</html>
"""

@app.route("/admin", methods=["GET", "POST"])
def admin_panel():
    if request.method == "POST":
        pwd = request.form.get("password")
        if pwd == ADMIN_PASSWORD:
            return render_template_string(ADMIN_HTML, logged_in=True, password=pwd)
        return render_template_string(ADMIN_HTML, logged_in=False, error="गलत पासवर्ड!")
    return render_template_string(ADMIN_HTML, logged_in=False)

@app.route("/admin/set", methods=["POST"])
def set_prediction():
    data = request.get_json() or {}
    if data.get("password") != ADMIN_PASSWORD:
        return jsonify({"status": "error", "message": "Unauthorized"}), 401

    choice = data.get("prediction")
    if choice == "AUTO":
        api_worker.is_manual = False
        api_worker.current_prediction = "BIG 🔴" if random.random() > 0.5 else "SMALL 🟢"
    elif choice in ["BIG 🔴", "SMALL 🟢"]:
        api_worker.is_manual = True
        api_worker.current_prediction = choice
    else:
        return jsonify({"status": "error", "message": "Invalid choice"}), 400

    return jsonify({"status": "ok", "prediction": api_worker.current_prediction})

# Start background sync thread
threading.Thread(target=background_sync, daemon=True).start()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="0.0.0.0", port=port)
