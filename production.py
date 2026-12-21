# FARM MANAGER - Tconnectprops - v2 COMPLETE + FINANCE + STOCK + SALES.
import os, hashlib, re, shutil, json, io
from datetime import date as DATE, timedelta as TD
from flask import Flask, request, session, redirect, g, send_file, Response
app = Flask(__name__)
app.secret_key = "farm-manager-secret-2026"
@app.route("/512.jpg")
def icon512(): return send_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), "512.jpg"), mimetype="image/jpeg")
@app.route("/192.jpg")
def icon192(): return send_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), "192.jpg"), mimetype="image/jpeg")
@app.route("/64.jpg")
def icon64(): return send_file(os.path.join(os.path.dirname(os.path.abspath(__file__)), "64.jpg"), mimetype="image/jpeg")
@app.route("/192.png")
def icon192png():
    from PIL import Image
    b=io.BytesIO(); Image.open("192.jpg").convert("RGB").save(b,"PNG"); b.seek(0)
    return send_file(b,mimetype="image/png")
@app.route("/512.png")
def icon512png():
    from PIL import Image
    b=io.BytesIO(); Image.open("512.jpg").convert("RGB").save(b,"PNG"); b.seek(0)
    return send_file(b,mimetype="image/png")
@app.route("/.well-known/assetlinks.json")
def assetlinks(): return Response(json.dumps([{"relation":["delegate_permission/common.handle_all_urls"],"target":{"namespace":"android_app","package_name":"com.omeyifarm.app","sha256_cert_fingerprints":["76:68:42:E7:E8:58:51:D3:BD:37:E7:E6:70:18:DA:D9:1B:93:CE:A0:F1:61:1C:2B:28:CE:3F:B3:82:86:D3:E2"]}}]),mimetype="application/json")
@app.route("/manifest.json")
def manifest():
    return Response(json.dumps({"name":"Omeyi Farm Manager","short_name":"Omeyi Farm","start_url":"/","scope":"/","display":"standalone","background_color":"#ffffff","theme_color":"#0a2a5e","icons":[{"src":"/192.png","sizes":"192x192","type":"image/png","purpose":"any"},{"src":"/512.png","sizes":"512x512","type":"image/png","purpose":"any maskable"}]}), mimetype="application/manifest+json")
@app.route("/sw.js")
def sw():
    return Response("self.addEventListener('fetch',e=>{e.respondWith(fetch(e.request))});", mimetype="application/javascript")
@app.after_request
def pwa_head(r):
    if r.content_type and "text/html" in r.content_type and not r.direct_passthrough:
        h=r.get_data(as_text=True)
        if "manifest.json" not in h:
            h='<link rel="icon" type="image/jpeg" href="/64.jpg?v=4"><link rel="apple-touch-icon" href="/192.jpg"><link rel="manifest" href="/manifest.json"><meta name="theme-color" content="#0a2a5e"><script>if("serviceWorker" in navigator)navigator.serviceWorker.register("/sw.js")</script>'+h      
            r.set_data(h)
    return r
DB = "farm.db"
FARM_NAME = "Tconnectprops and Farms Nig Ltd"
FARM_LOCATION = "Plot 327 Gaube Ext Farm Land, Kuje, Abuja"
KEY = "tconnectprops-admin-123"
DATABASE_URL = os.environ.get("DATABASE_URL", "")
USE_PG = bool(DATABASE_URL)
try:
    import psycopg2
    import psycopg2.extras
except:
    psycopg2 = None
class PGConn:
    def __init__(self, conn):
        self._c = conn
    def execute(self, sql, params=()):
        sql2 = sql.replace("%", "%%").replace("?", "%s")
        sql2 = sql2.replace("INTEGER PRIMARY KEY AUTOINCREMENT", "SERIAL PRIMARY KEY")
        cur = self._c.cursor(cursor_factory=psycopg2.extras.RealDictCursor)
        cur.execute(sql2, params if params else None)
        return cur
    def commit(self):
        self._c.commit()
    def close(self):
        try: self._c.close()
        except: pass    
def get_db():
    if "db" not in g:
        if USE_PG and psycopg2:
            raw = psycopg2.connect(DATABASE_URL)
            raw.autocommit = False
            g.db = PGConn(raw)
        else:
            import sqlite3
            g.db = sqlite3.connect(DB)
            g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def close_db(e):
    db = g.pop("db", None)
    if db:
        try: db.close()
        except: pass
def today_str(): return DATE.today().isoformat()
def entry_date(): return request.form.get("date") or today_str()
def date_field(label="Date"): return "<label>"+label+"</label><input name='date' type='date' value='"+today_str()+"' required>"
def safe(r,k):
    try:
        v = r[k]
        return v if v is not None else ""
    except: return ""
def _f(v,d=0.0):
    try: return float(v or 0)
    except: return d
def clean_username(first,last):
    s=(first.strip().lower()+"_"+last.strip().lower())
    s=re.sub(r'[^a-z0-9_]+','_',s); s=re.sub(r'_+','_',s).strip('_')
    return s or "user"
ALL_TABLES=["users","farms","farm_types","units","batches","daily_reports","feed_stock","purchases","stock_moves","sales","expenses","requests","period_reports","directives","edit_history"]
def init_db():
    if USE_PG and psycopg2:
        raw = psycopg2.connect(DATABASE_URL)
        conn = PGConn(raw)
        def ex(sql, params=()):
            try:
                c = conn.execute(sql, params)
                return c
            except Exception as e:
                print("INIT PG WARN:", e)
                raw.rollback()
                return None
        ex("CREATE TABLE IF NOT EXISTS users (id SERIAL PRIMARY KEY, username TEXT UNIQUE, password TEXT, role TEXT, name TEXT, first_name TEXT DEFAULT '', last_name TEXT DEFAULT '', must_setup INTEGER DEFAULT 1)")
        ex("CREATE TABLE IF NOT EXISTS farms (id SERIAL PRIMARY KEY, name TEXT, farm_type TEXT, location TEXT, owner TEXT, start_date TEXT, status TEXT DEFAULT 'Active')")
        ex("CREATE TABLE IF NOT EXISTS farm_types (id SERIAL PRIMARY KEY, farm_id INTEGER, name TEXT, category TEXT, description TEXT, status TEXT DEFAULT 'Active')")
        ex("CREATE TABLE IF NOT EXISTS units (id SERIAL PRIMARY KEY, farm_id INTEGER, farm_type_id INTEGER, name TEXT, unit_type TEXT, opening_qty DOUBLE PRECISION DEFAULT 0, current_qty DOUBLE PRECISION DEFAULT 0, unit TEXT, start_date TEXT, status TEXT DEFAULT 'Active', notes TEXT)")
        ex("CREATE TABLE IF NOT EXISTS batches (id SERIAL PRIMARY KEY, farm_id INTEGER, name TEXT, batch_type TEXT, opening_stock DOUBLE PRECISION DEFAULT 0, current_stock DOUBLE PRECISION DEFAULT 0, unit TEXT, start_date TEXT, status TEXT DEFAULT 'Active')")
        ex("CREATE TABLE IF NOT EXISTS daily_reports (id SERIAL PRIMARY KEY, farm_id INTEGER, batch_id INTEGER, date TEXT, opening_stock DOUBLE PRECISION DEFAULT 0, mortality DOUBLE PRECISION DEFAULT 0, closing_stock DOUBLE PRECISION DEFAULT 0, feed_name TEXT, feed_bags DOUBLE PRECISION DEFAULT 0, egg_open_crates DOUBLE PRECISION DEFAULT 0, egg_open_pieces DOUBLE PRECISION DEFAULT 0, egg_produced_crates DOUBLE PRECISION DEFAULT 0, egg_produced_pieces DOUBLE PRECISION DEFAULT 0, egg_close_crates DOUBLE PRECISION DEFAULT 0, egg_close_pieces DOUBLE PRECISION DEFAULT 0, medication TEXT, activities TEXT, notes TEXT, created_by TEXT, proof_status TEXT DEFAULT 'Pending Supervisor', supervisor_note TEXT DEFAULT '', md_note TEXT DEFAULT '')")
        ex("CREATE TABLE IF NOT EXISTS feed_stock (id SERIAL PRIMARY KEY, farm_id INTEGER, feed_name TEXT, qty_in DOUBLE PRECISION DEFAULT 0, qty_out DOUBLE PRECISION DEFAULT 0, date TEXT, note TEXT)")
        ex("CREATE TABLE IF NOT EXISTS purchases (id SERIAL PRIMARY KEY, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, item TEXT, category TEXT, qty DOUBLE PRECISION DEFAULT 0, unit TEXT, price_per_unit DOUBLE PRECISION DEFAULT 0, total DOUBLE PRECISION DEFAULT 0, supplier TEXT, created_by TEXT)")
        ex("CREATE TABLE IF NOT EXISTS harvests (id SERIAL PRIMARY KEY, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, product TEXT, qty DOUBLE PRECISION DEFAULT 0, unit TEXT, note TEXT, created_by TEXT)")
        ex("CREATE TABLE IF NOT EXISTS stock_moves (id SERIAL PRIMARY KEY, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, item TEXT, move_type TEXT, qty DOUBLE PRECISION DEFAULT 0, unit TEXT, balance_after DOUBLE PRECISION DEFAULT 0, note TEXT, created_by TEXT)")
        ex("CREATE TABLE IF NOT EXISTS sales (id SERIAL PRIMARY KEY, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, item TEXT, sale_type TEXT, qty DOUBLE PRECISION DEFAULT 0, unit TEXT, price_per_unit DOUBLE PRECISION DEFAULT 0, total DOUBLE PRECISION DEFAULT 0, buyer TEXT, created_by TEXT)")
        ex("CREATE TABLE IF NOT EXISTS expenses (id SERIAL PRIMARY KEY, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, title TEXT, category TEXT, amount DOUBLE PRECISION DEFAULT 0, note TEXT, created_by TEXT)")
        ex("CREATE TABLE IF NOT EXISTS requests (id SERIAL PRIMARY KEY, farm_id INTEGER, req_type TEXT, title TEXT, amount DOUBLE PRECISION DEFAULT 0, details TEXT, notes TEXT, status TEXT, created_by TEXT, created_role TEXT, supervisor_note TEXT, md_note TEXT, date TEXT)")
        ex("CREATE TABLE IF NOT EXISTS period_reports (id SERIAL PRIMARY KEY, farm_id INTEGER, period_type TEXT, title TEXT, content TEXT, status TEXT, created_by TEXT, supervisor_note TEXT, md_note TEXT, date TEXT, start_date TEXT, end_date TEXT)")
        ex("CREATE TABLE IF NOT EXISTS directives (id SERIAL PRIMARY KEY, farm_id INTEGER, from_role TEXT, to_role TEXT, message TEXT, date TEXT, created_by TEXT, reply_text TEXT DEFAULT '', reply_by TEXT DEFAULT '', reply_date TEXT DEFAULT '')")
        ex("CREATE TABLE IF NOT EXISTS edit_history (id SERIAL PRIMARY KEY, table_name TEXT, record_id INTEGER, field_name TEXT, old_value TEXT, new_value TEXT, edited_by TEXT, edited_at TEXT, farm_id INTEGER)")
        raw.commit()
        try:
            c = conn.execute("SELECT * FROM users LIMIT 1")
            if not c.fetchone():
                for u,p,r,n in [("mdceo","md123","MD/CEO","MD/CEO"),("supervisor","sup123","Supervisor","Supervisor"),("manager","man123","Manager","Manager")]:
                    conn.execute("INSERT INTO users (username,password,role,name,first_name,last_name,must_setup) VALUES (?,?,?,?,?,?,?)",(u,hashlib.sha256(p.encode()).hexdigest(),r,n,"","",1))
                raw.commit()
            c2 = conn.execute("SELECT * FROM farms LIMIT 1")
            if not c2.fetchone():
                conn.execute("INSERT INTO farms (name,farm_type,location,owner,start_date) VALUES (?,?,?,?,?)",(FARM_NAME,"Poultry + Crops (Mixed)",FARM_LOCATION,"Farm Owner",today_str()))
                raw.commit()
        except Exception as e:
            print("SEED PG WARN:", e); raw.rollback()
        raw.close()
        return
    import sqlite3
    c=sqlite3.connect(DB); c.row_factory=sqlite3.Row
    c.execute("CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, role TEXT, name TEXT, first_name TEXT DEFAULT '', last_name TEXT DEFAULT '', must_setup INTEGER DEFAULT 1)")
    c.execute("CREATE TABLE IF NOT EXISTS farms (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, name TEXT, farm_type TEXT, location TEXT, owner TEXT, start_date TEXT, status TEXT DEFAULT 'Active')")
    c.execute("CREATE TABLE IF NOT EXISTS farm_types (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, name TEXT, category TEXT, description TEXT, status TEXT DEFAULT 'Active')")
    c.execute("CREATE TABLE IF NOT EXISTS units (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, farm_type_id INTEGER, name TEXT, unit_type TEXT, opening_qty REAL DEFAULT 0, current_qty REAL DEFAULT 0, unit TEXT, start_date TEXT, status TEXT DEFAULT 'Active', notes TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS batches (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, name TEXT, batch_type TEXT, opening_stock REAL DEFAULT 0, current_stock REAL DEFAULT 0, unit TEXT, start_date TEXT, status TEXT DEFAULT 'Active')")
    c.execute("CREATE TABLE IF NOT EXISTS daily_reports (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, batch_id INTEGER, date TEXT, opening_stock REAL DEFAULT 0, mortality REAL DEFAULT 0, closing_stock REAL DEFAULT 0, feed_name TEXT, feed_bags REAL DEFAULT 0, egg_open_crates REAL DEFAULT 0, egg_open_pieces REAL DEFAULT 0, egg_produced_crates REAL DEFAULT 0, egg_produced_pieces REAL DEFAULT 0, egg_close_crates REAL DEFAULT 0, egg_close_pieces REAL DEFAULT 0, medication TEXT, activities TEXT, notes TEXT, created_by TEXT, proof_status TEXT DEFAULT 'Pending Supervisor', supervisor_note TEXT DEFAULT '', md_note TEXT DEFAULT '')")
    c.execute("CREATE TABLE IF NOT EXISTS feed_stock (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, feed_name TEXT, qty_in REAL DEFAULT 0, qty_out REAL DEFAULT 0, date TEXT, note TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS purchases (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, item TEXT, category TEXT, qty REAL DEFAULT 0, unit TEXT, price_per_unit REAL DEFAULT 0, total REAL DEFAULT 0, supplier TEXT, created_by TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS harvests (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, product TEXT, qty REAL DEFAULT 0, unit TEXT, note TEXT, created_by TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS stock_moves (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, item TEXT, move_type TEXT, qty REAL DEFAULT 0, unit TEXT, balance_after REAL DEFAULT 0, note TEXT, created_by TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS sales (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, item TEXT, sale_type TEXT, qty REAL DEFAULT 0, unit TEXT, price_per_unit REAL DEFAULT 0, total REAL DEFAULT 0, buyer TEXT, created_by TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS expenses (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, farm_type_id INTEGER, unit_id INTEGER, date TEXT, title TEXT, category TEXT, amount REAL DEFAULT 0, note TEXT, created_by TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, req_type TEXT, title TEXT, amount REAL DEFAULT 0, details TEXT, notes TEXT, status TEXT, created_by TEXT, created_role TEXT, supervisor_note TEXT, md_note TEXT, date TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS period_reports (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, period_type TEXT, title TEXT, content TEXT, status TEXT, created_by TEXT, supervisor_note TEXT, md_note TEXT, date TEXT, start_date TEXT, end_date TEXT)")
    c.execute("CREATE TABLE IF NOT EXISTS directives (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, from_role TEXT, to_role TEXT, message TEXT, date TEXT, created_by TEXT, reply_text TEXT DEFAULT '', reply_by TEXT DEFAULT '', reply_date TEXT DEFAULT '')")
    c.execute("CREATE TABLE IF NOT EXISTS edit_history (id INTEGER PRIMARY KEY AUTOINCREMENT, table_name TEXT, record_id INTEGER, field_name TEXT, old_value TEXT, new_value TEXT, edited_by TEXT, edited_at TEXT, farm_id INTEGER)")
    if not c.execute("SELECT * FROM users").fetchone():
        for u,p,r,n in [("mdceo","md123","MD/CEO","MD/CEO"),("supervisor","sup123","Supervisor","Supervisor"),("manager","man123","Manager","Manager")]:
            c.execute("INSERT INTO users (username,password,role,name,first_name,last_name,must_setup) VALUES (?,?,?,?,?,?,?)",(u,hashlib.sha256(p.encode()).hexdigest(),r,n,"","",1))
    if not c.execute("SELECT * FROM farms").fetchone():
        c.execute("INSERT INTO farms (name,farm_type,location,owner,start_date) VALUES (?,?,?,?,?)",(FARM_NAME,"Poultry + Crops (Mixed)",FARM_LOCATION,"Farm Owner",today_str()))
    c.commit(); c.close()
