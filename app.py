from flask import Flask, request, session, redirect, render_template
from pymongo import MongoClient
from datetime import datetime, timedelta
import secrets, string, os

app = Flask(__name__, template_folder='.')
app.secret_key = 'infernox_super_secret_key_2011'

# MongoDB Connection (Vercel पर ENV variable सेट करना न भूलें)
MONGO_URI = os.environ.get("MONGO_URI", "YOUR_MONGO_DB_LINK_HERE")

try:
    client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
    db = client['infernox_db']
    users_col = db['users']
    keys_col = db['license_keys']
    
    if users_col.count_documents({"username": "2011"}) == 0:
        users_col.insert_one({"username": "2011", "password": "2011", "role": "admin", "is_banned": 0})
except Exception as e:
    print("DATABASE CONNECTION FAILED:", e)

@app.route('/', methods=['GET', 'POST'])
def main_page():
    # लॉगिन लॉजिक
    if request.method == 'POST' and 'login' in request.form:
        user = users_col.find_one({"username": request.form['username'], "password": request.form['password']})
        if user:
            if user.get('is_banned') == 1: return "Account Banned! <a href='/'>Back</a>"
            session['username'] = user['username']
            session['role'] = user['role']
        else:
            return "Invalid Credentials! <a href='/'>Try Again</a>"

    # अगर लॉगिन नहीं है, तो सिर्फ लॉगिन पेज दिखाओ
    if not session.get('role'):
        return render_template('index.html', logged_in=False)

    # अगर लॉगिन है, तो डैशबोर्ड का डेटा निकालो
    query = {} if session['role'] == 'admin' else {"created_by": session['username']}
    keys = list(keys_col.find(query).sort("_id", -1))
    resellers = list(users_col.find({"role": "reseller"})) if session['role'] == 'admin' else []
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
    
    keys_col.insert_one({
        "license_key": new_key, "duration_hours": hours,
        "expires_at": (datetime.now() + timedelta(hours=hours)).strftime('%Y-%m-%d %H:%M:%S'),
        "is_banned": 0, "created_by": session['username']
    })
    return redirect('/')

@app.route('/create_reseller', methods=['POST'])
def create_reseller():
    if session.get('role') != 'admin': return "Denied"
    users_col.insert_one({"username": request.form['new_user'], "password": request.form['new_pass'], "role": "reseller", "is_banned": 0})
    return redirect('/')

@app.route('/ban/<username>')
def ban(username):
    if session.get('role') != 'admin': return "Denied"
    user = users_col.find_one({"username": username})
    if user:
        users_col.update_one({"username": username}, {"$set": {"is_banned": 0 if user.get('is_banned') == 1 else 1}})
    return redirect('/')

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