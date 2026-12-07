from flask import Flask, request, session, redirect, render_template_string
from pymongo import MongoClient
from datetime import datetime, timedelta
import secrets, string

app = Flask(__name__)
app.secret_key = 'infernox_super_secret_key_2011'

# 🔥 यहाँ अपना MongoDB Connection String डालें 🔥
# (नीचे स्टेप 4 में बताया है इसे कैसे लेना है)
MONGO_URI = "mongodb+srv://your_username:your_password@cluster0.xxxxx.mongodb.net/?retryWrites=true&w=majority"
client = MongoClient(MONGO_URI)
db = client['infernox_db']
users_col = db['users']
keys_col = db['license_keys']

# डिफ़ॉल्ट एडमिन बनाएं (2011 / 2011)
if not users_col.find_one({"username": "2011"}):
    users_col.insert_one({"username": "2011", "password": "2011", "role": "admin", "is_banned": 0})

BASE_HTML = """
<!DOCTYPE html>
<html>
<head>
    <title>Inferno X</title>
    <style>
        body { background-color: #050a12; color: #fff; font-family: sans-serif; padding: 20px; }
        .header { border-bottom: 2px solid #00e5ff; padding-bottom: 10px; margin-bottom: 20px; }
        h1 { color: #00e5ff; margin: 0; text-shadow: 0 0 10px #00e5ff; }
        .card { background: #0a121e; border: 1px solid #00e5ff; border-radius: 10px; padding: 20px; margin-bottom: 20px; }
        input, select { width: 100%; padding: 10px; margin: 10px 0; background: #111; border: 1px solid #333; color: #fff; border-radius: 5px; }
        button { background: #00e5ff; color: #000; border: none; padding: 10px 20px; font-weight: bold; cursor: pointer; border-radius: 5px; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; }
        th, td { padding: 12px; text-align: left; border-bottom: 1px solid #333; }
        th { background: #00e5ff; color: #000; }
        .active { color: #00ff00; } .expired { color: #ff0000; }
    </style>
</head>
<body>
    <div class="header"><h1>INFERNO X</h1>
    {% if session.get('role') %}<a href="/logout" style="color:red;">Logout</a>{% endif %}
    </div>
    <div class="content">{% block content %}{% endblock %}</div>
</body>
</html>
"""

@app.route('/')
def home(): return redirect('/login')

@app.route('/login', methods=['GET', 'POST'])
def login():
    if request.method == 'POST':
        user = users_col.find_one({"username": request.form['username'], "password": request.form['password']})
        if user:
            if user.get('is_banned') == 1: return "Banned! <a href='/login'>Back</a>"
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect('/dashboard')
        return "Invalid! <a href='/login'>Back</a>"
    return render_template_string(BASE_HTML + """
        {% block content %}
        <div class="card" style="max-width: 400px; margin: auto; text-align: center;">
            <h2>System Login</h2>
            <form method="POST">
                <input type="text" name="username" placeholder="Username" required>
                <input type="password" name="password" placeholder="Password" required>
                <button type="submit" style="width: 100%;">LOGIN</button>
            </form>
        </div>{% endblock %}
    """)

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/login')

@app.route('/dashboard')
def dashboard():
    if not session.get('role'): return redirect('/login')
    
    query = {} if session['role'] == 'admin' else {"created_by": session['username']}
    keys = list(keys_col.find(query).sort("_id", -1))
    resellers = list(users_col.find({"role": "reseller"})) if session['role'] == 'admin' else []
    
    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    
    html = BASE_HTML + """
    {% block content %}
    <div style="display: flex; gap: 20px;">
        <div class="card" style="flex: 1;">
            <h2>Generate Key</h2>
            <form method="POST" action="/generate_key">
                <input type="number" name="hours" value="3" required>
                <button type="submit" style="width: 100%;">Generate</button>
            </form>
        </div>
        {% if session['role'] == 'admin' %}
        <div class="card" style="flex: 1;">
            <h2>Create Reseller</h2>
            <form method="POST" action="/create_reseller">
                <input type="text" name="new_user" placeholder="Username" required>
                <input type="text" name="new_pass" placeholder="Password" required>
                <button type="submit" style="width: 100%;">Create</button>
            </form>
        </div>
        {% endif %}
    </div>
    <div class="card">
        <h2>Keys List</h2>
        <table>
            <tr><th>Key</th><th>Expires At</th><th>Status</th></tr>
            {% for key in keys %}
            <tr>
                <td>{{ key.license_key }}</td>
                <td>{{ key.expires_at }}</td>
                <td>{% if key.expires_at < now %}<span class="expired">EXPIRED</span>{% else %}<span class="active">ACTIVE</span>{% endif %}</td>
            </tr>
            {% endfor %}
        </table>
    </div>
    {% if session['role'] == 'admin' %}
    <div class="card">
        <h2>Resellers</h2>
        <table>
            <tr><th>Username</th><th>Action</th></tr>
            {% for res in resellers %}
            <tr>
                <td>{{ res.username }}</td>
                <td><a href="/ban/{{ res.username }}"><button style="background:red; color:white;">Ban/Unban</button></a></td>
            </tr>
            {% endfor %}
        </table>
    </div>
    {% endif %}
    {% endblock %}
    """
    from jinja2 import Template
    return Template(html).render(keys=keys, resellers=resellers, now=now, session=session)

@app.route('/generate_key', methods=['POST'])
def generate_key():
    if not session.get('role'): return redirect('/login')
    hours = int(request.form['hours'])
    new_key = "INFERNO-" + ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
    
    keys_col.insert_one({
        "license_key": new_key, "duration_hours": hours,
        "expires_at": (datetime.now() + timedelta(hours=hours)).strftime('%Y-%m-%d %H:%M:%S'),
        "is_banned": 0, "created_by": session['username']
    })
    return redirect('/dashboard')

@app.route('/create_reseller', methods=['POST'])
def create_reseller():
    if session.get('role') != 'admin': return "Denied"
    users_col.insert_one({"username": request.form['new_user'], "password": request.form['new_pass'], "role": "reseller", "is_banned": 0})
    return redirect('/dashboard')

@app.route('/ban/<username>')
def ban(username):
    if session.get('role') != 'admin': return "Denied"
    user = users_col.find_one({"username": username})
    if user:
        users_col.update_one({"username": username}, {"$set": {"is_banned": 0 if user.get('is_banned') == 1 else 1}})
    return redirect('/dashboard')

# 🔥 API (जो APK इस्तेमाल करेगी) 🔥
@app.route('/api', methods=['POST'])
def api():
    key_str = request.form.get('key', '')
    key = keys_col.find_one({"license_key": key_str})
    
    if not key: return "status:failed|message:Invalid Key"
    if key.get('is_banned') == 1: return "status:failed|message:Banned"
    
    if datetime.now().strftime('%Y-%m-%d %H:%M:%S') > key['expires_at']:
        return "status:expired|message:Key Expired"
    return "status:success|message:Valid"

if __name__ == '__main__':
    app.run(debug=True)