init_db()
@app.route("/tconnectprops-logo.png")
def serve_tconnectprops_logo():
    for p in ["tconnectprops-logo.png", "static/tconnectprops-logo.png", "static/omeyi.png", "omeyi.png"]:
        if os.path.exists(p):
            return send_file(p)
    return "", 404
def tconnectprops_logo_html(size=32):
    return f"<span style='display:inline-flex;align-items:center;gap:6px'><img src='/tconnectprops-logo.png' alt='Tconnectprops' style='height:{size}px;width:auto;border-radius:6px;background:#fff;padding:2px' onerror=\"this.style.display='none';this.nextElementSibling.style.display='inline-flex'\"><span style='display:none;background:#fff;color:#14532d;font-weight:900;padding:4px 10px;border-radius:20px;font-size:13px;letter-spacing:1px'>TCONNECTPROPS</span></span>"
STYLE="""<style>body{font-family:system-ui;background:#f1f5f9;margin:0;padding:14px} .top{color:#fff;padding:16px;border-radius:12px;display:flex;justify-content:space-between;align-items:center;flex-wrap:wrap} .top a{color:#fff;text-decoration:none;font-weight:700} .card{background:#fff;padding:16px;border-radius:12px;margin:12px 0;box-shadow:0 2px 8px #0001} input,select,textarea{width:100%;padding:10px;margin:6px 0;border:1px solid #cbd5e1;border-radius:8px;box-sizing:border-box} button{background:#16a34a;color:#fff;border:0;padding:10px 16px;border-radius:8px;font-weight:700;cursor:pointer;margin:2px} .red{background:#dc2626} .grey{background:#64748b} .amber{background:#d97706} .purple{background:#7c3aed} .blue{background:#0369a1} table{width:100%;border-collapse:collapse} th,td{border:1px solid #e2e8f0;padding:8px;text-align:left;font-size:14px} .grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px} .stat{background:#dcfce7;padding:14px;border-radius:12px;text-align:center} .stat b{font-size:22px} .muted{color:#64748b;font-size:13px} .omeyi{opacity:.9;font-size:12px;text-align:center;color:#64748b;display:flex;align-items:center;justify-content:center;gap:8px} .omeyi img{height:28px;width:auto} .role-banner{padding:14px;border-radius:12px;color:#fff;font-size:18px;font-weight:800;margin:12px 0} .chain{background:#fef9c3;padding:10px;border-radius:10px;font-weight:700;margin:10px 0} .directive{background:#eff6ff;border-left:5px solid #0369a1;padding:12px;border-radius:10px;margin:8px 0} .reply{background:#dcfce7;border-left:5px solid #16a34a;padding:12px;border-radius:10px;margin:8px 0 8px 20px} .logo-bar{background:#fff;padding:12px 16px;border-radius:12px;display:flex;align-items:center;gap:12px;box-shadow:0 2px 8px #0001;margin-bottom:12px} .logo-bar b{font-size:18px} @media print{ .top,button,.no-print{display:none!important} body{background:#fff} }</style>"""
def back_btn(url,label="Back to Dashboard"): return "<a href=\""+url+"\"><button class=\"grey\">"+label+"</button></a>"
def edit_btn(url,label="Edit"): return "<a href=\""+url+"\"><button class=\"amber\">"+label+"</button></a>"
def top(title):
    u=session.get("username",""); r=session.get("role","")
    if r=="MD/CEO": colour="#7c3aed"; label="👑 MD/CEO DASHBOARD"; dash="/md"
    elif r=="Supervisor": colour="#0369a1"; label="🧢 SUPERVISOR DASHBOARD"; dash="/supervisor"
    elif r=="Manager": colour="#14532d"; label="🌾 MANAGER DASHBOARD"; dash="/manager"
    else: colour="#14532d"; label="🌾 STAFF DASHBOARD"; dash="/manager"
    dir_link=""
    if r=="MD/CEO":
        dir_link="<a href='/directives' style='background:#fff;color:"+colour+";padding:6px 10px;border-radius:8px;margin-right:8px'>📩 Directives</a>"
    reset_link=""
    if r in ["MD/CEO","Supervisor"]:
        reset_link="<a href='/reset-password' style='background:#fff;color:"+colour+";padding:6px 10px;border-radius:8px;margin-right:8px'>Reset Password</a>"
    return "<div class='logo-bar'>"+tconnectprops_logo_html(36)+"<div><b>"+FARM_NAME+"</b><br><span class='muted'>"+FARM_LOCATION+"</span></div></div><div class='top' style='background:"+colour+"'><b>"+label+" - "+str(title)+"</b><span><a href='"+dash+"' style='background:#fff;color:"+colour+";padding:6px 10px;border-radius:8px;margin-right:8px'>My Dashboard</a>"+dir_link+reset_link+str(u)+" ("+r+") | <a href='/logout'>Logout</a></span></div>"
def page_end(): return "<p class='omeyi'>"+tconnectprops_logo_html(28)+"<span>"+FARM_NAME+" | "+FARM_LOCATION+" | Farm Management System | Powered by Omeyi | Farm Only</span></p>"
def login_required(): return "username" in session
def role(): return session.get("role","")
def only_manager(): return role()=="Manager"
def only_sup(): return role()=="Supervisor"
def only_md(): return role()=="MD/CEO"
def log_edit(table,rid,field,old,new,farm_id=None):
    try:
        conn=get_db(); conn.execute("INSERT INTO edit_history (table_name,record_id,field_name,old_value,new_value,edited_by,edited_at,farm_id) VALUES (?,?,?,?,?,?,?,?)",(table,rid,field,str(old),str(new),session.get("username",""),today_str(),farm_id)); conn.commit()
    except: pass
def byline(r): return str(safe(r,"created_by") or "")
def chain_html(): return "<div class='chain'>CHAIN: Manager → Supervisor (Scrutinise + Note) → MD/CEO (View + Final Accept) &nbsp;|&nbsp; MD Directives → Supervisor → Manager &nbsp;|&nbsp; MD Rejects → Back to Supervisor (Supervisor decides) &nbsp;|&nbsp; Rejected Requests Stay PENDING Until Settled</div>"
def directive_html(d, show_reply=True):
    h="<div class='directive'><b>📩 From "+str(d["from_role"])+" ("+str(safe(d,"created_by"))+") → To "+str(d["to_role"])+"</b> — "+str(d["date"])+"<br>"+str(d["message"])+"</div>"
    if safe(d,"reply_text"):
        h+="<div class='reply'><b>↩️ Reply from "+str(safe(d,"reply_by"))+"</b> — "+str(safe(d,"reply_date"))+"<br>"+str(safe(d,"reply_text"))+"</div>"
    elif show_reply:
        h+="<form method='post' action='/reply-directive/"+str(d["id"])+"' class='no-print'><label>✍️ Your Reply</label><textarea name='reply_text' placeholder='Type your reply here...' required></textarea><button>↩️ Send Reply</button></form>"
    return h
def directives_for_my_role():
    try:
        conn=get_db(); r=role(); rows=conn.execute("SELECT * FROM directives WHERE to_role=? OR to_role='All' ORDER BY id DESC LIMIT 10",(r,)).fetchall()
        if not rows: return "<p class='muted'>No directives for you yet.</p>"
        h=""
        for d in rows: h+=directive_html(d, True)
        return h
    except: return "<p class='muted'>No directives yet.</p>"
@app.route("/")
def home(): return redirect("/dashboard" if login_required() else "/login")
@app.route("/omeyi-logo.png")
def omeyi_logo():
    return send_file("omeyi-logo.png", mimetype="image/png")
@app.route("/login", methods=["GET","POST"])
def login():
    err=""
    if request.method=="POST":
        u=(request.form.get("username") or "").strip()
        p=request.form.get("password") or ""
        conn=get_db()
        row=None
        try:
            row=conn.execute("SELECT * FROM users WHERE username=?",(u,)).fetchone()
        except:
            row=None
        if row and row["password"]==hashlib.sha256(p.encode()).hexdigest():
            session["username"]=row["username"]
            session["role"]=row["role"]
            session["name"]=row["name"]
            session["uid"]=row["id"]
            if safe(row,"must_setup")==1 or not safe(row,"first_name") or not safe(row,"last_name"):
                return redirect("/setup-profile")
            return redirect("/dashboard")
        err="Wrong username or password. Try again."
    err_html="<p style='background:#fee2e2;color:#b91c1c;padding:10px;border-radius:10px;margin-top:18px'>"+err+"</p>" if err else ""
    return STYLE+"<div style='max-width:480px;margin:30px auto;padding:0 14px'><div style='background:#fff;border-radius:16px;padding:28px 22px;box-shadow:0 8px 30px rgba(0,0,0,0.08);text-align:center'><img src='/omeyi-logo.png' style='height:70px;object-fit:contain'><div style='font-size:16px;font-weight:800;color:#111;margin-top:8px'>Tconnectprops and Farms Nig Ltd</div><div style='color:#64748b;margin:4px 0 2px'>Farm Management System</div><div style='font-size:12px;color:#64748b'>Plot 327, Gaube Ext. Kwali Area Council, FCT - Abuja.</div>"+err_html+"<form method='post' style='text-align:left;margin-top:22px'><label>Username</label><input name='username' required placeholder='Enter username' style='width:100%;padding:13px;border:1.5px solid #e2e8f0;border-radius:10px;margin:6px 0 14px;box-sizing:border-box'><label>Password</label><input name='password' type='password' required placeholder='Enter password' style='width:100%;padding:13px;border:1.5px solid #e2e8f0;border-radius:10px;margin:6px 0 18px;box-sizing:border-box'><button style='width:100%;padding:14px;background:#16a34a;color:#fff;border:none;border-radius:10px;font-size:17px;font-weight:800'>Login</button></form><div style='text-align:center;margin-top:16px'><a href='/forgot-password' style='color:#16a34a;font-weight:700;text-decoration:none'>Forgot Password?</a></div></div><div style='text-align:center;font-size:12px;color:#94a3b8;margin-top:16px'></div></div>"+page_end()
@app.route("/setup-profile", methods=["GET","POST"])
def setup_profile():
    if not login_required(): return redirect("/login")
    conn=get_db(); u=conn.execute("SELECT * FROM users WHERE id=?",(session.get("uid"),)).fetchone()
    if not u: return redirect("/login")
    if request.method=="POST":
        fn=request.form.get("first_name","").strip(); ln=request.form.get("last_name","").strip(); npw=request.form.get("new_password",""); cpw=request.form.get("confirm_password","")
        if not fn or not ln: return STYLE+"<div class='card'><b>First and Last Name are required.</b><br><a href='/setup-profile'>Back</a></div>"
        if len(npw)<4: return STYLE+"<div class='card'><b>New password must be at least 4 characters.</b><br><a href='/setup-profile'>Back</a></div>"
        if npw!=cpw: return STYLE+"<div class='card'><b>Passwords do not match.</b><br><a href='/setup-profile'>Back</a></div>"
        new_user=clean_username(fn,ln); base=new_user; i=2
        while True:
            ex=conn.execute("SELECT * FROM users WHERE username=? AND id!=?",(new_user,session.get("uid"))).fetchone()
            if not ex: break
            new_user=f"{base}{i}"; i+=1
        full=fn+" "+ln; conn.execute("UPDATE users SET username=?, password=?, name=?, first_name=?, last_name=?, must_setup=0 WHERE id=?",(new_user,hashlib.sha256(npw.encode()).hexdigest(),full,fn,ln,session.get("uid"))); conn.commit(); session["username"]=new_user; session["name"]=full
        return STYLE+"<div class='card'><h2>Profile Saved ✅</h2><p>Your new username is: <b>"+new_user+"</b></p><p>Use this username + your new password next time.</p><a href='/dashboard'><button>Go to My Dashboard</button></a></div>"
    return STYLE+"<div class='card' style='max-width:480px;margin:30px auto'><h2>Welcome! Set Up Your Profile</h2><p class='muted'>One-time. Username will be <b>firstname_lastname</b>.</p><form method='post'><label>First Name</label><input name='first_name' value='"+str(safe(u,'first_name'))+"' required><label>Last Name</label><input name='last_name' value='"+str(safe(u,'last_name'))+"' required><label>New Password</label><input name='new_password' type='password' required><label>Confirm New Password</label><input name='confirm_password' type='password' required><button>Save My Profile</button></form><p class='muted'>Example: John + Okafor → <b>john_okafor</b></p></div>"
@app.route("/logout")
def logout(): session.clear(); return redirect("/login")
@app.route("/forgot-password")
def forgot_password():
    return STYLE+"<div class='card' style='max-width:420px;margin:40px auto;text-align:center'><h2>Forgot Password?</h2><p>Please contact the MD/CEO or Supervisor to reset your password.</p><p class='muted'>For security, your password cannot be reset with username alone.</p><a href='/login'><button>Back to Login</button></a></div>"
@app.route("/reset-password")
def reset_password_page():
    if not login_required(): return redirect("/login")
    if role() not in ["MD/CEO","Supervisor"]:
        return STYLE+top("Reset Password")+"<div class='card'><b>Only MD/CEO or Supervisor can reset passwords.</b></div>"
    return STYLE+top("Reset Password")+"<div class='card' style='max-width:520px;margin:20px auto'><h2>Reset Forgotten Password</h2><p class='muted'>Enter the user's username and a temporary password. They must set their own password after login.</p><form method='post' action='/reset-user-password'><label>Username</label><input name='username' required><label>Temporary Password</label><input name='new_password' type='password' required><label>Confirm Temporary Password</label><input name='confirm_password' type='password' required><button class='amber'>Reset Password</button></form></div>"
@app.route("/reset-user-password", methods=["POST"])
def reset_user_password():
    if not login_required(): return redirect("/login")
    if role() not in ["MD/CEO","Supervisor"]:
        return STYLE+"<div class='card'><b>Only MD/CEO or Supervisor can reset passwords.</b><br><a href='/dashboard'>Back</a></div>"
    username=request.form.get("username","").strip()
    new_password=request.form.get("new_password","")
    confirm_password=request.form.get("confirm_password","")
    if len(new_password)<4:
        return STYLE+"<div class='card'><b>Temporary password must be at least 4 characters.</b><br><a href='/dashboard'>Back</a></div>"
    if new_password!=confirm_password:
        return STYLE+"<div class='card'><b>Passwords do not match.</b><br><a href='/dashboard'>Back</a></div>"
    conn=get_db()
    user=conn.execute("SELECT * FROM users WHERE username=?",(username,)).fetchone()
    if not user:
        return STYLE+"<div class='card'><b>Username not found.</b><br><a href='/dashboard'>Back</a></div>"
    conn.execute("UPDATE users SET password=? WHERE username=?",(hashlib.sha256(new_password.encode()).hexdigest(),username))
    try:
        conn.execute("UPDATE users SET must_setup=1 WHERE username=?",(username,))
    except:
        pass
    conn.commit()
    return STYLE+"<div class='card'><b>Password reset successful for "+username+".</b><p>Give them the temporary password. They must set their own password after login.</p><a href='/dashboard'><button>Back to Dashboard</button></a></div>"   
@app.route("/dashboard")
def dashboard():
    if not login_required(): return redirect("/login")
    if role()=="MD/CEO": return redirect("/md")
    if role()=="Supervisor": return redirect("/supervisor")
    return redirect("/manager")
@app.route("/manager")
def manager():
    if not login_required(): return redirect("/login")
    if not only_manager(): return redirect("/dashboard")
    conn=get_db()
    try:
        farms=conn.execute("SELECT * FROM farms ORDER BY id ASC LIMIT 1").fetchall()
    except:
        farms=[]
    if farms:
        return redirect("/farm-view/"+str(farms[0]["id"]))
    return redirect("/farm")
@app.route("/backup")
def backup():
    if request.args.get("key")!=KEY: return redirect("/login")
    conn=get_db(); data={"farm":FARM_NAME,"date":today_str(),"tables":{}}
    for t in ALL_TABLES:
        try:
            rows=conn.execute("SELECT * FROM "+t).fetchall()
            data["tables"][t]=[dict(r) for r in rows]
        except Exception as e:
            data["tables"][t]=[]
    j=json.dumps(data, default=str, indent=2)
    fname=f"farm_backup_{today_str()}.json"
    return Response(j, mimetype="application/json", headers={"Content-Disposition": f"attachment; filename={fname}"})
