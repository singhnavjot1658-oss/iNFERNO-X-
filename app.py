from flask import Flask, request, session, redirect, render_template_string
from datetime import datetime, timedelta
import secrets, string, requests, json

app = Flask(__name__)
app.secret_key = 'infernox_super_secret_key_2011'

# 🔥 Firebase URL (सुनिश्चित किया गया है कि आखिर में स्लैश न हो)
FIREBASE_URL = "https://inferno-x-default-rtdb.firebaseio.com"

def firebase_request(method, path, data=None):
    url = f"{FIREBASE_URL}/{path}.json"
    headers = {'Content-Type': 'application/json'}
    try:
        if method == 'GET': res = requests.get(url)
        elif method == 'PUT': res = requests.put(url, data=json.dumps(data), headers=headers)
        elif method == 'PATCH': res = requests.patch(url, data=json.dumps(data), headers=headers)
        
        # अगर Firebase परमिशन की वजह से ब्लॉक करेगा (Error 401)
        if res.status_code != 200:
            return {"error": f"Firebase Error Code: {res.status_code}. Please check Rules."}
        
        return res.json()
    except Exception as e:
        return {"error": f"Connection Failed: {str(e)}"}

# 🔥 डेटाबेस सेटअप फंक्शन (एडमिन न हो तो बनाएगा)
def init_db():
    admin = firebase_request('GET', 'users/2011')
    if not admin or "error" in admin:
        firebase_request('PUT', 'users/2011', {"username": "2011", "password": "2011", "role": "admin", "is_banned": 0})

# 🔥 MAGIC ROUTE (इसे एक बार वेबसाइट पर जरूर खोलें)
@app.route('/setup')
def setup():
    init_db()
    admin = firebase_request('GET', 'users/2011')
    if admin and "error" not in admin:
        return "✅ डेटाबेस सेट हो गया! अब <a href='/'>यहाँ क्लिक करके 2011/2011 से लॉगिन करें</a>"
    else:
        return f"❌ Firebase में एरर है: {admin.get('error', 'Unknown Error')}<br>कृपया Firebase Realtime Database के Rules में '.read': true और '.write': true करके Publish करें।"

HTML_TEMPLATE = """
<!DOCTYPE html>
<html>
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Inferno X</title>
    <style>
        * { box-sizing: border-box; }
        body { background-color: #050a12; color: #fff; font-family: sans-serif; margin: 0; padding: 15px; }
        .header { display: flex; justify-content: space-between; align-items: center; border-bottom: 2px solid #00e5ff; padding-bottom: 10px; margin-bottom: 20px; flex-wrap: wrap; gap: 10px; }
        h1 { color: #00e5ff; margin: 0; text-shadow: 0 0 10px #00e5ff; font-size: 24px; }
        .card { background: #0a121e; border: 1px solid #00e5ff; border-radius: 10px; padding: 20px; margin-bottom: 20px; }
        input { width: 100%; padding: 12px; margin: 10px 0; background: #111; border: 1px solid #333; color: #fff; border-radius: 5px; font-size: 16px; }
        button { background: #00e5ff; color: #000; border: none; padding: 12px 20px; font-weight: bold; cursor: pointer; border-radius: 5px; width: 100%; font-size: 16px; }
        table { width: 100%; border-collapse: collapse; margin-top: 20px; font-size: 14px; }
        th, td { padding: 12px; border-bottom: 1px solid #333; text-align: left; }
        th { background: #00e5ff; color: #000; }
        .active { color: #00ff00; font-weight: bold; } 
        .expired { color: #ff0000; font-weight: bold; }
        .login-wrapper { display: flex; justify-content: center; align-items: center; min-height: 80vh; width: 100%; }
        .login-box { width: 100%; max-width: 380px; text-align: center; }
        .flex-row { display: flex; gap: 20px; flex-wrap: wrap; }
        .flex-row .card { flex: 1; min-width: 100%; }
        @media(min-width: 768px) { .flex-row .card { min-width: 300px; } }
        .logout-btn { background: transparent; color: red; border: 1px solid red; padding: 8px 15px; width: auto; text-decoration: none; border-radius: 5px; font-size: 14px;}
        .error { color: #ff4444; background: #220000; padding: 10px; border-radius: 5px; border: 1px solid red; margin-bottom: 10px; font-size: 14px;}
    </style>
</head>
<body>
{% if not logged_in %}
    <div class="login-wrapper">
        <div class="card login-box">
            <h1 style="margin-bottom: 20px;">INFERNO X</h1>
            {% if error_msg %}
                <div class="error">{{ error_msg }}</div>
            {% endif %}
            <form method="POST">
                <input type="text" name="username" placeholder="Username" required>
                <input type="password" name="password" placeholder="Password" required>
                <button type="submit" name="login">LOGIN</button>
            </form>
        </div>
    </div>
{% else %}
    <div class="header">
        <h1>INFERNO X ({{ role | upper }})</h1>
        <div>User: {{ username }} | <a href="/logout" class="logout-btn">Logout</a></div>
    </div>
    <div class="flex-row">
        <div class="card">
            <h3 style="margin-top: 0;">Generate Key</h3>
            <form method="POST" action="/generate_key">
                <input type="number" name="hours" value="3" required>
                <button type="submit">Generate</button>
            </form>
        </div>
        {% if role == 'admin' %}
        <div class="card">
            <h3 style="margin-top: 0;">Create Reseller</h3>
            <form method="POST" action="/create_reseller">
                <input type="text" name="new_user" placeholder="Username" required>
                <input type="text" name="new_pass" placeholder="Password" required>
                <button type="submit">Create</button>
            </form>
        </div>
        {% endif %}
    </div>
    <div class="card">
        <h3 style="margin-top: 0;">Keys List</h3>
        <div style="overflow-x: auto;">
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
    </div>
    {% if role == 'admin' %}
    <div class="card">
        <h3 style="margin-top: 0;">Resellers</h3>
        <div style="overflow-x: auto;">
            <table>
                <tr><th>Username</th><th>Action</th></tr>
                {% for res in resellers %}
                <tr>
                    <td>{{ res.username }}</td>
                    <td><a href="/ban/{{ res.username }}"><button style="background:red; color:white; width:auto; padding: 5px 10px; font-size:12px;">Ban/Unban</button></a></td>
                </tr>
                {% endfor %}
            </table>
        </div>
    </div>
    {% endif %}
{% endif %}
</body>
</html>
"""

