"""
Chạy file này để mở giao diện xem database:
    python xem_db.py
Sau đó mở trình duyệt vào: http://localhost:5000
"""

from flask import Flask, render_template_string, jsonify
import sqlite3
import datetime

app = Flask(__name__)
DB_PATH = "quan_ly_lab.db"

HTML = """
<!DOCTYPE html>
<html lang="vi">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>Quản lý Lab - Lịch sử nhận dạng</title>
<style>
  * { box-sizing: border-box; margin: 0; padding: 0; }
  body {
    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
    background: #f5f5f5;
    color: #1a1a1a;
    padding: 24px;
  }
  h1 { font-size: 22px; font-weight: 600; margin-bottom: 4px; }
  .sub { color: #666; font-size: 14px; margin-bottom: 24px; }

  .stats {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(150px, 1fr));
    gap: 12px;
    margin-bottom: 24px;
  }
  .stat-card {
    background: #fff;
    border: 0.5px solid #e0e0e0;
    border-radius: 10px;
    padding: 16px;
  }
  .stat-label { font-size: 12px; color: #888; margin-bottom: 4px; }
  .stat-val { font-size: 28px; font-weight: 600; }

  .card {
    background: #fff;
    border: 0.5px solid #e0e0e0;
    border-radius: 12px;
    overflow: hidden;
    margin-bottom: 20px;
  }
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 14px 20px;
    border-bottom: 0.5px solid #e8e8e8;
  }
  .card-title { font-size: 15px; font-weight: 500; }

  .btn-refresh {
    background: none;
    border: 0.5px solid #ccc;
    border-radius: 8px;
    padding: 6px 14px;
    font-size: 13px;
    cursor: pointer;
    display: flex;
    align-items: center;
    gap: 6px;
  }
  .btn-refresh:hover { background: #f0f0f0; }

  table { width: 100%; border-collapse: collapse; }
  thead { background: #fafafa; }
  th {
    padding: 10px 20px;
    text-align: left;
    font-size: 12px;
    font-weight: 500;
    color: #888;
    text-transform: uppercase;
    letter-spacing: 0.05em;
    border-bottom: 0.5px solid #e8e8e8;
  }
  td {
    padding: 12px 20px;
    font-size: 14px;
    border-bottom: 0.5px solid #f0f0f0;
  }
  tr:last-child td { border-bottom: none; }
  tr:hover td { background: #fafafa; }

  .badge {
    display: inline-block;
    padding: 3px 10px;
    border-radius: 20px;
    font-size: 12px;
    font-weight: 500;
    background: #e8f4ff;
    color: #1a6fbf;
  }
  .id-col { color: #aaa; font-size: 13px; }
  .time-col { color: #555; }

  .empty { padding: 40px 20px; text-align: center; color: #aaa; font-size: 14px; }

  .chart-wrap { padding: 20px; }
  .bar-row {
    display: flex;
    align-items: center;
    gap: 10px;
    margin-bottom: 8px;
    font-size: 13px;
  }
  .bar-label { min-width: 130px; color: #555; white-space: nowrap; overflow: hidden; text-overflow: ellipsis; }
  .bar-track { flex: 1; background: #f0f0f0; border-radius: 4px; height: 20px; overflow: hidden; }
  .bar-fill { height: 100%; background: #378ADD; border-radius: 4px; transition: width 0.5s ease; }
  .bar-count { min-width: 30px; text-align: right; font-weight: 500; color: #333; }

  .dot {
    width: 8px; height: 8px; border-radius: 50%; background: #4caf50;
    display: inline-block; margin-right: 6px;
    animation: pulse 1.5s infinite;
  }
  @keyframes pulse { 0%,100%{opacity:1} 50%{opacity:0.3} }
</style>
</head>
<body>

<h1>🔬 Quản lý Lab</h1>
<p class="sub">Lịch sử nhận dạng linh kiện từ camera AI</p>

<div class="stats" id="stats">
  <div class="stat-card"><div class="stat-label">Tổng lần ghi nhận</div><div class="stat-val" id="total">—</div></div>
  <div class="stat-card"><div class="stat-label">Hôm nay</div><div class="stat-val" id="today">—</div></div>
  <div class="stat-card"><div class="stat-label">Loại linh kiện</div><div class="stat-val" id="kinds">—</div></div>
  <div class="stat-card"><div class="stat-label">Ghi nhận gần nhất</div><div class="stat-val" style="font-size:14px;padding-top:6px;" id="latest">—</div></div>
</div>

<div class="card">
  <div class="card-header">
    <span class="card-title">Thống kê theo loại linh kiện</span>
  </div>
  <div class="chart-wrap" id="chart"></div>
</div>

<div class="card">
  <div class="card-header">
    <span class="card-title"><span class="dot"></span>Nhật ký ghi nhận</span>
    <button class="btn-refresh" onclick="load()">↻ Tải lại</button>
  </div>
  <table>
    <thead>
      <tr>
        <th>#</th>
        <th>Linh kiện</th>
        <th>Thời gian ghi nhận</th>
      </tr>
    </thead>
    <tbody id="tbody"></tbody>
  </table>
</div>

<script>
async function load() {
  const res = await fetch('/api/data');
  const d = await res.json();

  document.getElementById('total').textContent = d.total;
  document.getElementById('today').textContent = d.today;
  document.getElementById('kinds').textContent = d.kinds;
  document.getElementById('latest').textContent = d.latest || '—';

  const tbody = document.getElementById('tbody');
  if (d.rows.length === 0) {
    tbody.innerHTML = '<tr><td colspan="3" class="empty">Chưa có dữ liệu nào</td></tr>';
  } else {
    tbody.innerHTML = d.rows.map(r => `
      <tr>
        <td class="id-col">${r[0]}</td>
        <td><span class="badge">${r[1]}</span></td>
        <td class="time-col">${r[2]}</td>
      </tr>
    `).join('');
  }

  const chart = document.getElementById('chart');
  const max = Math.max(...d.stats.map(s => s[1]), 1);
  chart.innerHTML = d.stats.length === 0
    ? '<p style="color:#aaa;font-size:14px;">Chưa có dữ liệu</p>'
    : d.stats.map(s => `
      <div class="bar-row">
        <div class="bar-label">${s[0]}</div>
        <div class="bar-track">
          <div class="bar-fill" style="width:${Math.round(s[1]/max*100)}%"></div>
        </div>
        <div class="bar-count">${s[1]}</div>
      </div>
    `).join('');
}

load();
setInterval(load, 5000);
</script>
</body>
</html>
"""