@app.route("/restore-backup", methods=["GET","POST"])
def restore_backup():
    if request.args.get("key")!=KEY: return redirect("/login")
    if request.method=="POST":
        f=request.files.get("backup_file")
        if not f: return "No file selected. <a href='/restore-backup?key="+KEY+"'>Back</a>"
        try:
            data=json.loads(f.read().decode("utf-8"))
            tables=data.get("tables", data) if isinstance(data, dict) else {}
            conn=get_db()
            for t in ALL_TABLES:
                rows=tables.get(t, [])
                if not isinstance(rows, list): continue
                conn.execute("DELETE FROM "+t)
                for row in rows:
                    if not isinstance(row, dict) or not row: continue
                    cols=list(row.keys()); vals=[row[c] for c in cols]
                    ph=",".join(["?"]*len(cols))
                    try:
                        conn.execute(f"INSERT INTO {t} ({','.join(cols)}) VALUES ({ph})", tuple(vals))
                    except Exception as e:
                        print("RESTORE SKIP", t, e)
                        try:
                            if USE_PG: conn._c.rollback()
                        except: pass
            conn.commit()
            return STYLE+"<div class='card'><h2>Backup Restored ✅</h2><p>All data from your backup file is back. Please login again.</p><a href='/login'><button>Login</button></a></div>"
        except Exception as e:
            return f"Restore failed: {e} <a href='/restore-backup?key={KEY}'>Back</a>"
    return STYLE+"<div class='card'><h2>📤 Restore Backup</h2><p class='muted'>Choose the farm_backup_...json file you downloaded from your Backup link.</p><form method='post' enctype='multipart/form-data'><input type='file' name='backup_file' accept='.json' required><button class='red'>Restore Backup</button></form><br><a href='/farm'><button class='grey'>Back to Farms</button></a></div>"
@app.route("/directives")
def directives_page():
    if not login_required(): return redirect("/login")
    if not only_md():
        return STYLE+top("Directives")+ "<div class='card'><b>Past directives record is for MD/CEO only.</b><br><p class='muted'>You can only see directives sent directly to you on your own dashboard.</p></div>" + back_btn("/dashboard") + page_end()
    conn=get_db(); rows=conn.execute("SELECT * FROM directives ORDER BY id DESC").fetchall(); h="<div class='card'><h2>📩 All Directives — MD/CEO Only — Reply to Any</h2>"
    for d in rows: h+=directive_html(d, True)
    if not rows: h+="<p class='muted'>No directives yet.</p>"
    h+="</div>"
    return STYLE+top("Directives")+h+back_btn("/dashboard")+page_end()
@app.route("/reply-directive/<int:did>", methods=["POST"])
def reply_directive(did):
    if not login_required(): return redirect("/login")
    txt=request.form.get("reply_text","").strip()
    if not txt: return redirect("/directives")
    conn=get_db(); d=conn.execute("SELECT * FROM directives WHERE id=?",(did,)).fetchone()
    if not d: return redirect("/directives")
    conn.execute("UPDATE directives SET reply_text=?, reply_by=?, reply_date=? WHERE id=?",(txt, session.get("username","")+" ("+role()+")", today_str(), did)); conn.commit()
    return redirect("/directives" if only_md() else "/dashboard")
@app.route("/md", methods=["GET","POST"])
def md_dash():
    if not login_required(): return redirect("/login")
    if not only_md(): return redirect("/dashboard")
    conn=get_db()
    if request.method=="POST":
        conn.execute("INSERT INTO directives (farm_id,from_role,to_role,message,date,created_by) VALUES (?,?,?,?,?,?)",(request.form.get("farm_id"),"MD/CEO","Supervisor",request.form.get("message"),today_str(),session.get("username"))); conn.commit(); return redirect("/md")
    farms=conn.execute("SELECT * FROM farms").fetchall(); fo="".join([f"<option value='{f['id']}'>{f['name']}</option>" for f in farms])
    reqs_md=conn.execute("SELECT * FROM requests WHERE status='Pending MD' ORDER BY id DESC").fetchall()
    pending_unsettled=conn.execute("SELECT * FROM requests WHERE status LIKE 'Pending%' OR status LIKE 'Rejected%' OR status LIKE 'Returned%' ORDER BY id DESC").fetchall()
    proofs_md=conn.execute("SELECT * FROM daily_reports WHERE proof_status='Pending MD' ORDER BY date DESC LIMIT 10").fetchall()
    h="<div class='role-banner' style='background:#7c3aed'>👑 MD/CEO DASHBOARD — Welcome "+str(session.get("username"))+"</div>"+chain_html()
    h+="<div class='card'><p class='muted'>You VIEW everything, give FINAL ACCEPT, and give directives to Supervisor only. You do NOT input Sales, Purchases, Expenses, Stock or Daily Reports.</p><p><a href='/farm'><button class='purple'>View All Farms</button></a> <a href='/directives'><button class='grey'>📩 All Directives (MD Only)</button></a></p></div>"
    if pending_unsettled: h+="<div class='card' style='border:3px solid #dc2626;background:#fef2f2'><h3>🚨 PENDING / REJECTED REQUESTS — NOT SETTLED, NOT RETIRED</h3>"+"".join(["<p><b>"+str(q["title"])+"</b> — "+str(q["status"])+" — Action still required until Approved by MD.</p>" for q in pending_unsettled])+"</div>"
    h+="<div class='card'><h3>📝 Give Directive — To Supervisor Only</h3><form method='post'><label>Farm</label><select name='farm_id'>"+fo+"</select><label>Directive to Supervisor</label><textarea name='message' placeholder='Supervisor, please...' required></textarea><button class='purple'>Send Directive to Supervisor</button></form></div>"
    h+="<div class='card'><h3>⏳ Requests Waiting for YOUR Final Approval</h3><p class='muted'>If you reject, it goes BACK to Supervisor as PENDING, not retired. It stays highlighted until settled and finally approved.</p>"
    if not reqs_md: h+="<p class='muted'>No requests waiting for MD.</p>"
    for q in reqs_md:
        h+="<div style='border:2px solid #f59e0b;background:#fffbeb;padding:10px;border-radius:10px;margin:6px 0'><b>🚨 PENDING ACTION: "+str(q["title"])+"</b> - "+str(q["amount"])+" - By "+str(safe(q,"created_by"))+"<br><span class='muted'>Supervisor Note: "+str(safe(q,"supervisor_note"))+"</span><form method='post' action='/md-decide-request/"+str(q["id"])+"'><label>Your MD Note (required)</label><textarea name='md_note' required></textarea><button name='action' value='approve'>✅ Final Approve — Settle & Retire</button> <button class='red' name='action' value='reject'>❌ Reject — Return to Supervisor (Stays Pending)</button></form></div>"
    h+="</div><div class='card'><h3>📋 Proofs Waiting for YOUR Final Accept</h3>"
    if not proofs_md: h+="<p class='muted'>No proofs waiting for MD.</p>"
    for r in proofs_md:
        h+="<div style='border:1px solid #e2e8f0;padding:10px;border-radius:10px;margin:6px 0'><b>"+str(r["date"])+"</b> - Close "+str(r["closing_stock"])+" - By "+str(byline(r))+"<br><span class='muted'>Supervisor Note: "+str(safe(r,"supervisor_note"))+"</span><form method='post' action='/md-decide-proof/"+str(r["id"])+"'><label>Your MD Note (required)</label><textarea name='md_note' required></textarea><button name='action' value='accept'>✅ Final Accept Proof</button> <button class='red' name='action' value='reject'>❌ Reject Proof — Return to Supervisor</button></form></div>"
    h+="</div>"
    return STYLE+top("MD/CEO")+h+page_end()
@app.route("/md-decide-request/<int:rid>", methods=["POST"])
def md_decide_request(rid):
    if not only_md(): return redirect("/dashboard")
    conn=get_db(); act=request.form.get("action"); note=request.form.get("md_note","")
    st="Approved by MD" if act=="approve" else "Pending Supervisor - Rejected by MD, Not Settled"
    if act=="approve":
        q=conn.execute("SELECT * FROM requests WHERE id=?",(rid,)).fetchone()
        if q and str(safe(q,"status"))!="Approved by MD":
            amt=_f(safe(q,"amount")); marker="[REQ#"+str(rid)+"]"
            if str(safe(q,"req_type")) in ["Stock","Feed","Drugs","Medication","Equipment"]:
                exists=conn.execute("SELECT id FROM purchases WHERE farm_id=? AND supplier LIKE ?",(q["farm_id"],"%"+marker+"%")).fetchone()
                if not exists and amt>0: conn.execute("INSERT INTO purchases (farm_id,date,item,category,qty,unit,price_per_unit,total,supplier,created_by) VALUES (?,?,?,?,?,?,?,?,?,?)",(q["farm_id"],today_str(),q["title"],q["req_type"],1,"lot",amt,amt,marker+" Approved Request",safe(q,"created_by")))
            else:
                exists=conn.execute("SELECT id FROM expenses WHERE farm_id=? AND note LIKE ?",(q["farm_id"],"%"+marker+"%")).fetchone()
                if not exists and amt>0: conn.execute("INSERT INTO expenses (farm_id,date,title,category,amount,note,created_by) VALUES (?,?,?,?,?,?,?)",(q["farm_id"],today_str(),q["title"],q["req_type"],amt,marker+" "+str(safe(q,"details")),safe(q,"created_by")))
    conn.execute("UPDATE requests SET status=?, md_note=? WHERE id=?",(st,note,rid)); conn.commit(); return redirect("/md")
@app.route("/md-decide-proof/<int:rid>", methods=["POST"])
def md_decide_proof(rid):
    if not only_md(): return redirect("/dashboard")
    conn=get_db(); act=request.form.get("action"); note=request.form.get("md_note","")
    st="Accepted by MD" if act=="accept" else "Returned to Supervisor by MD"
    conn.execute("UPDATE daily_reports SET proof_status=?, md_note=? WHERE id=?",(st,note,rid)); conn.commit(); return redirect("/md")
@app.route("/supervisor", methods=["GET","POST"])
def supervisor_dash():
    if not login_required(): return redirect("/login")
    if not only_sup(): return redirect("/dashboard")
    conn=get_db()
    if request.method=="POST":
        conn.execute("INSERT INTO directives (farm_id,from_role,to_role,message,date,created_by) VALUES (?,?,?,?,?,?)",(request.form.get("farm_id"),"Supervisor","Manager",request.form.get("message"),today_str(),session.get("username"))); conn.commit(); return redirect("/supervisor")
    farms=conn.execute("SELECT * FROM farms").fetchall(); fo="".join([f"<option value='{f['id']}'>{f['name']}</option>" for f in farms])
    reqs_sup=conn.execute("SELECT * FROM requests WHERE status='Pending Supervisor' ORDER BY id DESC").fetchall()
    returned_sup=conn.execute("SELECT * FROM requests WHERE status LIKE 'Pending Supervisor - Rejected by MD%' OR status='Returned to Supervisor by MD' ORDER BY id DESC").fetchall()
    pending_manager=conn.execute("SELECT * FROM requests WHERE status LIKE 'Pending Manager%' OR status LIKE 'Rejected by Supervisor%' ORDER BY id DESC").fetchall()
    proofs_sup=conn.execute("SELECT * FROM daily_reports WHERE proof_status='Pending Supervisor' ORDER BY date DESC LIMIT 10").fetchall()
    returned_proofs=conn.execute("SELECT * FROM daily_reports WHERE proof_status='Returned to Supervisor by MD' ORDER BY date DESC LIMIT 10").fetchall()
    h="<div class='role-banner' style='background:#0369a1'>🧢 SUPERVISOR DASHBOARD — Welcome "+str(session.get("username"))+"</div>"+chain_html()
    h+="<div class='card'><h3>📩 Directives FROM MD/CEO To You — Reply Here</h3>"+directives_for_my_role()+"</div>"
    my_sent=conn.execute("SELECT * FROM directives WHERE from_role='Supervisor' ORDER BY id DESC LIMIT 10").fetchall()
    h+="<div class='card'><h3>📩 Your Directives To Manager — Replies Here</h3>"+"".join([directive_html(d, False) for d in my_sent])+"</div>" if my_sent else "<div class='card'><h3>📩 Your Directives To Manager — Replies Here</h3><p class='muted'>No directives sent yet.</p></div>"
    h+="<div class='card'><p class='muted'>You scrutinise Manager's work, write your note, then send to MD. You do NOT input Sales, Purchases, Expenses, Stock or Daily Reports. If MD returns a request, YOU decide what next, it stays PENDING until settled.</p><p><a href='/farm'><button class='blue'>View Farms</button></a></p></div>"
    if pending_manager: h+="<div class='card' style='border:3px solid #dc2626;background:#fef2f2'><h3>🚨 PENDING WITH MANAGER — REJECTED, NOT SETTLED, NOT RETIRED</h3>"+"".join(["<p><b>"+str(q["title"])+"</b> — "+str(q["status"])+"</p>" for q in pending_manager])+"</div>"
    h+="<div class='card'><h3>⏳ Requests Waiting for YOUR Scrutiny</h3>"
    if not reqs_sup: h+="<p class='muted'>No requests waiting for Supervisor.</p>"
    for q in reqs_sup:
        h+="<div style='border:2px solid #f59e0b;background:#fffbeb;padding:10px;border-radius:10px;margin:6px 0'><b>🚨 PENDING ACTION: "+str(q["title"])+"</b> - "+str(q["amount"])+" - By "+str(safe(q,"created_by"))+"<br>"+str(safe(q,"details"))+"<form method='post' action='/sup-decide-request/"+str(q["id"])+"'><label>Your Supervisor Note (required)</label><textarea name='sup_note' required></textarea><button class='blue' name='action' value='approve'>➡️ Approve & Send to MD</button> <button class='red' name='action' value='reject'>❌ Reject & Return to Manager (Stays Pending)</button></form></div>"
    h+="</div><div class='card' style='border:3px solid #dc2626;background:#fef2f2'><h3>🚨 Returned From MD — PENDING, YOU Decide, NOT RETIRED</h3><p class='muted'>MD rejected these and sent them back to YOU. Send back to Manager to fix & resubmit, or resend to MD. Either way it stays pending until finally approved by MD.</p>"
    if not returned_sup: h+="<p class='muted'>No requests returned from MD.</p>"
    for q in returned_sup:
        h+="<div style='border:2px solid #dc2626;background:#fff;padding:10px;border-radius:10px;margin:6px 0'><b>🚨 PENDING ACTION: "+str(q["title"])+"</b> - "+str(q["amount"])+" - By "+str(safe(q,"created_by"))+"<br><span class='muted'>MD Note: "+str(safe(q,"md_note"))+"</span><form method='post' action='/sup-decide-returned/"+str(q["id"])+"'><label>Your Supervisor Note (required)</label><textarea name='sup_note' required></textarea><button class='red' name='action' value='return_to_manager'>↩️ Send Back to Manager — Fix & Resubmit (Stays Pending)</button> <button class='blue' name='action' value='resend_to_md'>➡️ Resend to MD</button></form></div>"
    h+="</div><div class='card'><h3>📋 Daily Proofs Waiting for YOUR Scrutiny</h3>"
    if not proofs_sup: h+="<p class='muted'>No proofs waiting.</p>"
    for r in proofs_sup:
        h+="<div style='border:1px solid #e2e8f0;padding:10px;border-radius:10px;margin:6px 0'><b>"+str(r["date"])+"</b> - Close "+str(r["closing_stock"])+" - Feed "+str(r["feed_bags"])+" bags - By "+str(byline(r))+"<form method='post' action='/sup-decide-proof/"+str(r["id"])+"'><label>Your Supervisor Note (required)</label><textarea name='sup_note' required></textarea><button class='blue' name='action' value='approve'>➡️ Proof OK & Send to MD</button> <button class='red' name='action' value='reject'>❌ Reject & Return to Manager</button></form></div>"
    h+="</div>"
    if returned_proofs:
        h+="<div class='card'><h3>🔄 Proofs Returned From MD — YOU Decide</h3>"
        for r in returned_proofs:
            h+="<div style='border:2px solid #f59e0b;padding:10px;border-radius:10px;margin:6px 0'><b>"+str(r["date"])+"</b> - Close "+str(r["closing_stock"])+" - By "+str(byline(r))+"<br><span class='muted'>MD Note: "+str(safe(r,"md_note"))+"</span><form method='post' action='/sup-decide-returned-proof/"+str(r["id"])+"'><label>Your Supervisor Note (required)</label><textarea name='sup_note' required></textarea><button class='red' name='action' value='return_to_manager'>↩️ Send Back to Manager</button> <button class='blue' name='action' value='resend_to_md'>➡️ Fix & Resend to MD</button></form></div>"
        h+="</div>"
    h+="<div class='card'><h3>📝 Give Directive — To Manager Only</h3><form method='post'><label>Farm</label><select name='farm_id'>"+fo+"</select><label>Directive to Manager</label><textarea name='message' required></textarea><button class='blue'>Send Directive to Manager</button></form></div>"
    return STYLE+top("Supervisor")+h+page_end()
