import os, re, json, time, sqlite3, subprocess, threading, secrets
from pathlib import Path
from datetime import datetime, timedelta
from functools import wraps
from urllib.parse import quote
import requests
from flask import Flask, request, jsonify, session, redirect, render_template
from flask_socketio import SocketIO, emit
from werkzeug.security import generate_password_hash, check_password_hash

BASE = Path(__file__).resolve().parent
DATA = Path(os.environ.get("DIABLO_DATA_DIR", BASE / "data"))
DATA.mkdir(parents=True, exist_ok=True)
DB = Path(os.environ.get("USER_DB_PATH", DATA / "users.db"))
ADMIN_PASSWORD = os.environ.get("ADMIN_PASSWORD", "")
SECRET_KEY = os.environ.get("SECRET_KEY") or secrets.token_hex(32)
CREDIT_SECONDS = 2 * 60 * 60
app = Flask(__name__, template_folder=str(BASE / "templates"))
app.secret_key = SECRET_KEY
socketio = SocketIO(app, cors_allowed_origins=[])
CONNECTED = set()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")
LOCK = threading.RLock()
PROCESSES = {}
BROADCAST = ""

def db():
    con = sqlite3.connect(DB, timeout=20)
    con.row_factory = sqlite3.Row
    return con

def init_db():
    with db() as c:
        c.executescript("""
        CREATE TABLE IF NOT EXISTS users(
          id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE NOT NULL,
          password_hash TEXT NOT NULL, credits INTEGER NOT NULL DEFAULT 4,
          role TEXT NOT NULL DEFAULT 'user', created_at TEXT NOT NULL,
          device_hash TEXT UNIQUE, bot_name TEXT DEFAULT '', bot_uid TEXT DEFAULT '',
          bot_password TEXT DEFAULT '', running INTEGER DEFAULT 0,
          pid INTEGER, started_at REAL, expires_at REAL, remaining REAL DEFAULT 0
        );
        CREATE TABLE IF NOT EXISTS logs(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
          created_at TEXT NOT NULL, message TEXT NOT NULL
        );
        CREATE TABLE IF NOT EXISTS coupons(
          id INTEGER PRIMARY KEY AUTOINCREMENT, code TEXT UNIQUE, credits INTEGER,
          max_uses INTEGER DEFAULT 1, used_count INTEGER DEFAULT 0,
          active INTEGER DEFAULT 1, redeemed_by TEXT DEFAULT ''
        );
        CREATE TABLE IF NOT EXISTS audits(
          id INTEGER PRIMARY KEY AUTOINCREMENT, admin_user TEXT, target_user_id INTEGER,
          amount INTEGER, note TEXT, created_at TEXT
        );
        CREATE TABLE IF NOT EXISTS tasks(
          id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER, coupon_code TEXT,
          short_url TEXT, status TEXT DEFAULT 'assigned'
        );
        """)
        admin_name = os.environ.get("ADMIN_USERNAME", "admin")
        admin_hash = generate_password_hash(ADMIN_PASSWORD) if ADMIN_PASSWORD else ""
        if admin_hash:
            c.execute("INSERT OR IGNORE INTO users(username,password_hash,credits,role,created_at) VALUES(?,?,0,'admin',?)",
                      (admin_name, admin_hash, datetime.utcnow().isoformat()))
        c.commit()

def add_log(uid, message):
    stamp = datetime.utcnow().strftime("%Y-%m-%d %H:%M:%S")
    with db() as c:
        c.execute("INSERT INTO logs(user_id,created_at,message) VALUES(?,?,?)",
                  (uid, stamp, str(message)[:2000]))
        c.commit()
        u = c.execute("SELECT username,bot_name FROM users WHERE id=?", (uid,)).fetchone()
    socketio.emit("new_log", {"user": (u["bot_name"] or u["username"]) if u else str(uid), "data": str(message), "msg": str(message)})

def user_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not session.get("user_id"): return jsonify(status="error", message="Please sign in."), 401
        return fn(*a, **kw)
    return inner

def admin_required(fn):
    @wraps(fn)
    def inner(*a, **kw):
        if not session.get("admin"): return jsonify(status="error", message="Admin login required."), 401
        return fn(*a, **kw)
    return inner

def get_user(uid=None):
    uid = uid or session.get("user_id")
    with db() as c: return c.execute("SELECT * FROM users WHERE id=?", (uid,)).fetchone()

