from flask import Flask, request, session, redirect, render_template
from datetime import datetime, timedelta
import secrets, string, requests, json

app = Flask(__name__, template_folder='.')
app.secret_key = 'infernox_super_secret_key_2011'

# 🔥 तुम्हारा Firebase URL यहाँ फिक्स कर दिया गया है 🔥
FIREBASE_URL = "https://inferno-x-default-rtdb.firebaseio.com"

# Firebase में डेटा भेजने और लाने का फंक्शन
def firebase_request(method, path, data=None):
    url = f"{FIREBASE_URL}/{path}.json"
    headers = {'Content-Type': 'application/json'}
    try:
        if method == 'GET':
            res = requests.get(url)
        elif method == 'PUT':
            res = requests.put(url, data=json.dumps(data), headers=headers)
        elif method == 'PATCH':
            res = requests.patch(url, data=json.dumps(data), headers=headers)
        elif method == 'DELETE':
            res = requests.delete(url)
        return res.json()
    except Exception as e:
        print("Firebase Error:", e)
        return None

# डिफ़ॉल्ट एडमिन बनाएं (2011 / 2011)
def init_db():
    admin = firebase_request('GET', 'users/2011')
    if not admin:
        firebase_request('PUT', 'users/2011', {"username": "2011", "password": "2011", "role": "admin", "is_banned": 0})
init_db()

@app.route('/', methods=['GET', 'POST'])
def main_page():
    if request.method == 'POST' and 'login' in request.form:
        username = request.form['username']
        user = firebase_request('GET', f'users/{username}')
        
        if user and user.get('password') == request.form['password']:
            if user.get('is_banned') == 1: return "Account Banned! <a href='/'>Back</a>"
            session['username'] = user['username']
            session['role'] = user['role']
        else:
            return "Invalid Credentials! <a href='/'>Try Again</a>"

    if not session.get('role'):
        return render_template('index.html', logged_in=False)

    all_keys = firebase_request('GET', 'keys') or {}
    keys = []
    for k, v in all_keys.items():
        if session['role'] == 'admin' or v.get('created_by') == session['username']:
            v['license_key'] = k
            keys.append(v)
    keys.sort(key=lambda x: x.get('expires_at', ''), reverse=True)

    resellers = []
    if session['role'] == 'admin':
        all_users = firebase_request('GET', 'users') or {}
        for u, v in all_users.items():
            if v.get('role') == 'reseller':
                resellers.append(v)

    now = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
    return render_template('index.html', logged_in=True, keys=keys, resellers=resellers, now=now)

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
    if user:
        user['is_banned'] = 0 if user.get('is_banned') == 1 else 1
        firebase_request('PUT', f'users/{username}', user)
    return redirect('/')

# 🔥 API (APK के लिए)
@app.route('/api', methods=['POST'])
def api():
    key_str = request.form.get('key', '')
    key = firebase_request('GET', f'keys/{key_str}')
    
    if not key: return "status:failed|message:Invalid Key"
    if key.get('is_banned') == 1: return "status:failed|message:Banned"
    
    if datetime.now().strftime('%Y-%m-%d %H:%M:%S') > key['expires_at']:
        return "status:expired|message:Key Expired"
    return "status:success|message:Valid"

if __name__ == '__main__':
    app.run(debug=True)