@app.route("/sup-decide-request/<int:rid>", methods=["POST"])
def sup_decide_request(rid):
    if not only_sup(): return redirect("/dashboard")
    conn=get_db(); act=request.form.get("action"); note=request.form.get("sup_note","")
    st="Pending MD" if act=="approve" else "Pending Manager - Rejected by Supervisor, Not Settled"
    conn.execute("UPDATE requests SET status=?, supervisor_note=? WHERE id=?",(st,note,rid)); conn.commit(); return redirect("/supervisor")
@app.route("/sup-decide-returned/<int:rid>", methods=["POST"])
def sup_decide_returned(rid):
    if not only_sup(): return redirect("/dashboard")
    conn=get_db(); act=request.form.get("action"); note=request.form.get("sup_note","")
    if act=="return_to_manager":
        conn.execute("UPDATE requests SET status=?, supervisor_note=? WHERE id=?",("Pending Manager - Rejected, Fix & Resubmit, Not Settled",note,rid))
    else:
        conn.execute("UPDATE requests SET status=?, supervisor_note=? WHERE id=?",("Pending MD",note,rid))
    conn.commit(); return redirect("/supervisor")
@app.route("/sup-decide-proof/<int:rid>", methods=["POST"])
def sup_decide_proof(rid):
    if not only_sup(): return redirect("/dashboard")
    conn=get_db(); act=request.form.get("action"); note=request.form.get("sup_note","")
    st="Pending MD" if act=="approve" else "Rejected by Supervisor - Fix & Resubmit"
    conn.execute("UPDATE daily_reports SET proof_status=?, supervisor_note=? WHERE id=?",(st,note,rid)); conn.commit(); return redirect("/supervisor")
@app.route("/sup-decide-returned-proof/<int:rid>", methods=["POST"])
def sup_decide_returned_proof(rid):
    if not only_sup(): return redirect("/dashboard")
    conn=get_db(); act=request.form.get("action"); note=request.form.get("sup_note","")
    if act=="return_to_manager":
        conn.execute("UPDATE daily_reports SET proof_status=?, supervisor_note=? WHERE id=?",("Rejected by Supervisor - Fix & Resubmit",note,rid))
    else:
        conn.execute("UPDATE daily_reports SET proof_status=?, supervisor_note=? WHERE id=?",("Pending MD",note,rid))
    conn.commit(); return redirect("/supervisor")
@app.route("/farm")
def farm_list():
    if not login_required(): return redirect("/login")
    conn=get_db(); farms=conn.execute("SELECT * FROM farms ORDER BY id DESC").fetchall()
    h="<div class='card'><h2>Tconnectprops - Farms</h2>"
    for f in farms:
        h+=f"<div style='border:1px solid #e2e8f0;padding:12px;border-radius:10px;margin:8px 0'><b>{f['name']}</b> - {f['farm_type']} | {f['location']}<br><a href='/farm-view/{f['id']}'><button>Open Farm</button></a></div>"
    h+="</div>"
    return STYLE+top("Farms")+h+page_end()