@app.route('/', methods=['GET', 'POST'])
def main_page():
    error_msg = None
    if request.method == 'POST' and 'login' in request.form:
        username = request.form['username']
        password = request.form['password']
        
        # अगर एडमिन से लॉगिन कर रहा है, तो पहले उसे डेटाबेस में बनाओ (अगर नहीं है तो)
        if username == '2011' and password == '2011':
            init_db()
            
        user = firebase_request('GET', f'users/{username}')
        
        # एरर हैंडलिंग (असली दिक्कत स्क्रीन पर दिखेगी)
        if not user:
            error_msg = "User not found in Database!"
        elif "error" in user:
            error_msg = user["error"]
        elif user.get('password') != password:
            error_msg = "Wrong Password!"
        elif user.get('is_banned') == 1:
            error_msg = "Account Banned!"
        else:
            session['username'] = user['username']
            session['role'] = user['role']
            return redirect('/')

    if not session.get('role'):
        return render_template_string(HTML_TEMPLATE, logged_in=False, error_msg=error_msg)

    all_keys = firebase_request('GET', 'keys') or {}
    keys = []
    if "error" not in all_keys:
        for k, v in all_keys.items():
            if session['role'] == 'admin' or v.get('created_by') == session['username']:
                v['license_key'] = k
                keys.append(v)
    keys.sort(key=lambda x: x.get('expires_at', ''), reverse=True)

    resellers = []
    if session['role'] == 'admin':
        all_users = firebase_request('GET', 'users') or {}
        if "error" not in all_users:
            for u, v in all_users.items():
                if v.get('role') == 'reseller':
                    resellers.append(v)

    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    return render_template_string(HTML_TEMPLATE, logged_in=True, keys=keys, resellers=resellers, now=now, username=session['username'], role=session['role'])

@app.route('/logout')
def logout():
    session.clear()
    return redirect('/')

@app.route('/generate_key', methods=['POST'])
def generate_key():
    if not session.get('role'): return redirect('/')
    hours = int(request.form['hours'])
    new_key = "INFERNO-" + ''.join(secrets.choice(string.ascii_uppercase + string.digits) for _ in range(6))
    
    key_data = {
        "duration_hours": hours,
        "expires_at": (datetime.now() + timedelta(hours=hours)).strftime('%Y-%m-%d %H:%M:%S'),
        "is_banned": 0,
        "created_by": session['username']
    }
    firebase_request('PUT', f'keys/{new_key}', key_data)
    return redirect('/')

@app.route('/create_reseller', methods=['POST'])
def create_reseller():
    if session.get('role') != 'admin': return "Denied"
    new_user = request.form['new_user']
    user_data = {"username": new_user, "password": request.form['new_pass'], "role": "reseller", "is_banned": 0}
    firebase_request('PUT', f'users/{new_user}', user_data)
    return redirect('/')

@app.route('/ban/<username>')
def ban(username):
    if session.get('role') != 'admin': return "Denied"
    user = firebase_request('GET', f'users/{username}')
    if user and "error" not in user:
        user['is_banned'] = 0 if user.get('is_banned') == 1 else 1
        firebase_request('PUT', f'users/{username}', user)
    return redirect('/')

@app.route('/api', methods=['POST'])
def api():
    key_str = request.form.get('key', '')
    key = firebase_request('GET', f'keys/{key_str}')
    
    if not key or "error" in key: return "status:failed|message:Invalid Key"
    if key.get('is_banned') == 1: return "status:failed|message:Banned"
    
    if datetime.now().strftime('%Y-%m-%d %H:%M:%S') > key['expires_at']:
        return "status:expired|message:Key Expired"
    return "status:success|message:Valid"

application = app

if __name__ == '__main__':
    app.run(debug=True)