@app.route("/")
def index():
    return render_template_string(HTML)


@app.route("/api/data")
def api_data():
    conn = sqlite3.connect(DB_PATH)
    c = conn.cursor()

    c.execute("SELECT COUNT(*) FROM lich_su_muon_tra")
    total = c.fetchone()[0]

    today = datetime.date.today().isoformat()
    c.execute(
        "SELECT COUNT(*) FROM lich_su_muon_tra WHERE thoi_gian_ghi_nhan LIKE ?", (today + "%",))
    today_count = c.fetchone()[0]

    c.execute("SELECT COUNT(DISTINCT ten_linh_kien) FROM lich_su_muon_tra")
    kinds = c.fetchone()[0]

    c.execute(
        "SELECT thoi_gian_ghi_nhan FROM lich_su_muon_tra ORDER BY id DESC LIMIT 1")
    latest_row = c.fetchone()
    latest = latest_row[0] if latest_row else None

    c.execute("SELECT ten_linh_kien, COUNT(*) as cnt FROM lich_su_muon_tra GROUP BY ten_linh_kien ORDER BY cnt DESC")
    stats = c.fetchall()

    c.execute(
        "SELECT id, ten_linh_kien, thoi_gian_ghi_nhan FROM lich_su_muon_tra ORDER BY id DESC LIMIT 100")
    rows = c.fetchall()

    conn.close()
    return jsonify(total=total, today=today_count, kinds=kinds, latest=latest, stats=stats, rows=rows)


if __name__ == "__main__":
    print("Mở trình duyệt vào: http://localhost:5050")
    # Đổi port từ 5000 sang 5050
    app.run(debug=True, port=5050)
