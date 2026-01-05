"""
discord_server_monitor.py
Monitor Discord server members - CHỈ DÙNG CHO MỤC ĐÍCH HỌC TẬP
Selfbot vi phạm ToS Discord!
"""

import requests
import json
import time
import threading
from datetime import datetime
from flask import Flask, jsonify
import logging
import os
from dotenv import load_dotenv
load_dotenv()

# ==================== CẤU HÌNH ====================
DISCORD_TOKEN = os.getenv("token")  # THAY THẾ BẰNG TOKEN CỦA BẠN
CHECK_INTERVAL = 300  # 5 phút = 300 giây

# Danh sách server cần monitor
SERVERS_TO_MONITOR = {
    "lonelyhub": 1409783780217983029,
    "hnchub": 1385467307089723413,
    # Thêm server khác nếu cần: "tên_server": server_id
}

# ==================== DISCORD API FUNCTIONS ====================
DISCORD_API = "https://discord.com/api/v10"

def discord_login(token, bot=False):
    """
    Hàm login Discord - CHỈ DÙNG CHO MỤC ĐÍCH HỌC TẬP
    
    Args:
        token (str): Discord token
        bot (bool): True nếu là bot token
    
    Returns:
        dict: Thông tin đăng nhập
    """
    headers = {
        "Authorization": token,
        "Content-Type": "application/json"
    }
    
    try:
        # Kiểm tra token bằng cách lấy thông tin user
        response = requests.get(f"{DISCORD_API}/users/@me", headers=headers)
        
        if response.status_code != 200:
            return {
                "success": False,
                "error": f"HTTP {response.status_code}",
                "message": "Token không hợp lệ"
            }
        
        user_data = response.json()
        
        # Lấy danh sách server
        guilds_response = requests.get(f"{DISCORD_API}/users/@me/guilds", headers=headers)
        guilds_data = guilds_response.json() if guilds_response.status_code == 200 else []
        
        result = {
            "success": True,
            "user": {
                "id": user_data.get("id"),
                "username": user_data.get("username"),
                "discriminator": user_data.get("discriminator"),
                "avatar": user_data.get("avatar"),
                "bot": user_data.get("bot", False)
            },
            "guilds_count": len(guilds_data) if isinstance(guilds_data, list) else 0,
            "login_time": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            "token_type": "bot" if bot else "user"
        }
        
        print(f"[{datetime.now().strftime('%H:%M:%S')}] ✅ Đăng nhập thành công!")
        print(f"    👤 User: {result['user']['username']}#{result['user']['discriminator']}")
        print(f"    🏰 Số server: {result['guilds_count']}")
        
        return result
        
    except Exception as e:
        return {
            "success": False,
            "error": str(e),
            "message": "Lỗi kết nối đến Discord API"
        }

def check_server_members(token, server_id):
    """
    Kiểm tra số lượng thành viên trong server
    
    Args:
        token (str): Discord token
        server_id (str/int): ID của server
    
    Returns:
        dict: Thông tin server
    """
    headers = {
        "Authorization": token,
        "Content-Type": "application/json"
    }
    
    url = f"{DISCORD_API}/guilds/{server_id}"
    
    try:
        # Thêm with_counts để lấy approximate member count
        params = {"with_counts": "true"}
        response = requests.get(url, headers=headers, params=params)
        
        if response.status_code == 200:
            data = response.json()
            return {
                "success": True,
                "server_id": str(server_id),
                "server_name": data.get("name", "Unknown"),
                "icon": data.get("icon"),
                "total_members": data.get("approximate_member_count", 0),
                "online_members": data.get("approximate_presence_count", 0),
                "last_updated": datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            }
        elif response.status_code == 403:
            return {
                "success": False,
                "error": "Forbidden",
                "message": "Không có quyền truy cập server này"
            }
        elif response.status_code == 404:
            return {
                "success": False,
                "error": "Not Found",
                "message": "Không tìm thấy server"
            }
        else:
            return {
                "success": False,
                "error": f"HTTP {response.status_code}",
                "message": response.text[:100]
            }
            
    except Exception as e:
        return {
            "success": False,
            "error": str(e)
        }

