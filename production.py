import sqlite3, os, datetime, hashlib
from flask import Flask, request, session, redirect, g, send_file

app = Flask(__name__)
app.secret_key = "production-manager-secret-2026"
DB = "production.db"

def today_str(): return datetime.date.today().isoformat()
def safe(r,k):
    try: return r[k] if r[k] is not None else ""
    except: return ""
def _f(v, d=0.0):
    try: return float(v or 0)
    except: return d

def get_db():
    if 'db' not in g:
        g.db = sqlite3.connect(DB); g.db.row_factory = sqlite3.Row
    return g.db
@app.teardown_appcontext
def close_db(e):
    db=g.pop('db',None)
    if db: db.close()

def init_db():
    conn=sqlite3.connect(DB); conn.row_factory=sqlite3.Row
    conn.execute("""CREATE TABLE IF NOT EXISTS users (id INTEGER PRIMARY KEY AUTOINCREMENT, username TEXT UNIQUE, password TEXT, role TEXT, name TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS farms (id INTEGER PRIMARY KEY AUTOINCREMENT, name TEXT, farm_type TEXT, location TEXT, owner TEXT, start_date TEXT, status TEXT DEFAULT 'Active')""")
    conn.execute("""CREATE TABLE IF NOT EXISTS batches (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, name TEXT, batch_type TEXT, opening_stock REAL DEFAULT 0, current_stock REAL DEFAULT 0, unit TEXT, start_date TEXT, status TEXT DEFAULT 'Active')""")
    conn.execute("""CREATE TABLE IF NOT EXISTS daily_reports (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, batch_id INTEGER, date TEXT, opening_stock REAL DEFAULT 0, mortality REAL DEFAULT 0, closing_stock REAL DEFAULT 0, feed_name TEXT, feed_bags REAL DEFAULT 0, egg_open_crates REAL DEFAULT 0, egg_open_pieces REAL DEFAULT 0, egg_produced_crates REAL DEFAULT 0, egg_produced_pieces REAL DEFAULT 0, egg_close_crates REAL DEFAULT 0, egg_close_pieces REAL DEFAULT 0, medication TEXT, activities TEXT, notes TEXT, created_by TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS feed_stock (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, feed_name TEXT, qty_in REAL DEFAULT 0, qty_out REAL DEFAULT 0, date TEXT, note TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS produce_stock (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, item TEXT, qty_in REAL DEFAULT 0, qty_out REAL DEFAULT 0, unit TEXT, date TEXT, note TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS activities (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, date TEXT, category TEXT, description TEXT, done_by TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS medications (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, batch_id INTEGER, date TEXT, drug TEXT, dosage TEXT, reason TEXT)""")
    # 3 roles only - Secretary/Admin hidden for future
    if not conn.execute("SELECT * FROM users").fetchone():
        _users=[('mdceo','md123','MD/CEO','MD/CEO'),('supervisor','sup123','Supervisor','Supervisor'),('manager','man123','Manager','Manager')]
        for _u,_p,_r,_n in _users:
            conn.execute("INSERT INTO users (username,password,role,name) VALUES (?,?,?,?)",(_u,hashlib.sha256(_p.encode()).hexdigest(),_r,_n))
    conn.commit(); conn.close()

init_db()

STYLE="""<style>body{font-family:system-ui;background:#f1f5f9;margin:0;padding:14px} .top{background:#14532d;color:#fff;padding:14px;border-radius:12px;display:flex;justify-content:space-between;align-items:center} .top a{color:#fff;text-decoration:none;font-weight:700} .card{background:#fff;padding:16px;border-radius:12px;margin:12px 0;box-shadow:0 2px 8px #0001} input,select,textarea{width:100%;padding:10px;margin:6px 0;border:1px solid #cbd5e1;border-radius:8px;box-sizing:border-box} button{background:#16a34a;color:#fff;border:0;padding:10px 16px;border-radius:8px;font-weight:700;cursor:pointer} .red{background:#dc2626} .grey{background:#64748b} table{width:100%;border-collapse:collapse} th,td{border:1px solid #e2e8f0;padding:8px;text-align:left;font-size:14px} .tabs{display:flex;gap:8px;margin:12px 0} .tabs a{background:#fff;padding:10px 16px;border-radius:20px;text-decoration:none;color:#14532d;font-weight:800;border:2px solid #14532d} .tabs a.active{background:#14532d;color:#fff} .grid{display:grid;grid-template-columns:1fr 1fr 1fr;gap:10px} .stat{background:#dcfce7;padding:14px;border-radius:12px;text-align:center} .stat b{font-size:22px} .muted{color:#64748b;font-size:13px}</style>"""
def top(title):
    u=session.get('username','')
    _dash=""
    if session.get('role') in ['Supervisor','MD/CEO']:
        _dash="<a href='/supervisor' style='background:#fff;color:#14532d;padding:6px 10px;border-radius:8px;margin-right:8px'>Supervisor Dashboard</a>"
    if session.get('role')=='Manager':
        _dash="<a href='/manager' style='background:#fff;color:#14532d;padding:6px 10px;border-radius:8px;margin-right:8px'>My Dashboard</a>"
    return "<div class='top'><b><img src='/omeyi-logo.png' style='height:32px;vertical-align:middle;background:#fff;padding:2px 8px;border-radius:8px;margin-right:8px'> Production Management System - " + str(title) + "</b><span>" + _dash + str(u) + " (" + str(session.get('role','')) + ") | <a href='/logout'>Logout</a></span></div><div class='tabs'><a href='/farm' class='active'>Farm</a><a href='/water'>Table Water (Soon)</a><a href='/bakery'>Bakery (Soon)</a></div>"

def end(): return "<p class='muted' style='text-align:center'>Production Management System • Farm • Table Water • Bakery</p>"
def login_required(): return 'username' in session

@app.route("/")
def home(): return redirect("/farm" if login_required() else "/login")