def safe_process_alive(pid):
    if not pid: return False
    try: os.kill(int(pid), 0); return True
    except Exception: return False

def stop_user_bot(u, save_remaining=True):
    uid = int(u["id"])
    proc = PROCESSES.pop(uid, None)
    if proc and proc.poll() is None:
        proc.terminate()
        try: proc.wait(timeout=8)
        except subprocess.TimeoutExpired: proc.kill()
    elif u["pid"] and safe_process_alive(u["pid"]):
        try: os.kill(int(u["pid"]), 15)
        except Exception: pass
    now = time.time()
    remaining = max(0, (float(u["expires_at"] or now)-now)) if u["expires_at"] else float(u["remaining"] or 0)
    with db() as c:
        c.execute("UPDATE users SET running=0,pid=NULL,remaining=? WHERE id=?", (remaining if save_remaining else 0, uid))
        c.commit()
    add_log(uid, "Bot stopped.")

def start_user_bot(u, resume=False):
    uid = int(u["id"])
    if uid in PROCESSES and PROCESSES[uid].poll() is None:
        return False, "BOT IS ALREADY RUNNING"
    bot_uid = (u["bot_uid"] or "").strip()
    cred_path = DATA / ("user_%s_bot.txt" % uid)
    try:
        values = {}
        for line in cred_path.read_text(encoding="utf-8").splitlines():
            if "=" in line:
                k, v = line.split("=", 1); values[k.strip()] = v.strip()
        bot_pw = values.get("bot_password", "")
    except Exception:
        bot_pw = ""
    if not bot_uid or not bot_pw: return False, "Enter bot UID and password again."
    now = time.time()
    remaining = float(u["remaining"] or 0) if resume else CREDIT_SECONDS
    if remaining <= 0: remaining = CREDIT_SECONDS
    env = os.environ.copy()
    env.update({"BOT_UID":bot_uid, "REGION_PREF":os.environ.get("REGION_PREF","BD"),
                "PYTHONUNBUFFERED":"1", "BOT_CREDENTIALS_FILE":str(cred_path)})
    log_path = DATA / ("user_%s.log" % uid)
    out = open(log_path, "a", encoding="utf-8")
    try:
        proc = subprocess.Popen([os.environ.get("PYTHON", "python"), str(BASE / "main.py")],
                                cwd=str(BASE), env=env, stdout=out, stderr=subprocess.STDOUT,
                                start_new_session=True)
    except Exception as e:
        out.close()
        return False, "Could not start bot process: " + str(e)
    PROCESSES[uid] = proc
    out.close()
    expires = now + remaining
    with db() as c:
        c.execute("UPDATE users SET running=1,pid=?,started_at=?,expires_at=?,remaining=? WHERE id=?",
                  (proc.pid, now, expires, remaining, uid))
        c.commit()
    add_log(uid, "Bot process started.")
    return True, (now, expires, remaining)

def monitor_processes():
    while True:
        time.sleep(3)
        with LOCK:
            with db() as c: rows = c.execute("SELECT * FROM users WHERE running=1").fetchall()
            for u in rows:
                proc = PROCESSES.get(int(u["id"]))
                if float(u["expires_at"] or 0) <= time.time():
                    stop_user_bot(u, save_remaining=False)
                    add_log(u["id"], "Runtime expired; bot stopped.")
                elif proc and proc.poll() is not None:
                    PROCESSES.pop(int(u["id"]), None)
                    with db() as c: c.execute("UPDATE users SET running=0,pid=NULL,remaining=MAX(0,expires_at-?) WHERE id=?", (time.time(),u["id"])); c.commit()
                    add_log(u["id"], "Bot process exited.")
threading.Thread(target=monitor_processes, daemon=True).start()


@socketio.on("connect")
def socket_connect():
    CONNECTED.add(request.sid)
    emit("user_count", {"count": len(CONNECTED)}, broadcast=True)

@socketio.on("disconnect")
def socket_disconnect():
    CONNECTED.discard(request.sid)
    socketio.emit("user_count", {"count": len(CONNECTED)})

@app.get("/")
def home():
    if session.get("admin"): return redirect("/admin-login")
    if not session.get("user_id"): return redirect("/login")
    return render_template("index.html")

@app.get("/login")
def login_page(): return render_template("login.html")

@app.get("/register")
def register_page(): return render_template("register.html")

