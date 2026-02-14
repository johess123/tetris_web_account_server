from flask import Flask, request, jsonify
from flask_cors import CORS
from pymongo import MongoClient, DESCENDING
import json
import os
from dotenv import load_dotenv

load_dotenv()

# MongoDB 連線資訊
MONGO_URI = os.getenv("MONGO_URI")
DB_NAME = os.getenv("DB_NAME")
COLLECTION_NAME = os.getenv("COLLECTION_NAME")

def connectDB():
    try:
        # 加入連線逾時設定，避免卡死
        client = MongoClient(MONGO_URI, serverSelectionTimeoutMS=5000)
        db = client[DB_NAME]
        collection = db[COLLECTION_NAME]
        # 測試連線是否真的通
        client.admin.command('ping')
        print("MongoDB Connected Successfully!")
        return collection
    except Exception as e:
        print(f"Error connecting to MongoDB: {e}")
        exit(1)

app = Flask(__name__)
CORS(app) # 允許跨來源請求
user_col = connectDB()

# 確保名稱是唯一的
user_col.create_index("name", unique=True)

@app.route('/regist', methods=['POST'])
def regist():
    account = request.form.get('account')
    password = request.form.get('password')
    
    print(f"Attempting to register user: {account}")
    
    if not account or not password:
        return 'e'
    
    # 檢查玩家是否已存在
    if user_col.find_one({"name": account}):
        print(f"User {account} already exists.")
        return 'n'
    
    # 預設設定
    default_settings = {
        "Left": "left", "Right": "right", "Down": "down", "Drop": "space",
        "Rotate-Right": "z", "Rotate-Left": "x",
        "Leftj": "0", "Rightj": "1", "Downj": "2", "Dropj": "3",
        "Rotate-Rightj": "4", "Rotate-Leftj": "5",
        "show_preview": "1"
    }
    
    new_user = {
        "name": account,
        "password": password,
        "best_score": 0,
        "win": 0,
        "lose": 0,
        "tie": 0,
        "settings": default_settings
    }
    
    try:
        result = user_col.insert_one(new_user)
        print(f"User {account} successfully created in MongoDB with ID: {result.inserted_id}")
        return 'y'
    except Exception as e:
        print(f"Insert Error: {e}")
        return 'e'

@app.route('/login', methods=['POST'])
def login():
    account = request.form.get('account')
    password = request.form.get('password')
    
    print(f"Login attempt for: {account}")
    
    if not account or not password:
        return 'e'
        
    user = user_col.find_one({"name": account, "password": password})
    if user:
        print(f"Login successful for user: {account}")
        return 'y'
    else:
        print(f"Login failed for user: {account}")
        return 'n'

@app.route('/get_score', methods=['POST'])
def get_score():
    account = request.form.get('account')
    user = user_col.find_one({"name": account})
    if not user:
        return jsonify({"error": "User not found"}), 404
        
    leaderboard_cursor = user_col.find().sort("best_score", DESCENDING).limit(5)
    leaderboard = list(leaderboard_cursor)
    
    # 確保數值正確轉為字串
    best = str(user.get('best_score', 0))
    win = str(user.get('win', 0))
    lose = str(user.get('lose', 0))
    tie = str(user.get('tie', 0))
    
    return_text = f"{best},{win},{lose},{tie},"
    
    leader_entries = []
    for entry in leaderboard:
        l_name = entry.get('name', 'Unknown')
        l_score = str(entry.get('best_score', 0))
        leader_entries.append(f"{l_name} {l_score}")
    
    return_text += ",".join(leader_entries)
    settings = user.get('settings', {})
    
    return jsonify({'return_text': return_text, 'settings': settings})

@app.route('/save_settings', methods=['POST'])
def save_settings():
    data = request.get_json()
    account = data.get('account')
    settings = data.get('settings')
    
    user_col.update_one(
        {"name": account},
        {"$set": {"settings": settings}}
    )
    return 't'

@app.route('/record', methods=['POST'])
def record():
    account = request.form.get('account')
    score = int(request.form.get('score', 0))
    win_lose = request.form.get('win_lose')
    
    user = user_col.find_one({"name": account})
    if not user:
        return 'n'
    
    old_score = int(user.get('best_score', 0))
    update_fields = {}
    
    if score > old_score:
        update_fields["best_score"] = score
        
    if win_lose == '1':
        update_fields["win"] = user.get('win', 0) + 1
    elif win_lose == '0':
        update_fields["tie"] = user.get('tie', 0) + 1
    else:
        update_fields["lose"] = user.get('lose', 0) + 1
        
    user_col.update_one({"name": account}, {"$set": update_fields})
    return 't'

if __name__ == '__main__':
    app.run(host="0.0.0.0", port=5001, debug=True, threaded=True)


