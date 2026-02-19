from flask import Flask, request, jsonify, render_template
import sqlite3
import datetime
import uuid
import os

app = Flask(__name__)

DB_PATH = 'emergency.db'

PRIORITY_MAP = {
    'Fire':    'Critical',
    'Medical': 'High',
    'Police':  'Urgent'
}

# ─────────────────────────────────────────────
# Database
# ─────────────────────────────────────────────

def get_db():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    return conn

def init_db():
    with get_db() as conn:
        conn.execute('''
            CREATE TABLE IF NOT EXISTS alerts (
                id            TEXT PRIMARY KEY,
                emergency_type TEXT NOT NULL,
                latitude      REAL,
                longitude     REAL,
                timestamp     TEXT NOT NULL,
                priority      TEXT NOT NULL,
                status        TEXT DEFAULT "Received"
            )
        ''')
        conn.commit()

# ─────────────────────────────────────────────
# Routes – Pages
# ─────────────────────────────────────────────

@app.route('/')
def citizen():
    return render_template('citizen.html')

@app.route('/dashboard')
def dashboard():
    return render_template('dashboard.html')

# ─────────────────────────────────────────────
# Routes – API
# ─────────────────────────────────────────────

@app.route('/api/alert', methods=['POST'])
def submit_alert():
    data    = request.get_json(force=True)
    etype   = data.get('type', '').strip()
    lat     = data.get('latitude')
    lng     = data.get('longitude')

    if etype not in PRIORITY_MAP:
        return jsonify({'success': False, 'error': 'Invalid emergency type'}), 400

    alert_id  = str(uuid.uuid4())[:8].upper()
    timestamp = datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    priority  = PRIORITY_MAP[etype]

    with get_db() as conn:
        conn.execute(
            'INSERT INTO alerts VALUES (?, ?, ?, ?, ?, ?, ?)',
            (alert_id, etype, lat, lng, timestamp, priority, 'Received')
        )
        conn.commit()

    return jsonify({'success': True, 'alert_id': alert_id, 'priority': priority})


@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    with get_db() as conn:
        rows = conn.execute(
            'SELECT * FROM alerts ORDER BY timestamp DESC'
        ).fetchall()

    alerts = [dict(row) for row in rows]
    # Rename key to match frontend expectations
    for a in alerts:
        a['type'] = a.pop('emergency_type')
    return jsonify(alerts)


@app.route('/api/alert/<alert_id>/status', methods=['PUT'])
def update_status(alert_id):
    data       = request.get_json(force=True)
    new_status = data.get('status', '').strip()

    valid_statuses = ['Received', 'Dispatched', 'Resolved']
    if new_status not in valid_statuses:
        return jsonify({'success': False, 'error': 'Invalid status'}), 400

    with get_db() as conn:
        conn.execute(
            'UPDATE alerts SET status = ? WHERE id = ?',
            (new_status, alert_id)
        )
        conn.commit()

    return jsonify({'success': True})


@app.route('/api/stats', methods=['GET'])
def get_stats():
    with get_db() as conn:
        total      = conn.execute('SELECT COUNT(*) FROM alerts').fetchone()[0]
        received   = conn.execute("SELECT COUNT(*) FROM alerts WHERE status='Received'").fetchone()[0]
        dispatched = conn.execute("SELECT COUNT(*) FROM alerts WHERE status='Dispatched'").fetchone()[0]
        resolved   = conn.execute("SELECT COUNT(*) FROM alerts WHERE status='Resolved'").fetchone()[0]

    return jsonify({
        'total': total,
        'received': received,
        'dispatched': dispatched,
        'resolved': resolved
    })


# ─────────────────────────────────────────────
# Entry Point
# ─────────────────────────────────────────────

if __name__ == '__main__':
    init_db()
    print("\n" + "="*50)
    print("  🚨  CITIZEN EMERGENCY HELP SYSTEM  🚨")
    print("="*50)
    print("  Citizen Portal  → http://127.0.0.1:5000/")
    print("  Authority Dashboard → http://127.0.0.1:5000/dashboard")
    print("="*50 + "\n")
    app.run(debug=True, port=5000)