@app.get("/admin-login")
def admin_page():
    if not session.get("admin"): return redirect("/login")
    return render_template("admin.html")

@app.post("/api/register")
def register():
    d=request.get_json(silent=True) or {}
    name=str(d.get("username","")).strip()
    pw=str(d.get("password",""))
    device=str(d.get("device_fingerprint",""))
    if not re.fullmatch(r"[A-Za-z0-9_.-]{3,24}",name) or len(pw)<8 or len(pw)>128:
        return jsonify(status="error",message="Invalid username or password length."),400
    if not device: return jsonify(status="error",message="Device verification required."),400
    try:
        with db() as c:
            c.execute("INSERT INTO users(username,password_hash,credits,created_at,device_hash) VALUES(?,?,4,?,?)",
                      (name,generate_password_hash(pw),datetime.utcnow().isoformat(),device))
            c.commit()
        return jsonify(status="success")
    except sqlite3.IntegrityError:
        return jsonify(status="error",message="Username or device already registered."),409

@app.post("/api/login_auth")
def login_auth():
    d=request.get_json(silent=True) or {}
    with db() as c: u=c.execute("SELECT * FROM users WHERE username=?",(str(d.get("username","")).strip(),)).fetchone()
    if not u or not check_password_hash(u["password_hash"],str(d.get("password",""))):
        return jsonify(status="error",message="Invalid username or password."),401
    if u["role"]=="admin":
        session["admin"]=True
        return jsonify(status="success",role="admin",redirect="/admin-login")
    session.clear(); session["user_id"]=u["id"]
    return jsonify(status="success")

@app.post("/api/logout")
def logout():
    session.clear()
    return jsonify(status="success")

@app.get("/api/me")
@user_required
def me():
    u=get_user()
    return jsonify(status="success",username=u["username"],credits=u["credits"],role=u["role"])

@app.post("/api/control")
@user_required
def control():
    d=request.get_json(silent=True) or {}; u=get_user()
    action=str(d.get("action","")).lower()
    if action not in ("start","stop","restart","force","force_kill","clear"): return jsonify(status="error",message="Unknown action."),400
    if action=="clear":
        with db() as c: c.execute("DELETE FROM logs WHERE user_id=?",(u["id"],)); c.commit()
        log_path=DATA/("user_%s.log"%u["id"])
        try: log_path.write_text("",encoding="utf-8")
        except OSError: pass
        return jsonify(status="success",message="Logs cleared.")
    if action in ("stop","force","force_kill"):
        stop_user_bot(u, save_remaining=True)
        stopped_user=get_user(u["id"])
        return jsonify(status="success",message="Bot stopped.",running=False,rem_sec=int(stopped_user["remaining"] or 0))
    if u["running"] and action=="start":
        return jsonify(status="error",message="BOT IS ALREADY RUNNING",running=True),409
    uid=str(d.get("uid") or u["bot_uid"] or "").strip()
    pw=str(d.get("pw") or d.get("password") or u["bot_password"] or "")
    name=str(d.get("name") or "DIABLO").strip()[:40]
    if not uid or not pw: return jsonify(status="error",message="Enter bot UID and password."),400
    if u["running"] and action=="restart": stop_user_bot(u,save_remaining=True); u=get_user(u["id"])
    elif not u["running"] and not u["remaining"]:
        if int(u["credits"])<1: return jsonify(status="error",message="Not enough credits."),402
        with db() as c: c.execute("UPDATE users SET credits=credits-1 WHERE id=?",(u["id"],)); c.commit()
        u=get_user(u["id"])
    cred_path = DATA / ("user_%s_bot.txt" % u["id"])
    cred_path.write_text("bot_uid=%s\nbot_password=%s\n" % (uid, pw), encoding="utf-8")
    try: os.chmod(cred_path, 0o600)
    except OSError: pass
    with db() as c:
        c.execute("UPDATE users SET bot_uid=?,bot_password='',bot_name=? WHERE id=?",(uid,name,u["id"])); c.commit()
    u=get_user(u["id"])
    ok,result=start_user_bot(u,resume=bool(u["remaining"]))
    if not ok:
        if not u["remaining"]:
            with db() as c: c.execute("UPDATE users SET credits=credits+1 WHERE id=?",(u["id"],)); c.commit()
        return jsonify(status="error",message=result),500
    started,expires,rem=result
    return jsonify(status="success",message="Bot started.",running=True,started_at=datetime.fromtimestamp(started).isoformat(),expires_at=datetime.fromtimestamp(expires).isoformat(),rem_sec=int(rem))

