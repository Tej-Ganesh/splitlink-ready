from flask import Flask, request, redirect, jsonify, g, send_from_directory
import sqlite3, uuid, datetime, os, hashlib, hmac, secrets, jwt
from werkzeug.utils import secure_filename
from apscheduler.schedulers.background import BackgroundScheduler
from services.google_vision import analyze_image_file
from services.amazon_pa import search_amazon_by_keywords

SECRET_KEY = os.environ.get('SECRET_KEY', 'devsecret')
JWT_SECRET = os.environ.get('JWT_SECRET', 'jwtsecret')
DB_PATH = os.environ.get('CLICK_DB', 'clicks_deploy.db')
UPLOAD_FOLDER = os.environ.get('UPLOAD_FOLDER', 'uploads')
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

def get_db():
    db = getattr(g, '_database', None)
    if db is None:
        db = g._database = sqlite3.connect(DB_PATH, detect_types=sqlite3.PARSE_DECLTYPES)
        db.row_factory = sqlite3.Row
    return db

def init_db():
    db = get_db()
    db.executescript(open('backend/schema.sql').read())
    db.commit()

app = Flask(__name__, static_folder='../frontend', static_url_path='')
app.config['UPLOAD_FOLDER'] = UPLOAD_FOLDER

@app.before_request
def before_request():
    get_db()

@app.teardown_appcontext
def close_connection(exception):
    db = getattr(g, '_database', None)
    if db is not None:
        db.close()

def hash_password(password, salt=None):
    if not salt:
        salt = secrets.token_hex(16)
    pw = hashlib.pbkdf2_hmac('sha256', password.encode(), salt.encode(), 100000).hex()
    return f'{salt}${pw}'

def verify_password(stored, provided):
    try:
        salt, pw = stored.split('$')
        check = hashlib.pbkdf2_hmac('sha256', provided.encode(), salt.encode(), 100000).hex()
        return hmac.compare_digest(check, pw)
    except Exception:
        return False

def create_token(user_id, username):
    payload = {'user_id': user_id, 'username': username, 'iat': datetime.datetime.utcnow().timestamp()}
    return jwt.encode(payload, JWT_SECRET, algorithm='HS256')

def decode_token(token):
    try:
        return jwt.decode(token, JWT_SECRET, algorithms=['HS256'])
    except Exception:
        return None

# Scheduler (simple) for ingestion job (placeholder)
def scheduled_ingest_job():
    try:
        print('Scheduled ingest would run here (hook to ingest script).')
    except Exception as e:
        print('Ingest job failed', e)

scheduler = BackgroundScheduler()
scheduler.add_job(scheduled_ingest_job, 'interval', minutes=60)  # every hour
scheduler.start()

@app.route('/init', methods=['POST'])
def init():
    init_db()
    return jsonify({"status":"ok","message":"db initialized"})

@app.route('/register', methods=['POST'])
def register():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    if not username or not password:
        return jsonify({'error':'username & password required'}), 400
    db = get_db()
    hashed = hash_password(password)
    try:
        cur = db.execute('INSERT INTO users (username, password_hash, created_at) VALUES (?,?,?)', (username, hashed, datetime.datetime.utcnow()))
        db.commit()
        user_id = cur.lastrowid
        token = create_token(user_id, username)
        return jsonify({'status':'ok','token':token, 'username': username})
    except sqlite3.IntegrityError:
        return jsonify({'error':'username exists'}), 400

@app.route('/login', methods=['POST'])
def login():
    data = request.get_json() or {}
    username = data.get('username')
    password = data.get('password')
    db = get_db()
    user = db.execute('SELECT user_id,username,password_hash FROM users WHERE username=?', (username,)).fetchone()
    if not user or not verify_password(user['password_hash'], password):
        return jsonify({'error':'invalid credentials'}), 401
    token = create_token(user['user_id'], username)
    return jsonify({'status':'ok','token':token, 'username': username})

def auth_required(req):
    auth = req.headers.get('Authorization','')
    if auth.startswith('Bearer '):
        token = auth.split(' ',1)[1]
        data = decode_token(token)
        return data
    return None

@app.route('/r/<username>/<asin>', methods=['GET'])
def redirect_link(username, asin):
    db = get_db()
    user = db.execute('SELECT user_id FROM users WHERE username = ?', (username,)).fetchone()
    if not user:
        cur = db.execute('INSERT INTO users (username, created_at) VALUES (?, ?)', (username, datetime.datetime.utcnow()))
        db.commit()
        user_id = cur.lastrowid
    else:
        user_id = user['user_id']

    click_id = str(uuid.uuid4())
    ip = request.remote_addr or '0.0.0.0'
    ua = request.headers.get('User-Agent','')
    ts = datetime.datetime.utcnow().isoformat()

    redirect_url = f'https://www.amazon.in/dp/{asin}?tag={os.environ.get("AMAZON_ASSOC_TAG","yourtag-21")}'

    db.execute('INSERT INTO clicks (click_id, user_id, product_asin, timestamp, ip, user_agent, redirect_url) VALUES (?,?,?,?,?,?,?)',
               (click_id, user_id, asin, ts, ip, ua, redirect_url))
    db.commit()

    resp = redirect(redirect_url)
    resp.set_cookie('splitlink_click', click_id, max_age=60*60*24)
    return resp

@app.route('/upload', methods=['POST'])
def upload_image():
    auth = auth_required(request)
    if not auth:
        return jsonify({'error':'auth required'}), 401
    if 'image' not in request.files:
        return jsonify({'error':'no file'}), 400
    file = request.files['image']
    filename = secure_filename(file.filename)
    save_path = os.path.join(app.config['UPLOAD_FOLDER'], filename)
    file.save(save_path)
    labels = analyze_image_file(save_path)
    matches = search_amazon_by_keywords(labels, country=os.environ.get('AMAZON_COUNTRY','in'))
    return jsonify({'status':'ok','matches':matches})

@app.route('/api/clicks', methods=['GET'])
def api_clicks():
    auth = auth_required(request)
    if not auth:
        return jsonify({'error':'auth required'}), 401
    username = auth['username']
    db = get_db()
    rows = db.execute('SELECT c.click_id,c.product_asin,c.timestamp FROM clicks c JOIN users u ON c.user_id=u.user_id WHERE u.username=? ORDER BY c.timestamp DESC', (username,)).fetchall()
    return jsonify([dict(r) for r in rows])

@app.route('/api/earnings', methods=['GET'])
def api_earnings():
    auth = auth_required(request)
    if not auth:
        return jsonify({'error':'auth required'}), 401
    username = auth['username']
    db = get_db()
    rows = db.execute('SELECT ue.earning_id, ue.sale_id, ue.assigned_commission, ue.confidence, ue.status FROM user_earnings ue JOIN users u ON ue.user_id=u.user_id WHERE u.username=? ORDER BY ue.assigned_at DESC', (username,)).fetchall()
    return jsonify([dict(r) for r in rows])

# Serve frontend
@app.route('/', defaults={'path': ''})
@app.route('/<path:path>')
def serve_frontend(path):
    if path != "" and os.path.exists(os.path.join(app.static_folder, path)):
        return send_from_directory(app.static_folder, path)
    return send_from_directory(app.static_folder, 'index.html')

if __name__ == '__main__':
    app.run(host='0.0.0.0', port=int(os.environ.get('PORT',5000)), debug=True)