# ==================== MONITOR SYSTEM ====================
class DiscordMonitor:
    def __init__(self, token, servers):
        self.token = token
        self.servers = servers
        self.data = {}
        self.running = False
        self.thread = None
        
        # Kiểm tra token
        print("=" * 50)
        print("🎮 DISCORD SERVER MONITOR")
        print("📚 CHỈ DÙNG CHO MỤC ĐÍCH HỌC TẬP")
        print("⚠️  Selfbot vi phạm ToS Discord!")
        print("=" * 50)
        
        login_result = discord_login(token)
        if not login_result["success"]:
            print(f"❌ Đăng nhập thất bại: {login_result.get('message')}")
            return
        
        print("✅ Sẵn sàng monitor servers!")
        
    def start_monitoring(self, interval=300):
        """Bắt đầu monitor"""
        if self.running:
            return
            
        self.running = True
        self.thread = threading.Thread(target=self._monitor_loop, args=(interval,), daemon=True)
        self.thread.start()
        print(f"🚀 Bắt đầu monitor {len(self.servers)} server (kiểm tra mỗi {interval} giây)")
        
    def stop_monitoring(self):
        """Dừng monitor"""
        self.running = False
        if self.thread:
            self.thread.join(timeout=2)
        print("🛑 Đã dừng monitor")
        
    def _monitor_loop(self, interval):
        """Vòng lặp monitor"""
        while self.running:
            self.check_all_servers()
            time.sleep(interval)
            
    def check_all_servers(self):
        """Kiểm tra tất cả server"""
        print(f"\n[{datetime.now().strftime('%Y-%m-%d %H:%M:%S')}] 📊 Đang kiểm tra servers...")
        
        for server_name, server_id in self.servers.items():
            try:
                result = check_server_members(self.token, server_id)
                
                if result["success"]:
                    self.data[server_name] = result
                    print(f"  ✅ {server_name}: {result['online_members']}/{result['total_members']} online")
                else:
                    print(f"  ❌ {server_name}: Lỗi - {result.get('error', 'Unknown')}")
                    
            except Exception as e:
                print(f"  ⚠️ {server_name}: Exception - {e}")
        
        print("=" * 50)
        
    def get_server_data(self, server_name=None):
        """Lấy dữ liệu server"""
        if server_name:
            return self.data.get(server_name)
        return self.data

# ==================== FLASK API ====================
app = Flask(__name__)
monitor = None

@app.route('/')
def home():
    return """
    <html>
    <head><title>Discord Server Monitor</title></head>
    <body style="font-family: Arial; padding: 20px; background: #2c2f33; color: white;">
        <h1>🎮 Discord Server Monitor</h1>
        <p><strong>Status:</strong> <span style="color: lightgreen;">Working</span></p>
        <p><strong>Endpoints:</strong></p>
        <ul>
            <li><a href="/lonelyhub" style="color: #7289da;">/lonelyhub</a> - LonelyHub Server</li>
            <li><a href="/hnchub" style="color: #7289da;">/hnchub</a> - HNCHub Server</li>
            <li><a href="/all" style="color: #7289da;">/all</a> - All Servers</li>
        </ul>
        <p><small>⚠️ Chỉ dùng cho mục đích học tập</small></p>
    </body>
    </html>
    """

@app.route('/lonelyhub')
def get_lonelyhub():
    if monitor:
        data = monitor.get_server_data("lonelyhub")
        if data:
            return jsonify(data)
    return jsonify({"error": "Server data not available"})

@app.route('/hnchub')
def get_hnchub():
    if monitor:
        data = monitor.get_server_data("hnchub")
        if data:
            return jsonify(data)
    return jsonify({"error": "Server data not available"})

@app.route('/all')
def get_all():
    if monitor:
        return jsonify(monitor.get_server_data())
    return jsonify({"error": "Monitor not initialized"})

@app.route('/health')
def health_check():
    return jsonify({
        "status": "running",
        "timestamp": datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
        "monitored_servers": list(SERVERS_TO_MONITOR.keys())
    })

def run_flask():
    """Chạy Flask API"""
    print("🌐 Khởi động Flask API tại http://localhost:5000")
    app.run(host='0.0.0.0', port=5000, debug=False, use_reloader=False)

# ==================== MAIN ====================
def main():
    global monitor
    
    # Khởi tạo monitor
    monitor = DiscordMonitor(DISCORD_TOKEN, SERVERS_TO_MONITOR)
    
    if not monitor.running:  # Nếu login thành công
        # Chạy Flask trong thread riêng
        flask_thread = threading.Thread(target=run_flask, daemon=True)
        flask_thread.start()
        
        time.sleep(2)  # Đợi Flask khởi động
        
        # Bắt đầu monitor
        monitor.start_monitoring(CHECK_INTERVAL)
        
        # Giữ chương trình chạy
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("\n👋 Đang dừng chương trình...")
            monitor.stop_monitoring()
            
    else:
        print("Không thể khởi động monitor. Kiểm tra token.")

if __name__ == "__main__":
    # Cài đặt logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(levelname)s - %(message)s'
    )
    
    # Kiểm tra token
    if DISCORD_TOKEN == "YOUR_DISCORD_TOKEN_HERE":
        print("❌ VUI LÒNG THAY THẾ 'YOUR_DISCORD_TOKEN_HERE' BẰNG TOKEN CỦA BẠN!")
        print("\n💡 Hướng dẫn lấy token Discord (CHỈ CHO HỌC TẬP):")
        print("1. Mở Discord trong trình duyệt (Chrome/Firefox)")
        print("2. Nhấn F12 → Tab Application")
        print("3. Mở Local Storage → https://discord.com")
        print("4. Tìm key 'token' và copy value")
        print("\n⚠️  CẢNH BÁO QUAN TRỌNG:")
        print("   • KHÔNG chia sẻ token với ai")
        print("   • Selfbot vi phạm ToS Discord")
        print("   • Có thể bị ban tài khoản")
        print("   • Chỉ dùng cho mục đích học tập")
    else:
        main()