@app.get("/api/control/status")
@user_required
def control_status():
    u=get_user()
    if u["running"] and not safe_process_alive(u["pid"]):
        with db() as c: c.execute("UPDATE users SET running=0,pid=NULL,remaining=MAX(0,expires_at-?) WHERE id=?",(time.time(),u["id"])); c.commit()
        u=get_user()
    rem=max(0,int((u["expires_at"] or time.time())-time.time())) if u["running"] else int(u["remaining"] or 0)
    return jsonify(status="success",running=bool(u["running"]),started_at=datetime.fromtimestamp(u["started_at"]).isoformat() if u["started_at"] else None,
                   expires_at=datetime.fromtimestamp(u["expires_at"]).isoformat() if u["expires_at"] else None,rem_sec=rem)

@app.get("/api/user/logs")
@user_required
def user_logs():
    u=get_user(); limit=min(500,max(1,int(request.args.get("limit",300))))
    with db() as c: rows=c.execute("SELECT created_at,message FROM logs WHERE user_id=? ORDER BY id DESC LIMIT ?",(u["id"],limit)).fetchall()
    path=DATA/("user_%s.log"%u["id"])
    extra=[]
    if path.exists():
        try: extra=[{"created_at":"","message":x.rstrip()} for x in path.read_text(errors="replace").splitlines()[-limit:]]
        except Exception: pass
    return jsonify(status="success",logs=list(reversed([dict(x) for x in rows]))+extra[-limit:])

@app.post("/api/admin")
def legacy_admin():
    d=request.get_json(silent=True) or {}
    if d.get("action")=="login":
        if not ADMIN_PASSWORD or not secrets.compare_digest(str(d.get("password","")),ADMIN_PASSWORD):
            return jsonify(status="error",message="Invalid admin password."),401
        session["admin"]=True
        with db() as c: users=c.execute("SELECT username,credits,running FROM users WHERE role='user'").fetchall()
        return jsonify(status="success",users=[dict(x) for x in users])
    return jsonify(status="error",message="Unsupported action."),400


@app.post("/api/admin/files")
@admin_required
def admin_files_legacy():
    d=request.get_json(silent=True) or {}; action=d.get("action")
    name=str(d.get("filename",""))
    p=(BASE/name).resolve()
    if p.parent!=BASE.resolve() or not p.is_file() or name in (".env","bot.txt","users.db"):
        return jsonify(status="error",message="File access denied."),403
    if action=="read": return jsonify(status="success",content=p.read_text(errors="replace")[:500000])
    if action=="write":
        p.write_text(str(d.get("content","")),encoding="utf-8")
        return jsonify(status="success",message="File saved.")
    return jsonify(status="error",message="Unknown action."),400

@app.post("/api/admin/broadcast")
@admin_required
def admin_broadcast_legacy():
    global BROADCAST
    d=request.get_json(silent=True) or {}
    BROADCAST=str(d.get("message",""))[:1000]
    return jsonify(status="success",message="Broadcast queued.")

@app.get("/api/admin/user-logs")
@admin_required
def admin_user_logs():
    user_id=request.args.get("user_id",type=int)
    with db() as c:
        u=c.execute("SELECT id,username FROM users WHERE id=?",(user_id,)).fetchone()
        rows=c.execute("SELECT created_at,message FROM logs WHERE user_id=? ORDER BY id DESC LIMIT ?",(user_id,min(500,request.args.get("limit",400,type=int)))).fetchall()
    if not u:return jsonify(status="error",message="User not found."),404
    path=DATA/("user_%s.log"%user_id)
    file_rows=[]
    if path.exists():
        try: file_rows=[{"created_at":"","message":line.rstrip(),"session_name":"bot"} for line in path.read_text(errors="replace").splitlines()[-300:]]
        except OSError: pass
    history=[dict(x,session_name="bot") for x in reversed(rows)]
    return jsonify(status="success",user=dict(u),logs=(history+file_rows)[-500:])

