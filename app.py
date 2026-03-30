import os, time, threading, sqlite3, platform, subprocess
from flask import Flask, jsonify, render_template_string

app = Flask(__name__)
DB_FILE = 'network_audit.db'

# --- CONFIGURATION: SPECIFY YOUR IPs HERE ---
# Use 'tracert 8.8.8.8' in your terminal to find these hops.
MESH_IP = "YOUR_MESH_GATEWAY_IP"     # e.g., "192.168.1.1"
ROUTER_IP = "YOUR_MAIN_ROUTER_IP"   # e.g., "192.168.0.1"
EXTERNAL_IP = "8.8.8.8"             # Standard Google DNS for ISP testing
# --------------------------------------------

def init_db():
    with sqlite3.connect(DB_FILE) as conn:
        conn.execute('''CREATE TABLE IF NOT EXISTS stats 
                        (timestamp DATETIME DEFAULT CURRENT_TIMESTAMP, 
                         h1 REAL, h2 REAL, h3 REAL)''')
        conn.execute('''CREATE TABLE IF NOT EXISTS outages 
                        (start_time DATETIME, duration_sec REAL, culprit TEXT)''')

def ping(ip):
    # Validates if the user has replaced the placeholder text
    if "YOUR_" in ip: return 0 
    
    param = '-n' if platform.system().lower() == 'windows' else '-c'
    cmd = ['ping', param, '1', '-w', '1000', ip]
    start = time.time()
    res = subprocess.run(cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return (time.time() - start) * 1000 if res.returncode == 0 else 0

def monitor():
    outage_start = None
    while True:
        l1, l2, l3 = ping(MESH_IP), ping(ROUTER_IP), ping(EXTERNAL_IP)
        with sqlite3.connect(DB_FILE) as conn:
            conn.execute("INSERT INTO stats (h1, h2, h3) VALUES (?, ?, ?)", (l1, l2, l3))
            if l3 == 0:
                if not outage_start: outage_start = time.time()
            elif outage_start:
                dur = time.time() - outage_start
                if dur > 4:
                    who = "ISP" if l2 > 0 else ("Main Router" if l1 > 0 else "Mesh Network")
                    conn.execute("INSERT INTO outages (start_time, duration_sec, culprit) VALUES (datetime(?, 'unixepoch'), ?, ?)", 
                                 (outage_start, round(dur, 2), who))
                outage_start = None
        time.sleep(2)

@app.route('/')
def home():
    return render_template_string(HTML_TEMPLATE)

@app.route('/data')
def get_data():
    with sqlite3.connect(DB_FILE) as conn:
        stats = conn.execute("SELECT timestamp, h1, h2, h3 FROM stats WHERE timestamp >= datetime('now', '-1 day')").fetchall()
        logs = conn.execute("SELECT start_time, duration_sec, culprit FROM outages ORDER BY start_time DESC LIMIT 10").fetchall()
        summary = conn.execute("SELECT SUM(duration_sec), COUNT(*) FROM outages WHERE start_time >= datetime('now', '-1 day')").fetchone()
    return jsonify({
        "labels": [s[0] for s in stats], "h1": [s[1] for s in stats], "h2": [s[2] for s in stats], "h3": [s[3] for s in stats],
        "logs": [{"time": l[0], "dur": l[1], "who": l[2]} for l in logs],
        "total_min": round((summary[0] or 0) / 60, 2), "count": summary[1] or 0
    })

HTML_TEMPLATE = '''
<!DOCTYPE html>
<html>
<head>
    <title>Network Audit Dashboard</title>
    <script src="https://cdn.jsdelivr.net/npm/chart.js"></script>
    <style>
        body { font-family: sans-serif; background: #0f172a; color: #f8fafc; padding: 20px; }
        .grid { display: grid; grid-template-columns: repeat(3, 1fr); gap: 20px; margin-bottom: 20px; }
        .card { background: #1e293b; padding: 20px; border-radius: 12px; border: 1px solid #334155; }
        .stat-val { font-size: 2.2em; font-weight: bold; color: #38bdf8; }
        table { width: 100%; border-collapse: collapse; margin-top: 15px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #334155; }
        .culprit { color: #f87171; font-weight: bold; }
    </style>
</head>
<body>
    <div style="max-width: 1100px; margin: auto;">
        <h1>Network Audit Dashboard</h1>
        <div class="grid">
            <div class="card"><div>Outage Count (24h)</div><div class="stat-val" id="count">0</div></div>
            <div class="card"><div>Total Downtime</div><div class="stat-val"><span id="mins">0</span>m</div></div>
            <div class="card"><div>Current Status</div><div class="stat-val" id="status" style="color:#4ade80">ONLINE</div></div>
        </div>
        <div class="card" style="margin-bottom:20px;"><canvas id="chart" height="100"></canvas></div>
        <div class="card">
            <h3>Outage Log (Root Cause Analysis)</h3>
            <table id="logTable"><thead><tr><th>Start Time</th><th>Duration</th><th>Point of Failure</th></tr></thead><tbody></tbody></table>
        </div>
    </div>
    <script>
        async function refresh() {
            try {
                const r = await fetch('/data'); const d = await r.json();
                document.getElementById('count').innerText = d.count;
                document.getElementById('mins').innerText = d.total_min;
                const ctx = document.getElementById('chart').getContext('2d');
                new Chart(ctx, {
                    type: 'line', data: {
                        labels: d.labels,
                        datasets: [
                            { label: 'ISP', data: d.h3, borderColor: '#ef4444', pointRadius: 0 },
                            { label: 'Main Router', data: d.h2, borderColor: '#fbbf24', pointRadius: 0 },
                            { label: 'Mesh Network', data: d.h1, borderColor: '#38bdf8', pointRadius: 0 }
                        ]
                    },
                    options: { animation: false, scales: { y: { beginAtZero: true } } }
                });
                document.querySelector('#logTable tbody').innerHTML = d.logs.map(l => 
                    `<tr><td>${l.time}</td><td>${l.dur}s</td><td class="culprit">${l.who}</td></tr>`).join('');
            } catch (e) {}
        }
        setInterval(refresh, 10000); refresh();
    </script>
</body>
</html>
'''

if __name__ == '__main__':
    init_db(); threading.Thread(target=monitor, daemon=True).start()
    app.run(host='0.0.0.0', port=5000)
