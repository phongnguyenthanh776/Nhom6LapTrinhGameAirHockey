import os
import json

SHOP_PROGRESS_FILE = os.path.join(os.path.dirname(__file__), 'shop_progress.json')
shop_progress = {}

# Thêm một biến để giữ tham chiếu đến ui_manager
# Điều này sẽ được thiết lập từ main.py khi khởi tạo
ui_manager_ref = None

def init_player_data(ui_manager):
    """Khởi tạo module với một tham chiếu đến ui_manager."""
    global ui_manager_ref
    ui_manager_ref = ui_manager
    load_shop_data()

def load_shop_data():
    """Tải dữ liệu tiến trình của tất cả người dùng từ file."""
    global shop_progress
    try:
        if os.path.exists(SHOP_PROGRESS_FILE):
            with open(SHOP_PROGRESS_FILE, 'r', encoding='utf-8') as f:
                shop_progress = json.load(f)
        else:
            shop_progress = {}
    except Exception:
        shop_progress = {}

def save_shop_data():
    """Lưu dữ liệu tiến trình của tất cả người dùng vào file."""
    try:
        with open(SHOP_PROGRESS_FILE, 'w', encoding='utf-8') as f:
            json.dump(shop_progress, f, indent=2)
    except Exception:
        pass

def _user_key():
    """Lấy key của người dùng hiện tại (username hoặc 'Guest')."""
    if ui_manager_ref:
        user = getattr(ui_manager_ref, "current_user", None)
        return user if user else "Guest"
    return "Guest"

def ensure_user_profile():
    """Đảm bảo người dùng hiện tại có một hồ sơ trong shop_progress."""
    key = _user_key()
    if key not in shop_progress:
        shop_progress[key] = {
            "matches": 0, 
            "wins": 0, 
            "coins": 0,
            "unlocked_items": ["classic", "none"],
            "equipped": {"skin": "classic", "effect": "none"}
        }
        save_shop_data()
    else:
        # Đảm bảo các hồ sơ cũ có các trường mới
        prof = shop_progress[key]
        prof.setdefault("wins", 0)
        prof.setdefault("coins", 0)
        prof.setdefault("unlocked_items", ["classic", "none"])
        prof.setdefault("equipped", {"skin": "classic", "effect": "none"})
        # Không cần lưu lại ở đây trừ khi có thay đổi thực sự, nhưng để an toàn thì cứ lưu
        save_shop_data()
    return shop_progress[key]

def get_user_matches():
    """Lấy số trận đã chơi của người dùng hiện tại."""
    return ensure_user_profile().get("matches", 0)

def get_user_wins():
    """Lấy số trận thắng của người dùng hiện tại."""
    return ensure_user_profile().get("wins", 0)

def get_user_coins():
    """Lấy số coin của người dùng hiện tại."""
    return ensure_user_profile().get("coins", 0)

def equip_item(item_type, item_id):
    """Trang bị một vật phẩm cho người dùng hiện tại."""
    prof = ensure_user_profile()
    prof.setdefault("equipped", {})[item_type] = item_id
    save_shop_data()

def get_equipped(item_type):
    """Lấy vật phẩm đang được trang bị của người dùng hiện tại."""
    prof = ensure_user_profile()
    defaults = {"skin": "classic", "effect": "none"}
    # Đảm bảo luôn trả về giá trị mặc định nếu không tìm thấy
    return prof.get("equipped", {}).get(item_type) or defaults.get(item_type)

def is_unlocked(item):
    """Kiểm tra xem một vật phẩm đã được người dùng mua hay chưa."""
    prof = ensure_user_profile()
    return item["id"] in prof.get("unlocked_items", [])

def purchase_item(item):
    """Mua một vật phẩm, trừ coin và thêm vào danh sách đã mở khóa."""
    prof = ensure_user_profile()
    price = item.get("price", 0)
    if prof.get("coins", 0) >= price:
        prof["coins"] -= price
        prof.setdefault("unlocked_items", []).append(item["id"])
        save_shop_data()
        return True
    return False

def record_finished_match():
    """Ghi nhận một trận đấu đã kết thúc (thắng hoặc thua)."""
    prof = ensure_user_profile()
    prof["matches"] = int(prof.get("matches", 0)) + 1
    save_shop_data()

def record_user_win(winner_label, game_mode, ai_difficulty):
    """Tăng số trận thắng và thưởng coin nếu người dùng thắng."""
    key = _user_key()
    if not key or key == "Guest":
        return

    human_won = (winner_label == "Player 1")

    if human_won:
        prof = ensure_user_profile()
        prof["wins"] = int(prof.get("wins", 0)) + 1
        
        coin_reward = 0
        if game_mode == "1vAI":
            if ai_difficulty == "Easy": coin_reward = 1
            elif ai_difficulty == "Medium": coin_reward = 2
            elif ai_difficulty == "Hard": coin_reward = 3
        else: # 1v1
            coin_reward = 2
            
        prof["coins"] = int(prof.get("coins", 0)) + coin_reward
        save_shop_data()