@app.post("/api/admin/action")
@admin_required
def admin_action():
    d=request.get_json(silent=True) or {}; action=d.get("action")
    if action=="list_files":
        files=[]
        for p in BASE.iterdir():
            if p.is_file() and p.name not in (".env","bot.txt"): files.append(p.name)
        return jsonify(status="success",files=sorted(files))
    if action in ("read","write"):
        name=str(d.get("filename",""))
        p=(BASE/name).resolve()
        if p.parent!=BASE.resolve() or not p.is_file() or name in (".env","bot.txt","users.db"): return jsonify(status="error",message="File access denied."),403
        if action=="read": return jsonify(status="success",content=p.read_text(errors="replace")[:500000])
        p.write_text(str(d.get("content","")),encoding="utf-8")
        return jsonify(status="success",message="File saved.")
    if action=="broadcast":
        global BROADCAST
        BROADCAST=str(d.get("message",""))[:1000]
        return jsonify(status="success",message="Broadcast saved.")
    return jsonify(status="error",message="Unknown admin action."),400

@app.post("/api/admin/credit")
@admin_required
def admin_credit():
    d=request.get_json(silent=True) or {}; action=d.get("action")
    with db() as c:
        if action=="generate_coupons":
            credits=max(1,min(10000,int(d.get("credits",4))))
            count=max(1,min(100,int(d.get("count",1))))
            generated=[]
            for _ in range(count):
                code=secrets.token_hex(5).upper()
                c.execute("INSERT INTO coupons(code,credits,max_uses) VALUES(?,?,1)",(code,credits))
                generated.append({"code":code,"short_url":""})
            c.commit()
            return jsonify(status="success",message=f"Generated {len(generated)} coupon(s).",generated=generated)
        if action=="import_coupons":
            credits=max(1,min(10000,int(d.get("credits",4))))
            codes=[x.strip().upper() for x in str(d.get("codes","")).replace(",", "\n").splitlines() if x.strip()]
            added=0; duplicates=[]; invalid=[]
            for code in codes:
                if not re.fullmatch(r"[A-Z0-9_-]{4,40}",code):
                    invalid.append(code); continue
                try:
                    c.execute("INSERT INTO coupons(code,credits,max_uses) VALUES(?,?,1)",(code,credits)); added+=1
                except sqlite3.IntegrityError: duplicates.append(code)
            c.commit()
            return jsonify(status="success",message=f"Imported {added} coupon(s).",added=added,duplicates=duplicates,invalid=invalid,failed=[])
        if action=="overview":
            users=[dict(x) for x in c.execute("SELECT id,username,credits,role FROM users ORDER BY id").fetchall()]
            coupons=[dict(x) for x in c.execute("SELECT * FROM coupons ORDER BY id DESC").fetchall()]
            audits=[dict(x) for x in c.execute("SELECT a.*,u.username FROM audits a LEFT JOIN users u ON u.id=a.target_user_id ORDER BY a.id DESC LIMIT 100").fetchall()]
            activity=[]
            return jsonify(status="success",users=users,coupons=coupons,audits=audits,activity=activity,credit_service={"configured":bool(os.environ.get("TCP_CREDIT_SHARED_SECRET"))})
        if action in ("grant","adjust"):
            target=int(d.get("user_id",0)); amount=int(d.get("amount",0))
            if action=="adjust": amount=int(d.get("amount",0))
            if amount==0:return jsonify(status="error",message="Amount cannot be zero."),400
            c.execute("UPDATE users SET credits=MAX(0,credits+?) WHERE id=? AND role='user'",(amount,target))
            c.execute("INSERT INTO audits(admin_user,target_user_id,amount,note,created_at) VALUES('admin',?,?,?,?)",(target,amount,str(d.get("note","Manual adjustment")),datetime.utcnow().isoformat()))
            c.commit(); return jsonify(status="success",message="Credits updated.")
        if action=="reset_password":
            pw=str(d.get("new_password",""))
            if not 8<=len(pw)<=128:return jsonify(status="error",message="Password must be 8–128 characters."),400
            c.execute("UPDATE users SET password_hash=? WHERE id=? AND role='user'",(generate_password_hash(pw),int(d.get("user_id",0))));c.commit()
            return jsonify(status="success",message="Password reset.")
        if action=="delete_user":
            target=int(d.get("user_id",0)); u=c.execute("SELECT * FROM users WHERE id=? AND role='user'",(target,)).fetchone()
            if not u:return jsonify(status="error",message="User not found."),404
            stop_user_bot(u,False); c.execute("DELETE FROM users WHERE id=?",(target,));c.execute("DELETE FROM logs WHERE user_id=?",(target,));c.commit()
            try: (DATA/("user_%s_bot.txt"%target)).unlink(missing_ok=True)
            except OSError: pass
            return jsonify(status="success",message="User deleted.")
        if action=="create_coupon":
            code=str(d.get("code") or secrets.token_hex(4).upper()).upper()
            c.execute("INSERT INTO coupons(code,credits,max_uses) VALUES(?,?,?)",(code,int(d.get("credits",1)),int(d.get("max_uses",1))));c.commit()
            return jsonify(status="success",message="Coupon created.",code=code)
        if action in ("toggle_coupon","delete_coupon","edit_coupon"):
            cid=int(d.get("coupon_id",0))
            if action=="toggle_coupon": c.execute("UPDATE coupons SET active=1-active WHERE id=?",(cid,))
            elif action=="delete_coupon": c.execute("DELETE FROM coupons WHERE id=? AND used_count=0",(cid,))
            else: c.execute("UPDATE coupons SET credits=?,max_uses=? WHERE id=?",(int(d.get("credits",1)),int(d.get("max_uses",1)),cid))
            c.commit();return jsonify(status="success",message="Coupon updated.")
    return jsonify(status="error",message="Unknown credit action."),400