@app.route("/farm-view/<int:fid>")
def farm_view(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone()
    if not farm: return redirect("/farm")
    batches=conn.execute("SELECT * FROM batches WHERE farm_id=?",(fid,)).fetchall(); reports=conn.execute("SELECT * FROM daily_reports WHERE farm_id=? ORDER BY date DESC, id DESC LIMIT 10",(fid,)).fetchall(); total_birds=sum(float(safe(b,"current_stock") or 0) for b in batches if "Bird" in str(b["batch_type"]))
    pending_reqs=conn.execute("SELECT * FROM requests WHERE farm_id=? AND (status LIKE 'Pending%' OR status LIKE 'Rejected%' OR status LIKE 'Returned%') ORDER BY id DESC",(fid,)).fetchall()
    pending_html=""
    if pending_reqs: pending_html="<div class='card' style='border:3px solid #dc2626;background:#fef2f2'><h3>🚨 PENDING / REJECTED REQUESTS — ACTION REQUIRED, NOT SETTLED, NOT RETIRED</h3>"+"".join(["<p><b>"+str(q["title"])+"</b> — "+str(q["status"])+"</p>" for q in pending_reqs])+"<a href=\"/requests/"+str(fid)+"\"><button class='red'>🚨 Open Pending Requests — Act Now</button></a></div>"
    br=""
    for b in batches: br+="<tr><td><b>"+str(b["name"])+"</b></td><td>"+str(b["batch_type"])+"</td><td>"+str(b["current_stock"])+" "+str(b["unit"])+"</td><td>"+str(b["status"])+"</td><td>"+(edit_btn("/edit-batch/"+str(b["id"]),"Edit") if only_manager() else "<span class='muted'>View only</span>")+"</td></tr>"
    if not br: br="<tr><td colspan='5'>No batches yet.</td></tr>"
    rr=""
    for r in reports:
        ed=edit_btn("/edit-report/"+str(r["id"]),"Edit") if only_manager() else "<span class='muted'>View only</span>"
        rr+="<tr><td>"+str(r["date"])+"</td><td>Open "+str(r["opening_stock"])+" - Loss "+str(r["mortality"])+" = Close <b>"+str(r["closing_stock"])+"</b></td><td>"+str(r["feed_bags"])+" "+str(r["feed_name"])+"</td><td>"+str(r["egg_produced_crates"])+" crates + "+str(r["egg_produced_pieces"])+" pieces</td><td>"+str(safe(r,"proof_status"))+"</td><td><span class='muted'>By "+byline(r)+"</span><br>"+ed+" <a href=\"/print-report-id/"+str(r["id"])+"\" target=\"_blank\"><button>View / Print</button></a></td></tr>"
    if not rr: rr="<tr><td colspan='6'>No reports yet.</td></tr>"
    if only_manager():
        eb="<a href=\"/daily-report/"+str(fid)+"\"><button>New Daily Report</button></a>"
        eb+=" <a href=\"/farm-types/"+str(fid)+"\"><button class='purple'>🏡 Farm Types (Tconnectprops)</button></a> <a href=\"/finance/"+str(fid)+"\"><button class='purple'>📊 Finance At A Glance</button></a> <a href=\"/purchases/"+str(fid)+"\"><button>Purchases</button></a> <a href=\"/stock/"+str(fid)+"\"><button>Stock</button></a> <a href=\"/sales/"+str(fid)+"\"><button>Sales</button></a> <a href=\"/expenses/"+str(fid)+"\"><button>Expenses</button></a> <a href=\"/requests/"+str(fid)+"\"><button>Requests & Reports</button></a> <a href=\"/stores/"+str(fid)+"\"><button>Stores</button></a> <a href=\"/reports/"+str(fid)+"\"><button>📅 View Reports by Period</button></a> <a href=\"/edit-history/"+str(fid)+"\"><button class='grey'>Edit History</button></a>"
        eb+=" <a href=\"/harvests/"+str(fid)+"\"><button>🌾 Harvests</button></a>"
    else:
        eb="<p class='muted'><b>View Only:</b> Only Manager inputs Daily Reports, Sales, Purchases, Expenses, Stock and Harvests.</p>"
        eb+=" <a href=\"/farm-types/"+str(fid)+"\"><button class='purple'>🏡 View Farm Types</button></a> <a href=\"/finance/"+str(fid)+"\"><button class='purple'>📊 Finance At A Glance</button></a> <a href=\"/requests/"+str(fid)+"\"><button>View Requests & Reports</button></a> <a href=\"/reports/"+str(fid)+"\"><button>📅 View Reports by Period</button></a> <a href=\"/edit-history/"+str(fid)+"\"><button class='grey'>Edit History</button></a>"
    eb+=" <a href=\"/general-stock\"><button class='purple'>📦 General Stock Report</button></a>"
    bf=""
        if only_manager(): bf="<div class='card'><b>Add Batch / Flock / Herd / Pond / Crop</b><form method='post' action='/create-batch'><input type='hidden' name='farm_id' value='"+str(fid)+"'><label>Name</label><input name='name' required><label>Type</label><select name='batch_type'><option>Poultry - Layers</option><option>Poultry - Broilers</option><option>Poultry - Noilers</option><option>Piggery - Pigs</option><option>Fishery - Catfish</option><option>Fishery - Tilapia</option><option>Goatry - Goats</option><option>Cattle</option><option>Sheep</option><option>Crop - Tomatoes</option><option>Crop - Cucumber</option><option>Crop - Beans</option><option>Crop - Maize</option><option>Crop - Cassava</option><option>Crop - Yam</option><option>Crop - Pepper</option><option>Crop - Plantain</option><option>Crop - Banana</option><option>Crop - Paw Paw</option><option>Crop - Other</option></select><label>Opening Stock</label><input name='opening_stock' type='number' step='any' value='0'><label>Unit</label><select name='unit'><option>Birds</option><option>Heads</option><option>Fish</option><option>Crates</option><option>Plots</option><option>Heaps</option><option>KG</option><option>Bags</option><option>Baskets</option><option>Measures</option><option>Mudus</option><option>Trees</option><option>Stands</option><option>Bunches</option><option>Tubers</option><option>Pieces</option><option>Litres</option></select>"+date_field("Start Date")+"<button>Add Batch</button></form></div>"    
    return STYLE+top(str(farm["name"]))+chain_html()+pending_html+"<div class='card'><h3>📩 Directives For You — Reply Here</h3>"+directives_for_my_role()+"</div>"+"<div class='card'><b>"+str(farm["name"])+"</b> <span class='muted'>- "+str(farm["farm_type"])+" | "+str(farm["location"])+"</span><br><div class='grid'><div class='stat'>Total Birds<br><b>"+str(total_birds)+"</b></div><div class='stat'>Batches<br><b>"+str(len(batches))+"</b></div><div class='stat'>Reports<br><b>"+str(len(reports))+"</b></div></div><br>"+eb+" "+back_btn("/farm","Back to Farms")+"</div>"+bf+"<div class='card'><b>Batches / Herds / Ponds / Crops</b><table><tr><th>Name</th><th>Type</th><th>Current Stock</th><th>Status</th><th>Edit</th></tr>"+br+"</table></div><div class='card'><b>Last 10 Daily Reports + Proof Status</b><table><tr><th>Date</th><th>Stock</th><th>Feeding / Input</th><th>Production</th><th>Proof Status</th><th>By / Edit / Print</th></tr>"+rr+"</table></div>"+page_end()
@app.route("/create-batch", methods=["POST"])
def create_batch():
    if not login_required(): return redirect("/login")
    if not only_manager(): return redirect("/farm")
    conn=get_db(); fid=request.form.get("farm_id"); op=_f(request.form.get("opening_stock")); conn.execute("INSERT INTO batches (farm_id,name,batch_type,opening_stock,current_stock,unit,start_date) VALUES (?,?,?,?,?,?,?)",(fid,request.form.get("name"),request.form.get("batch_type"),op,op,request.form.get("unit"),entry_date())); conn.commit(); return redirect("/farm-view/"+str(fid))
@app.route("/edit-batch/<int:bid>", methods=["GET","POST"])
def edit_batch(bid):
    if not login_required(): return redirect("/login")
    if not only_manager(): return STYLE+top("Edit Batch")+"<div class='card'><b>Only Manager can edit batches.</b></div>"+back_btn("/farm")
    conn=get_db(); b=conn.execute("SELECT * FROM batches WHERE id=?",(bid,)).fetchone()
    if not b: return redirect("/farm")
    if request.method=="POST":
        for field,formkey in [("name","name"),("batch_type","batch_type"),("current_stock","current_stock"),("unit","unit"),("status","status")]:
            old=str(safe(b,field)); new=request.form.get(formkey,"")
            if old!=new: log_edit("batches",bid,field,old,new,b["farm_id"])
        conn.execute("UPDATE batches SET name=?, batch_type=?, current_stock=?, unit=?, status=? WHERE id=?",(request.form.get("name"),request.form.get("batch_type"),_f(request.form.get("current_stock")),request.form.get("unit"),request.form.get("status"),bid)); conn.commit(); return redirect("/farm-view/"+str(b["farm_id"]))
    return STYLE+top("Edit Batch")+"<div class='card'><form method='post'><label>Name</label><input name='name' value=\""+str(b["name"])+"\" required><label>Type</label><input name='batch_type' value=\""+str(b["batch_type"])+"\"><label>Current Stock</label><input name='current_stock' type='number' step='any' value=\""+str(b["current_stock"])+"\"><label>Unit</label><input name='unit' value=\""+str(b["unit"])+"\"><label>Status</label><select name='status'><option>Active</option><option>Closed</option></select><button>Save Changes</button></form>"+back_btn("/farm-view/"+str(b["farm_id"]),"Back to Farm")+"</div>"+page_end()
@app.route("/daily-report/<int:fid>")
def daily_report_form(fid):
    if not login_required(): return redirect("/login")
    if not only_manager(): return STYLE+top("Daily Report")+"<div class='card'><b>Only Manager enters Daily Report.</b></div>"+back_btn("/farm-view/"+str(fid))
    conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone()
    if not farm: return redirect("/farm")
    batches=conn.execute("SELECT * FROM batches WHERE farm_id=?",(fid,)).fetchall(); bo=""
    for b in batches: bo+="<option value=\""+str(b["id"])+"\">"+str(b["name"])+" ("+str(b["batch_type"])+") - "+str(b["current_stock"])+" "+str(b["unit"])+"</option>"
    if not bo: bo="<option value=''>No batch/herd/pond/crop yet - add one on Farm page first</option>"
    ftypes=conn.execute("SELECT * FROM farm_types WHERE farm_id=? ORDER BY id",(fid,)).fetchall(); fto=""
    for ft in ftypes: fto+="<option>"+str(ft["name"])+" ("+str(ft["category"])+")</option>"
    if not fto: fto="".join(["<option>"+c+"</option>" for c in ["Poultry","Piggery","Fishery","Goatry","Cattle","Sheep","Crops","Mixed Farm"]])
    units=conn.execute("SELECT * FROM units WHERE farm_id=? ORDER BY id",(fid,)).fetchall(); uo="<option>General / Whole Farm Type</option>"
    for u in units: uo+="<option>"+str(u["name"])+" ("+str(safe(u,"unit_type"))+") - "+str(safe(u,"current_qty"))+" "+str(safe(u,"unit"))+"</option>"
    last=conn.execute("SELECT * FROM daily_reports WHERE farm_id=? ORDER BY date DESC, id DESC LIMIT 1",(fid,)).fetchone(); lc=last["closing_stock"] if last else (batches[0]["current_stock"] if batches else 0); ec=last["egg_close_crates"] if last else 0; ep=last["egg_close_pieces"] if last else 0
    return STYLE+top("Daily Report - "+str(farm["name"]))+"<div class='card'><h2>DAILY FARM REPORT - ALL FARM TYPES - "+today_str()+"</h2><p class='muted'>Reporting as: <b>"+str(session.get("username"))+" ("+str(role())+")</b> → Goes to Supervisor for proof, then to MD. Select the Farm Type/Class first, Poultry is NOT default.</p><form method='post' action='/save-daily-report'><input type='hidden' name='farm_id' value='"+str(fid)+"'><label>Farm Type / Class</label><select name='farm_type_name' required>"+fto+"</select><label>Unit / Pen / Pond / Herd / Plot</label><select name='unit_name'>"+uo+"</select><label>Batch / Flock / Herd / Pond / Crop</label><select name='batch_id'>"+bo+"</select><h3>1. Stock (Birds / Pigs / Fish / Goats / Cattle / Sheep / Crop Stands)</h3><label>Opening Stock</label><input name='opening_stock' type='number' step='any' value='"+str(lc)+"' required><label>Mortality / Loss / Removed</label><input name='mortality' type='number' step='any' value='0' required><h3>2. Feeding / Input Used</h3><label>Feed / Input Name</label><input name='feed_name' placeholder='e.g. Layers feed, Pig feed, Fish feed, Fertilizer'><label>Feed Bags / Input Qty Used</label><input name='feed_bags' type='number' step='any' value='0'><h3>3. Production (Eggs / Milk / Harvest / Other)</h3><label>Opening Production - Crates/Baskets/Bags</label><input name='egg_open_crates' type='number' step='any' value='"+str(ec)+"'><label>Opening Production - Pieces</label><input name='egg_open_pieces' type='number' step='any' value='"+str(ep)+"'><label>Produced Today - Crates/Baskets/Bags</label><input name='egg_produced_crates' type='number' step='any' value='0'><label>Produced Today - Pieces</label><input name='egg_produced_pieces' type='number' step='any' value='0'><h3>4. Medication / Treatment</h3><input name='medication'><h3>5. Activities</h3><textarea name='activities' rows='3'></textarea><label>Notes</label><textarea name='notes' rows='2'></textarea>"+date_field("Report Date")+"<button>Save Daily Report (Send to Supervisor)</button></form>"+back_btn("/farm-view/"+str(fid),"Back to Farm")+"</div>"+page_end()
@app.route("/save-daily-report", methods=["POST"])
def save_daily_report():
    if not only_manager(): return redirect("/farm")
    conn=get_db(); fid=request.form.get("farm_id"); bid=request.form.get("batch_id") or None; op=_f(request.form.get("opening_stock")); mort=_f(request.form.get("mortality")); close=op-mort; eco=_f(request.form.get("egg_open_crates")); epo=_f(request.form.get("egg_open_pieces")); ecp=_f(request.form.get("egg_produced_crates")); epp=_f(request.form.get("egg_produced_pieces")); tc=(eco*30+epo)+(ecp*30+epp); cc=int(tc//30); cp=int(tc%30)
    act="[Farm Type: "+str(request.form.get("farm_type_name") or "")+" | Unit: "+str(request.form.get("unit_name") or "")+"] "+str(request.form.get("activities") or "")
    conn.execute("INSERT INTO daily_reports (farm_id,batch_id,date,opening_stock,mortality,closing_stock,feed_name,feed_bags,egg_open_crates,egg_open_pieces,egg_produced_crates,egg_produced_pieces,egg_close_crates,egg_close_pieces,medication,activities,notes,created_by,proof_status) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(fid,bid,entry_date(),op,mort,close,request.form.get("feed_name"),_f(request.form.get("feed_bags")),eco,epo,ecp,epp,cc,cp,request.form.get("medication"),act,request.form.get("notes"),session.get("username"),"Pending Supervisor"))    
    if bid: conn.execute("UPDATE batches SET current_stock=? WHERE id=?",(close,bid))
    conn.commit(); return redirect("/farm-view/"+str(fid))
@app.route("/edit-report/<int:rid>", methods=["GET","POST"])
def edit_report(rid):
    if not login_required(): return redirect("/login")
    if not only_manager(): return STYLE+top("Edit Report")+"<div class='card'><b>Only Manager can edit.</b></div>"+back_btn("/farm")
    conn=get_db(); r=conn.execute("SELECT * FROM daily_reports WHERE id=?",(rid,)).fetchone()
    if not r: return redirect("/farm")
    if request.method=="POST":
        for field,formkey in [("mortality","mortality"),("feed_bags","feed_bags"),("medication","medication"),("activities","activities"),("notes","notes")]:
            old=str(safe(r,field)); new=request.form.get(formkey,"")
            if old!=new: log_edit("daily_reports",rid,field,old,new,r["farm_id"])
        op=_f(request.form.get("opening_stock")); mort=_f(request.form.get("mortality")); close=op-mort
        conn.execute("UPDATE daily_reports SET opening_stock=?, mortality=?, closing_stock=?, feed_bags=?, medication=?, activities=?, notes=? WHERE id=?",(op,mort,close,_f(request.form.get("feed_bags")),request.form.get("medication"),request.form.get("activities"),request.form.get("notes"),rid)); conn.commit(); return redirect("/farm-view/"+str(r["farm_id"]))
    return STYLE+top("Edit Daily Report")+"<div class='card'><p class='muted'>Original by: <b>"+byline(r)+"</b> on "+str(r["date"])+"</p><form method='post'><label>Opening Stock</label><input name='opening_stock' type='number' step='any' value='"+str(r["opening_stock"])+"'><label>Mortality / Loss</label><input name='mortality' type='number' step='any' value='"+str(r["mortality"])+"'><label>Feed / Input Qty</label><input name='feed_bags' type='number' step='any' value='"+str(r["feed_bags"])+"'><label>Medication / Treatment</label><input name='medication' value='"+str(safe(r,"medication"))+"'><label>Activities</label><textarea name='activities'>"+str(safe(r,"activities"))+"</textarea><label>Notes</label><textarea name='notes'>"+str(safe(r,"notes"))+"</textarea><button>Save Changes (Edit Logged)</button></form>"+back_btn("/farm-view/"+str(r["farm_id"]))+"</div>"+page_end()
@app.route("/print-report-id/<int:rid>")
def print_report_id(rid):
    if not login_required(): return redirect("/login")
    conn=get_db(); r=conn.execute("SELECT * FROM daily_reports WHERE id=?",(rid,)).fetchone()
    if not r: return redirect("/farm")
    return STYLE+top("Daily Report")+"<div class='card'><h2>DAILY REPORT - "+str(r["date"])+"</h2><p>By: <b>"+byline(r)+"</b> | Proof: <b>"+str(safe(r,"proof_status"))+"</b></p><p>Supervisor Note: "+str(safe(r,"supervisor_note"))+"<br>MD Note: "+str(safe(r,"md_note"))+"</p><p>Opening: "+str(r["opening_stock"])+" | Mortality/Loss: "+str(r["mortality"])+" | Closing: <b>"+str(r["closing_stock"])+"</b></p><p>Feed/Input: "+str(r["feed_bags"])+" "+str(safe(r,"feed_name"))+"</p><p>Production: "+str(r["egg_produced_crates"])+" crates/baskets/bags + "+str(r["egg_produced_pieces"])+" pieces</p><p>Medication/Treatment: "+str(safe(r,"medication"))+"</p><p>Activities: "+str(safe(r,"activities"))+"</p><p>Notes: "+str(safe(r,"notes"))+"</p><div class='no-print'><button onclick='window.print()'>🖨️ Print / Save as PDF</button> "+back_btn("/farm-view/"+str(r["farm_id"]))+"</div></div>"+page_end()
def period_range(ptype, dstr):
    try:
        parts=(dstr or today_str()).split("-"); y=int(parts[0]); m=int(parts[1]); d=int(parts[2])
    except: y,m,d=2026,12,12
    y_s=str(y); m_s=str(m).zfill(2)
    if ptype=="daily": return dstr, dstr
    if ptype=="weekly":
        try:
            base=DATE(y,m,d); start_s=base-TD(days=base.weekday()); end_s=start_s+TD(days=6); return start_s.isoformat(), end_s.isoformat()
        except: return dstr, dstr
    if ptype=="monthly":
        if m==12: nxt_y, nxt_m = y+1, 1
        else: nxt_y, nxt_m = y, m+1
        last_day=(DATE(nxt_y,nxt_m,1)-TD(days=1)).day
        return f"{y_s}-{m_s}-01", f"{y_s}-{m_s}-{str(last_day).zfill(2)}"
    if ptype=="quarterly":
        q=(m-1)//3; sm=q*3+1; em=sm+2; em_s=str(em).zfill(2)
        if em==12: last_day=31
        else:
            nxt_m=em+1; last_day=(DATE(y,nxt_m,1)-TD(days=1)).day
        return f"{y_s}-{str(sm).zfill(2)}-01", f"{y_s}-{em_s}-{str(last_day).zfill(2)}"
    return f"{y_s}-01-01", f"{y_s}-12-31"
@app.route("/reports/<int:fid>", methods=["GET","POST"])
def reports_page(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone()
    if not farm: return redirect("/farm")
    ptype=request.args.get("period","weekly"); dstr=request.args.get("date",today_str()); start_s,end_s=period_range(ptype,dstr)
    rows=conn.execute("SELECT * FROM daily_reports WHERE farm_id=? AND date>=? AND date<=? ORDER BY date ASC",(fid,start_s,end_s)).fetchall()
    if request.method=="POST" and request.form.get("save_report") and only_manager():
        tot_m=sum(_f(safe(r,"mortality")) for r in rows); tot_f=sum(_f(safe(r,"feed_bags")) for r in rows); tot_e=sum(_f(safe(r,"egg_produced_crates"))*30+_f(safe(r,"egg_produced_pieces")) for r in rows)
        content=f"Period: {ptype} {start_s} to {end_s} | Reports: {len(rows)} | Mortality/Loss: {tot_m} | Feed/Input Qty: {tot_f} | Production (pieces): {tot_e}"
        conn.execute("INSERT INTO period_reports (farm_id,period_type,title,content,status,created_by,date,start_date,end_date) VALUES (?,?,?,?,?,?,?,?,?)",(fid,ptype,f"{ptype.title()} Report {start_s} to {end_s}",content,"Pending Supervisor",session.get("username"),today_str(),start_s,end_s)); conn.commit(); return redirect(f"/reports/{fid}?period={ptype}&date={dstr}&saved=1")
    tot_m=sum(_f(safe(r,"mortality")) for r in rows); tot_f=sum(_f(safe(r,"feed_bags")) for r in rows); tot_c=sum(_f(safe(r,"egg_produced_crates")) for r in rows); tot_p=sum(_f(safe(r,"egg_produced_pieces")) for r in rows); saved=conn.execute("SELECT * FROM period_reports WHERE farm_id=? ORDER BY id DESC LIMIT 5",(fid,)).fetchall()
    tr=""
    for r in rows: tr+=f"<tr><td>{r['date']}</td><td>{r['opening_stock']} - {r['mortality']} = <b>{r['closing_stock']}</b></td><td>{r['feed_bags']}</td><td>{r['egg_produced_crates']} + {r['egg_produced_pieces']} pcs</td><td>{byline(r)}<br><span class='muted'>{safe(r,'proof_status')}</span></td></tr>"
    if not tr: tr="<tr><td colspan='5'>No reports in this period.</td></tr>"
    sv=""
    for s in saved: sv+=f"<p>{s['title']} - Status: <b>{safe(s,'status')}</b> - By {safe(s,'created_by')} - <a href='/print-period/{s['id']}' target='_blank'><button>View / Print</button></a></p>"
    sel="".join([f"<option value='{p}' {'selected' if p==ptype else ''}>{p.title()}</option>" for p in ["daily","weekly","monthly","quarterly","yearly"]])
    save_form="<form method='post'><input type='hidden' name='save_report' value='1'><button>💾 Save This Period Report (Send to Supervisor)</button></form>" if only_manager() else "<p class='muted'>View only. Only Manager saves period reports.</p>"
    return STYLE+top("Reports - "+str(farm["name"]))+chain_html()+"<div class='card'><h2>📅 Reports by Period</h2><div class='no-print'><form method='get'><label>Period Type</label><select name='period'>"+sel+"</select><label>Pick Any Date in Period (Calendar 📅)</label><input type='date' name='date' value='"+dstr+"' required><button>View Report</button></form></div><p><b>"+ptype.title()+" Report:</b> "+str(start_s)+" to "+str(end_s)+" | Reports: "+str(len(rows))+"</p><div class='grid'><div class='stat'>Total Mortality/Loss<br><b>"+str(tot_m)+"</b></div><div class='stat'>Feed/Input Qty<br><b>"+str(tot_f)+"</b></div><div class='stat'>Production<br><b>"+str(tot_c)+" + "+str(tot_p)+" pcs</b></div></div><table><tr><th>Date</th><th>Stock</th><th>Feed/Input</th><th>Production</th><th>By / Proof</th></tr>"+tr+"</table><div class='no-print'><br>"+save_form+" <button onclick='window.print()'>🖨️ Print / Save as PDF</button> "+back_btn("/farm-view/"+str(fid))+"</div></div><div class='card'><h3>Saved Period Reports</h3>"+(sv or "<p class='muted'>No saved period reports yet.</p>")+"</div>"+page_end()
@app.route("/print-period/<int:pid>")
def print_period(pid):
    if not login_required(): return redirect("/login")
    conn=get_db(); s=conn.execute("SELECT * FROM period_reports WHERE id=?",(pid,)).fetchone()
    if not s: return redirect("/farm")
    return STYLE+top("Period Report")+"<div class='card'><h2>"+str(s["title"])+"</h2><p>"+str(safe(s,"content"))+"</p><p>Status: <b>"+str(safe(s,"status"))+"</b><br>By: <b>"+str(safe(s,"created_by"))+"</b> | Date: "+str(s["date"])+"<br>Supervisor Note: "+str(safe(s,"supervisor_note"))+"<br>MD Note: "+str(safe(s,"md_note"))+"</p><div class='no-print'><button onclick='window.print()'>🖨️ Print / Save as PDF</button> "+back_btn("/farm")+"</div></div>"+page_end()
@app.route("/edit-history/<int:fid>")
def edit_history_page(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); rows=conn.execute("SELECT * FROM edit_history WHERE farm_id=? ORDER BY id DESC LIMIT 100",(fid,)).fetchall(); tr=""
    for r in rows: tr+=f"<tr><td>{r['edited_at']}</td><td>{r['table_name']} #{r['record_id']}</td><td>{r['field_name']}</td><td>{r['old_value']} → <b>{r['new_value']}</b></td><td>{r['edited_by']}</td></tr>"
    if not tr: tr="<tr><td colspan='5'>No edits yet.</td></tr>"
    return STYLE+top("Edit History")+"<div class='card'><h2>📝 Edit History - All Edited Entries Kept</h2><table><tr><th>Date</th><th>Record</th><th>Field</th><th>Old → New</th><th>Edited By</th></tr>"+tr+"</table><br>"+back_btn("/farm-view/"+str(fid))+"</div>"+page_end()
@app.route("/stores/<int:fid>", methods=["GET","POST"])
def stores(fid):
    if not login_required(): return redirect("/login")
    conn=get_db()
    allrows=conn.execute("SELECT * FROM stock_moves WHERE farm_id=? ORDER BY id",(fid,)).fetchall()
    items={}
    for r in allrows:
        k=str(r["item"]).strip().lower()+"|"+str(r["unit"]).strip().lower()
        if k not in items: items[k]={"name":str(r["item"]).strip(),"unit":str(r["unit"]).strip(),"in":0,"out":0}
        if r["move_type"] in ("Purchase In","Harvest In"): items[k]["in"]+=float(r["qty"] or 0)
        else: items[k]["out"]+=float(r["qty"] or 0)
    summ="".join(["<tr><td>"+v["name"]+"</td><td>"+str(v["in"])+" "+v["unit"]+"</td><td>"+str(v["out"])+" "+v["unit"]+"</td><td><b>"+str(v["in"]-v["out"])+" "+v["unit"]+"</b></td></tr>" for v in items.values()])
    rows=list(reversed(allrows[-30:]))
    tr="".join(["<tr><td>"+str(r["date"])+"</td><td>"+str(r["item"])+"</td><td>"+str(r["move_type"])+"</td><td>"+str(r["qty"])+" "+str(r["unit"])+"</td><td>"+str(safe(r,"note"))+"</td><td>"+str(safe(r,"created_by"))+"</td></tr>" for r in rows])
    btns="<a href='/purchases/"+str(fid)+"'><button>Purchases In</button></a> <a href='/harvests/"+str(fid)+"'><button>🌾 Harvest In</button></a> <a href='/stock/"+str(fid)+"'><button>Daily Use Out</button></a> <a href='/sales/"+str(fid)+"'><button>Sales Out</button></a>" if only_manager() else "<p class='muted'>View only. Only Manager inputs stock movements.</p>"
    return STYLE+top("Stores")+"<div class='card'><h2>🏪 Stores — What Is Physically In Store</h2><p class='muted'>View only. No manual entry here, to prevent double-counting. Purchases and Harvests bring stock in; Daily Use and Sales take stock out.</p>"+btns+"<h3>Store Balance At A Glance</h3><table><tr><th>Item</th><th>Total In</th><th>Total Out</th><th>In Store Now</th></tr>"+(summ or "<tr><td colspan='4'>Nothing in store yet.</td></tr>")+"</table><h3>Recent Store Movements</h3><table><tr><th>Date</th><th>Item</th><th>Movement</th><th>Qty</th><th>Note</th><th>By</th></tr>"+(tr or "<tr><td colspan='6'>No movements yet.</td></tr>")+"</table><br>"+back_btn("/farm-view/"+str(fid))+"</div>"+page_end()
@app.route("/requests/<int:fid>", methods=["GET","POST"])
def reqs(fid):
    if not login_required(): return redirect("/login")
    conn=get_db()
    if request.method=="POST":
        if not only_manager(): return STYLE+top("Requests")+"<div class='card'><b>Only Manager creates requests.</b><p>MD/CEO and Supervisor view, scrutinise and approve/reject only.</p></div>"+back_btn("/dashboard")
        conn.execute("INSERT INTO requests (farm_id,req_type,title,amount,details,notes,status,created_by,created_role,date) VALUES (?,?,?,?,?,?,?,?,?,?)",(fid,request.form.get("req_type"),request.form.get("title"),_f(request.form.get("amount")),request.form.get("details"),"", "Pending Supervisor",session.get("username"),role(),entry_date())); conn.commit(); return redirect("/requests/"+str(fid))
    rows=conn.execute("SELECT * FROM requests WHERE farm_id=? ORDER BY id DESC",(fid,)).fetchall(); tr=""; pending_html=""
    for r in rows:
        st=str(r["status"] or ""); unsettled=st.startswith("Pending") or st.startswith("Rejected") or st.startswith("Returned")
        style=" style='background:#fef2f2;border:2px solid #dc2626'" if unsettled else ""
        badge="🚨 PENDING - NOT SETTLED<br>" if unsettled else "✅ SETTLED<br>"
        tr+=f"<tr{style}><td>{r['date']}</td><td>{r['req_type']} - {r['title']}</td><td>{r['amount']}</td><td>{badge}<b>{st}</b></td><td>By {safe(r,'created_by')}<br><span class='muted'>Sup: {safe(r,'supervisor_note')} | MD: {safe(r,'md_note')}</span></td></tr>"
        if unsettled and only_manager() and (st.startswith("Pending Manager") or st.startswith("Rejected by Supervisor")):
            pending_html+="<div class='card' style='border:3px solid #dc2626;background:#fef2f2'><h3>🚨 PENDING ACTION REQUIRED — REJECTED REQUEST, NOT RETIRED</h3><p><b>"+str(r["title"])+"</b> — "+st+"<br>Supervisor Note: "+str(safe(r,"supervisor_note"))+"<br>MD Note: "+str(safe(r,"md_note"))+"</p><form method='post' action='/resubmit-request/"+str(r["id"])+"'><label>Corrected Title</label><input name='title' value=\""+str(r["title"] or "")+"\" required><label>Corrected Amount (₦)</label><input name='amount' type='number' step='any' value=\""+str(r["amount"] or 0)+"\"><label>Corrected Details</label><textarea name='details'>"+str(safe(r,"details"))+"</textarea><label>Budget Date</label><input name='date' type='date' value='"+str(r["date"] or today_str())+"'><button class='red'>🚨 Fix & Resubmit to Supervisor</button></form></div>"
        elif unsettled:
            pending_html+="<div class='card' style='border:3px solid #dc2626;background:#fef2f2'><h3>🚨 PENDING — NOT SETTLED, NOT RETIRED</h3><p><b>"+str(r["title"])+"</b> — "+st+"</p></div>"
    if only_manager():
        form_html="<form method='post'><label>Type</label><select name='req_type'><option>Stock</option><option>Feed</option><option>Drugs</option><option>Equipment</option><option>Vaccines</option><option>Labour</option><option>Cash</option><option>Other</option></select><label>Title</label><input name='title' required><label>Amount (₦)</label><input name='amount' type='number' step='any'><label>Details</label><textarea name='details'></textarea>"+date_field("Budget Date")+"<button>Submit Request (To Supervisor)</button></form>"
    else:
        form_html="<div class='card'><b>View only.</b><p>Only Manager creates requests. Act on pending requests from your dashboard.</p><a href='/dashboard'><button class='purple'>Go to My Dashboard</button></a></div>"
    return STYLE+top("Requests & Reports")+chain_html()+pending_html+"<div class='card'><h2>Requests — Chain: Manager → Supervisor → MD</h2><p class='muted'>Rejected requests stay PENDING and highlighted until finally Approved by MD, only then settled/retired.</p>"+form_html+"<table><tr><th>Date</th><th>Request</th><th>Amount</th><th>Status</th><th>By / Notes</th></tr>"+(tr or "<tr><td colspan='5'>No requests.</td></tr>")+"</table><br>"+back_btn("/farm-view/"+str(fid))+"</div>"+page_end()
@app.route("/resubmit-request/<int:rid>", methods=["POST"])
def resubmit_request(rid):
    if not only_manager(): return redirect("/dashboard")
    conn=get_db(); q=conn.execute("SELECT * FROM requests WHERE id=?",(rid,)).fetchone()
    if not q: return redirect("/farm")
    conn.execute("UPDATE requests SET title=?, amount=?, details=?, status=?, date=? WHERE id=?",(request.form.get("title"),_f(request.form.get("amount")),request.form.get("details"),"Pending Supervisor",entry_date(),rid)); conn.commit(); return redirect("/requests/"+str(q["farm_id"]))
# ============ V2: FARM TYPES, UNITS, PURCHASES, STOCK, SALES, EXPENSES, FINANCE ============
FARM_TYPE_CATEGORIES = ["Poultry","Piggery","Fishery","Goatry","Cattle","Sheep","Crops","Mixed Farm"]
UNIT_SUGGESTIONS = ["Layers Batch","Broilers Batch","Noilers Batch","Pen","Farrowing Pen","Catfish Pond","Tilapia Pond","Goat Herd","Cattle Herd","Sheep Flock","Tomatoes","Cucumber","Paw Paw","Plantain","Banana","Palm Trees","Rice","Soyabean","Maize","Cassava","Yam","Pepper","Okra","Other Crop"]
def finance_totals(fid=None, ftid=None, uid=None, start_s=None, end_s=None):
    conn=get_db()
    def q(table, col):
        sql="SELECT COALESCE(SUM("+col+"),0) as t FROM "+table+" WHERE 1=1"
        params=[]
        if fid: sql+=" AND farm_id=?"; params.append(fid)
        if ftid: sql+=" AND farm_type_id=?"; params.append(ftid)
        if uid: sql+=" AND unit_id=?"; params.append(uid)
        if start_s: sql+=" AND date>=?"; params.append(start_s)
        if end_s: sql+=" AND date<=?"; params.append(end_s)
        try:
            r=conn.execute(sql, tuple(params)).fetchone()
            return float(r["t"] or 0) if r else 0.0
        except: return 0.0
    sales=q("sales","total"); purch=q("purchases","total"); exp=q("expenses","amount")
    return {"sales":sales,"purchases":purch,"expenses":exp,"profit":sales-purch-exp}
@app.route("/farm-types/<int:fid>")
def farm_types_list(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone()
    if not farm: return redirect("/farm")
    types=conn.execute("SELECT * FROM farm_types WHERE farm_id=? ORDER BY id DESC",(fid,)).fetchall()
    h="<div class='card'><h2>Tconnectprops - Farm Types</h2><p class='muted'>Main Farm: <b>"+str(farm["name"])+"</b></p>"
    if only_manager():
        h+="<form method='post' action='/create-farm-type'><input type='hidden' name='farm_id' value='"+str(fid)+"'><label>Farm Type Name (e.g. Poultry, Piggery, Fishery, Crops - Tomatoes)</label><input name='name' placeholder='e.g. Poultry, Piggery, Fishery, Crops - Tomatoes' required><label>Category</label><select name='category'>"+"".join(["<option>"+c+"</option>" for c in FARM_TYPE_CATEGORIES])+"</select><label>Description</label><input name='description'><button>Add Farm Type</button></form>"
    else:
        h+="<p class='muted'>View only. Only Manager adds Farm Types.</p>"
    h+="</div>"
    h+="<div class='card'><h3>All Farm Types</h3>"
    for t in types:
        ft=finance_totals(fid, t["id"])
        h+="<div style='border:1px solid #e2e8f0;padding:12px;border-radius:10px;margin:8px 0'><b>"+str(t["name"])+"</b> - "+str(t["category"])+"<br><span class='muted'>Sales N"+str(round(ft['sales']))+" | Purchases N"+str(round(ft['purchases']))+" | Expenses N"+str(round(ft['expenses']))+" | <b>Profit N"+str(round(ft['profit']))+"</b></span><br><a href='/farm-type-view/"+str(t["id"])+"'><button>Open Farm Type</button></a> <a href='/finance/"+str(fid)+"?farm_type_id="+str(t["id"])+"'><button class='grey'>Finance</button></a></div>"
    if not types: h+="<p class='muted'>No Farm Type yet. Add Poultry, Piggery, Fishery, Goatry, Crops etc.</p>"
    h+="</div>"
    return STYLE+top("Farm Types - "+str(farm["name"]))+h+back_btn("/farm-view/"+str(fid))+page_end()
@app.route("/create-farm-type", methods=["POST"])
def create_farm_type():
    if not login_required(): return redirect("/login")
    if not only_manager(): return redirect("/farm")
    conn=get_db(); fid=request.form.get("farm_id")
    conn.execute("INSERT INTO farm_types (farm_id,name,category,description) VALUES (?,?,?,?)",(fid,request.form.get("name"),request.form.get("category"),request.form.get("description","")))
    conn.commit(); return redirect("/farm-types/"+str(fid))
@app.route("/farm-type-view/<int:ftid>")
def farm_type_view(ftid):
    if not login_required(): return redirect("/login")
    conn=get_db(); ft=conn.execute("SELECT * FROM farm_types WHERE id=?",(ftid,)).fetchone()
    if not ft: return redirect("/farm")
    fid=ft["farm_id"]; units=conn.execute("SELECT * FROM units WHERE farm_type_id=? ORDER BY id DESC",(ftid,)).fetchall()
    ftot=finance_totals(fid, ftid)
    input_btns="<br><a href='/purchases/"+str(fid)+"?farm_type_id="+str(ftid)+"'><button>Purchases</button></a> <a href='/stock/"+str(fid)+"?farm_type_id="+str(ftid)+"'><button>Stock</button></a> <a href='/sales/"+str(fid)+"?farm_type_id="+str(ftid)+"'><button>Sales</button></a> <a href='/expenses/"+str(fid)+"?farm_type_id="+str(ftid)+"'><button>Expenses</button></a> <a href='/finance/"+str(fid)+"?farm_type_id="+str(ftid)+"'><button class='purple'>Finance At A Glance</button></a>" if only_manager() else "<br><p class='muted'>View only. Only Manager inputs Purchases, Stock, Sales and Expenses.</p><a href='/finance/"+str(fid)+"?farm_type_id="+str(ftid)+"'><button class='purple'>Finance At A Glance</button></a>"
    h="<div class='card'><h2>"+str(ft["name"])+" - "+str(ft["category"])+"</h2><p class='muted'>"+str(safe(ft,"description"))+"</p><div class='grid'><div class='stat'>Sales<br><b>N"+str(round(ftot['sales']))+"</b></div><div class='stat'>Purchases<br><b>N"+str(round(ftot['purchases']))+"</b></div><div class='stat'>Profit<br><b>N"+str(round(ftot['profit']))+"</b></div></div>"+input_btns+"</div>"
    if only_manager():
        h+="<div class='card'><h3>Add Unit / Batch / Pond / Plot - Inside This Farm Type</h3><p class='muted'>Examples: Poultry - Layers Batch 1, Broilers Batch 1 | Piggery - Pen 1 | Fishery - Catfish Pond 1 | Crops - Tomatoes Plot A, Plantain Plot, Palm Trees Plot, Paw Paw Plot, Rice Field</p><form method='post' action='/create-unit'><input type='hidden' name='farm_id' value='"+str(fid)+"'><input type='hidden' name='farm_type_id' value='"+str(ftid)+"'><label>Unit Name</label><input name='name' placeholder='e.g. Layers Batch 1, Broilers Batch 1, Pen 1, Catfish Pond 1, Tomatoes Plot A' required><label>Unit Type</label><select name='unit_type'>"+"".join(["<option>"+u+"</option>" for u in UNIT_SUGGESTIONS])+"</select><label>Opening Quantity</label><input name='opening_qty' type='number' step='any' value='0'><label>Unit</label><select name='unit'><option>Birds</option><option>Pigs</option><option>Goats</option><option>Fish</option><option>Heads</option><option>Plots</option><option>Heaps</option><option>KG</option><option>Crates</option><option>Bags</option><option>Baskets</option><option>Measures</option><option>Mudus</option><option>Trees</option><option>Stands</option><option>Bunches</option><option>Tubers</option><option>Pieces</option><option>Litres</option></select><label>Notes</label><input name='notes'>"+date_field("Start Date")+"<button>Add Unit</button></form></div>"    
    h+="<div class='card'><h3>Units in "+str(ft["name"])+"</h3>"
    for u in units:
        ut=finance_totals(fid, ftid, u["id"])
        h+="<div style='border:1px solid #e2e8f0;padding:12px;border-radius:10px;margin:8px 0'><b>"+str(u["name"])+"</b> - "+str(safe(u,"unit_type"))+"<br><b>"+str(u["current_qty"])+" "+str(u["unit"])+"</b><br><span class='muted'>Sales N"+str(round(ut['sales']))+" | Purchases N"+str(round(ut['purchases']))+" | Expenses N"+str(round(ut['expenses']))+" | Profit N"+str(round(ut['profit']))+"</span><br><a href='/unit-view/"+str(u["id"])+"'><button>Open Unit</button></a></div>"
    if not units: h+="<p class='muted'>No unit yet. Add a Batch / Pen / Pond / Plot.</p>"
    h+="</div>"
    return STYLE+top(str(ft["name"]))+h+back_btn("/farm-types/"+str(fid))+page_end()
@app.route("/create-unit", methods=["POST"])
def create_unit():
    if not login_required(): return redirect("/login")
    if not only_manager(): return redirect("/farm")
    conn=get_db(); fid=request.form.get("farm_id"); ftid=request.form.get("farm_type_id"); op=_f(request.form.get("opening_qty"))
    conn.execute("INSERT INTO units (farm_id,farm_type_id,name,unit_type,opening_qty,current_qty,unit,start_date,notes) VALUES (?,?,?,?,?,?,?,?,?)",(fid,ftid,request.form.get("name"),request.form.get("unit_type"),op,op,request.form.get("unit"),entry_date(),request.form.get("notes","")))    
    conn.commit(); return redirect("/farm-type-view/"+str(ftid))
@app.route("/unit-view/<int:uid>")
def unit_view(uid):
    if not login_required(): return redirect("/login")
    conn=get_db(); u=conn.execute("SELECT * FROM units WHERE id=?",(uid,)).fetchone()
    if not u: return redirect("/farm")
    ft=conn.execute("SELECT * FROM farm_types WHERE id=?",(u["farm_type_id"],)).fetchone()
    fid=u["farm_id"]; ftid=u["farm_type_id"]; tot=finance_totals(fid, ftid, uid)
    input_btns="<br><a href='/purchases/"+str(fid)+"?farm_type_id="+str(ftid)+"&unit_id="+str(uid)+"'><button>Purchases</button></a> <a href='/stock/"+str(fid)+"?farm_type_id="+str(ftid)+"&unit_id="+str(uid)+"'><button>Stock / Daily Use</button></a> <a href='/sales/"+str(fid)+"?farm_type_id="+str(ftid)+"&unit_id="+str(uid)+"'><button>Sales</button></a> <a href='/expenses/"+str(fid)+"?farm_type_id="+str(ftid)+"&unit_id="+str(uid)+"'><button>Expenses</button></a> <a href='/finance/"+str(fid)+"?farm_type_id="+str(ftid)+"&unit_id="+str(uid)+"'><button class='purple'>Finance</button></a>" if only_manager() else "<br><p class='muted'>View only. Only Manager inputs Purchases, Stock, Sales and Expenses.</p><a href='/finance/"+str(fid)+"?farm_type_id="+str(ftid)+"&unit_id="+str(uid)+"'><button class='purple'>Finance</button></a>"
    h="<div class='card'><h2>"+str(u["name"])+" - "+str(u["unit_type"])+"</h2><p class='muted'>Farm Type: "+str(ft["name"] if ft else "")+" | Current Stock: <b>"+str(u["current_qty"])+" "+str(u["unit"])+"</b></p><div class='grid'><div class='stat'>Sales<br><b>N"+str(round(tot['sales']))+"</b></div><div class='stat'>Purchases<br><b>N"+str(round(tot['purchases']))+"</b></div><div class='stat'>Profit<br><b>N"+str(round(tot['profit']))+"</b></div></div>"+input_btns+"</div>"
    return STYLE+top(str(u["name"]))+h+back_btn("/farm-type-view/"+str(ftid))+page_end()
@app.route("/general-stock")
def general_stock():
    if not login_required(): return redirect("/login")
    conn=get_db()
    rows=conn.execute("SELECT * FROM stock_moves ORDER BY id").fetchall()
    farms={str(r["id"]):str(r["name"]) for r in conn.execute("SELECT * FROM farms").fetchall()}
    fts={str(r["id"]):str(r["name"]) for r in conn.execute("SELECT * FROM farm_types").fetchall()}
    units={str(r["id"]):str(r["name"]) for r in conn.execute("SELECT * FROM units").fetchall()}
    levels={"Company Total":{},"Per Farm":{},"Per Farm Type":{},"Per Unit":{}}
    for r in rows:
        qty=float(r["qty"] or 0)
        if r["move_type"] not in ("Purchase In","Harvest In"): qty=-qty
        item=str(r["item"]).strip()+" ("+str(r["unit"]).strip()+")"
        keys={"Company Total":"All Farms","Per Farm":farms.get(str(r["farm_id"]),"Farm "+str(r["farm_id"])),"Per Farm Type":fts.get(str(r["farm_type_id"]),"Unassigned"),"Per Unit":units.get(str(r["unit_id"]),"Unassigned")}
        for lvl,grp in keys.items():
            k=grp+"|"+item
            levels[lvl][k]=levels[lvl].get(k,0)+qty
    html=""
    for lvl,vals in levels.items():
        tr="".join(["<tr><td>"+k.split("|")[0]+"</td><td>"+k.split("|")[1]+"</td><td><b>"+str(v)+"</b></td></tr>" for k,v in sorted(vals.items())])
        html+="<h3>"+lvl+"</h3><table><tr><th>Group</th><th>Item (Unit)</th><th>Balance</th></tr>"+(tr or "<tr><td colspan='3'>No stock yet.</td></tr>")+"</table>"
    return STYLE+top("General Stock Report")+"<div class='card'><h2>📦 General Stock Report — Aggregate</h2><p class='muted'>One ledger: Purchases + Harvests - Daily Use - Sales. Unassigned = recorded without Farm Type/Unit.</p>"+html+"<br>"+back_btn("/farm","Back to Farms")+"</div>"+page_end()
@app.route("/harvests/<int:fid>", methods=["GET","POST"])
def harvests_page(fid):
    if not login_required(): return redirect("/login")
    conn=get_db()
    if request.method=="POST":
        if not only_manager(): return redirect("/farm-view/"+str(fid))
        uid=request.form.get("unit_id") or None
        ftid=None
        if uid:
            u=conn.execute("SELECT * FROM units WHERE id=?",(uid,)).fetchone()
            ftid=u["farm_type_id"] if u else None
        conn.execute("INSERT INTO harvests (farm_id,farm_type_id,unit_id,date,product,qty,unit,note,created_by) VALUES (?,?,?,?,?,?,?,?,?)",(fid,ftid,uid,entry_date(),request.form.get("product"),_f(request.form.get("qty")),request.form.get("unit"),request.form.get("note"),session.get("username"))); conn.execute("INSERT INTO stock_moves (farm_id,farm_type_id,unit_id,date,item,move_type,qty,unit,note,created_by) VALUES (?,?,?,?,?,?,?,?,?,?)",(fid,ftid,uid,entry_date(),request.form.get("product"),"Harvest In",_f(request.form.get("qty")),request.form.get("unit"),"Harvest - "+str(request.form.get("note") or ""),session.get("username"))); conn.commit(); return redirect("/harvests/"+str(fid))
    units=conn.execute("SELECT * FROM units WHERE farm_id=? ORDER BY id DESC",(fid,)).fetchall()
    uo="".join(["<option value='"+str(u["id"])+"'>"+str(u["name"])+" ("+str(u["current_qty"])+" "+str(u["unit"])+")</option>" for u in units])
    rows=conn.execute("SELECT * FROM harvests WHERE farm_id=? ORDER BY id DESC",(fid,)).fetchall()
    tr="".join(["<tr><td>"+str(r["date"])+"</td><td>"+str(r["product"])+"</td><td>"+str(r["qty"])+" "+str(r["unit"])+"</td><td>"+str(safe(r,"note"))+"</td><td>"+str(safe(r,"created_by"))+"</td></tr>" for r in rows])
    totals=conn.execute("SELECT product,unit,SUM(qty) AS total FROM harvests WHERE farm_id=? GROUP BY product,unit",(fid,)).fetchall()
    tt="".join(["<div class='stat'>"+str(t["product"])+"<br><b>"+str(t["total"])+" "+str(t["unit"])+"</b></div>" for t in totals])
    form="<form method='post'><label>Production Unit (e.g. Layers Batch 1, Pawpaw Plot A)</label><select name='unit_id'>"+uo+"</select><label>Harvest Product</label><select name='product'><option>Eggs</option><option>Paw Paw</option><option>Palm Bunches</option><option>Plantain</option><option>Banana</option><option>Other</option></select><label>Quantity Harvested</label><input name='qty' type='number' step='any' required><label>Unit</label><select name='unit'><option>Crates</option><option>Pieces</option><option>Bunches</option><option>Kg</option><option>Bags</option></select><label>Note</label><input name='note'>"+date_field("Harvest Date")+"<button>Record Harvest</button></form>" if only_manager() else "<p class='muted'>View only. Only Manager records harvests.</p>"
    return STYLE+top("Harvests")+"<div class='card'><h2>🌾 Harvest Stock — Separate From Birds/Trees</h2><p class='muted'>Eggs in Crates/Pieces, Pawpaw in Pieces, Palm/Plantain/Banana in Bunches.</p><div class='grid'>"+tt+"</div>"+form+"<table><tr><th>Date</th><th>Product</th><th>Qty</th><th>Note</th><th>By</th></tr>"+(tr or "<tr><td colspan='5'>No harvest yet.</td></tr>")+"</table><br>"+back_btn("/farm-view/"+str(fid))+"</div>"+page_end()
@app.route("/purchases/<int:fid>", methods=["GET","POST"])
def purchases_page(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); ftid=request.args.get("farm_type_id") or request.form.get("farm_type_id"); uid=request.args.get("unit_id") or request.form.get("unit_id")
    if uid:
        ur=conn.execute("SELECT * FROM units WHERE id=?",(uid,)).fetchone()
        if ur: ftid=str(ur["farm_type_id"])
    if request.method=="POST":
        if not only_manager(): return redirect("/farm-view/"+str(fid))
        qty=_f(request.form.get("qty")); price=_f(request.form.get("price_per_unit")); total=qty*price
        if uid:
            ur=conn.execute("SELECT * FROM units WHERE id=?",(uid,)).fetchone()
            if ur: ftid=str(ur["farm_type_id"])
        conn.execute("INSERT INTO purchases (farm_id,farm_type_id,unit_id,date,item,category,qty,unit,price_per_unit,total,supplier,created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(fid,ftid or None,uid or None,request.form.get("date") or today_str(),request.form.get("item"),request.form.get("category"),qty,request.form.get("unit"),price,total,request.form.get("supplier"),session.get("username")))
        conn.execute("INSERT INTO stock_moves (farm_id,farm_type_id,unit_id,date,item,move_type,qty,unit,note,created_by) VALUES (?,?,?,?,?,?,?,?,?,?)",(fid,ftid or None,uid or None,entry_date(),request.form.get("item"),"Purchase In",qty,request.form.get("unit"),"Purchase - "+str(request.form.get("supplier","")),session.get("username")))
        conn.commit(); return redirect("/purchases/"+str(fid)+"?farm_type_id="+(ftid or "")+"&unit_id="+(uid or ""))
    rows=conn.execute("SELECT * FROM purchases WHERE farm_id=? ORDER BY id DESC LIMIT 50",(fid,)).fetchall()
    tr=""
    for r in rows: tr+="<tr><td>"+str(r["date"])+"</td><td>"+str(r["item"])+"</td><td>"+str(r["category"])+"</td><td>"+str(r["qty"])+" "+str(r["unit"])+"</td><td>N"+str(round(float(r["price_per_unit"] or 0)))+"</td><td><b>N"+str(round(float(r["total"] or 0)))+"</b></td><td>"+str(safe(r,"supplier"))+"</td><td>"+(edit_btn("/edit-purchase/"+str(r["id"]),"Edit") if only_manager() else "<span class='muted'>View only</span>")+"</td></tr>"
    if not tr: tr="<tr><td colspan='8'>No purchases yet.</td></tr>"
    uopts="<option value=''>-- General / Unassigned --</option>"
    for u in conn.execute("SELECT * FROM units WHERE farm_id=? ORDER BY name",(fid,)).fetchall():
        uopts+="<option value='"+str(u["id"])+"'"+(" selected" if str(u["id"])==str(uid) else "")+">"+str(u["name"])+"</option>"
    form="<form method='post'><label>For Unit (Batch/Plot)</label><select name='unit_id'>"+uopts+"</select><label>Item</label><input name='item' placeholder='e.g. Feed, Fertilizer' required><label>Category</label><input name='category' placeholder='e.g. Feed, Drugs, Equipment'><div class='grid'><div><label>Qty</label><input name='qty' type='number' step='any' required></div><div><label>Unit</label><input name='unit' placeholder='bags, kg, litres' required></div><div><label>Unit Cost ₦</label><input name='price_per_unit' type='number' step='any' value='0'></div></div><label>Supplier</label><input name='supplier'><label>Date</label><input name='date' type='date' value='"+today_str()+"'><label>Note</label><input name='note'><button>Save Purchase</button></form>" if only_manager() else "<p class='muted'>View only. Only Manager inputs purchases.</p>"
    return STYLE+top("Purchases")+"<div class='card'><h2>🛒 Purchases</h2><p class='muted'>Record what you buy. This adds to Stock / Stores and records expense.</p>"+form+"</div><div class='card'><h3>Purchase History</h3><div class='table-wrap'><table><tr><th>Date</th><th>Item</th><th>Category</th><th>Qty</th><th>Unit Cost</th><th>Total</th><th>Supplier</th><th>Action</th></tr>"+tr+"</table></div><br>"+back_btn("/farm-view/"+str(fid),"Back to Farm")+"</div>"+page_end()
@app.route("/edit-purchase/<int:pid>", methods=["GET","POST"])
def edit_purchase(pid):
    if not login_required(): return redirect("/login")
    if not only_manager(): return redirect("/farm")
    conn=get_db(); p=conn.execute("SELECT * FROM purchases WHERE id=?",(pid,)).fetchone()
    if not p: return redirect("/farm")
    if request.method=="POST":
        qty=_f(request.form.get("qty")); price=_f(request.form.get("price_per_unit")); total=qty*price
        new={"date":request.form.get("date"),"item":request.form.get("item"),"category":request.form.get("category"),"qty":qty,"unit":request.form.get("unit"),"price_per_unit":price,"total":total,"supplier":request.form.get("supplier")}
        for field in new:
            if str(safe(p,field))!=str(new[field]): log_edit("purchases",pid,field,safe(p,field),new[field],p["farm_id"])
        conn.execute("UPDATE purchases SET date=?,item=?,category=?,qty=?,unit=?,price_per_unit=?,total=?,supplier=? WHERE id=?",(new["date"],new["item"],new["category"],qty,new["unit"],price,total,new["supplier"],pid)); conn.commit(); return redirect("/purchases/"+str(p["farm_id"]))
    return STYLE+top("Edit Purchase")+"<div class='card'><form method='post'><label>Date</label><input name='date' type='date' value=\""+str(p["date"] or "")+"\"><label>Item</label><input name='item' value=\""+str(p["item"] or "")+"\" required><label>Category</label><input name='category' value=\""+str(p["category"] or "")+"\"><div class='grid'><div><label>Qty</label><input name='qty' type='number' step='any' value=\""+str(p["qty"] or 0)+"\"></div><div><label>Unit</label><input name='unit' value=\""+str(p["unit"] or "")+"\"></div><div><label>Unit Cost ₦</label><input name='price_per_unit' type='number' step='any' value=\""+str(p["price_per_unit"] or 0)+"\"></div></div><label>Supplier</label><input name='supplier' value=\""+str(safe(p,"supplier"))+"\"><button>Save Changes (Edit Logged)</button></form>"+back_btn("/purchases/"+str(p["farm_id"]),"Back to Purchases")+"</div>"+page_end()
@app.route("/stock/<int:fid>", methods=["GET","POST"])
def stock_page(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); ftid=request.args.get("farm_type_id") or request.form.get("farm_type_id"); uid=request.args.get("unit_id") or request.form.get("unit_id")
    allrows=conn.execute("SELECT * FROM stock_moves WHERE farm_id=? ORDER BY id",(fid,)).fetchall()
    items={}
    for r in allrows:
        k=str(r["item"]).strip().lower()+"|"+str(r["unit"]).strip().lower()
        if k not in items: items[k]={"name":str(r["item"]).strip(),"unit":str(r["unit"]).strip(),"in":0,"out":0}
        if r["move_type"] in ("Purchase In","Harvest In"): items[k]["in"]+=float(r["qty"] or 0)
        else: items[k]["out"]+=float(r["qty"] or 0)
    if request.method=="POST":
        if not only_manager(): return redirect("/farm-view/"+str(fid))
        qty=_f(request.form.get("qty")); raw=request.form.get("item") or ""
        if "|" not in raw: return redirect("/stock/"+str(fid)+"?err=Select+an+item+from+stock")
        item,unit=raw.split("|",1); k=item.strip().lower()+"|"+unit.strip().lower()
        bal=(items[k]["in"]-items[k]["out"]) if k in items else 0
        if qty<=0 or qty>bal: return redirect("/stock/"+str(fid)+"?err=Only+"+str(bal)+"+"+unit+"+available+for+"+item)
        conn.execute("INSERT INTO stock_moves (farm_id,farm_type_id,unit_id,date,item,move_type,qty,unit,note,created_by) VALUES (?,?,?,?,?,?,?,?,?,?)",(fid,ftid or None,uid or None,entry_date(),item,"Daily Use",qty,unit,request.form.get("note",""),session.get("username")))
        conn.commit(); return redirect("/stock/"+str(fid)+"?farm_type_id="+str(ftid or "")+"&unit_id="+str(uid or ""))
    opts="".join(["<option value='"+v["name"]+"|"+v["unit"]+"'>"+v["name"]+" — "+str(v["in"]-v["out"])+" "+v["unit"]+" available</option>" for v in items.values() if v["in"]-v["out"]>0])
    summ="".join(["<tr><td>"+v["name"]+"</td><td>"+str(v["in"])+" "+v["unit"]+"</td><td>"+str(v["out"])+" "+v["unit"]+"</td><td><b>"+str(v["in"]-v["out"])+" "+v["unit"]+"</b></td></tr>" for v in items.values()])
    rows=list(reversed(allrows[-50:]))
    tr="".join(["<tr><td>"+str(r["date"])+"</td><td>"+str(r["item"])+"</td><td>"+str(r["move_type"])+"</td><td>"+str(r["qty"])+" "+str(r["unit"])+"</td><td>"+str(safe(r,"note"))+"</td></tr>" for r in rows])
    err="<p style='color:red'><b>"+str(request.args.get("err"))+"</b></p>" if request.args.get("err") else ""
    form="<form method='post'><input type='hidden' name='farm_type_id' value='"+str(ftid or "")+"'><input type='hidden' name='unit_id' value='"+str(uid or "")+"'><label>Item Used — Select From Stock</label><select name='item' required>"+(opts or "<option value=''>No stock available</option>")+"</select><label>Quantity Used</label><input name='qty' type='number' step='any' required><label>Used For / Note</label><input name='note'>"+date_field("Stock Use Date")+"<button>Save Daily Use</button></form>" if only_manager() else "<p class='muted'>View only. Only Manager inputs stock use.</p>"
    return STYLE+top("Stock")+"<div class='card'><h2>Stock - Purchases, Harvests, Daily Use, Balance</h2><p class='muted'>Balance = Purchased + Harvested - Used - Sold. Select item, never type it.</p>"+err+"<h3>Daily Use</h3>"+form+"<h3>Stock Balance At A Glance</h3><table><tr><th>Item</th><th>In</th><th>Out</th><th>Remaining</th></tr>"+(summ or "<tr><td colspan='4'>No stock yet.</td></tr>")+"</table><h3>Recent Stock Moves</h3><table><tr><th>Date</th><th>Item</th><th>Type</th><th>Qty</th><th>Note</th></tr>"+(tr or "<tr><td colspan='5'>No moves yet.</td></tr>")+"</table><br>"+back_btn("/farm-view/"+str(fid))+"</div>"+page_end()
@app.route("/sales/<int:fid>", methods=["GET","POST"])
def sales_page(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); ftid=request.args.get("farm_type_id") or request.form.get("farm_type_id"); uid=request.args.get("unit_id") or request.form.get("unit_id")
    allrows=conn.execute("SELECT * FROM stock_moves WHERE farm_id=? ORDER BY id",(fid,)).fetchall()
    items={}
    for r in allrows:
        k=str(r["item"]).strip().lower()+"|"+str(r["unit"]).strip().lower()
        if k not in items: items[k]={"name":str(r["item"]).strip(),"unit":str(r["unit"]).strip(),"in":0,"out":0}
        if r["move_type"] in ("Purchase In","Harvest In"): items[k]["in"]+=float(r["qty"] or 0)
        else: items[k]["out"]+=float(r["qty"] or 0)
    if request.method=="POST":
        if not only_manager(): return redirect("/farm-view/"+str(fid))
        qty=_f(request.form.get("qty")); price=_f(request.form.get("price_per_unit")); total=qty*price
        if request.form.get("form_type")=="live":
            item=request.form.get("item"); unit=request.form.get("unit"); suid=request.form.get("unit_id") or uid
            conn.execute("INSERT INTO sales (farm_id,farm_type_id,unit_id,date,item,sale_type,qty,unit,price_per_unit,total,buyer,created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(fid,ftid or None,suid or None,entry_date(),item,"Live Animal",qty,unit,price,total,request.form.get("buyer"),session.get("username")))
            if suid:
                try: conn.execute("UPDATE units SET current_qty=current_qty-? WHERE id=?",(qty,suid))
                except: pass
            conn.commit(); return redirect("/sales/"+str(fid))
        raw=request.form.get("item") or ""
        if "|" not in raw: return redirect("/sales/"+str(fid)+"?err=Select+an+item+from+stock")
        item,unit=raw.split("|",1); k=item.strip().lower()+"|"+unit.strip().lower()
        bal=(items[k]["in"]-items[k]["out"]) if k in items else 0
        if qty<=0 or qty>bal: return redirect("/sales/"+str(fid)+"?err=Only+"+str(bal)+"+"+unit+"+available+for+"+item)
        conn.execute("INSERT INTO sales (farm_id,farm_type_id,unit_id,date,item,sale_type,qty,unit,price_per_unit,total,buyer,created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",(fid,ftid or None,uid or None,entry_date(),item,"Harvest Product",qty,unit,price,total,request.form.get("buyer"),session.get("username")))
        conn.execute("INSERT INTO stock_moves (farm_id,farm_type_id,unit_id,date,item,move_type,qty,unit,note,created_by) VALUES (?,?,?,?,?,?,?,?,?,?)",(fid,ftid or None,uid or None,entry_date(),item,"Sales Out",qty,unit,"Sale - "+str(request.form.get("buyer","")),session.get("username")))
        conn.commit(); return redirect("/sales/"+str(fid))
    opts="".join(["<option value='"+v["name"]+"|"+v["unit"]+"'>"+v["name"]+" — "+str(v["in"]-v["out"])+" "+v["unit"]+" available</option>" for v in items.values() if v["in"]-v["out"]>0])
    units=conn.execute("SELECT * FROM units WHERE farm_id=? ORDER BY id DESC",(fid,)).fetchall()
    uo="".join(["<option value='"+str(u["id"])+"'>"+str(u["name"])+" ("+str(u["current_qty"])+" "+str(u["unit"])+")</option>" for u in units])
    rows=conn.execute("SELECT * FROM sales WHERE farm_id=? ORDER BY id DESC LIMIT 50",(fid,)).fetchall()
    total=sum(float(r["total"] or 0) for r in rows)
    tr="".join(["<tr><td>"+str(r["date"])+"</td><td>"+str(r["item"])+"</td><td>"+str(r["sale_type"])+"</td><td>"+str(r["qty"])+" "+str(r["unit"])+"</td><td>N"+str(round(float(r["price_per_unit"] or 0)))+"</td><td><b>N"+str(round(float(r["total"] or 0)))+"</b></td><td>"+str(safe(r,"buyer"))+"</td><td>"+(edit_btn("/edit-sale/"+str(r["id"]),"Edit") if only_manager() else "<span class='muted'>View only</span>")+"</td></tr>" for r in rows])
    err="<p style='color:red'><b>"+str(request.args.get("err"))+"</b></p>" if request.args.get("err") else ""
    form1="<h3>🌾 Sell Harvest Product — From Stock</h3><form method='post'><input type='hidden' name='form_type' value='product'><label>Item — Select From Stock</label><select name='item' required>"+(opts or "<option value=''>No harvest stock available</option>")+"</select><label>Quantity Sold</label><input name='qty' type='number' step='any' required><label>Price Per Unit (N)</label><input name='price_per_unit' type='number' step='any' required><label>Buyer</label><input name='buyer'>"+date_field("Sale Date")+"<button>Save Product Sale</button></form>" if only_manager() else "<p class='muted'>View only. Only Manager inputs sales.</p>"
    form2="<h3>🐔 Sell Live Animal — From Unit</h3><form method='post'><input type='hidden' name='form_type' value='live'><label>Unit</label><select name='unit_id'>"+uo+"</select><label>Animal</label><select name='item'><option>Broiler Birds</option><option>Layer Birds (Spent)</option><option>Pigs</option><option>Goats</option><option>Cattle</option><option>Sheep</option><option>Catfish</option><option>Tilapia</option></select><label>Quantity Sold</label><input name='qty' type='number' step='any' required><label>Unit</label><select name='unit'><option>Birds</option><option>Heads</option><option>Kg</option><option>Pieces</option></select><label>Price Per Unit (N)</label><input name='price_per_unit' type='number' step='any' required><label>Buyer</label><input name='buyer'>"+date_field("Sale Date")+"<button>Save Live Animal Sale</button></form>" if only_manager() else ""
    farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone(); fname=farm["name"] if farm else "Farm"
    return STYLE+top("Sales")+"<div class='card'><h2>💰 Sales — "+fname+"</h2><p><b>Total Sales Shown: N"+str(round(total))+"</b></p>"+err+form1+form2+"</div><div class='card'><h3>Sales History</h3><div class='table-wrap'><table><tr><th>Date</th><th>Item</th><th>Type</th><th>Qty</th><th>Price</th><th>Total</th><th>Buyer</th><th>Action</th></tr>"+tr+"</table></div><br>"+back_btn("/farm-view/"+str(fid),"Back to Farm")+"</div>"+page_end()
@app.route("/edit-sale/<int:sid>", methods=["GET","POST"])
def edit_sale(sid):
    if not login_required(): return redirect("/login")
    if not only_manager(): return redirect("/farm")
    conn=get_db(); s=conn.execute("SELECT * FROM sales WHERE id=?",(sid,)).fetchone()
    if not s: return redirect("/farm")
    if request.method=="POST":
        qty=_f(request.form.get("qty")); price=_f(request.form.get("price_per_unit")); total=qty*price
        new={"date":request.form.get("date"),"item":request.form.get("item"),"sale_type":request.form.get("sale_type"),"qty":qty,"unit":request.form.get("unit"),"price_per_unit":price,"total":total,"buyer":request.form.get("buyer")}
        for field in new:
            if str(safe(s,field))!=str(new[field]): log_edit("sales",sid,field,safe(s,field),new[field],s["farm_id"])
        conn.execute("UPDATE sales SET date=?,item=?,sale_type=?,qty=?,unit=?,price_per_unit=?,total=?,buyer=? WHERE id=?",(new["date"],new["item"],new["sale_type"],qty,new["unit"],price,total,new["buyer"],sid)); conn.commit(); return redirect("/sales/"+str(s["farm_id"]))
    return STYLE+top("Edit Sale")+"<div class='card'><form method='post'><label>Date</label><input name='date' type='date' value=\""+str(s["date"] or "")+"\"><label>Item</label><input name='item' value=\""+str(s["item"] or "")+"\" required><label>Type</label><input name='sale_type' value=\""+str(s["sale_type"] or "")+"\"><div class='grid'><div><label>Qty</label><input name='qty' type='number' step='any' value=\""+str(s["qty"] or 0)+"\"></div><div><label>Unit</label><input name='unit' value=\""+str(s["unit"] or "")+"\"></div><div><label>Price ₦</label><input name='price_per_unit' type='number' step='any' value=\""+str(s["price_per_unit"] or 0)+"\"></div></div><label>Buyer</label><input name='buyer' value=\""+str(safe(s,"buyer"))+"\"><button>Save Changes (Edit Logged)</button></form>"+back_btn("/sales/"+str(s["farm_id"]),"Back to Sales")+"</div>"+page_end()
@app.route("/expenses/<int:fid>", methods=["GET","POST"])
def expenses_page(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); ftid=request.args.get("farm_type_id") or request.form.get("farm_type_id"); uid=request.args.get("unit_id") or request.form.get("unit_id")
    if request.method=="POST":
        if not only_manager(): return redirect("/farm-view/"+str(fid))
        conn.execute("INSERT INTO expenses (farm_id,farm_type_id,unit_id,date,title,category,amount,note,created_by) VALUES (?,?,?,?,?,?,?,?,?)",(fid,ftid or None,uid or None,entry_date(),request.form.get("title"),request.form.get("category"),_f(request.form.get("amount")),request.form.get("note"),session.get("username")))        
        conn.commit(); return redirect("/expenses/"+str(fid)+"?farm_type_id="+(ftid or "")+"&unit_id="+(uid or ""))
    rows=conn.execute("SELECT * FROM expenses WHERE farm_id=? ORDER BY id DESC LIMIT 50",(fid,)).fetchall()
    total=sum(float(r["amount"] or 0) for r in rows)
    tr=""
    for r in rows: tr+="<tr><td>"+str(r["date"])+"</td><td>"+str(r["title"])+"</td><td>"+str(r["category"])+"</td><td><b>N"+str(round(float(r["amount"] or 0)))+"</b></td><td>"+str(safe(r,"note"))+"</td><td>"+(edit_btn("/edit-expense/"+str(r["id"]),"Edit") if only_manager() else "<span class='muted'>View only</span>")+"</td></tr>"
    if not tr: tr="<tr><td colspan='6'>No expenses yet.</td></tr>"
    form="<form method='post'><input type='hidden' name='farm_type_id' value='"+str(ftid or "")+"'><input type='hidden' name='unit_id' value='"+str(uid or "")+"'><label>Expense Title</label><input name='title' placeholder='e.g. Labour, Transport, Veterinary, Repairs' required><label>Category</label><select name='category'><option>Labour</option><option>Transport</option><option>Veterinary</option><option>Repairs</option><option>Rent</option><option>Other</option></select><label>Amount (N)</label><input name='amount' type='number' step='any' required><label>Note</label><input name='note'>"+date_field("Expense Date")+"<button>Save Expense</button></form>" if only_manager() else "<p class='muted'>View only. Only Manager inputs expenses.</p>"    
    return STYLE+top("Expenses")+"<div class='card'><h2>Expenses</h2><p><b>Total Expenses: N"+str(round(total))+"</b></p>"+form+"<h3>Expenses History</h3><div class='table-wrap'><table><tr><th>Date</th><th>Title</th><th>Category</th><th>Amount</th><th>Note</th><th>Action</th></tr>"+tr+"</table></div><br><a href='/farm-view/"+str(fid)+"'><button class='grey'>Back to Farm</button></a></div>"+page_end()
@app.route("/edit-expense/<int:eid>", methods=["GET","POST"])
def edit_expense(eid):
    if not login_required(): return redirect("/login")
    if not only_manager(): return redirect("/farm")
    conn=get_db(); e=conn.execute("SELECT * FROM expenses WHERE id=?",(eid,)).fetchone()
    if not e: return redirect("/farm")
    if request.method=="POST":
        amt=_f(request.form.get("amount")); new={"date":request.form.get("date"),"title":request.form.get("title"),"category":request.form.get("category"),"amount":amt,"note":request.form.get("note")}
        for field in new:
            if str(safe(e,field))!=str(new[field]): log_edit("expenses",eid,field,safe(e,field),new[field],e["farm_id"])
        conn.execute("UPDATE expenses SET date=?,title=?,category=?,amount=?,note=? WHERE id=?",(new["date"],new["title"],new["category"],amt,new["note"],eid)); conn.commit(); return redirect("/expenses/"+str(e["farm_id"]))
    return STYLE+top("Edit Expense")+"<div class='card'><form method='post'><label>Date</label><input name='date' type='date' value=\""+str(e["date"] or "")+"\"><label>Expense Title</label><input name='title' value=\""+str(e["title"] or "")+"\" required><label>Category</label><input name='category' value=\""+str(e["category"] or "")+"\"><label>Amount (N)</label><input name='amount' type='number' step='any' value=\""+str(e["amount"] or 0)+"\"><label>Note</label><input name='note' value=\""+str(safe(e,"note"))+"\"><button>Save Changes (Edit Logged)</button></form>"+back_btn("/expenses/"+str(e["farm_id"]),"Back to Expenses")+"</div>"+page_end()
@app.route("/finance/<int:fid>")
def finance_page(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone()
    ftid=request.args.get("farm_type_id"); uid=request.args.get("unit_id")
    start_s=request.args.get("start") or ""; end_s=request.args.get("end") or ""
    tot=finance_totals(fid, int(ftid) if ftid and ftid.isdigit() else None, int(uid) if uid and uid.isdigit() else None, start_s or None, end_s or None)
    types=conn.execute("SELECT * FROM farm_types WHERE farm_id=?",(fid,)).fetchall()
    brow=""
    for t in types:
        tt=finance_totals(fid, t["id"], None, start_s or None, end_s or None)
        brow+="<tr><td><b>"+str(t["name"])+"</b> ("+str(t["category"])+")</td><td>N"+str(round(tt['sales']))+"</td><td>N"+str(round(tt['purchases']))+"</td><td>N"+str(round(tt['expenses']))+"</td><td><b>N"+str(round(tt['profit']))+"</b></td></tr>"
    if not brow: brow="<tr><td colspan='5'>No Farm Types yet.</td></tr>"
    recs=[]
    for r in conn.execute("SELECT * FROM sales WHERE farm_id=? ORDER BY date DESC LIMIT 30",(fid,)).fetchall(): recs.append((str(r["date"]), "SALE - "+str(r["item"]), float(r["total"] or 0), 0))
    for r in conn.execute("SELECT * FROM purchases WHERE farm_id=? ORDER BY date DESC LIMIT 30",(fid,)).fetchall(): recs.append((str(r["date"]), "PURCHASE - "+str(r["item"]), 0, float(r["total"] or 0)))
    for r in conn.execute("SELECT * FROM expenses WHERE farm_id=? ORDER BY date DESC LIMIT 30",(fid,)).fetchall(): recs.append((str(r["date"]), "EXPENSE - "+str(r["title"]), 0, float(r["amount"] or 0)))
    recs=sorted(recs, reverse=True)[:40]
    rrows=""
    for d,desc,inc,exp in recs: rrows+="<tr><td>"+d+"</td><td>"+desc+"</td><td>N"+str(round(inc))+"</td><td>N"+str(round(exp))+"</td></tr>"
    if not rrows: rrows="<tr><td colspan='4'>No financial records yet.</td></tr>"
    return STYLE+top("Finance At A Glance")+"<div class='card'><h2>Finance At A Glance - Tconnectprops</h2><p class='muted'>Clear, no ambiguity. Profit = Total Sales - Total Purchases - Total Expenses. All automatic.</p><form method='get'><label>From Date</label><input type='date' name='start' value='"+start_s+"'><label>To Date</label><input type='date' name='end' value='"+end_s+"'><button>Filter</button></form><div class='grid'><div class='stat'>Total Sales<br><b>N"+str(round(tot['sales']))+"</b></div><div class='stat'>Total Purchases<br><b>N"+str(round(tot['purchases']))+"</b></div><div class='stat'>Total Expenses<br><b>N"+str(round(tot['expenses']))+"</b></div></div><div class='card' style='background:#dcfce7;text-align:center'><h2>PROFIT: N"+str(round(tot['profit']))+"</h2><p class='muted'>Profit = Sales - Purchases - Expenses</p></div><h3>Profit Per Farm Type</h3><table><tr><th>Farm Type</th><th>Sales</th><th>Purchases</th><th>Expenses</th><th>Profit</th></tr>"+brow+"</table><h3>All Financial Records At A Glance (Latest 40)</h3><table><tr><th>Date</th><th>Description</th><th>Money In</th><th>Money Out</th></tr>"+rrows+"</table><br><a href='/farm-view/"+str(fid)+"'><button class='grey'>Back to Farm</button></a> <button onclick='window.print()'>Print / Save PDF</button></div>"+page_end()
@app.route("/admin/clear-test", methods=["GET","POST"])
def clear_test_data():
    if request.args.get("key")!=KEY: return redirect("/farm")
    if request.method=="POST":
        if request.form.get("confirm")!="CLEAR": return "Type CLEAR."
        conn=get_db()
        for t in ["daily_reports","batches","feed_stock","purchases","stock_moves","sales","expenses","harvests","farm_types","units","requests","period_reports","directives","edit_history"]:
            try: conn.execute("DELETE FROM "+t)
            except: pass
        conn.execute("DELETE FROM users")
        for u,p,r,n in [("mdceo","md123","MD/CEO","MD/CEO"),("supervisor","sup123","Supervisor","Supervisor"),("manager","man123","Manager","Manager")]:
            conn.execute("INSERT INTO users (username,password,role,name,first_name,last_name,must_setup) VALUES (?,?,?,?,?,?,?)",(u,hashlib.sha256(p.encode()).hexdigest(),r,n,"","",1))
        conn.execute("DELETE FROM farms"); conn.execute("INSERT INTO farms (name,farm_type,location,owner,start_date) VALUES (?,?,?,?,?)",(FARM_NAME,"Poultry + Crops (Mixed)",FARM_LOCATION,"Farm Owner",today_str())); conn.commit()
        return STYLE+"<div class='card'><h2>Cleared</h2><p>Farm is clean. Login again and you will be asked to set name + new password.</p><a href='/login'>Login</a></div>"
    return STYLE+"<div class='card'><h2>DANGER - Clear All Test Data</h2><form method='post'><input name='confirm' placeholder='Type CLEAR' required><button class='red'>Clear All</button></form></div>"
if __name__=="__main__":
    port=int(os.environ.get("PORT",5001)); app.run(debug=True,host="0.0.0.0",port=port)