@app.route("/login", methods=["GET","POST"])
def login():
    if request.method=="POST":
        conn=get_db(); u=conn.execute("SELECT * FROM users WHERE username=?",(request.form.get("username"),)).fetchone()
        if u and u['password']==hashlib.sha256(request.form.get("password","").encode()).hexdigest():
            session['username']=u['username']; session['role']=u['role']; session['name']=u['name']; return redirect("/farm")
        return STYLE+"<div class='card'><b style='color:red'>Wrong username or password</b><br><a href='/login'>Try again</a></div>"
    return STYLE+f"<div class='card' style='max-width:420px;margin:40px auto'><h2>🌾 Production Management System</h2><p class='muted'>Login to continue</p><form method='post'><label>Username</label><input name='username' required><label>Password</label><input name='password' type='password' required><button>Login</button></form><p class='muted'>MD/CEO: mdceo / md123<br>Supervisor: supervisor / sup123<br>Manager: manager / man123</p></div>"

@app.route("/logout")
def logout(): session.clear(); return redirect("/login")

@app.route("/water")
def water(): return STYLE+top("Table Water")+f"<div class='card'><h2>💧 Table Water</h2><p class='muted'>Coming soon — Production, Bags, Bottles, Distribution. Farm is live now.</p><a href='/farm'><button>Go to Farm</button></a></div>"+end()
@app.route("/bakery")
def bakery(): return STYLE+top("Bakery")+f"<div class='card'><h2>🍞 Bakery & Confectionery</h2><p class='muted'>Coming soon — Bread, Cakes, Ingredients, Sales. Farm is live now.</p><a href='/farm'><button>Go to Farm</button></a></div>"+end()

@app.route("/farm")
def farm():
    if not login_required(): return redirect("/login")
    conn=get_db(); farms=conn.execute("SELECT * FROM farms ORDER BY id DESC").fetchall()
    cards="".join([f"<div class='card'><b>🌾 {f['name']}</b> <span class='muted'>— {f['farm_type']} • {f['location']}</span><br><a href='/farm-view/{f['id']}'><button>Open Farm</button></a></div>" for f in farms]) or "<div class='card'>No farm yet. Create your first farm below.</div>"
    _user_form = """<div class='card'><b>👥 Create User (MD/CEO & Supervisor only)</b><form method='post' action='/create-user'><label>Full Name</label><input name='name' required><label>Username</label><input name='username' required><label>Password</label><input name='password' type='password' required><label>Role</label><select name='role'><option>MD/CEO</option><option>Supervisor</option><option>Manager</option></select><button>Create User</button></form></div>""" if session.get('role') in ['MD/CEO','Supervisor'] else ""
    return STYLE+top("Farm")+_user_form+f"""<div class='card'><b>➕ Create New Farm</b><form method='post' action='/create-farm'><label>Farm Name</label><input name='name' placeholder='e.g. Green Valley Farm' required><label>Farm Type</label><select name='farm_type'><option>Poultry + Crops (Mixed)</option><option>Poultry Only</option><option>Crops Only</option><option>Fishery</option><option>Piggery</option><option>Cattle</option><option>Mixed Farm</option></select><label>Location</label><input name='location' placeholder='e.g. Abuja'><button>Create Farm</button></form></div><h3>Your Farms ({len(farms)})</h3>{cards}"""+end()

@app.route("/create-farm", methods=["POST"])
def create_farm():
    if not login_required(): return redirect("/login")
    conn=get_db(); conn.execute("INSERT INTO farms (name,farm_type,location,owner,start_date) VALUES (?,?,?,?,?)",(request.form.get("name"),request.form.get("farm_type"),request.form.get("location"),session.get('name'),today_str())); conn.commit(); return redirect("/farm")

@app.route("/create-user", methods=["POST"])
def create_user():
    if not login_required(): return redirect("/login")
    if session.get('role') not in ['MD/CEO','Supervisor']: return STYLE+"<div class='card'><b>Only MD/CEO or Supervisor can create users.</b><br><a href='/farm'>Back</a></div>"
    conn=get_db()
    try:
        conn.execute("INSERT INTO users (username,password,role,name) VALUES (?,?,?,?)",(request.form.get("username"),hashlib.sha256(request.form.get("password","").encode()).hexdigest(),request.form.get("role"),request.form.get("name"))); conn.commit()
    except Exception as e: return f"Username already exists. <a href='/farm'>Back</a>"
    return redirect("/farm")