@app.get("/api/admin/task-links")
@admin_required
def task_links():
    with db() as c:
        rows=c.execute("SELECT t.*,u.username FROM tasks t LEFT JOIN users u ON u.id=t.user_id ORDER BY t.id DESC").fetchall()
    return jsonify(status="success",links=[dict(x) for x in rows])

@app.post("/api/admin/task-approve")
@admin_required
def task_approve():
    d=request.get_json(silent=True) or {}
    with db() as c:
        t=c.execute("SELECT * FROM tasks WHERE id=?",(int(d.get("link_id",0)),)).fetchone()
        if not t:return jsonify(status="error",message="Task not found."),404
        c.execute("UPDATE users SET credits=credits+1 WHERE id=?",(t["user_id"],))
        c.execute("UPDATE tasks SET status='completed' WHERE id=?",(t["id"],));c.commit()
    return jsonify(status="success",message="Task approved; 1 credit added.")

@app.post("/api/coupon/redeem")
@user_required
def redeem_coupon():
    d=request.get_json(silent=True) or {}; code=str(d.get("code","")).upper()
    with db() as c:
        cp=c.execute("SELECT * FROM coupons WHERE code=? AND active=1",(code,)).fetchone()
        if not cp or cp["used_count"]>=cp["max_uses"]:return jsonify(status="error",message="Invalid or used coupon."),400
        c.execute("UPDATE users SET credits=credits+? WHERE id=?",(cp["credits"],session["user_id"]))
        c.execute("UPDATE coupons SET used_count=used_count+1,redeemed_by=? WHERE id=?",(get_user()["username"],cp["id"]));c.commit()
        credits=c.execute("SELECT credits FROM users WHERE id=?",(session["user_id"],)).fetchone()["credits"]
    return jsonify(status="success",message="Coupon redeemed.",credits=credits)

@app.post("/api/credit-link")
@user_required
def credit_link(): return jsonify(status="error",message="Credit-link service is not configured."),503

@app.get("/api/task/current")
@user_required
def task_current(): return jsonify(status="success",task=None)

@app.post("/api/task/get")
@user_required
def task_get(): return jsonify(status="error",message="Task links are not configured."),503

@app.get("/api/proxy_guild")
@user_required
def proxy_guild():
    typ=request.args.get("type","")
    if typ not in ("info","search","join","leave","guild_info"): return jsonify(success=False,message="Unsupported guild request."),400
    params={k:v for k,v in request.args.items() if k in ("guild_id","region","uid","password")}
    try:
        r=requests.get("https://danger-guild-management-web.vercel.app/"+quote(typ,safe=""),params=params,timeout=20)
        return (r.text,r.status_code,{"Content-Type":r.headers.get("Content-Type","application/json")})
    except requests.RequestException:
        return jsonify(success=False,message="Guild service unavailable."),502

@app.get("/admin")
def admin_redirect(): return redirect("/admin-login")

if __name__=="__main__":
    init_db()
    if not ADMIN_PASSWORD:
        print("WARNING: Set ADMIN_PASSWORD and SECRET_KEY in hosting environment.")
    socketio.run(app,host="0.0.0.0",port=int(os.environ.get("PORT","8080")),debug=False,allow_unsafe_werkzeug=True)
