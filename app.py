import os
from datetime import datetime
from functools import wraps
from flask import Flask, jsonify, request, session, send_from_directory
import mysql.connector
from mysql.connector import pooling, IntegrityError
from werkzeug.security import generate_password_hash, check_password_hash

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
app = Flask(__name__, static_folder=None)
app.secret_key = os.environ.get('SECRET_KEY', 'change-this-development-secret-before-deployment')
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE='Lax')
if os.environ.get('COOKIE_SECURE', '0') == '1':
    app.config['SESSION_COOKIE_SECURE'] = True

pool = pooling.MySQLConnectionPool(
    pool_name='homeworth_pool', pool_size=5,
    host=os.environ.get('DB_HOST', '127.0.0.1'),
    port=int(os.environ.get('DB_PORT', '3306')),
    user=os.environ.get('DB_USER', 'root'),
    password=os.environ.get('DB_PASSWORD', ''),
    database=os.environ.get('DB_NAME', 'homeworth_db'),
)

def db_conn():
    return pool.get_connection()

def user_payload(row):
    return {'id': row[0], 'name': row[1], 'email': row[2], 'created_at': row[3].isoformat() if row[3] else None}

def login_required(fn):
    @wraps(fn)
    def wrapped(*args, **kwargs):
        if not session.get('user_id'):
            return jsonify(error='Please sign in to access your personal data.'), 401
        return fn(*args, **kwargs)
    return wrapped

@app.get('/')
def index():
    return send_from_directory(BASE_DIR, 'index.html')

@app.get('/<path:path>')
def static_files(path):
    # Only serve project assets; never expose Python or environment files.
    if path.endswith(('.py', '.env', '.sql')) or path.startswith('.'):
        return ('Not found', 404)
    return send_from_directory(BASE_DIR, path)

@app.post('/api/register')
def register():
    data = request.get_json(silent=True) or {}
    name, email, password = (str(data.get(k, '')).strip() for k in ('name', 'email', 'password'))
    if len(name) < 2 or len(name) > 100:
        return jsonify(error='Enter a name between 2 and 100 characters.'), 400
    if len(email) > 190 or '@' not in email or '.' not in email.rsplit('@', 1)[-1]:
        return jsonify(error='Enter a valid email address.'), 400
    if len(password) < 8:
        return jsonify(error='Password must contain at least 8 characters.'), 400
    conn = db_conn()
    try:
        cur = conn.cursor()
        cur.execute('INSERT INTO users (name,email,password_hash) VALUES (%s,%s,%s)',
                    (name, email.lower(), generate_password_hash(password)))
        conn.commit()
        uid = cur.lastrowid
        cur.execute('SELECT id,name,email,created_at FROM users WHERE id=%s', (uid,))
        row = cur.fetchone()
        session.clear(); session['user_id'] = uid
        return jsonify(user=user_payload(row)), 201
    except IntegrityError:
        conn.rollback(); return jsonify(error='An account with this email already exists. Please sign in.'), 409
    finally:
        conn.close()

@app.post('/api/login')
def login():
    data = request.get_json(silent=True) or {}
    email, password = str(data.get('email','')).strip().lower(), str(data.get('password',''))
    conn = db_conn()
    try:
        cur = conn.cursor()
        cur.execute('SELECT id,name,email,password_hash,created_at FROM users WHERE email=%s', (email,))
        row = cur.fetchone()
        if not row or not check_password_hash(row[3], password):
            return jsonify(error='Incorrect email or password.'), 401
        session.clear(); session['user_id'] = row[0]
        return jsonify(user=user_payload((row[0],row[1],row[2],row[4])))
    finally: conn.close()

@app.get('/api/me')
@login_required
def me():
    conn = db_conn()
    try:
        cur=conn.cursor(); cur.execute('SELECT id,name,email,created_at FROM users WHERE id=%s',(session['user_id'],)); row=cur.fetchone()
        if not row: session.clear(); return jsonify(error='Account not found.'),404
        return jsonify(user=user_payload(row))
    finally: conn.close()

@app.post('/api/logout')
def logout():
    session.clear(); return jsonify(message='Signed out.')

@app.route('/api/history', methods=['GET','POST'])
@login_required
def history():
    uid=session['user_id']; conn=db_conn()
    try:
        cur=conn.cursor(dictionary=True)
        if request.method=='POST':
            d=request.get_json(silent=True) or {}
            typ=d.get('search_type')
            if typ not in ('prediction','quote_check'): return jsonify(error='Invalid search type.'),400
            try:
                area=int(d['area']); beds=int(d['bedrooms']); baths=float(d['bathrooms']); sqft=int(d['area_sqft']); estimate=float(d['estimated_price'])
                quote=float(d['quoted_price']) if d.get('quoted_price') is not None else None
            except (KeyError,TypeError,ValueError): return jsonify(error='Incomplete or invalid search details.'),400
            if not (0<=area<=7 and 1<=beds<=10 and 0<baths<=10 and 300<=sqft<=100000 and 0<estimate<10**12):
                return jsonify(error='Search values are outside allowed limits.'),400
            cur.execute('INSERT INTO search_history(user_id,search_type,area,bedrooms,bathrooms,area_sqft,estimated_price,quoted_price,verdict) VALUES(%s,%s,%s,%s,%s,%s,%s,%s,%s)',
                (uid,typ,area,beds,baths,sqft,estimate,quote,str(d.get('verdict',''))[:80] or None))
            conn.commit(); return jsonify(message='Search saved.'),201
        cur.execute('SELECT id,search_type,area,bedrooms,bathrooms,area_sqft,estimated_price,quoted_price,verdict,created_at FROM search_history WHERE user_id=%s ORDER BY created_at DESC LIMIT 100',(uid,))
        rows=cur.fetchall()
        for x in rows: x['created_at']=x['created_at'].isoformat() if x['created_at'] else None
        return jsonify(history=rows)
    finally: conn.close()

if __name__ == '__main__':
    app.run(host='127.0.0.1', port=int(os.environ.get('PORT','5000')), debug=False)