@app.route("/farm-view/<int:fid>")
def farm_view(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone()
    if not farm: return redirect("/farm")
    batches=conn.execute("SELECT * FROM batches WHERE farm_id=?",(fid,)).fetchall()
    reports=conn.execute("SELECT * FROM daily_reports WHERE farm_id=? ORDER BY date DESC, id DESC LIMIT 10",(fid,)).fetchall()
    total_birds=sum(float(safe(b,'current_stock') or 0) for b in batches if 'Bird' in str(b['batch_type']))
    batch_rows="".join([f"<tr><td><b>{b['name']}</b></td><td>{b['batch_type']}</td><td>{b['current_stock']} {b['unit']}</td><td>{b['status']}</td></tr>" for b in batches]) or "<tr><td colspan='4'>No batches yet. Add a batch below.</td></tr>"
    rep_rows="".join([f"<tr><td>{r['date']}</td><td>Open {r['opening_stock']} - Mort {r['mortality']} = Close <b>{r['closing_stock']}</b></td><td>{r['feed_bags']} bags {r['feed_name']}</td><td>{r['egg_produced_crates']} crates + {r['egg_produced_pieces']} eggs</td><td>{r['medication']}</td></tr>" for r in reports]) or "<tr><td colspan='5'>No reports yet.</td></tr>"
    _can_enter = session.get('role')=='Manager'
    _enter_btn = f"<a href='/daily-report/{fid}'><button>➕ New Daily Report</button></a>" if _can_enter else "<p class='muted'>Only Manager enters Daily Report. Supervisor proofs it, MD/CEO views + gives directive.</p>"
    _enter_btn += f" <a href='/requests/{fid}'><button>📝 Requests & Reports</button></a>"
    _enter_btn += f" <a href='/stores/{fid}'><button>🏪 Stores</button></a>"

    return STYLE+top(farm['name'])+f"""<div class='card'><b>🌾 {farm['name']}</b> <span class='muted'>— {farm['farm_type']} • {farm['location']}</span><br><div class='grid'><div class='stat'>Total Birds<br><b>{total_birds}</b></div><div class='stat'>Batches<br><b>{len(batches)}</b></div><div class='stat'>Reports<br><b>{len(reports)}</b></div></div><br>{_enter_btn} <a href='/farm'><button class='grey'>Back to Farms</button></a></div><div class='card'><b>➕ Add Batch / Flock / Crop</b><form method='post' action='/create-batch'><input type='hidden' name='farm_id' value='{fid}'><label>Name (e.g. Batch 1 - Layers, Cucumber Plot A, Maize Plot 1)</label><input name='name' required><label>Type</label><select name='batch_type'><option>Birds - Layers</option><option>Birds - Broilers</option><option>Crop - Cucumber</option><option>Crop - Beans</option><option>Crop - Maize</option><option>Crop - Other</option><option>Fish - Catfish</option><option>Pigs</option><option>Cattle</option></select><label>Opening Stock / Quantity</label><input name='opening_stock' type='number' step='any' value='0'><label>Unit</label><select name='unit'><option>Birds</option><option>Crates</option><option>Plots</option><option>Heaps</option><option>KG</option><option>Fish</option></select><button>Add Batch</button></form></div><div class='card'><b>📦 Batches / Flocks / Crops</b><table><tr><th>Name</th><th>Type</th><th>Current Stock</th><th>Status</th></tr>{batch_rows}</table></div><div class='card'><b>📋 Last 10 Daily Reports</b><table><tr><th>Date</th><th>Bird Stock</th><th>Feeding</th><th>Eggs Produced</th><th>Medication</th></tr>{rep_rows}</table></div>"""+end()

@app.route("/create-batch", methods=["POST"])
def create_batch():
    if not login_required(): return redirect("/login")
    if session.get('role') not in ['Manager','Supervisor','MD/CEO']: return redirect("/farm")
    conn=get_db(); fid=request.form.get("farm_id"); op=_f(request.form.get("opening_stock"))
    conn.execute("INSERT INTO batches (farm_id,name,batch_type,opening_stock,current_stock,unit,start_date) VALUES (?,?,?,?,?,?,?)",(fid,request.form.get("name"),request.form.get("batch_type"),op,op,request.form.get("unit"),today_str())); conn.commit(); return redirect(f"/farm-view/{fid}")

@app.route("/daily-report/<int:fid>")
def daily_report_form(fid):
    if not login_required(): return redirect("/login")
    if session.get('role')!='Manager': return STYLE+top("Daily Report")+f"<div class='card'><b>Only Manager enters Daily Report.</b><br>Supervisor proofs, MD/CEO views.<br><a href='/farm-view/{fid}'><button>Back</button></a></div>"+end()
    conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone(); batches=conn.execute("SELECT * FROM batches WHERE farm_id=?",(fid,)).fetchall()
    b_opts="".join([f"<option value='{b['id']}'>{b['name']} — {b['current_stock']} {b['unit']}</option>" for b in batches])
    last=conn.execute("SELECT * FROM daily_reports WHERE farm_id=? ORDER BY date DESC, id DESC LIMIT 1",(fid,)).fetchone()
    last_close = last['closing_stock'] if last else (batches[0]['current_stock'] if batches else 0)
    last_egg_c = last['egg_close_crates'] if last else 0; last_egg_p = last['egg_close_pieces'] if last else 0
    return STYLE+top(f"Daily Report - {farm['name']}")+f"""<div class='card'><h2>📋 DAILY FARM REPORT — {today_str()}</h2><p class='muted'>Same as your paper report — fill it, we auto-calculate Closing Stock.</p><form method='post' action='/save-daily-report'><input type='hidden' name='farm_id' value='{fid}'><label>Batch / Flock</label><select name='batch_id'>{b_opts}</select><h3>1. Bird Stock Record</h3><label>Opening Stock (auto from yesterday: {last_close})</label><input name='opening_stock' type='number' step='any' value='{last_close}' required><label>Mortality</label><input name='mortality' type='number' step='any' value='0' required><p class='muted'>Closing = Opening - Mortality (auto)</p><h3>2. Feeding</h3><label>Feed Name</label><input name='feed_name' value='New Hope feed'><label>Feed Bags Used Today</label><input name='feed_bags' type='number' step='any' value='0'><h3>3. Egg Production</h3><label>Opening - Crates</label><input name='egg_open_crates' type='number' step='any' value='{last_egg_c}'><label>Opening - Eggs (pieces)</label><input name='egg_open_pieces' type='number' step='any' value='{last_egg_p}'><label>Daily Production - Crates</label><input name='egg_produced_crates' type='number' step='any' value='0'><label>Daily Production - Eggs (pieces)</label><input name='egg_produced_pieces' type='number' step='any' value='0'><p class='muted'>Closing Eggs auto = Opening + Produced (1 crate = 30 eggs)</p><h3>4. Medication</h3><label>Medication / Tonic Given</label><input name='medication' placeholder='e.g. Liver booster tonic'><h3>5. Other Farm Activities & Matters</h3><label>Activities (e.g. Cucumber staked, Beans planted, Water channels opened for maize)</label><textarea name='activities' rows='3' placeholder='Cucumber leaves were staked... Beans were planted...'></textarea><label>Notes</label><textarea name='notes' rows='2'></textarea><button>Save Daily Report</button></form></div>"""+end()

@app.route("/save-daily-report", methods=["POST"])
def save_daily_report():
    if session.get('role')!='Manager': return redirect("/farm")
    conn=get_db(); fid=request.form.get("farm_id"); bid=request.form.get("batch_id")
    op=_f(request.form.get("opening_stock")); mort=_f(request.form.get("mortality")); close=op-mort
    ec_o=_f(request.form.get("egg_open_crates")); ep_o=_f(request.form.get("egg_open_pieces")); ec_p=_f(request.form.get("egg_produced_crates")); ep_p=_f(request.form.get("egg_produced_pieces"))
    total_open=ec_o*30+ep_o; total_prod=ec_p*30+ep_p; total_close=total_open+total_prod; close_c=int(total_close//30); close_p=int(total_close%30)
    conn.execute("INSERT INTO daily_reports (farm_id,batch_id,date,opening_stock,mortality,closing_stock,feed_name,feed_bags,egg_open_crates,egg_open_pieces,egg_produced_crates,egg_produced_pieces,egg_close_crates,egg_close_pieces,medication,activities,notes,created_by) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?,?)",(fid,bid,today_str(),op,mort,close,request.form.get("feed_name"),_f(request.form.get("feed_bags")),ec_o,ep_o,ec_p,ep_p,close_c,close_p,request.form.get("medication"),request.form.get("activities"),request.form.get("notes"),session.get('name')))
    if bid: conn.execute("UPDATE batches SET current_stock=? WHERE id=?",(close,bid))
    if request.form.get("activities"): conn.execute("INSERT INTO activities (farm_id,date,category,description,done_by) VALUES (?,?,?,?,?)",(fid,today_str(),'General',request.form.get("activities"),session.get('name')))
    if request.form.get("medication"): conn.execute("INSERT INTO medications (farm_id,batch_id,date,drug,dosage,reason) VALUES (?,?,?,?,?,?)",(fid,bid,today_str(),request.form.get("medication"),'As directed','Daily medication'))
    if _f(request.form.get("feed_bags"))>0: conn.execute("INSERT INTO feed_stock (farm_id,feed_name,qty_in,qty_out,date,note) VALUES (?,?,?,?,?,?)",(fid,request.form.get("feed_name"),0,_f(request.form.get("feed_bags")),today_str(),'Daily feeding'))
    conn.commit(); return redirect(f"/farm-view/{fid}")

# FRESH BATCH 3 - Requests & Approvals & Directives
def ensure_req_tables():
    conn=get_db()
    conn.execute("""CREATE TABLE IF NOT EXISTS requests (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, req_type TEXT, title TEXT, amount REAL DEFAULT 0, details TEXT, notes TEXT, status TEXT DEFAULT 'Pending Supervisor', created_by TEXT, created_role TEXT, supervisor_note TEXT, md_note TEXT, date TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS directives (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, from_role TEXT, to_role TEXT, message TEXT, date TEXT, created_by TEXT)""")
    conn.execute("""CREATE TABLE IF NOT EXISTS period_reports (id INTEGER PRIMARY KEY AUTOINCREMENT, farm_id INTEGER, period_type TEXT, title TEXT, content TEXT, status TEXT DEFAULT 'Sent to Supervisor', created_by TEXT, supervisor_note TEXT, md_note TEXT, date TEXT)""")
    conn.commit()

@app.route("/requests/<int:fid>")
def requests_page(fid):
    if not login_required(): return redirect("/login")
    ensure_req_tables(); conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone()
    reqs=conn.execute("SELECT * FROM requests WHERE farm_id=? ORDER BY id DESC",(fid,)).fetchall()
    dirs=conn.execute("SELECT * FROM directives WHERE farm_id=? ORDER BY id DESC LIMIT 10",(fid,)).fetchall()
    preps=conn.execute("SELECT * FROM period_reports WHERE farm_id=? ORDER BY id DESC LIMIT 10",(fid,)).fetchall()
    role=session.get('role')
    def req_actions(r):
        if r['status']=='Pending Supervisor' and role=='Supervisor':
            return f"<form method='post' action='/act-request/{r['id']}' style='display:inline'><input name='note' placeholder='Supervisor note' required><button name='action' value='approve_sup'>Approve → MD/CEO</button> <button name='action' value='reject' class='red'>Reject</button></form>"
        if r['status']=='Pending MD/CEO' and role=='MD/CEO':
            return f"<form method='post' action='/act-request/{r['id']}' style='display:inline'><input name='note' placeholder='MD/CEO note' required><button name='action' value='approve_md'>Approve Final ✅</button> <button name='action' value='reject' class='red'>Reject</button></form>"
        return f"<span class='muted'>{r['status']}</span>"
    req_rows="".join([f"<tr><td>{r['date']}</td><td><b>{r['req_type']}</b><br>{r['title']}</td><td>{r['amount']}</td><td>{r['details']}<br><small>Notes: {r['notes']}</small><br><small>Sup: {r['supervisor_note'] or ''} | MD: {r['md_note'] or ''}</small></td><td>{r['created_by']} ({r['created_role']})</td><td>{req_actions(r)}</td></tr>" for r in reqs]) or "<tr><td colspan='6'>No requests yet.</td></tr>"
    dir_rows="".join([f"<tr><td>{d['date']}</td><td>{d['from_role']} → {d['to_role']}</td><td>{d['message']}</td><td>{d['created_by']}</td></tr>" for d in dirs]) or "<tr><td colspan='4'>No directives yet.</td></tr>"
    prep_rows="".join([f"<tr><td>{p['date']}</td><td>{p['period_type']} - {p['title']}</td><td>{p['content'][:120]}</td><td>{p['status']}<br><small>Sup: {p['supervisor_note'] or ''} | MD: {p['md_note'] or ''}</small></td><td>{prep_actions(p, role) if True else ''}</td></tr>" for p in preps]) or "<tr><td colspan='5'>No period reports yet.</td></tr>"
    _req_form = f"""<div class='card'><b>➕ New Request (Manager only)</b><form method='post' action='/create-request'><input type='hidden' name='farm_id' value='{fid}'><label>Type</label><select name='req_type'><option>Budget</option><option>Purchase</option><option>Expense</option><option>Other</option></select><label>Title</label><input name='title' placeholder='e.g. Buy 50 bags New Hope feed' required><label>Amount (₦)</label><input name='amount' type='number' step='any' value='0'><label>Details</label><textarea name='details' rows='2'></textarea><label>Your Notes</label><textarea name='notes' rows='2'></textarea><button>Send to Supervisor</button></form></div>""" if role=='Manager' else ""
    _prep_form = f"""<div class='card'><b>📊 Send Period Report (Manager to Supervisor)</b><form method='post' action='/create-period-report'><input type='hidden' name='farm_id' value='{fid}'><label>Period</label><select name='period_type'><option>End of Day</option><option>End of Week</option><option>End of Month</option><option>End of Quarter</option><option>End of Year</option></select><label>Title</label><input name='title' required><label>Report Content</label><textarea name='content' rows='4' required></textarea><button>Send to Supervisor</button></form></div>""" if role=='Manager' else ""
    _dir_form = f"""<div class='card'><b>📣 Give Directive / Recommendation</b><form method='post' action='/create-directive'><input type='hidden' name='farm_id' value='{fid}'><label>To</label><select name='to_role'><option>Supervisor</option><option>Manager</option></select><label>Message</label><textarea name='message' rows='2' required></textarea><button>Send Directive</button></form></div>""" if role in ['MD/CEO','Supervisor'] else ""
    return STYLE+top(f"Requests - {farm['name']}")+f"""<div class='card'><b>Workflow:</b> Manager → Supervisor → MD/CEO <a href='/farm-view/{fid}'><button class='grey'>Back to Farm</button></a></div>{_req_form}{_prep_form}{_dir_form}<div class='card'><b>📝 Requests ({len(reqs)})</b><table><tr><th>Date</th><th>Request</th><th>Amount</th><th>Details / Notes</th><th>From</th><th>Action</th></tr>{req_rows}</table></div><div class='card'><b>📊 Period Reports ({len(preps)}) — Manager → Supervisor → MD/CEO</b><table><tr><th>Date</th><th>Report</th><th>Content</th><th>Status</th><th>Action</th></tr>{prep_rows}</table></div><div class='card'><b>📣 Directives / Recommendations</b><table><tr><th>Date</th><th>From → To</th><th>Message</th><th>By</th></tr>{dir_rows}</table></div>"""+end()

def prep_actions(p, role):
    if p['status']=='Sent to Supervisor' and role=='Supervisor':
        return f"<form method='post' action='/act-period/{p['id']}'><input name='note' placeholder='Supervisor note' required><button name='action' value='forward'>Proof & Forward to MD/CEO</button> <button name='action' value='reject' class='red'>Reject</button></form>"
    if p['status']=='Sent to MD/CEO' and role=='MD/CEO':
        return f"<form method='post' action='/act-period/{p['id']}'><input name='note' placeholder='MD/CEO note' required><button name='action' value='approve'>Acknowledge ✅</button></form>"
    return ""

@app.route("/create-request", methods=["POST"])
def create_request():
    if session.get('role')!='Manager': return redirect("/farm")
    ensure_req_tables(); conn=get_db()
    conn.execute("INSERT INTO requests (farm_id,req_type,title,amount,details,notes,status,created_by,created_role,date) VALUES (?,?,?,?,?,?,?,?,?,?)",(request.form.get("farm_id"),request.form.get("req_type"),request.form.get("title"),_f(request.form.get("amount")),request.form.get("details"),request.form.get("notes"),'Pending Supervisor',session.get('name'),session.get('role'),today_str())); conn.commit(); return redirect(f"/requests/{request.form.get('farm_id')}")

@app.route("/act-request/<int:rid>", methods=["POST"])
def act_request(rid):
    ensure_req_tables(); conn=get_db(); r=conn.execute("SELECT * FROM requests WHERE id=?",(rid,)).fetchone(); act=request.form.get("action"); note=request.form.get("note","")
    if act=='approve_sup' and session.get('role')=='Supervisor':
        conn.execute("UPDATE requests SET status='Pending MD/CEO', supervisor_note=? WHERE id=?",(note,rid))
    elif act=='approve_md' and session.get('role')=='MD/CEO':
        conn.execute("UPDATE requests SET status='Approved', md_note=? WHERE id=?",(note,rid))
    elif act=='reject' and session.get('role') in ['Supervisor','MD/CEO']:
        if session.get('role')=='Supervisor': conn.execute("UPDATE requests SET status='Rejected by Supervisor', supervisor_note=? WHERE id=?",(note,rid))
        else: conn.execute("UPDATE requests SET status='Rejected by MD/CEO', md_note=? WHERE id=?",(note,rid))
    conn.commit(); return redirect(f"/requests/{r['farm_id']}")

@app.route("/create-directive", methods=["POST"])
def create_directive():
    if session.get('role') not in ['MD/CEO','Supervisor']: return redirect("/farm")
    ensure_req_tables(); conn=get_db()
    conn.execute("INSERT INTO directives (farm_id,from_role,to_role,message,date,created_by) VALUES (?,?,?,?,?,?)",(request.form.get("farm_id"),session.get('role'),request.form.get("to_role"),request.form.get("message"),today_str(),session.get('name'))); conn.commit(); return redirect(f"/requests/{request.form.get('farm_id')}")

@app.route("/create-period-report", methods=["POST"])
def create_period_report():
    if session.get('role')!='Manager': return redirect("/farm")
    ensure_req_tables(); conn=get_db()
    conn.execute("INSERT INTO period_reports (farm_id,period_type,title,content,status,created_by,date) VALUES (?,?,?,?,?,?,?)",(request.form.get("farm_id"),request.form.get("period_type"),request.form.get("title"),request.form.get("content"),'Sent to Supervisor',session.get('name'),today_str())); conn.commit(); return redirect(f"/requests/{request.form.get('farm_id')}")

@app.route("/act-period/<int:pid>", methods=["POST"])
def act_period(pid):
    ensure_req_tables(); conn=get_db(); p=conn.execute("SELECT * FROM period_reports WHERE id=?",(pid,)).fetchone(); act=request.form.get("action"); note=request.form.get("note","")
    if act=='forward' and session.get('role')=='Supervisor': conn.execute("UPDATE period_reports SET status='Sent to MD/CEO', supervisor_note=? WHERE id=?",(note,pid))
    elif act=='reject' and session.get('role')=='Supervisor': conn.execute("UPDATE period_reports SET status='Rejected by Supervisor', supervisor_note=? WHERE id=?",(note,pid))
    elif act=='approve' and session.get('role')=='MD/CEO': conn.execute("UPDATE period_reports SET status='Acknowledged by MD/CEO', md_note=? WHERE id=?",(note,pid))
    conn.commit(); return redirect(f"/requests/{p['farm_id']}")

# FRESH BATCH 4 - Stores + Print
@app.route("/stores/<int:fid>")
def stores_page(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone()
    feeds=conn.execute("SELECT * FROM feed_stock WHERE farm_id=? ORDER BY id DESC LIMIT 20",(fid,)).fetchall()
    # Feed balance
    feed_in=sum(float(safe(f,'qty_in') or 0) for f in feeds); feed_out=sum(float(safe(f,'qty_out') or 0) for f in feeds); feed_bal=feed_in-feed_out
    feed_rows="".join([f"<tr><td>{f['date']}</td><td>{f['feed_name']}</td><td>{f['qty_in']}</td><td>{f['qty_out']}</td><td>{f['note']}</td></tr>" for f in feeds]) or "<tr><td colspan='5'>No feed records yet.</td></tr>"
    # Egg balance from daily_reports
    reps=conn.execute("SELECT * FROM daily_reports WHERE farm_id=? ORDER BY id DESC LIMIT 10",(fid,)).fetchall()
    last_rep=reps[0] if reps else None
    egg_bal_c = last_rep['egg_close_crates'] if last_rep else 0; egg_bal_p = last_rep['egg_close_pieces'] if last_rep else 0
    role=session.get('role')
    _feed_form = f"""<div class='card'><b>➕ Add Feed Stock (Manager)</b><form method='post' action='/add-feed'><input type='hidden' name='farm_id' value='{fid}'><label>Feed Name</label><input name='feed_name' value='New Hope feed' required><label>Bags Added</label><input name='qty' type='number' step='any' value='0' required><label>Note</label><input name='note' placeholder='e.g. Bought from supplier'><button>Add Feed</button></form></div>""" if role=='Manager' else ""
    return STYLE+top(f"Stores - {farm['name']}")+f"""<div class='card'><b>🏪 Farm Stores</b> <a href='/farm-view/{fid}'><button class='grey'>Back to Farm</button></a><a href='/print-report/{fid}' target='_blank'><button>🖨️ Print Daily Report</button></a><div class='grid'><div class='stat'>Feed Balance<br><b>{feed_bal} bags</b><br><small>In {feed_in} - Out {feed_out}</small></div><div class='stat'>Egg Balance<br><b>{egg_bal_c} crates + {egg_bal_p} eggs</b><br><small>From last report</small></div></div></div>{_feed_form}<div class='card'><b>🌾 Feed Store — Last 20</b><table><tr><th>Date</th><th>Feed</th><th>In</th><th>Out (Feeding)</th><th>Note</th></tr>{feed_rows}</table></div><div class='card'><b>🥚 Egg Production — Last 10 Reports</b><table><tr><th>Date</th><th>Opening</th><th>Produced</th><th>Closing</th></tr>{''.join([f"<tr><td>{r['date']}</td><td>{r['egg_open_crates']} crates + {r['egg_open_pieces']}</td><td>{r['egg_produced_crates']} crates + {r['egg_produced_pieces']}</td><td><b>{r['egg_close_crates']} crates + {r['egg_close_pieces']}</b></td></tr>" for r in reps]) or '<tr><td colspan=4>No egg reports</td></tr>'}</table></div>"""+end()

@app.route("/add-feed", methods=["POST"])
def add_feed():
    if session.get('role')!='Manager': return redirect("/farm")
    conn=get_db(); fid=request.form.get("farm_id")
    conn.execute("INSERT INTO feed_stock (farm_id,feed_name,qty_in,qty_out,date,note) VALUES (?,?,?,?,?,?)",(fid,request.form.get("feed_name"),_f(request.form.get("qty")),0,today_str(),request.form.get("note"))); conn.commit(); return redirect(f"/stores/{fid}")

@app.route("/print-report/<int:fid>")
def print_report(fid):
    if not login_required(): return redirect("/login")
    conn=get_db(); farm=conn.execute("SELECT * FROM farms WHERE id=?",(fid,)).fetchone()
    r=conn.execute("SELECT * FROM daily_reports WHERE farm_id=? ORDER BY date DESC, id DESC LIMIT 1",(fid,)).fetchone()
    if not r: return STYLE+f"<div class='card'>No report yet for {farm['name']}. <a href='/farm-view/{fid}'>Back</a></div>"
    return f"""<html><head><title>Daily Farm Report - {farm['name']}</title><style>body{{font-family:Georgia,serif;max-width:700px;margin:20px auto;padding:20px}} h1{{text-align:center}} h2{{border-bottom:2px solid #14532d}} @media print{{button{{display:none}}}}</style></head><body><button onclick='window.print()'>🖨️ Print</button><h1>DAILY FARM REPORT</h1><p style='text-align:center'><b>{farm['name']} — {farm['location']}</b><br>Date: {r['date']}</p><h2>1. Feeding</h2><p>The birds were fed with {r['feed_bags']} bags of {r['feed_name']} during the day.</p><h2>2. Bird Stock Record</h2><p>Opening Stock: {r['opening_stock']}<br>Mortality: {r['mortality']}<br><b>Closing Stock: {r['closing_stock']}</b></p><h2>3. Other Farm Activities and Matters</h2><p>{r['activities'] or 'No activities recorded.'}</p><h2>4. Egg Production</h2><p>Opening Stock: {r['egg_open_crates']} crates and {r['egg_open_pieces']} eggs.<br>Daily Production: {r['egg_produced_crates']} crates and {r['egg_produced_pieces']} eggs.<br><b>Closing Stock: {r['egg_close_crates']} crates and {r['egg_close_pieces']} eggs.</b></p><h2>5. Medication</h2><p>{r['medication'] or 'No medication.'}</p><hr><p><b>Notes:</b> {r['notes'] or ''}<br><b>Reported by:</b> {r['created_by']}</p><br><br><p>Manager Signature: ___________________ &nbsp;&nbsp; Supervisor Signature: ___________________</p></body></html>"""

# FRESH BATCH 5 - Supervisor Dashboard
@app.route("/supervisor")
def supervisor_dash():
    if not login_required(): return redirect("/login")
    if session.get('role') not in ['Supervisor','MD/CEO']: return STYLE+top("Supervisor")+f"<div class='card'><b>Only Supervisor & MD/CEO can view this dashboard.</b><br><a href='/farm'>Back</a></div>"+end()
    ensure_req_tables(); conn=get_db()
    farms=conn.execute("SELECT * FROM farms ORDER BY id DESC").fetchall()
    # Pending for Supervisor
    pend_req=conn.execute("SELECT * FROM requests WHERE status='Pending Supervisor' ORDER BY id DESC").fetchall()
    pend_period=conn.execute("SELECT * FROM period_reports WHERE status='Sent to Supervisor' ORDER BY id DESC").fetchall()
    # For MD/CEO, also show Pending MD/CEO
    pend_md_req=conn.execute("SELECT * FROM requests WHERE status='Pending MD/CEO' ORDER BY id DESC").fetchall() if session.get('role')=='MD/CEO' else []
    pend_md_period=conn.execute("SELECT * FROM period_reports WHERE status='Sent to MD/CEO' ORDER BY id DESC").fetchall() if session.get('role')=='MD/CEO' else []
    # Today's reports
    today_reps=conn.execute("SELECT * FROM daily_reports WHERE date=? ORDER BY id DESC",(today_str(),)).fetchall()
    # Farm name lookup
    fmap={f['id']: f['name'] for f in farms}
    def req_card(r, label):
        return f"<tr><td>{r['date']}</td><td>{fmap.get(r['farm_id'],'Farm '+str(r['farm_id']))}</td><td><b>{r['req_type']}</b> - {r['title']}</td><td>{r['amount']}</td><td>{r['created_by']}</td><td><a href='/requests/{r['farm_id']}'><button>{label}</button></a></td></tr>"
    pend_rows="".join([req_card(r,'Review →') for r in pend_req]) or "<tr><td colspan='6'>No requests waiting for Supervisor. All clear ✅</td></tr>"
    pend_p_rows="".join([f"<tr><td>{p['date']}</td><td>{fmap.get(p['farm_id'],'')}</td><td>{p['period_type']} - {p['title']}</td><td>{p['created_by']}</td><td><a href='/requests/{p['farm_id']}'><button>Proof →</button></a></td></tr>" for p in pend_period]) or "<tr><td colspan='5'>No period reports waiting. All clear ✅</td></tr>"
    md_rows="".join([req_card(r,'Approve Final →') for r in pend_md_req]) if pend_md_req else ""
    md_p_rows="".join([f"<tr><td>{p['date']}</td><td>{fmap.get(p['farm_id'],'')}</td><td>{p['period_type']} - {p['title']}</td><td>{p['created_by']}</td><td><a href='/requests/{p['farm_id']}'><button>Acknowledge →</button></a></td></tr>" for p in pend_md_period]) if pend_md_period else ""
    today_rows="".join([f"<tr><td>{fmap.get(r['farm_id'],'')}</td><td>Open {r['opening_stock']} - Mort {r['mortality']} = <b>{r['closing_stock']}</b></td><td>{r['feed_bags']} bags {r['feed_name']}</td><td>{r['egg_produced_crates']} crates + {r['egg_produced_pieces']}</td><td>{r['created_by']}</td></tr>" for r in today_reps]) or "<tr><td colspan='5'>No Daily Report today yet.</td></tr>"
    farm_cards="".join([f"<div class='card'><b>🌾 {f['name']}</b> — {f['farm_type']}<br><a href='/farm-view/{f['id']}'><button>Open Farm</button></a> <a href='/requests/{f['id']}'><button class='grey'>Requests</button></a> <a href='/stores/{f['id']}'><button class='grey'>Stores</button></a></div>" for f in farms])
    _md_section = f"<div class='card' style='border:2px solid #dc2626'><b>🔴 Waiting For MD/CEO Final Approval ({len(pend_md_req)} requests, {len(pend_md_period)} reports)</b><table><tr><th>Date</th><th>Farm</th><th>Request</th><th>Amount</th><th>From</th><th>Action</th></tr>{md_rows or '<tr><td colspan=6>No MD/CEO items</td></tr>'}</table><br><table><tr><th>Date</th><th>Farm</th><th>Report</th><th>From</th><th>Action</th></tr>{md_p_rows or '<tr><td colspan=5>No MD/CEO reports</td></tr>'}</table></div>" if session.get('role')=='MD/CEO' else ""
    title = "Supervisor Dashboard" if session.get('role')=='Supervisor' else "MD/CEO Dashboard"
    return STYLE+top(title)+f"""<div class='card'><h2>👀 {title}</h2><p class='muted'>Your job: Proof everything, approve or reject with notes, forward to MD/CEO. You do NOT enter Daily Reports.</p><div class='grid'><div class='stat'>Waiting For You<br><b>{len(pend_req)} Requests</b></div><div class='stat'>Reports To Proof<br><b>{len(pend_period)}</b></div><div class='stat'>Today's Daily Reports<br><b>{len(today_reps)}</b></div></div></div><div class='card' style='border:2px solid #f59e0b'><b>🟡 Waiting For Supervisor — Requests ({len(pend_req)})</b><table><tr><th>Date</th><th>Farm</th><th>Request</th><th>Amount</th><th>From</th><th>Action</th></tr>{pend_rows}</table></div><div class='card' style='border:2px solid #f59e0b'><b>🟡 Waiting For Supervisor — Period Reports To Proof ({len(pend_period)})</b><table><tr><th>Date</th><th>Farm</th><th>Report</th><th>From</th><th>Action</th></tr>{pend_p_rows}</table></div>{_md_section}<div class='card'><b>📋 Today's Daily Reports (All Farms) — Manager entered, you proof</b><table><tr><th>Farm</th><th>Bird Stock</th><th>Feeding</th><th>Eggs</th><th>By</th></tr>{today_rows}</table></div><h3>All Farms</h3>{farm_cards}"""+end()

# FRESH BATCH 6 - Manager Dashboard
@app.route("/manager")
def manager_dash():
    if not login_required(): return redirect("/login")
    if session.get('role') not in ['Manager','Supervisor','MD/CEO']: return redirect("/farm")
    ensure_req_tables(); conn=get_db()
    farms=conn.execute("SELECT * FROM farms ORDER BY id DESC").fetchall()
    me=session.get('name')
    # My requests
    my_reqs=conn.execute("SELECT * FROM requests WHERE created_by=? ORDER BY id DESC LIMIT 10",(me,)).fetchall()
    # If Manager is 'Manager' generic, also show all recent (since demo uses same name)
    if not my_reqs: my_reqs=conn.execute("SELECT * FROM requests ORDER BY id DESC LIMIT 10").fetchall()
    # Today's reports
    today_reps=conn.execute("SELECT * FROM daily_reports WHERE date=? ORDER BY id DESC",(today_str(),)).fetchall()
    # Feed balance
    feeds=conn.execute("SELECT * FROM feed_stock").fetchall()
    feed_in=sum(float(safe(f,'qty_in') or 0) for f in feeds); feed_out=sum(float(safe(f,'qty_out') or 0) for f in feeds); feed_bal=feed_in-feed_out
    # My period reports
    my_preps=conn.execute("SELECT * FROM period_reports ORDER BY id DESC LIMIT 5").fetchall()
    fmap={f['id']: f['name'] for f in farms}
    req_rows="".join([f"<tr><td>{r['date']}</td><td>{fmap.get(r['farm_id'],'')}</td><td><b>{r['req_type']}</b> - {r['title']}</td><td>{r['amount']}</td><td><b>{r['status']}</b><br><small>Sup: {r['supervisor_note'] or '-'} | MD: {r['md_note'] or '-'}</small></td><td><a href='/requests/{r['farm_id']}'><button class='grey'>View</button></a></td></tr>" for r in my_reqs]) or "<tr><td colspan='6'>No requests yet. Create your first request below.</td></tr>"
    today_rows="".join([f"<tr><td>{fmap.get(r['farm_id'],'')}</td><td>Open {r['opening_stock']} - Mort {r['mortality']} = <b>{r['closing_stock']}</b></td><td>{r['feed_bags']} bags</td><td>{r['egg_produced_crates']} crates + {r['egg_produced_pieces']}</td></tr>" for r in today_reps]) or "<tr><td colspan='4'>No Daily Report today yet — enter one now below.</td></tr>"
    prep_rows="".join([f"<tr><td>{p['date']}</td><td>{p['period_type']} - {p['title']}</td><td>{p['status']}</td></tr>" for p in my_preps]) or "<tr><td colspan='3'>No period reports yet.</td></tr>"
    farm_cards="".join([f"<div class='card'><b>🌾 {f['name']}</b> — {f['farm_type']}<br><a href='/farm-view/{f['id']}'><button>Open Farm</button></a> <a href='/daily-report/{f['id']}'><button>➕ Daily Report</button></a> <a href='/requests/{f['id']}'><button class='grey'>Requests</button></a> <a href='/stores/{f['id']}'><button class='grey'>Stores</button></a></div>" for f in farms])
    _today_alert = f"<div class='card' style='border:2px solid #16a34a'><b>✅ Today's Daily Report Done ({len(today_reps)} report(s))</b></div>" if today_reps else f"<div class='card' style='border:2px solid #dc2626'><b>⚠️ No Daily Report Yet Today — Enter it now!</b><br><p class='muted'>Supervisor is waiting to proof it.</p></div>"
    return STYLE+top("Manager Dashboard")+f"""<div class='card'><h2>👨‍🌾 Manager Dashboard — {me}</h2><p class='muted'>Your job: Daily operation entries, run operations, prepare Budget / Purchase / Expense requests, send End of Day / Week / Month reports to Supervisor.</p><div class='grid'><div class='stat'>Feed Balance<br><b>{feed_bal} bags</b></div><div class='stat'>My Requests<br><b>{len(my_reqs)}</b></div><div class='stat'>Today's Reports<br><b>{len(today_reps)}</b></div></div></div>{_today_alert}<div class='card'><b>📝 My Requests — Latest 10</b><table><tr><th>Date</th><th>Farm</th><th>Request</th><th>Amount</th><th>Status / Notes</th><th>Action</th></tr>{req_rows}</table></div><div class='card'><b>📋 Today's Daily Reports</b><table><tr><th>Farm</th><th>Bird Stock</th><th>Feeding</th><th>Eggs</th></tr>{today_rows}</table></div><div class='card'><b>📊 My Period Reports</b><table><tr><th>Date</th><th>Report</th><th>Status</th></tr>{prep_rows}</table></div><h3>My Farms — Enter Daily Work Here</h3>{farm_cards}"""+end()

@app.route("/admin")
def admin_page():
    import sqlite3, os
    if request.args.get("key") != "omeyi-admin-123":
        return STYLE+top("Omeyi Admin")+"""<div class='card'><h2>🔐 Omeyi Admin</h2><p>Add <b>?key=omeyi-admin-123</b> to the end of the link.</p><p>Example: /admin?key=omeyi-admin-123</p></div>"""
    db = "production.db"
    con = sqlite3.connect(db); con.row_factory = sqlite3.Row
    tables = con.execute("SELECT name FROM sqlite_master WHERE type='table' ORDER BY name").fetchall()
    rows = ""
    for t in tables:
        n = con.execute(f"SELECT COUNT(*) c FROM \"{t['name']}\"").fetchone()["c"]
        rows += f"<tr><td>{t['name']}</td><td><b>{n}</b></td><td><a href='/admin/download?key=omeyi-admin-123'>Download DB</a></td></tr>"
    con.close()
    return STYLE+top("Omeyi Admin")+f"""<div class='card'><h2>👑 Omeyi Admin - Backend Access</h2><p>Database: <b>{db}</b> | Size: <b>{os.path.getsize(db)//1024} KB</b></p><table><tr><th>Table</th><th>Rows</th><th>Action</th></tr>{rows}</table><p><a href='/'>← Back to Home</a></p></div>"""

@app.route("/omeyi-logo.png")
def omeyi_logo():
    return send_file(os.path.join(os.path.dirname(__file__), "omeyi-logo.png"), mimetype="image/png")

@app.route("/admin/download")
def admin_download():
    if request.args.get("key") != "omeyi-admin-123":
        return "Access denied - wrong key", 403
    return send_file("production.db", as_attachment=True, download_name="omeyi-production.db")

if __name__=="__main__": app.run(debug=True, port=5001)