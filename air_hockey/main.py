import pygame
import os
# from define import *  # Bỏ dòng này nếu không có file define.py
import math
import random
import json
from user_interface import UserInterface  # Import hệ thống UI
# Import các hàm quản lý dữ liệu người chơi
import player_data

# Thêm các constants nếu không có file define.py
WINDOW_WIDTH = 1000  # Tăng chiều rộng để phù hợp tỉ lệ 2:1
WINDOW_HEIGHT = 500  # Giữ chiều cao
PATH_IMAGES = "images"  # Tạo thư mục này nếu cần

pygame.init()
pygame.mixer.init(frequency=22050, size=-16, channels=2, buffer=512)

WINDOW_GAME = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
pygame.display.set_caption("Air Hockey")

# Thêm error handling cho icon
try:
    pygame.display.set_icon(pygame.image.load(os.path.join(PATH_IMAGES, "icon.ico")))
except (pygame.error, FileNotFoundError):
    # Tạo icon mặc định 32x32
    icon_surface = pygame.Surface((32, 32))
    icon_surface.fill((45, 85, 135))
    pygame.draw.circle(icon_surface, (255, 255, 255), (16, 16), 12, 2)
    pygame.draw.circle(icon_surface, (255, 100, 100), (10, 16), 4)
    pygame.draw.circle(icon_surface, (100, 150, 255), (22, 16), 4)
    pygame.display.set_icon(icon_surface)

# Màu sắc air hockey thực tế
TABLE_COLOR = (45, 85, 135)
BORDER_COLOR = (200, 200, 200)
LINE_COLOR = (255, 255, 255)
GOAL_COLOR = (255, 100, 100)
PADDLE_BLUE = (100, 150, 255)
PADDLE_RED = (255, 100, 100)
PUCK_COLOR = (50, 50, 50)
SHADOW_COLOR = (0, 0, 0, 100)

# Thống nhất bảng màu menu để đồng bộ với menu chọn chế độ chơi
MENU_BUTTON_PRIMARY = PADDLE_BLUE      # màu chính (giống nút 1v1)
MENU_BUTTON_SECONDARY = PADDLE_RED     # màu phụ (giống nút 1vAI)
MENU_BUTTON_NEUTRAL = (100, 100, 100)  # màu trung tính (giống Settings/Back)

# Theme chia sẻ cho toàn bộ UI
THEME = {
    "bg": TABLE_COLOR,
    "title": LINE_COLOR,
    "text": (255, 255, 255),
    "muted": (150, 150, 150),
    "border": BORDER_COLOR,
    "primary": MENU_BUTTON_PRIMARY,
    "secondary": MENU_BUTTON_SECONDARY,
    "neutral": MENU_BUTTON_NEUTRAL,
}

# ==== SHOP: items, persistence and helpers ====# Items and unlock requirements (by total finished matches)
SHOP_ITEMS = {
    "skins": [
        {"id": "classic", "name": "Classic Blue", "color": (100, 150, 255), "price": 0},
        {"id": "crimson", "name": "Crimson",      "color": (210, 50, 60),   "price": 5},
        {"id": "neon",    "name": "Neon Blue",    "color": (80, 200, 255),  "price": 10},
        {"id": "emerald", "name": "Emerald",      "color": (40, 180, 120),  "price": 15},
        {"id": "shadow",  "name": "Shadow",       "color": (60, 60, 70),    "price": 25},
        {"id": "gold",    "name": "Gold",         "color": (240, 200, 80),  "price": 50},
    ],
    "effects": [
        {"id": "none",          "name": "None",            "price": 0},
        {"id": "trail_rainbow", "name": "Rainbow Trail",   "price": 20},
        {"id": "trail_ice",     "name": "Ice Trail",       "price": 30},
        {"id": "hit_thunder",   "name": "Thunder Hit",     "price": 40},
        {"id": "sparkle",       "name": "Sparkle Hits",    "price": 60},
    ],
}
# Xóa các hàm quản lý dữ liệu đã được chuyển sang player_data.py

def find_item(item_type, item_id):
    for it in SHOP_ITEMS[item_type]:
        if it["id"] == item_id:
            return it
    return None

def equipped_skin_color_for_left():
    skin_id = player_data.get_equipped("skin")
    # Thêm kiểm tra an toàn: nếu skin_id là None, dùng 'classic'
    if not skin_id:
        skin_id = "classic"
    
    skin = find_item("skins", skin_id)
    # Thêm một lớp bảo vệ nữa: nếu skin không tìm thấy, luôn quay về skin classic
    if not skin:
        skin = find_item("skins", "classic")
        
    # Đảm bảo skin không bao giờ là None trước khi lấy màu
    if skin:
        return tuple(skin.get("color", PADDLE_BLUE))
    
    # Fallback cuối cùng nếu ngay cả skin 'classic' cũng không tồn tại
    return PADDLE_BLUE

def effect_enabled(effect_id):
    return player_data.get_equipped("effect") == effect_id

def rainbow_color(t):
    # simple rainbow generator based on time t (0..1)
    import math as _m
    # Sửa lỗi: Đảm bảo các giá trị màu không bao giờ âm bằng cách kẹp chúng trong khoảng 0-255.
    r = max(0, min(255, int(127 + 128 * _m.sin(2*_m.pi * (t + 0/3)))))
    g = max(0, min(255, int(127 + 128 * _m.sin(2*_m.pi * (t + 1/3)))))
    b = max(0, min(255, int(127 + 128 * _m.sin(2*_m.pi * (t + 2/3)))))
    return (r, g, b)

def spark_color_for_collider(player):
    # Only decorate when the human (left) has an effect equipped
    if getattr(player, "player_side", "") == "left":
        if effect_enabled("sparkle"):
            return (255, 255, 180)  # warm sparkle
        if effect_enabled("hit_thunder"):
            return (180, 220, 255)  # blue-white thunder
    return None

def default_spark_color():
    return (255, 220, 80)

# Hệ thống âm thanh
class SoundManager:
    def __init__(self):
        self.sounds = {}
        self.sound_enabled = True
        self.volume = 0.7
        self.load_sounds()
    
    def load_sounds(self):
        """Load tất cả âm thanh game"""
        sound_files = {
            'paddle_hit': 'paddle_hit.wav',
            'wall_hit': 'wall_hit.wav', 
            'goal': 'goal.wav',
            'menu_select': 'menu_select.wav',
            'game_start': 'game_start.wav'
        }
        
        sounds_dir = os.path.join(os.path.dirname(__file__), 'sounds')
        
        # Tạo thư mục sounds nếu chưa có
        if not os.path.exists(sounds_dir):
            os.makedirs(sounds_dir)
        
        for sound_name, filename in sound_files.items():
            try:
                sound_path = os.path.join(sounds_dir, filename)
                if os.path.exists(sound_path):
                    self.sounds[sound_name] = pygame.mixer.Sound(sound_path)
                    self.sounds[sound_name].set_volume(self.volume)
                    print(f"Loaded sound file: {filename}")
                else:
                    # Tạo âm thanh đơn giản bằng pygame mixer
                    self.create_simple_sound(sound_name)
            except pygame.error as e:
                print(f"Không thể load âm thanh: {filename}, error: {e}")
                self.create_simple_sound(sound_name)
    
    def create_simple_sound(self, sound_name):
        """Tạo âm thanh đơn giản bằng pygame mixer channels"""
        try:
            # Tạo âm thanh bằng cách sử dụng pygame.mixer với tần số đơn giản
            print(f"Creating simple beep sound for: {sound_name}")
            
            # Tạo một âm thanh beep đơn giản
            self.sounds[sound_name] = self.create_beep_sound(sound_name)
            
        except Exception as e:
            print(f"Không thể tạo âm thanh cho {sound_name}: {e}")
            # Tạo placeholder âm thanh im lặng
            self.sounds[sound_name] = None
    
    def create_beep_sound(self, sound_name):
        """Tạo âm thanh beep đơn giản"""
        try:
            # Sử dụng pygame.mixer để tạo tone đơn giản
            # Trả về một object giả để không bị lỗi
            class DummySound:
                def __init__(self, sound_type):
                    self.sound_type = sound_type
                    self.volume = 0.7
                
                def play(self):
                    # Chỉ in ra console thay vì phát âm thanh thật
                    print(f"♪ {self.sound_type} sound played")
                
                def set_volume(self, vol):
                    self.volume = vol
            
            return DummySound(sound_name)
            
        except Exception as e:
            print(f"Error creating beep for {sound_name}: {e}")
            return None
    
    def play_sound(self, sound_name, volume_modifier=1.0):
        """Phát âm thanh"""
        if not self.sound_enabled or sound_name not in self.sounds or self.sounds[sound_name] is None:
            return
        
        try:
            sound = self.sounds[sound_name]
            current_volume = self.volume * volume_modifier
            sound.set_volume(current_volume)
            sound.play()
        except Exception as e:
            print(f"Error playing sound {sound_name}: {e}")
    
    def set_volume(self, volume):
        """Điều chỉnh âm lượng (0.0 - 1.0)"""
        self.volume = max(0.0, min(1.0, volume))
        for sound in self.sounds.values():
            if sound is not None:
                try:
                    sound.set_volume(self.volume)
                except:
                    pass
        print(f"Volume set to: {int(self.volume * 100)}%")
    
    def toggle_sound(self):
        """Bật/tắt âm thanh"""
        self.sound_enabled = not self.sound_enabled
        status = "ON" if self.sound_enabled else "OFF"
        print(f"Sound: {status}")
        return self.sound_enabled

# Khởi tạo sound manager
sound_manager = SoundManager()

class Player: 
    def __init__(self, x, y, radius=35, player_side="left"):  # Tăng từ 25 lên 35
        self.x = x
        self.y = y
        self.radius = radius
        self.speed = 8  # Tăng tốc độ paddle từ 7 lên 8 để theo kịp puck
        self.player_side = player_side
        self.trail = []
        self.start_x = x
        self.start_y = y
    
    def move(self, keys, can_move=True):
        if not can_move:
            return
            
        self.trail.append((self.x, self.y))
        if len(self.trail) > 8:
            self.trail.pop(0)
            
        if self.player_side == "left":
            if keys[pygame.K_w] and self.y > self.radius + 25:
                self.y -= self.speed
            if keys[pygame.K_s] and self.y < WINDOW_HEIGHT - self.radius - 25:
                self.y += self.speed
            if keys[pygame.K_a] and self.x > self.radius + 25:
                self.x -= self.speed
            if keys[pygame.K_d] and self.x < WINDOW_WIDTH//2 - self.radius - 5:
                self.x += self.speed
        
        elif self.player_side == "right":
            if keys[pygame.K_UP] and self.y > self.radius + 25:
                self.y -= self.speed
            if keys[pygame.K_DOWN] and self.y < WINDOW_HEIGHT - self.radius - 25:
                self.y += self.speed
            if keys[pygame.K_LEFT] and self.x > WINDOW_WIDTH//2 + self.radius + 5:
                self.x -= self.speed
            if keys[pygame.K_RIGHT] and self.x < WINDOW_WIDTH - self.radius - 25:
                self.x += self.speed
    
    def draw(self, surface):
        # trail
        base_color = equipped_skin_color_for_left() if self.player_side == "left" else PADDLE_RED
        t_now = pygame.time.get_ticks() / 1000.0
        for i, (trail_x, trail_y) in enumerate(self.trail):
            alpha = int(200 * (i + 1) / max(1, len(self.trail)) * 0.35)
            trail_surf = pygame.Surface((self.radius*2, self.radius*2), pygame.SRCALPHA)
            if self.player_side == "left":
                if effect_enabled("trail_rainbow"):
                    col = rainbow_color((t_now * 0.6 + i * 0.08) % 1.0)
                elif effect_enabled("trail_ice"):
                    col = (180, 230, 255)
                else:
                    col = base_color
            else:
                col = base_color
            pygame.draw.circle(trail_surf, (*col, alpha), (self.radius, self.radius), max(1, self.radius - i))
            surface.blit(trail_surf, (trail_x - self.radius, trail_y - self.radius))

        # soft shadow
        shadow_surf = pygame.Surface((self.radius*2+8, self.radius*2+8), pygame.SRCALPHA)
        pygame.draw.circle(shadow_surf, (0,0,0,140), (self.radius+4, self.radius+4), int(self.radius*0.95))
        surface.blit(shadow_surf, (int(self.x - self.radius - 4), int(self.y - self.radius - 4)))

        # radial body gradient
        body_surf = pygame.Surface((self.radius*2, self.radius*2), pygame.SRCALPHA)
        inner_color = base_color  # was PADDLE_BLUE/RED
        dark = tuple(max(0, c-40) for c in inner_color)
        for r in range(self.radius, 0, -1):
            t = r / self.radius
            col = (
                int(dark[0]*(1-t) + inner_color[0]*t),
                int(dark[1]*(1-t) + inner_color[1]*t),
                int(dark[2]*(1-t) + inner_color[2]*t),
                255
            )
            pygame.draw.circle(body_surf, col, (self.radius, self.radius), r)

        # rim and decal
        pygame.draw.circle(body_surf, (220,220,220), (self.radius, self.radius), self.radius, 3)
        pygame.draw.circle(body_surf, (255,255,255,30), (self.radius, self.radius), int(self.radius*0.45))

        # gloss highlight
        highlight = pygame.Surface((self.radius*2, self.radius*2), pygame.SRCALPHA)
        pygame.draw.ellipse(highlight, (255,255,255,90), (int(self.radius*0.18), int(self.radius*0.05), int(self.radius*1.6), int(self.radius*0.6)))
        body_surf.blit(highlight, (0,0), special_flags=pygame.BLEND_RGBA_ADD)

        # blit paddle
        surface.blit(body_surf, (int(self.x - self.radius), int(self.y - self.radius)))

        # thin center dot
        pygame.draw.circle(surface, (255,255,255,200), (int(self.x), int(self.y)), 4)

    def reset_position(self):
        self.x = self.start_x
        self.y = self.start_y
        self.trail.clear()

class Puck:
    def __init__(self, x, y, radius=18):
        self.x = x
        self.y = y
        self.radius = radius
        self.vel_x = 0
        self.vel_y = 0
        self.friction = 0.997
        self.max_speed = 35
        self.trail = []
        self.spark_particles = []
        self.stuck_counter = 0
        self.last_collision_time = 0
        # --- CCD additions ---
        self.prev_x = x
        self.prev_y = y
        self.last_collider = None

    def create_spark_effect(self, color=None):
        """Tạo hiệu ứng tia lửa khi va chạm"""
        c = color if color is not None else default_spark_color()
        for _ in range(8):  
            self.spark_particles.append({
                'x': self.x + random.uniform(-5, 5),
                'y': self.y + random.uniform(-5, 5),
                'vel_x': random.uniform(-3, 3),
                'vel_y': random.uniform(-3, 3),
                'life': random.randint(10, 20),
                'color': c
            })

    def update(self):
        self.trail.append((self.x, self.y))
        if len(self.trail) > 12:
            self.trail.pop(0)
            
        # Cập nhật particles
        particles_to_remove = []
        for i, particle in enumerate(self.spark_particles):
            particle['x'] += particle['vel_x']
            particle['y'] += particle['vel_y']
            particle['life'] -= 1
            if particle['life'] <= 0:
                particles_to_remove.append(i)
        
        for i in reversed(particles_to_remove):
            self.spark_particles.pop(i)
        
        old_x, old_y = self.x, self.y
        
        # Lưu vị trí cũ để CCD
        self.prev_x, self.prev_y = self.x, self.y
        
        # Cập nhật vị trí
        self.x += self.vel_x
        self.y += self.vel_y

        # Thông số cầu môn
        wall_margin = 20
        goal_height = 180
        goal_y_top = WINDOW_HEIGHT//2 - goal_height//2
        goal_y_bottom = WINDOW_HEIGHT//2 + goal_height//2
        goal_depth = 60
        post_width = 8

        # KIỂM TRA BÀN THẮNG TRƯỚC - ưu tiên cao nhất
        # Cầu môn trái (Player phải ghi bàn)
        if (self.x <= goal_depth and 
            self.y >= goal_y_top + post_width and 
            self.y <= goal_y_bottom - post_width):
            return "goal_right"

        # Cầu môn phải (Player trái ghi bàn)  
        if (self.x >= WINDOW_WIDTH - goal_depth and 
            self.y >= goal_y_top + post_width and 
            self.y <= goal_y_bottom - post_width):
            return "goal_left"

        # Va chạm với tường trên/dưới (chỉ khi không trong vùng cầu môn)
        if self.y <= self.radius + wall_margin:
            # Kiểm tra không trong vùng cầu môn
            if not ((self.x <= goal_depth or self.x >= WINDOW_WIDTH - goal_depth) and 
                   self.y >= goal_y_top - 20 and self.y <= goal_y_bottom + 20):
                self.vel_y = abs(self.vel_y) * 0.8
                self.y = self.radius + wall_margin
                sound_manager.play_sound('wall_hit', volume_modifier=0.6)
                self.create_spark_effect()
        elif self.y >= WINDOW_HEIGHT - self.radius - wall_margin:
            # Kiểm tra không trong vùng cầu môn
            if not ((self.x <= goal_depth or self.x >= WINDOW_WIDTH - goal_depth) and 
                   self.y >= goal_y_top - 20 and self.y <= goal_y_bottom + 20):
                self.vel_y = -abs(self.vel_y) * 0.8
                self.y = WINDOW_HEIGHT - self.radius - wall_margin
                sound_manager.play_sound('wall_hit', volume_modifier=0.6)
                self.create_spark_effect()

        # Va chạm với tường trái (chỉ khi không trong vùng cầu môn)
        if self.x <= self.radius + wall_margin:
            if self.y < goal_y_top or self.y > goal_y_bottom:
                self.vel_x = abs(self.vel_x) * 0.8
                self.x = self.radius + wall_margin
                sound_manager.play_sound('wall_hit', volume_modifier=0.6)
                self.create_spark_effect()

        # Va chạm với tường phải (chỉ khi không trong vùng cầu môn)
        if self.x >= WINDOW_WIDTH - self.radius - wall_margin:
            if self.y < goal_y_top or self.y > goal_y_bottom:
                self.vel_x = -abs(self.vel_x) * 0.8
                self.x = WINDOW_WIDTH - self.radius - wall_margin
                sound_manager.play_sound('wall_hit', volume_modifier=0.6)
                self.create_spark_effect()

        # Collision với post cầu môn - CHỈ với post trên/dưới, KHÔNG có post sau
        puck_rect = pygame.Rect(self.x - self.radius, self.y - self.radius, self.radius * 2, self.radius * 2)

        # Post cầu môn trái - CHỈ trên và dưới
        left_post_top = pygame.Rect(0, goal_y_top - post_width, goal_depth + post_width, post_width)
        left_post_bottom = pygame.Rect(0, goal_y_bottom, goal_depth + post_width, post_width)
        # Xóa left_post_back để bóng có thể vào cầu môn

        if puck_rect.colliderect(left_post_top):
            self.vel_y = -abs(self.vel_y) * 0.7
            self.y = goal_y_top - post_width - self.radius
            sound_manager.play_sound('wall_hit', volume_modifier=0.8)
            self.create_spark_effect()
        elif puck_rect.colliderect(left_post_bottom):
            self.vel_y = abs(self.vel_y) * 0.7
            self.y = goal_y_bottom + post_width + self.radius
            sound_manager.play_sound('wall_hit', volume_modifier=0.8)
            self.create_spark_effect()
        # Xóa collision với left_post_back

        # Post cầu môn phải - CHỈ collision với post trên và dưới
        right_post_top = pygame.Rect(WINDOW_WIDTH - goal_depth - post_width, goal_y_top - post_width, goal_depth + post_width, post_width)
        right_post_bottom = pygame.Rect(WINDOW_WIDTH - goal_depth - post_width, goal_y_bottom, goal_depth + post_width, post_width)
        # Xóa right_post_back để bóng có thể vào cầu môn

        if puck_rect.colliderect(right_post_top):
            self.vel_y = -abs(self.vel_y) * 0.7
            self.y = goal_y_top - post_width - self.radius
            sound_manager.play_sound('wall_hit', volume_modifier=0.8)
            self.create_spark_effect()
        elif puck_rect.colliderect(right_post_bottom):
            self.vel_y = abs(self.vel_y) * 0.7
            self.y = goal_y_bottom + post_width + self.radius
            sound_manager.play_sound('wall_hit', volume_modifier=0.8)
            self.create_spark_effect()
        # Xóa collision với right_post_back

        # Anti-stuck mechanism
        movement = math.sqrt((self.x - old_x)**2 + (self.y - old_y)**2)
        speed = math.sqrt(self.vel_x**2 + self.vel_y**2)
        
        if movement < 0.1 and speed > 0.5:
            self.stuck_counter += 1
        else:
            self.stuck_counter = 0
        
        if self.stuck_counter > 45:
            center_x, center_y = WINDOW_WIDTH//2, WINDOW_HEIGHT//2
            to_center_x = center_x - self.x
            to_center_y = center_y - self.y
            distance = math.sqrt(to_center_x**2 + to_center_y**2)
            
            if distance > 0:
                to_center_x /= distance
                to_center_y /= distance
                self.vel_x = to_center_x * 8 + random.uniform(-1, 1)
                self.vel_y = to_center_y * 8 + random.uniform(-1, 1)
            
            self.stuck_counter = 0

        # Áp dụng ma sát
        self.vel_x *= self.friction
        self.vel_y *= self.friction
        
        if abs(self.vel_x) < 0.1 and abs(self.vel_y) < 0.1:
            self.vel_x = 0
            self.vel_y = 0

        # Cập nhật collision timer
        if self.last_collision_time > 0:
            self.last_collision_time -= 1
        
        return None

    def collide_with_player(self, player):
        dx = self.x - player.x
        dy = self.y - player.y
        distance = math.sqrt(dx*dx + dy*dy)
        
        # Cho phép va chạm nếu hết cooldown hoặc va chạm với paddle khác
        allow_hit = (self.last_collision_time == 0) or (self.last_collider is not player)

        # KHÓA: Nếu là AI, require paddle thực sự di chuyển về phía puck hoặc overlap thực sự
        is_ai_player = getattr(player, 'is_ai', False)
        if is_ai_player:
            paddle_vel_x = 0
            paddle_vel_y = 0
            if len(player.trail) >= 2:
                paddle_vel_x = player.trail[-1][0] - player.trail[-2][0]
                paddle_vel_y = player.trail[-1][1] - player.trail[-2][1]
            paddle_speed = math.hypot(paddle_vel_x, paddle_vel_y)
            # Nếu paddle gần như đứng im và không chồng lấn mạnh thì bỏ qua va chạm để tránh hit "ảo"
            if paddle_speed < 0.6 and distance > (self.radius + player.radius - 2):
                allow_hit = False

        if distance < self.radius + player.radius and distance > 0 and allow_hit:
            sound_manager.play_sound('paddle_hit', volume_modifier=0.8)
            
            # Chuẩn hóa vector va chạm
            dx /= distance
            dy /= distance
            
            # Tách puck ra khỏi paddle hoàn toàn
            overlap = self.radius + player.radius - distance + 3
            self.x += dx * overlap
            self.y += dy * overlap
            
            # Đảm bảo puck không đi ra ngoài boundaries
            self.x = max(self.radius + 25, min(WINDOW_WIDTH - self.radius - 25, self.x))
            self.y = max(self.radius + 25, min(WINDOW_HEIGHT - self.radius - 25, self.y))
            
            # Tính toán lực đẩy với paddle movement
            force_base = 20
            
            # Thêm component từ paddle movement
            paddle_vel_x = 0
            paddle_vel_y = 0
            if len(player.trail) >= 2:
                paddle_vel_x = player.trail[-1][0] - player.trail[-2][0]
                paddle_vel_y = player.trail[-1][1] - player.trail[-2][1]
            
            # Kết hợp lực va chạm và movement của paddle
            self.vel_x = dx * force_base + paddle_vel_x * 1.2
            self.vel_y = dy * force_base + paddle_vel_y * 1.2

            # Nếu va chạm với AI paddle, tránh việc tạo vel_x hướng vào cầu môn AI
            if getattr(player, 'is_ai', False):
                # AI ở phải, nên đảm bảo vel_x hướng sang trái (âm)
                if self.vel_x > -6:
                    self.vel_x = -max(6, abs(self.vel_x))
                # Hạn chế góc quá dốc khi ở sát khu vực goal của AI
                if self.x > WINDOW_WIDTH - 140:
                    self.vel_y *= 0.6

            # Giới hạn tốc độ tối đa
            speed = math.sqrt(self.vel_x**2 + self.vel_y**2)
            if speed > self.max_speed:
                self.vel_x = (self.vel_x / speed) * self.max_speed
                self.vel_y = (self.vel_y / speed) * self.max_speed
            
            # Đảm bảo có tốc độ tối thiểu
            if speed < 8:
                self.vel_x = dx * 8
                self.vel_y = dy * 8
            
            # Create colored spark if human player has sparkle effect
            self.create_spark_effect(color=spark_color_for_collider(player))
            self.last_collision_time = 8  # Cooldown 8 frames
            self.last_collider = player
            return True
        return False

    # --- CCD: swept collision against a paddle circle ---
    def _segment_circle_intersects(self, p0x, p0y, p1x, p1y, cx, cy, r):
        vx, vy = p1x - p0x, p1y - p0y
        wx, wy = cx - p0x, cy - p0y
        vv = vx*vx + vy*vy
        if vv == 0:
            # No movement: fall back to point check
            return (wx*wx + wy*wy) <= r*r, 0.0
        t = max(0.0, min(1.0, (wx*vx + wy*vy) / vv))
        closest_x = p0x + t * vx
        closest_y = p0y + t * vy
        dx = closest_x - cx
        dy = closest_y - cy
        return (dx*dx + dy*dy) <= r*r, t

    def collide_with_player_swept(self, player):
        # Cho phép va chạm nếu hết cooldown hoặc va chạm với paddle khác
        allow_hit = (self.last_collision_time == 0) or (self.last_collider is not player)
        if not allow_hit:
            return False

        r = self.radius + player.radius
        hit, toi = self._segment_circle_intersects(self.prev_x, self.prev_y, self.x, self.y, player.x, player.y, r)
        if not hit:
            # Nếu không trúng theo đường quét, kiểm tra chồng lấn cuối khung
            dx = self.x - player.x
            dy = self.y - player.y
            if dx*dx + dy*dy > r*r:
                return False

        # Tính normal tại điểm va chạm (dựa theo vị trí cuối)
        dx = self.x - player.x
        dy = self.y - player.y
        dist = math.hypot(dx, dy)
        if dist == 0:
            dx, dy = 1.0, 0.0
            dist = 1.0
        nx, ny = dx / dist, dy / dist

        # Đẩy puck ra khỏi paddle
        overlap = r - dist + 3
        if overlap > 0:
            self.x += nx * overlap
            self.y += ny * overlap

        # Lấy vận tốc paddle từ trail
        paddle_vel_x = 0
        paddle_vel_y = 0
        if len(player.trail) >= 2:
            paddle_vel_x = player.trail[-1][0] - player.trail[-2][0]
            paddle_vel_y = player.trail[-1][1] - player.trail[-2][1]

        # Phản xạ đơn giản theo normal + thêm vận tốc paddle
        # Thành phần pháp tuyến của vận tốc puck
        vn = self.vel_x * nx + self.vel_y * ny
        vt_x = self.vel_x - vn * nx
        vt_y = self.vel_y - vn * ny
        # Đảo chiều pháp tuyến, giảm nhẹ (hệ số đàn hồi)
        restitution = 0.9
        self.vel_x = vt_x - vn * nx * restitution + paddle_vel_x * 1.2
        self.vel_y = vt_y - vn * ny * restitution + paddle_vel_y * 1.2

        # Giới hạn tốc độ
        speed = math.hypot(self.vel_x, self.vel_y)
        if speed > self.max_speed:
            self.vel_x = (self.vel_x / speed) * self.max_speed
            self.vel_y = (self.vel_y / speed) * self.max_speed
        if speed < 8:
            self.vel_x = nx * 8
            self.vel_y = ny * 8

        # Đảm bảo trong boundaries cơ bản
        self.x = max(self.radius + 25, min(WINDOW_WIDTH - self.radius - 25, self.x))
        self.y = max(self.radius + 25, min(WINDOW_HEIGHT - self.radius - 25, self.y))

        sound_manager.play_sound('paddle_hit', volume_modifier=0.8)
        self.create_spark_effect()
        self.last_collision_time = 8
        self.last_collider = player
        return True

    # Thêm lại hàm reset để phục hồi vị trí puck và đồng bộ với CCD
    def reset(self, side="center"):
        if side == "left":
            self.x = WINDOW_WIDTH // 4
            self.y = WINDOW_HEIGHT // 2
        elif side == "right":
            self.x = WINDOW_WIDTH * 3 // 4
            self.y = WINDOW_HEIGHT // 2
        else:
            self.x = WINDOW_WIDTH // 2
            self.y = WINDOW_HEIGHT // 2

        self.prev_x = self.x  # đồng bộ CCD
        self.prev_y = self.y
        self.vel_x = 0
        self.vel_y = 0
        self.trail.clear()
        self.spark_particles.clear()
        self.last_collision_time = 0
        self.last_collider = None

    def draw(self, surface):
        # vẽ tia lửa
        for particle in self.spark_particles:
            alpha = max(0, min(255, int(255 * particle['life'] / 15)))
            if alpha > 0:
                c = particle.get('color', default_spark_color())
                pygame.draw.circle(surface, c, (int(particle['x']), int(particle['y'])), 2)
        # đổ bóng mềm
        shadow_surf = pygame.Surface((self.radius*2+8, self.radius*2+8), pygame.SRCALPHA)
        pygame.draw.circle(shadow_surf, (0, 0, 0, 150), (self.radius+4, self.radius+4), int(self.radius*0.95))
        surface.blit(shadow_surf, (int(self.x - self.radius - 4), int(self.y - self.radius - 4)))

        # thân puck với shading đơn giản
        body = pygame.Surface((self.radius*2, self.radius*2), pygame.SRCALPHA)
        for r in range(self.radius, 0, -1):
            t = r / self.radius
            gray = int(40 * (1 - t) + 90 * t)
            pygame.draw.circle(body, (gray, gray, gray, 255), (self.radius, self.radius), r)
        pygame.draw.circle(body, (25, 25, 25), (self.radius, self.radius), self.radius, 2)
        pygame.draw.circle(body, (255, 255, 255, 180), (int(self.radius*0.6), int(self.radius*0.45)), int(self.radius*0.22))
        surface.blit(body, (int(self.x - self.radius), int(self.y - self.radius)))

        # điểm highlight nhỏ
        pygame.draw.circle(surface, (180, 180, 180, 90), (int(self.x - 3), int(self.y - 3)), 3)

def draw_table(surface):
    # Vẽ nền bàn với màu xanh đậm (phần cao không di chuyển vào được)
    outer_margin = 40
    outer_color = (30, 60, 90)  # Màu xanh đậm
    pygame.draw.rect(surface, outer_color, (0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))

    # Vẽ viền gỗ bên ngoài
    border_w = 24
    wood_color = (100, 60, 30)
    pygame.draw.rect(surface, wood_color, (outer_margin, outer_margin, WINDOW_WIDTH - outer_margin*2, WINDOW_HEIGHT - outer_margin*2))

    # Vẽ mặt bàn bên trong
    inner_rect = (outer_margin + border_w, outer_margin + border_w, WINDOW_WIDTH - (outer_margin + border_w)*2, WINDOW_HEIGHT - (outer_margin + border_w)*2)
    pygame.draw.rect(surface, TABLE_COLOR, inner_rect)

    # Hiệu ứng gradient cho mặt bàn
    vignette = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
    for i in range(80):
        alpha = int(40 * (i / 80))
        pygame.draw.rect(vignette, (0, 0, 0, alpha), (i, i, WINDOW_WIDTH - 2*i, WINDOW_HEIGHT - 2*i), 1)
    surface.blit(vignette, (0, 0))

    # Vẽ đường giữa sân
    margin = outer_margin + border_w
    pygame.draw.line(surface, LINE_COLOR, (WINDOW_WIDTH // 2, margin), (WINDOW_WIDTH // 2, WINDOW_HEIGHT - margin), 6)

    # Vẽ vòng tròn trung tâm
    center_radius = 60
    pygame.draw.circle(surface, LINE_COLOR, (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2), center_radius, 5)
    pygame.draw.circle(surface, (0, 0, 0, 30), (WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2), center_radius + 6, 4)

    # Vẽ các góc bàn
    corner_radius = 20
    corner_positions = [
        (margin + corner_radius, margin + corner_radius),
        (WINDOW_WIDTH - margin - corner_radius, margin + corner_radius),
        (margin + corner_radius, WINDOW_HEIGHT - margin - corner_radius),
        (WINDOW_WIDTH - margin - corner_radius, WINDOW_HEIGHT - margin - corner_radius)
    ]
    for pos in corner_positions:
        pygame.draw.circle(surface, LINE_COLOR, pos, corner_radius, 4)

def draw_goals(surface):
    """Vẽ cầu môn thực tế với post và crossbar - KHÔNG có thanh chắn dọc"""
    goal_height = 180
    goal_y_top = WINDOW_HEIGHT // 2 - goal_height // 2
    goal_y_bottom = WINDOW_HEIGHT // 2 + goal_height // 2
    goal_depth = 60
    post_width = 8
    
    # Màu sắc cầu môn
    goal_area_color = (150, 30, 30)
    post_color = (180, 180, 180)
    net_color = (255, 255, 255)
    
    # Cầu môn trái - VẼ BACKGROUND TRƯỚC
    goal_area_left = pygame.Rect(0, goal_y_top, goal_depth, goal_height)
    pygame.draw.rect(surface, goal_area_color, goal_area_left)
    
    # Lưới cầu môn trái
    for i in range(5, goal_depth, 8):
        pygame.draw.line(surface, net_color, (i, goal_y_top), (i, goal_y_bottom), 1)
    for i in range(goal_y_top + 10, goal_y_bottom, 12):
        pygame.draw.line(surface, net_color, (0, i), (goal_depth, i), 1)
    
    # Cầu môn phải - VẼ BACKGROUND TRƯỚC
    goal_area_right = pygame.Rect(WINDOW_WIDTH - goal_depth, goal_y_top, goal_depth, goal_height)
    pygame.draw.rect(surface, goal_area_color, goal_area_right)
    
    # Lưới cầu môn phải
    for i in range(WINDOW_WIDTH - goal_depth + 5, WINDOW_WIDTH, 8):
        pygame.draw.line(surface, net_color, (i, goal_y_top), (i, goal_y_bottom), 1)
    for i in range(goal_y_top + 10, goal_y_bottom, 12):
        pygame.draw.line(surface, net_color, (WINDOW_WIDTH - goal_depth, i), (WINDOW_WIDTH, i), 1)
    
    # VẼ POST - CHỈ post trên và dưới, KHÔNG có post sau
    # Post cầu môn trái - CHỈ trên và dưới
    pygame.draw.rect(surface, post_color, (0, goal_y_top - post_width, goal_depth + post_width, post_width))
    pygame.draw.rect(surface, post_color, (0, goal_y_bottom, goal_depth + post_width, post_width))
    # KHÔNG vẽ post sau để bóng có thể vào
    
    # Post cầu môn phải - CHỈ trên và dưới
    pygame.draw.rect(surface, post_color, (WINDOW_WIDTH - goal_depth - post_width, goal_y_top - post_width, goal_depth + post_width, post_width))
    pygame.draw.rect(surface, post_color, (WINDOW_WIDTH - goal_depth - post_width, goal_y_bottom, goal_depth + post_width, post_width))
    # KHÔNG vẽ post sau để bóng có thể vào

    # Viền sáng cho post - CHỈ trên và dưới
    pygame.draw.rect(surface, (220, 220, 220), (0, goal_y_top - post_width, goal_depth + post_width, post_width), 2)
    pygame.draw.rect(surface, (220, 220, 220), (0, goal_y_bottom, goal_depth + post_width, post_width), 2)
    # KHÔNG vẽ viền cho post sau
    
    pygame.draw.rect(surface, (220, 220, 220), (WINDOW_WIDTH - goal_depth - post_width, goal_y_top - post_width, goal_depth + post_width, post_width), 2)
    pygame.draw.rect(surface, (220, 220, 220), (WINDOW_WIDTH - goal_depth - post_width, goal_y_bottom, goal_depth + post_width, post_width), 2)
    # KHÔNG vẽ viền cho post sau

def draw_hud(surface, score_left, score_right, font):
    # Tạo surface với độ trong suốt
    score_bg = pygame.Surface((200, 60))
    score_bg.set_alpha(128)  # Sử dụng set_alpha thay vì SRCALPHA để tương thích tốt hơn
    score_bg.fill((0, 0, 0))
    surface.blit(score_bg, (WINDOW_WIDTH//2 - 100, 10))
    
    # Vẽ viền
    pygame.draw.rect(surface, (255, 255, 255), (WINDOW_WIDTH//2 - 100, 10, 200, 60), 2)
    
    score_text = font.render(f"{score_left}", True, (255, 255, 255))
    surface.blit(score_text, (WINDOW_WIDTH//2 - 80, 25))
    
    vs_text = font.render(":", True, (255, 255, 255))
    surface.blit(vs_text, (WINDOW_WIDTH//2 - 10, 25))
    
    score_text2 = font.render(f"{score_right}", True, (255, 255, 255))
    surface.blit(score_text2, (WINDOW_WIDTH//2 + 30, 25))

    # Hiển thị trạng thái âm thanh
    sound_font = pygame.font.Font(None, 24)
    sound_status = "Sound: ON" if sound_manager.sound_enabled else "Sound: OFF"
    sound_color = (100, 255, 100) if sound_manager.sound_enabled else (255, 100, 100)
    sound_surface = sound_font.render(sound_status, True, sound_color)
    surface.blit(sound_surface, (WINDOW_WIDTH - 120, 10))

def draw_menu(surface, font):
    """Vẽ menu chọn chế độ chơi"""
    surface.fill(TABLE_COLOR)
    
    # Tiêu đề với font nhỏ hơn
    title_font = pygame.font.Font(None, 64)
    title_text = title_font.render("AIR HOCKEY", True, LINE_COLOR)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 80))
    surface.blit(title_text, title_rect)
    
    # Hướng dẫn chọn chế độ
    instruction_font = pygame.font.Font(None, 40)
    instruction_text = instruction_font.render("Choose Game Mode:", True, (255, 255, 255))
    instruction_rect = instruction_text.get_rect(center=(WINDOW_WIDTH//2, 140))
    surface.blit(instruction_text, instruction_rect)
    
    # Nút Player vs Player
    button_1v1 = pygame.Rect(WINDOW_WIDTH//2 - 150, 180, 300, 50)
    button_color_1v1 = PADDLE_BLUE
    pygame.draw.rect(surface, button_color_1v1, button_1v1)
    pygame.draw.rect(surface, BORDER_COLOR, button_1v1, 3)
    
    button_font = pygame.font.Font(None, 32)
    text_1v1 = button_font.render("1. Player vs Player", True, (255, 255, 255))
    text_rect_1v1 = text_1v1.get_rect(center=button_1v1.center)
    surface.blit(text_1v1, text_rect_1v1)
    
    # Nút Player vs AI
    button_1vAI = pygame.Rect(WINDOW_WIDTH//2 - 150, 250, 300, 50)
    button_color_1vAI = PADDLE_RED
    pygame.draw.rect(surface, button_color_1vAI, button_1vAI)
    pygame.draw.rect(surface, BORDER_COLOR, button_1vAI, 3)
    
    text_1vAI = button_font.render("2. Player vs AI", True, (255, 255, 255))
    text_rect_1vAI = text_1vAI.get_rect(center=button_1vAI.center)
    surface.blit(text_1vAI, text_rect_1vAI)
    
    # Nút Settings
    button_settings = pygame.Rect(WINDOW_WIDTH//2 - 150, 320, 300, 45)
    button_color_settings = (150, 150, 150)
    pygame.draw.rect(surface, button_color_settings, button_settings)
    pygame.draw.rect(surface, BORDER_COLOR, button_settings, 3)
    
    text_settings = button_font.render("3. Settings", True, (255, 255, 255))
    text_rect_settings = text_settings.get_rect(center=button_settings.center)
    surface.blit(text_settings, text_rect_settings)
    
    # Thêm nút Shop
    button_shop = pygame.Rect(WINDOW_WIDTH//2 - 150, 375, 300, 45)
    pygame.draw.rect(surface, (120, 120, 120), button_shop)
    pygame.draw.rect(surface, BORDER_COLOR, button_shop, 3)
    button_font = pygame.font.Font(None, 32)
    text_shop = button_font.render("4. Shop", True, (255, 255, 255))
    surface.blit(text_shop, text_shop.get_rect(center=button_shop.center))
    
    # Nút Back (shift xuống 5)
    button_exit = pygame.Rect(WINDOW_WIDTH//2 - 150, 430, 300, 45)
    pygame.draw.rect(surface, (100, 100, 100), button_exit)
    pygame.draw.rect(surface, BORDER_COLOR, button_exit, 3)
    text_exit = button_font.render("5. Back to Main Menu", True, (255, 255, 255))
    surface.blit(text_exit, text_exit.get_rect(center=button_exit.center))
    
    # Hướng dẫn điều khiển - Chuyển sang góc dưới bên trái
    control_font = pygame.font.Font(None, 24)
    controls_text = [
        "Use number keys or mouse to select",
        "ESC: Back to main menu | M: Toggle sound"
    ]
    
    start_y = WINDOW_HEIGHT - 50
    for i, text in enumerate(controls_text):
        control_surface = control_font.render(text, True, (150, 150, 150))
        # Căn lề trái tại x=15
        control_rect = control_surface.get_rect(topleft=(15, start_y + i*20))
        surface.blit(control_surface, control_rect)
    
    # Không gọi pygame.display.update() ở đây
    
def draw_mode_submenu(surface, font, mode_name):
    """Vẽ submenu cho từng chế độ chơi với New Game/Continue"""
    surface.fill(TABLE_COLOR)
    
    # Tiêu đề với tên chế độ
    title_font = pygame.font.Font(None, 56)
    if mode_name == "1v1":
        title_text = title_font.render("PLAYER VS PLAYER", True, PADDLE_BLUE)
    else:
        title_text = title_font.render("PLAYER VS AI", True, PADDLE_RED)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 70))
    surface.blit(title_text, title_rect)
    
    button_font = pygame.font.Font(None, 32)
    
    # Nút New Game - dùng màu primary (blue) cho đồng bộ
    button_new = pygame.Rect(WINDOW_WIDTH//2 - 150, 150, 300, 50)
    button_color_new = MENU_BUTTON_PRIMARY
    pygame.draw.rect(surface, button_color_new, button_new)
    pygame.draw.rect(surface, BORDER_COLOR, button_new, 3)
    
    text_new = button_font.render("1. New Game", True, (255, 255, 255))
    surface.blit(text_new, text_new.get_rect(center=button_new.center))
    
    # Nút Continue (nếu có) - dùng màu secondary (red) cho đồng bộ
    button_continue = None
    has_continue = game_started and current_saved_mode == mode_name
    
    if has_continue:
        button_continue = pygame.Rect(WINDOW_WIDTH//2 - 150, 220, 300, 50)
        button_color_continue = MENU_BUTTON_SECONDARY
        pygame.draw.rect(surface, button_color_continue, button_continue)
        pygame.draw.rect(surface, BORDER_COLOR, button_continue, 3)
        
        text_continue = button_font.render("2. Continue Game", True, (255, 255, 255))
        surface.blit(text_continue, text_continue.get_rect(center=button_continue.center))
        
        # Hiển thị điểm hiện tại
        score_font = pygame.font.Font(None, 24)
        current_score = f"Current Score: {score_left} - {score_right}"
        score_surface = score_font.render(current_score, True, (200, 200, 200))
        score_rect = score_surface.get_rect(center=(WINDOW_WIDTH//2, 275))
        surface.blit(score_surface, score_rect)
        
        y_offset = 70
    else:
        y_offset = 0
    
    # Thông tin điều khiển
    control_font = pygame.font.Font(None, 28)
    if mode_name == "1v1":
        controls_text = [
            "Player 1 (Blue): WASD keys",
            "Player 2 (Red): Arrow keys"
        ]
    else:
        controls_text = [
            "Player (Blue): WASD keys",
            "AI (Red): Computer controlled"
        ]
    
    start_y = 320 + y_offset
    for i, text in enumerate(controls_text):
        control_surface = control_font.render(text, True, (200, 200, 200))
        control_rect = control_surface.get_rect(center=(WINDOW_WIDTH//2, start_y + i*25))
        surface.blit(control_surface, control_rect)
    
    # Hướng dẫn
    guide_font = pygame.font.Font(None, 24)
    guide_texts = [
        "Press ESC to go back",
        "M: Toggle sound"
    ]
    
    guide_start_y = start_y + 80
    for i, text in enumerate(guide_texts):
        guide_surface = guide_font.render(text, True, (150, 150, 150))
        guide_rect = guide_surface.get_rect(center=(WINDOW_WIDTH//2, guide_start_y + i*20))
        surface.blit(guide_surface, guide_rect)
    
    return button_new, button_continue

def draw_difficulty_menu(surface, font, events):
    """Vẽ menu chọn độ khó AI và xử lý input."""
    global AI_DIFFICULTY, MENU_STATE, score_left, score_right, coin_tossing, coin_toss_timer, coin_toss_result, serving_player, waiting_for_serve, serve_touched, game_paused, goal_animation

    surface.fill(TABLE_COLOR)
    
    # Tiêu đề
    title_font = pygame.font.Font(None, 56)
    title_text = title_font.render("SELECT AI DIFFICULTY", True, LINE_COLOR)
    title_rect = title_text.get_rect(center=(WINDOW_WIDTH//2, 70))
    surface.blit(title_text, title_rect)
    
    button_font = pygame.font.Font(None, 32)
    
    # Các nút
    button_easy = pygame.Rect(WINDOW_WIDTH//2 - 150, 140, 300, 45)
    button_medium = pygame.Rect(WINDOW_WIDTH//2 - 150, 200, 300, 45)
    button_hard = pygame.Rect(WINDOW_WIDTH//2 - 150, 260, 300, 45)
    # Xóa nút Start Game

    def start_game_action():
        global MENU_STATE, score_left, score_right, coin_tossing, coin_toss_timer, coin_toss_result, serving_player, waiting_for_serve, serve_touched, game_paused, goal_animation
        ai_player.set_difficulty(AI_DIFFICULTY)
        save_settings()
        MENU_STATE = "playing"
        score_left = 0
        score_right = 0
        player1.reset_position()
        ai_player.reset_position()
        puck.reset("center")
        coin_tossing = True
        coin_toss_timer = 60
        coin_toss_result = coin_toss()
        serving_player = coin_toss_result
        waiting_for_serve = True
        serve_touched = False
        game_paused = False
        goal_animation = 0
        sound_manager.play_sound('game_start')

    # Xử lý sự kiện
    for event in events:
        if event.type == pygame.KEYDOWN:
            if event.key == pygame.K_1:
                AI_DIFFICULTY = "Easy"
                sound_manager.play_sound('menu_select')
            elif event.key == pygame.K_2:
                AI_DIFFICULTY = "Medium"
                sound_manager.play_sound('menu_select')
            elif event.key == pygame.K_3:
                AI_DIFFICULTY = "Hard"
                sound_manager.play_sound('menu_select')
            elif event.key == pygame.K_SPACE:
                start_game_action()
            elif event.key == pygame.K_ESCAPE:
                MENU_STATE = "mode_submenu"
                sound_manager.play_sound('menu_select')
        elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
            mouse_pos = pygame.mouse.get_pos()
            if button_easy.collidepoint(mouse_pos):
                AI_DIFFICULTY = "Easy"
                start_game_action()
            elif button_medium.collidepoint(mouse_pos):
                AI_DIFFICULTY = "Medium"
                start_game_action()
            elif button_hard.collidepoint(mouse_pos):
                AI_DIFFICULTY = "Hard"
                start_game_action()

    # Vẽ nút với màu sắc cập nhật
    pygame.draw.rect(surface, MENU_BUTTON_PRIMARY if AI_DIFFICULTY == "Easy" else MENU_BUTTON_NEUTRAL, button_easy)
    pygame.draw.rect(surface, BORDER_COLOR, button_easy, 3)
    text_easy = button_font.render("1. Easy - Relaxed Play", True, (255, 255, 255))
    surface.blit(text_easy, text_easy.get_rect(center=button_easy.center))
    
    pygame.draw.rect(surface, MENU_BUTTON_PRIMARY if AI_DIFFICULTY == "Medium" else MENU_BUTTON_NEUTRAL, button_medium)
    pygame.draw.rect(surface, BORDER_COLOR, button_medium, 3)
    text_medium = button_font.render("2. Medium - Balanced", True, (255, 255, 255))
    surface.blit(text_medium, text_medium.get_rect(center=button_medium.center))
    
    pygame.draw.rect(surface, MENU_BUTTON_SECONDARY if AI_DIFFICULTY == "Hard" else MENU_BUTTON_NEUTRAL, button_hard)
    pygame.draw.rect(surface, BORDER_COLOR, button_hard, 3)
    text_hard = button_font.render("3. Hard - Challenge Mode", True, (255, 255, 255))
    surface.blit(text_hard, text_hard.get_rect(center=button_hard.center))
    
    # Mô tả độ khó
    desc_font = pygame.font.Font(None, 26)
    descriptions = {
        "Easy": ["Slow reaction", "Basic movement", "Good for beginners"],
        "Medium": ["Normal reaction", "Smart positioning", "Balanced gameplay"],
        "Hard": ["Fast reaction", "Predictive AI", "Expert challenge"]
    }
    
    desc_text = descriptions.get(AI_DIFFICULTY, [])
    start_y = 330
    for i, text in enumerate(desc_text):
        desc_surface = desc_font.render(text, True, (200, 200, 200))
        desc_rect = desc_surface.get_rect(center=(WINDOW_WIDTH//2, start_y + i*22))
        surface.blit(desc_surface, desc_rect)
    
    # Hướng dẫn
    guide_font = pygame.font.Font(None, 28)
    guide_text = guide_font.render("Click difficulty or press SPACE to start", True, (255, 255, 255))
    guide_rect = guide_text.get_rect(center=(WINDOW_WIDTH//2, 430))
    surface.blit(guide_text, guide_rect)
    
    back_text = guide_font.render("Press ESC to go back", True, (150, 150, 150))
    back_rect = back_text.get_rect(center=(WINDOW_WIDTH//2, 465))
    surface.blit(back_text, back_rect)
    
    pygame.display.update()

def start_new_game():
    """Khởi tạo một trận đấu mới, reset điểm và bắt đầu tung đồng xu."""
    global MENU_STATE, score_left, score_right, current_saved_mode, coin_tossing, coin_toss_timer, coin_toss_result, serving_player, waiting_for_serve, serve_touched, game_paused, goal_animation

    score_left = 0
    score_right = 0
    current_saved_mode = GAME_MODE
    
    player1.reset_position()
    player2.reset_position()
    ai_player.reset_position()
    puck.reset("center")
    
    coin_tossing = True
    coin_toss_timer = 60
    coin_toss_result = coin_toss()
    serving_player = coin_toss_result
    waiting_for_serve = True
    serve_touched = False
    game_paused = False
    goal_animation = 0
    
    sound_manager.play_sound('game_start')
    
    if GAME_MODE == "1vAI":
        MENU_STATE = "difficulty"
    else:
        MENU_STATE = "playing"

def draw_settings_menu(surface, font):
    """Vẽ menu cài đặt"""
    surface.fill(TABLE_COLOR)
    title_font = pygame.font.Font(None, 56)
    title_text = title_font.render("SETTINGS", True, LINE_COLOR)
    surface.blit(title_text, title_text.get_rect(center=(WINDOW_WIDTH//2, 70)))

    setting_font = pygame.font.Font(None, 36)
    sound_text = setting_font.render("Sound:", True, (255, 255, 255))
    surface.blit(sound_text, (WINDOW_WIDTH//2 - 200, 150))
    sound_status = "ON" if sound_manager.sound_enabled else "OFF"
    sound_color = MENU_BUTTON_PRIMARY if sound_manager.sound_enabled else MENU_BUTTON_SECONDARY
    status_text = setting_font.render(sound_status, True, sound_color)
    surface.blit(status_text, (WINDOW_WIDTH//2 + 50, 150))

    volume_text = setting_font.render("Volume:", True, (255, 255, 255))
    surface.blit(volume_text, (WINDOW_WIDTH//2 - 200, 200))
    volume_bar_rect = pygame.Rect(WINDOW_WIDTH//2 - 50, 210, 200, 20)
    pygame.draw.rect(surface, (100, 100, 100), volume_bar_rect)
    pygame.draw.rect(surface, (255, 255, 255), volume_bar_rect, 2)
    volume_fill_width = int(200 * sound_manager.volume)
    volume_fill_rect = pygame.Rect(WINDOW_WIDTH//2 - 50, 210, volume_fill_width, 20)
    pygame.draw.rect(surface, MENU_BUTTON_PRIMARY, volume_fill_rect)
    volume_percent = int(sound_manager.volume * 100)
    percent_text = setting_font.render(f"{volume_percent}%", True, (255, 255, 255))
    surface.blit(percent_text, (WINDOW_WIDTH//2 + 170, 200))

    win_text = setting_font.render("Win Score:", True, (255, 255, 255))
    surface.blit(win_text, (WINDOW_WIDTH//2 - 200, 270))
    win_score_text = setting_font.render(f"{WIN_SCORE}", True, (255, 255, 255))
    surface.blit(win_score_text, (WINDOW_WIDTH//2 + 50, 270))

    instruction_font = pygame.font.Font(None, 28)
    instructions = [
        "S: Toggle Sound On/Off",
        "A/D: Decrease/Increase Volume",
        "Q/E: Decrease/Increase Win Score",
        "T: Test Sound",
        "ESC: Back to Menu"
    ]
    start_y = 350
    for i, instruction in enumerate(instructions):
        inst_surface = instruction_font.render(instruction, True, (200, 200, 200))
        inst_rect = inst_surface.get_rect(center=(WINDOW_WIDTH//2, start_y + i*30))
        surface.blit(inst_surface, inst_rect)

    pygame.display.update()
    return volume_bar_rect

# --- THÊM MỚI: Hàm vẽ giao diện Shop ---
def draw_shop_menu(surface, font, scroll_y=0):
    """Vẽ giao diện Shop với khả năng cuộn"""
    surface.fill(THEME["bg"])
    rects = {"skins": {}, "effects": {}, "back": None}

    # --- Constants for layout ---
    item_font = pygame.font.Font(None, 32)
    desc_font = pygame.font.Font(None, 24)
    header_font = pygame.font.Font(None, 40)
    start_x, base_y = 100, 120
    item_w, item_h = 250, 70
    gap_x, gap_y = 20, 20
    items_per_row = 3
    header_h = 40

    # --- Content drawing starts here, offset by scroll_y ---
    current_y = base_y + scroll_y

    # --- SKINS ---
    skins_header = header_font.render("PADDLE SKINS", True, THEME["title"])
    surface.blit(skins_header, (start_x, current_y))
    current_y += header_h

    equipped_skin = player_data.get_equipped("skin")
    for i, skin in enumerate(SHOP_ITEMS["skins"]):
        row = i // items_per_row
        col = i % items_per_row
        r = pygame.Rect(start_x + col * (item_w + gap_x), current_y + row * (item_h + gap_y), item_w, item_h)
        rects["skins"][skin["id"]] = r

        unlocked = player_data.is_unlocked(skin)
        equipped = equipped_skin == skin["id"]

        if equipped:
            bg_color, border_color = THEME["primary"], (255, 255, 255)
        elif unlocked:
            bg_color, border_color = THEME["neutral"], THEME["border"]
        else:
            bg_color, border_color = (40, 40, 40), (80, 80, 80)
        
        pygame.draw.rect(surface, bg_color, r, border_radius=5)
        pygame.draw.rect(surface, border_color, r, 2, border_radius=5)

        text_color = THEME["text"]
        name_surf = item_font.render(skin["name"], True, text_color)
        surface.blit(name_surf, (r.x + 15, r.y + 10))

        if equipped:
            status_text, status_color = "Equipped", (200, 255, 200)
        elif unlocked:
            status_text, status_color = "Owned", (180, 180, 180)
        else:
            price = skin.get('price', 0)
            status_text, status_color = f"Price: {price} Coins", (255, 215, 0)
        
        status_surf = desc_font.render(status_text, True, status_color)
        surface.blit(status_surf, (r.x + 15, r.y + 40))
    
    current_y += ((len(SHOP_ITEMS["skins"]) - 1) // items_per_row + 1) * (item_h + gap_y) + gap_y

    # --- EFFECTS ---
    effects_header = header_font.render("PUCK EFFECTS", True, THEME["title"])
    surface.blit(effects_header, (start_x, current_y))
    current_y += header_h

    equipped_effect = player_data.get_equipped("effect")
    for i, effect in enumerate(SHOP_ITEMS["effects"]):
        row = i // items_per_row
        col = i % items_per_row
        r = pygame.Rect(start_x + col * (item_w + gap_x), current_y + row * (item_h + gap_y), item_w, item_h)
        rects["effects"][effect["id"]] = r

        unlocked = player_data.is_unlocked(effect)
        equipped = equipped_effect == effect["id"]

        if equipped:
            bg_color, border_color = THEME["primary"], (255, 255, 255)
        elif unlocked:
            bg_color, border_color = THEME["neutral"], THEME["border"]
        else:
            bg_color, border_color = (40, 40, 40), (80, 80, 80)
            
        pygame.draw.rect(surface, bg_color, r, border_radius=5)
        pygame.draw.rect(surface, border_color, r, 2, border_radius=5)

        text_color = THEME["text"]
        name_surf = item_font.render(effect["name"], True, text_color)
        surface.blit(name_surf, (r.x + 15, r.y + 10))

        if equipped:
            status_text, status_color = "Equipped", (200, 255, 200)
        elif unlocked:
            status_text, status_color = "Owned", (180, 180, 180)
        else:
            price = effect.get('price', 0)
            status_text, status_color = f"Price: {price} Coins", (255, 215, 0)
            
        status_surf = desc_font.render(status_text, True, status_color)
        surface.blit(status_surf, (r.x + 15, r.y + 40))

    current_y += ((len(SHOP_ITEMS["effects"]) - 1) // items_per_row + 1) * (item_h + gap_y)
    total_content_height = current_y - scroll_y

    # --- Static Header and Footer (not scrolled) ---
    header_bg = pygame.Surface((WINDOW_WIDTH, 110))
    header_bg.fill(THEME["bg"])
    surface.blit(header_bg, (0, 0))

    title_font = pygame.font.Font(None, 56)
    title_text = title_font.render("SHOP", True, THEME["title"])
    surface.blit(title_text, title_text.get_rect(center=(WINDOW_WIDTH // 2, 40)))

    info_font = pygame.font.Font(None, 28)
    coins_text = f"Coins: {player_data.get_user_coins()}"
    coins_surf = info_font.render(coins_text, True, (255, 215, 0))
    surface.blit(coins_surf, coins_surf.get_rect(center=(WINDOW_WIDTH // 2, 80)))

    # --- Scrollbar ---
    view_height = WINDOW_HEIGHT
    if total_content_height > view_height:
        # Scrollbar track
        track_rect = pygame.Rect(WINDOW_WIDTH - 20, 0, 15, view_height)
        pygame.draw.rect(surface, (30, 30, 30), track_rect, border_radius=5)
        
        # Scrollbar handle
        handle_h = max(30, view_height * (view_height / total_content_height))
        scroll_ratio = -scroll_y / (total_content_height - view_height)
        handle_y = scroll_ratio * (view_height - handle_h)
        
        handle_rect = pygame.Rect(WINDOW_WIDTH - 20, handle_y, 15, handle_h)
        pygame.draw.rect(surface, THEME["neutral"], handle_rect, border_radius=5)

    pygame.display.update()
    return rects, total_content_height

# Khởi tạo UserInterface
ui_manager = UserInterface(WINDOW_GAME)
# Khởi tạo module player_data với tham chiếu đến ui_manager
player_data.init_player_data(ui_manager)

# Truyền theme cho UI (hỗ trợ cả khi không có set_theme)
if hasattr(ui_manager, "set_theme"):
    ui_manager.set_theme(THEME)
else:
    ui_manager.theme = getattr(ui_manager, "theme", {})
    ui_manager.theme.update(THEME)
    for k, v in THEME.items():
        setattr(ui_manager, f"color_{k}", v)

class AIPlayer(Player):
	"""AI Player với thuật toán thông minh"""
	def __init__(self, x, y, radius=35, player_side="right"):
		super().__init__(x, y, radius, player_side)
		# đánh dấu đây là AI để Puck có thể áp dụng hitbox nghiêm ngặt hơn
		self.is_ai = True
		self.set_difficulty("Medium")
		self.target_x = x
		self.target_y = y
		self.reaction_timer = 0
		self.mode = "defense"
		self.last_puck_pos = (x, y)
		self.attack_cooldown = 0
		self.mode_timer = 0
		self.serve_target_y = None
		self.last_serve_time = 0
		self.move_speed = self.speed
		self.velocity_x = 0
		self.velocity_y = 0
		self.acceleration = 0.8
		self.deceleration = 0.85
		self.retreat_timer = 0
		self.last_hit_time = 0

	def set_difficulty(self, difficulty):
		"""Thiết lập độ khó AI (phân hóa chủ yếu bằng tốc độ phản ứng)"""
		if difficulty == "Easy":
			self.difficulty = 0.3
			self.reaction_delay = 30          # phản ứng rất chậm (nửa giây)
			self.prediction_factor = 0.1
			self.prediction_horizon = 8       # dự đoán rất ngắn
			self.attack_chance = 0.2
			self.error_range = 70             # sai số rất lớn
			self.move_speed_base = 4          # di chuyển rất chậm
		elif difficulty == "Medium":
			self.difficulty = 0.7
			self.reaction_delay = 12          # phản ứng vừa phải
			self.prediction_factor = 0.6
			self.prediction_horizon = 20
			self.attack_chance = 0.5
			self.error_range = 25
			self.move_speed_base = 7          # tốc độ gần bằng người chơi
		elif difficulty == "Hard":
			self.difficulty = 0.95
			self.reaction_delay = 3           # phản ứng gần như tức thì
			self.prediction_factor = 0.9
			self.prediction_horizon = 30      # dự đoán xa và chính xác
			self.attack_chance = 0.8
			self.error_range = 5              # sai số rất nhỏ
			self.move_speed_base = 9          # nhanh hơn người chơi

		if difficulty == "Easy":
			self.mode_cooldown = 30
		elif difficulty == "Medium":
			self.mode_cooldown = 15
		else:
			self.mode_cooldown = 5

	def ai_move(self, puck, can_move=True, force_defense=False, serve_mode=False):
		"""AI di chuyển với logic cải thiện phòng thủ"""
		if not can_move:
			return

		self.trail.append((self.x, self.y))
		if len(self.trail) > 8:
			self.trail.pop(0)

		# đếm ngược phản ứng
		self.reaction_timer = max(0, self.reaction_timer - 1)
		self.attack_cooldown = max(0, self.attack_cooldown - 1)
		self.retreat_timer = max(0, self.retreat_timer - 1)

		# Serve mode giữ nguyên nhưng chặt hơn (tránh hit sớm)
		if serve_mode:
			target_x = max(WINDOW_WIDTH//2 + self.radius + 10, puck.x - 40)
			target_y = puck.y

			target_x = min(WINDOW_WIDTH - self.radius - 30, target_x)
			target_y = max(self.radius + 30, min(WINDOW_HEIGHT - self.radius - 30, target_y))

			dx = target_x - self.x
			dy = target_y - self.y

			if abs(dx) > 2:
				self.x += 3 if dx > 0 else -3
			if abs(dy) > 2:
				self.y += 3 if dy > 0 else -3

			dist_to_puck = math.hypot(puck.x - self.x, puck.y - self.y)
			# Ngưỡng bắt cú serve chặt hơn; yêu cầu puck nằm phía trước AI và paddle có chút động lượng về phía puck
			paddle_vel_x = 0
			paddle_vel_y = 0
			if len(self.trail) >= 2:
				paddle_vel_x = self.trail[-1][0] - self.trail[-2][0]
				paddle_vel_y = self.trail[-1][1] - self.trail[-2][1]
			dot = paddle_vel_x * (puck.x - self.x) + paddle_vel_y * (puck.y - self.y)

			if dist_to_puck <= self.radius + puck.radius + 8 and puck.x < self.x + 20 and (abs(dot) > 0.5 or dist_to_puck <= (self.radius + puck.radius)):
				# Thực hiện serve mạnh nhưng an toàn
				puck.vel_x = -18
				puck.vel_y = max(-8, min(8, random.uniform(-6, 6)))
				global waiting_for_serve, serve_touched
				waiting_for_serve = False
				serve_touched = True
				self.last_hit_time = pygame.time.get_ticks()
				self.retreat_timer = 90
			return

		# CHỈ cập nhật target khi hết thời gian phản ứng -> tạo khác biệt rõ rệt theo độ khó
		if self.reaction_timer == 0:
			# Logic chọn target (giữ nguyên ý tưởng cũ, bổ sung dự đoán + sai số)
			if self.retreat_timer > 0 or force_defense:
				if AI_DIFFICULTY == "Easy":
					defense_x = WINDOW_WIDTH - 150
				elif AI_DIFFICULTY == "Medium":
					defense_x = WINDOW_WIDTH - 130
				else:
					defense_x = WINDOW_WIDTH - 110

				# dự đoán điểm đến của puck theo horizon
				predicted_y = puck.y + puck.vel_y * (self.prediction_horizon if puck.vel_x > 0 else 6)
				new_tx = defense_x
				new_ty = predicted_y
			else:
				puck_speed = math.sqrt(puck.vel_x**2 + puck.vel_y**2)
			
				approaching = puck.vel_x > 0 and puck.x > WINDOW_WIDTH * 0.6
				
				if approaching or puck.x > WINDOW_WIDTH * 0.75:
					new_tx = WINDOW_WIDTH - 120
					new_ty = puck.y + puck.vel_y * self.prediction_horizon
				elif puck.x < WINDOW_WIDTH * 0.6 and puck_speed < 8:
					new_tx = max(WINDOW_WIDTH//2 + 50, puck.x + 40)
					new_ty = puck.y
				else:
					new_tx = WINDOW_WIDTH - 120
					new_ty = puck.y + puck.vel_y * (self.prediction_horizon * 0.5)

			# Thêm sai số theo độ khó (Easy nhiều sai số nhất)
			noise = random.uniform(-self.error_range, self.error_range) * 0.3
			new_ty += noise

			# Giới hạn target
			new_tx = max(WINDOW_WIDTH//2 + self.radius + 10, min(WINDOW_WIDTH - self.radius - 30, new_tx))
			new_ty = max(self.radius + 30, min(WINDOW_HEIGHT - self.radius - 30, new_ty))

			# Gán target mới
			self.target_x, self.target_y = new_tx, new_ty
			# Reset timer phản ứngs
			self.reaction_timer = self.reaction_delay
		# else: giữ nguyên self.target_x, self.target_y đã quyết định từ trước

		# Di chuyển theo tốc độ nền tảng theo độ khó
		dx = self.target_x - self.x
		dy = self.target_y - self.y
		
		base_speed = self.move_speed_base
		move_speed = int(base_speed * (0.8 if self.retreat_timer > 0 else 1.0))

		if abs(dx) > move_speed:
			self.x += move_speed if dx > 0 else -move_speed
		else:
			self.x = self.target_x
			
		if abs(dy) > move_speed:
			self.y += move_speed if dy > 0 else -move_speed
		else:
			self.y = self.target_y

		# Đảm bảo trong boundaries
		self.x = max(WINDOW_WIDTH//2 + self.radius + 10, min(WINDOW_WIDTH - self.radius - 30, self.x))
		self.y = max(self.radius + 30, min(WINDOW_HEIGHT - self.radius - 30, self.y))



		if force_defense or self.retreat_timer > 0:
			return

		# Tấn công cải thiện khi có cơ hội (giữ nguyên, vẫn khác biệt nhờ phản ứng)
		dx = puck.x - self.x
		dy = puck.y - self.y
		distance = math.hypot(dx, dy)
		puck_speed = math.sqrt(puck.vel_x**2 + puck.vel_y**2)
		
		# Chỉ tấn công khi gần và puck chậm; tinh chỉnh để giảm lỗi phản lưới
		if distance < self.radius + puck.radius + 28 and puck_speed < 6:
			current_time = pygame.time.get_ticks()
			if current_time - self.last_hit_time > 500:
				# Lấy vận tốc paddle từ trail
				paddle_vel_x = 0
				paddle_vel_y = 0
				if len(self.trail) >= 2:
					paddle_vel_x = self.trail[-1][0] - self.trail[-2][0]
					paddle_vel_y = self.trail[-1][1] - self.trail[-2][1]
				paddle_speed = math.hypot(paddle_vel_x, paddle_vel_y)
				# Yêu cầu paddle thực sự di chuyển hướng về puck hoặc rất gần (tránh hit "ảo")
				dot_move = paddle_vel_x * dx + paddle_vel_y * dy
				moving_towards = dot_move > 0.5 or paddle_speed > 0.6

				# Nếu AI không thực sự đẩy tới puck, giảm tần suất tấn công (tùy difficulty)
				if not moving_towards and random.random() > self.difficulty:
					return

				# Lựa chọn lực theo độ khó
				if AI_DIFFICULTY == "Easy":
					force = 18
				elif AI_DIFFICULTY == "Medium":
					force = 22
				else:
					force = 26

				# Nếu puck rất gần khu vực cầu môn AI, giảm lực và hướng về giữa sân để tránh phản lưới
				safety_x = WINDOW_WIDTH - 120
				if puck.x > WINDOW_WIDTH - 120:
					force = min(force, 14 + int(self.difficulty * 6))
					goal_y = WINDOW_HEIGHT // 2
				else:
					goal_y = WINDOW_HEIGHT // 2
					if AI_DIFFICULTY == "Easy":
						goal_y += random.uniform(-80, 80)
					elif AI_DIFFICULTY == "Medium":
						goal_y += random.uniform(-50, 50)
					else:
						goal_y += random.uniform(-30, 30)
				
				# Tính hướng tới khung bên kia (đảm bảo AI đánh ra ngoài, không đánh về cầu môn mình)
				direction_x = -1  # AI ở phải -> đánh sang trái
				# Tính thành phần y hợp lý và giới hạn
				direction_y = (goal_y - puck.y) / max(abs(goal_y - puck.y), 120)
				direction_y = max(-0.6, min(0.6, direction_y))
				
				# Áp lực dựa trên force nhưng thêm thành phần từ paddle movement (nhẹ)
				puck.vel_x = direction_x * force + paddle_vel_x * 1.0
				puck.vel_y = direction_y * force + paddle_vel_y * 1.0

				# Bảo đảm vel_x luôn ra khỏi khung AI (tránh phản lưới do logic vô tình)
				if puck.vel_x > -6:
					puck.vel_x = -max(6, abs(puck.vel_x))

				# Hạn chế component đứng quá lớn
				if abs(puck.vel_y) > 22:
					puck.vel_y = 22 * (1 if puck.vel_y > 0 else -1)

				self.last_hit_time = current_time
				self.retreat_timer = 60

# Save/Load system

def save_settings():
    """Lưu settings vào file"""
    settings = {
        'sound_enabled': sound_manager.sound_enabled,
        'volume': sound_manager.volume,
        'win_score': WIN_SCORE,
        'ai_difficulty': AI_DIFFICULTY
    }
    
    try:
        save_dir = os.path.dirname(__file__)
        settings_file = os.path.join(save_dir, 'settings.json')
        with open(settings_file, 'w') as f:
            json.dump(settings, f, indent=2)
        # Xóa thông báo console để không làm phiền
        # print("Settings saved successfully")
    except Exception as e:
        print(f"Error saving settings: {e}")

def load_settings():
    """Load settings từ file"""
    global WIN_SCORE, AI_DIFFICULTY
    
    try:
        save_dir = os.path.dirname(__file__)
        settings_file = os.path.join(save_dir, 'settings.json')
        
        if os.path.exists(settings_file):
            with open(settings_file, 'r') as f:
                settings = json.load(f)
            
            sound_manager.sound_enabled = settings.get('sound_enabled', True)
            sound_manager.set_volume(settings.get('volume', 0.7))
            WIN_SCORE = settings.get('win_score', 15)
            AI_DIFFICULTY = settings.get('ai_difficulty', 'Medium')
            
            # Xóa thông báo console
            # print("Settings loaded successfully")
            return True
    except Exception as e:
        print(f"Error loading settings: {e}")
    
    return False

def save_game():
    """Lưu trạng thái game hiện tại vào một file chung."""
    if not game_started or not ui_manager.current_user:
        return False
    
    username = ui_manager.current_user
    
    game_data = {
        'game_mode': GAME_MODE,
        'ai_difficulty': AI_DIFFICULTY,
        'score_left': score_left,
        'score_right': score_right,
        'current_saved_mode': current_saved_mode,
        'player1_pos': {'x': player1.x, 'y': player1.y},
        'player2_pos': {'x': player2.x, 'y': player2.y},
        'ai_player_pos': {'x': ai_player.x, 'y': ai_player.y},
        'puck_pos': {'x': puck.x, 'y': puck.y, 'vel_x': puck.vel_x, 'vel_y': puck.vel_y},
        'serving_player': serving_player,
        'waiting_for_serve': waiting_for_serve
    }
    
    try:
        save_dir = os.path.dirname(__file__)
        game_file = os.path.join(save_dir, 'savegame.json')
        
        # Đọc dữ liệu cũ (nếu có)
        try:
            with open(game_file, 'r') as f:
                all_saves = json.load(f)
        except (FileNotFoundError, json.JSONDecodeError):
            all_saves = {}
            
        # Cập nhật dữ liệu cho người dùng hiện tại
        all_saves[username] = game_data
        
        # Ghi lại toàn bộ dữ liệu
        with open(game_file, 'w') as f:
            json.dump(all_saves, f, indent=2)
            
        return True
    except Exception as e:
        print(f"Error saving game for user {username}: {e}")
        return False

def load_game():
    """Load trạng thái game đã lưu cho người dùng hiện tại từ file chung."""
    global GAME_MODE, AI_DIFFICULTY, score_left, score_right, current_saved_mode
    global serving_player, waiting_for_serve, game_started
    
    if not ui_manager.current_user:
        return False

    username = ui_manager.current_user
    
    try:
        save_dir = os.path.dirname(__file__)
        game_file = os.path.join(save_dir, 'savegame.json')
        
        if os.path.exists(game_file):
            with open(game_file, 'r') as f:
                all_saves = json.load(f)
            
            # Lấy dữ liệu của người dùng hiện tại
            game_data = all_saves.get(username)
            
            if not game_data:
                return False # Không có save cho user này

            GAME_MODE = game_data.get('game_mode', '1v1')
            AI_DIFFICULTY = game_data.get('ai_difficulty', 'Medium')
            score_left = game_data.get('score_left', 0)
            score_right = game_data.get('score_right', 0)
            current_saved_mode = game_data.get('current_saved_mode', None)
            
            # Restore player positions
            player1_pos = game_data.get('player1_pos', {'x': 100, 'y': WINDOW_HEIGHT//2})
            player1.x = player1_pos['x']
            player1.y = player1_pos['y']
            
            player2_pos = game_data.get('player2_pos', {'x': WINDOW_WIDTH-100, 'y': WINDOW_HEIGHT//2})
            player2.x = player2_pos['x']
            player2.y = player2_pos['y']
            
            ai_player_pos = game_data.get('ai_player_pos', {'x': WINDOW_WIDTH-100, 'y': WINDOW_HEIGHT//2})
            ai_player.x = ai_player_pos['x']
            ai_player.y = ai_player_pos['y']
            ai_player.set_difficulty(AI_DIFFICULTY)
            
            # Restore puck
            puck_pos = game_data.get('puck_pos', {'x': WINDOW_WIDTH//2, 'y': WINDOW_HEIGHT//2, 'vel_x': 0, 'vel_y': 0})
            puck.x = puck_pos['x']
            puck.y = puck_pos['y']
            puck.vel_x = puck_pos['vel_x']
            puck.vel_y = puck_pos['vel_y']
            
            serving_player = game_data.get('serving_player', 'left')
            waiting_for_serve = game_data.get('waiting_for_serve', False)
            game_started = True
            
            return True
    except Exception as e:
        print(f"Error loading game for user {username}: {e}")
    
    return False

def reset_game_state():
    """Reset tất cả các biến trạng thái game về mặc định."""
    global score_left, score_right, game_started, current_saved_mode, match_winner
    global coin_tossing, waiting_for_serve, game_paused, goal_animation
    
    score_left = 0
    score_right = 0
    game_started = False
    current_saved_mode = None
    match_winner = None
    coin_tossing = False
    waiting_for_serve = False
    game_paused = False
    goal_animation = 0
    
    player1.reset_position()
    player2.reset_position()
    ai_player.reset_position()
    puck.reset()

def coin_toss():
    """Tung đồng xu để xác định người giao bóng đầu tiên"""
    return random.choice(["left", "right"])

# Đặt lại trạng thái game khi bắt đầu vòng lặp mới
can_player1_move = True
can_player2_move = True
touched1 = False
touched2 = False

# Load settings khi khởi động
load_settings()
# Load shop progress once at start
player_data.ensure_user_profile()

# Khởi tạo đối tượng
run = True
clock = pygame.time.Clock()
player1 = Player(100, WINDOW_HEIGHT//2, player_side="left")
player2 = Player(WINDOW_WIDTH-100, WINDOW_HEIGHT//2, player_side="right")
ai_player = AIPlayer(WINDOW_WIDTH-100, WINDOW_HEIGHT//2, player_side="right")
puck = Puck(WINDOW_WIDTH//2, WINDOW_HEIGHT//2)
score_left = 0
score_right = 0
font = pygame.font.Font(None, 48)
shop_scroll_y = 0

MENU_STATE = "login"  # Thay đổi từ "menu" thành "login"
GAME_MODE = "1v1"    # "1v1" hoặc "1vAI"
AI_DIFFICULTY = "Medium"  # "Easy", "Medium", "Hard"

# Thêm biến để lưu chế độ game hiện tại
current_saved_mode = None

# Thêm biến cho hiệu ứng và điều khiển lượt
game_paused = False
goal_animation = 0
serving_player = None
game_started = False

# Thêm biến trạng thái giao bóng và hiệu ứng tung đồng xu
first_server = None
coin_tossing = False
coin_toss_result = None
coin_toss_timer = 0
waiting_for_serve = False
serve_touched = False

# Thêm biến cho giới hạn điểm thắng trận
WIN_SCORE = 15
match_winner = None

# Biến cho thông báo tạm thời
temp_message = None
temp_message_timer = 0
temp_message_color = (255, 255, 255)

def set_temp_message(message, color=(255, 255, 255), duration=120):
    """Hàm để thiết lập một thông báo tạm thời trên màn hình."""
    global temp_message, temp_message_timer, temp_message_color
    temp_message = message
    temp_message_color = color
    temp_message_timer = duration

# Gán hàm này cho ui_manager để các module khác có thể gọi
ui_manager.set_temp_message = set_temp_message

# Xóa việc load game ở đây, sẽ load sau khi đăng nhập
# if load_game():
#     # Chỉ hiển thị khi thực sự có game được restore
#     pass
current_user = None

def draw_global_elements(surface):
    """Vẽ các thành phần chung như thông báo tạm thời."""
    global temp_message, temp_message_timer
    # Vẽ thông báo tạm thời nếu có
    if temp_message and temp_message_timer > 0:
        msg_font = pygame.font.Font(None, 32)
        msg_surf = msg_font.render(temp_message, True, temp_message_color)
        msg_rect = msg_surf.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT - 30))
        
        # Vẽ nền cho thông báo
        bg_rect = msg_rect.inflate(20, 10)
        bg_surf = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
        bg_surf.fill((0, 0, 0, 180))
        surface.blit(bg_surf, (err_rect.x - 10, err_rect.y - 5))
        surface.blit(msg_surf, msg_rect)
        
        temp_message_timer -= 1
    else:
        temp_message = None

while run:
    clock.tick(60)
    
    # Lấy events để truyền cho UI manager
    events = pygame.event.get()
    
    # Kiểm tra quit event trước tiên để tránh treo
    for event in events:
        if event.type == pygame.QUIT:
            pygame.quit()
            exit()
    
    if MENU_STATE == "login":
        # Hiển thị màn hình đăng nhập và kiểm tra tính hợp lệ của thông tin đăng nhập
        next_state = ui_manager.show_login_screen(events)
        if next_state == "quit":
            run = False
        else:
            # Nếu UI muốn chuyển tới main_menu (tức login thành công), xác nhận current_user
            if next_state == "main_menu":
                # Kiểm tra nếu người dùng đã thay đổi
                new_user = getattr(ui_manager, "current_user", None)
                if new_user and new_user != current_user:
                    # Reset trạng thái game cũ khi người dùng mới đăng nhập
                    reset_game_state()
                    current_user = new_user
                    # Tải game cho người dùng mới (nếu có)
                    load_game()

                # CHỈ SỬA: Cho phép cả Guest đi tiếp
                if current_user:
                    MENU_STATE = next_state
                    # đảm bảo hồ sơ shop tồn tại cho user/Guest
                    player_data.ensure_user_profile()
                    # xóa lỗi đăng nhập nếu có
                    try:
                        ui_manager.login_error = ""
                        if hasattr(ui_manager, "set_login_error"):
                            ui_manager.set_login_error("")

                    except:
                        pass
                    try:
                        sound_manager.play_sound('menu_select')
                    except:
                        pass
                    # đảmd bảo hồ sơ shop tồn tại cho user/Guest
                    try:
                        player_data.ensure_user_profile()
                    except:
                        pass
                else:
                    MENU_STATE = "login"
                    if hasattr(ui_manager, "set_login_error"):
                        try:
                            ui_manager.set_login_error("Invalid username or password.")
                        except:
                            pass
                    else:
                        try:
                            ui_manager.login_error = "Invalid username or password."
                        except:
                            pass
                    print("Login failed: invalid username or password")
            else:
                # Các chuyển hướng khác (ví dụ register) vẫn cho phép
                MENU_STATE = next_state

        # Hiển thị lỗi đăng nhập (nếu có) lên đầu màn hình login/menu
        login_error = getattr(ui_manager, "login_error", None)
        if login_error:
            try:
                err_font = pygame.font.Font(None, 28)
                err_surf = err_font.render(str(login_error), True, (255, 120, 120))
                err_rect = err_surf.get_rect(center=(WINDOW_WIDTH//2, 40))
                # background
                bg_surf = pygame.Surface((err_rect.width + 20, err_rect.height + 10), pygame.SRCALPHA)
                bg_surf.fill((0, 0, 0, 160))
                WINDOW_GAME.blit(bg_surf, (err_rect.x - 10, err_rect.y - 5))
                WINDOW_GAME.blit(err_surf, err_rect)
            except Exception:
                pass

        # Bỏ pygame.display.update() ở đây
    
    elif MENU_STATE == "register":
        # Hiển thị màn hình đăng ký
        next_state = ui_manager.show_register_screen(events)
        if next_state == "quit":
            run = False
        else:
            # Nếu đăng ký thành công và chuyển về màn hình login
            if next_state == "login" and getattr(ui_manager, 'registration_success', False):
                set_temp_message("Account created! Please log in.", (100, 255, 100))
                ui_manager.registration_success = False # Reset cờ sau khi hiển thị
            MENU_STATE = next_state
        # Bỏ pygame.display.update() ở đây
    
    elif MENU_STATE == "main_menu":
        # Hiển thị menu chính sau khi đăng nhập
        next_state = ui_manager.show_main_menu(events)
        if next_state == "play":
            MENU_STATE = "menu"  # Chuyển đến menu chọn chế độ
        elif next_state == "profile":
            MENU_STATE = "profile"
        elif next_state == "login":
            # Khi logout, reset trạng thái game
            reset_game_state()
            current_user = None # Đặt lại người dùng hiện tại
            MENU_STATE = "login"
        elif next_state == "quit":
            run = False
        else:
            MENU_STATE = next_state
        # Bỏ pygame.display.update() ở đây
    
    elif MENU_STATE == "profile":
        # Hiển thị hồ sơ người chơi
        next_state = ui_manager.show_profile_screen(events)
        if next_state == "main_menu":
            MENU_STATE = "main_menu"
        elif next_state == "quit":
            run = False
        else:
            MENU_STATE = next_state
        # Bỏ pygame.display.update() ở đây
    
    elif MENU_STATE == "menu":
        # Hiển thị menu chọn chế độ chơi (menu cũ)
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_1:
                    GAME_MODE = "1v1"
                    MENU_STATE = "mode_submenu"
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_2:
                    GAME_MODE = "1vAI" 
                    MENU_STATE = "mode_submenu"
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_3:
                    MENU_STATE = "settings"
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_4:
                    MENU_STATE = "shop"
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_5:
                    MENU_STATE = "main_menu"
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_ESCAPE:
                    MENU_STATE = "main_menu"
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_m:
                    sound_enabled = sound_manager.toggle_sound()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                button_1v1 = pygame.Rect(WINDOW_WIDTH//2 - 150, 180, 300, 50)
                button_1vAI = pygame.Rect(WINDOW_WIDTH//2 - 150, 250, 300, 50)
                button_settings = pygame.Rect(WINDOW_WIDTH//2 - 150, 320, 300, 45)
                button_shop = pygame.Rect(WINDOW_WIDTH//2 - 150, 375, 300, 45)
                button_exit = pygame.Rect(WINDOW_WIDTH//2 - 150, 430, 300, 45)
                
                if button_1v1.collidepoint(mouse_pos):
                    GAME_MODE = "1v1"
                    MENU_STATE = "mode_submenu"
                    sound_manager.play_sound('menu_select')
                elif button_1vAI.collidepoint(mouse_pos):
                    GAME_MODE = "1vAI"
                    MENU_STATE = "mode_submenu"
                    sound_manager.play_sound('menu_select')
                elif button_settings.collidepoint(mouse_pos):
                    MENU_STATE = "settings"
                    sound_manager.play_sound('menu_select')
                elif button_shop.collidepoint(mouse_pos):
                    MENU_STATE = "shop"
                    sound_manager.play_sound('menu_select')
                elif button_exit.collidepoint(mouse_pos):
                    MENU_STATE = "main_menu"
                    sound_manager.play_sound('menu_select')
        draw_menu(WINDOW_GAME, font)

    elif MENU_STATE == "mode_submenu":
        # Hiển thị submenu cho chế độ đã chọn
        for event in events:
            if event.type == pygame.KEYDOWN:
                has_continue = game_started and current_saved_mode == GAME_MODE
                if event.key == pygame.K_1:
                    start_new_game()
                elif event.key == pygame.K_2 and has_continue:
                    MENU_STATE = "playing"
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_ESCAPE:
                    MENU_STATE = "menu"
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_m:
                    sound_enabled = sound_manager.toggle_sound()
            elif event.type == pygame.MOUSEBUTTONDOWN:
                mouse_pos = pygame.mouse.get_pos()
                has_continue = game_started and current_saved_mode == GAME_MODE
                button_new = pygame.Rect(WINDOW_WIDTH//2 - 150, 150, 300, 50)
                button_continue = pygame.Rect(WINDOW_WIDTH//2 - 150, 220, 300, 50) if has_continue else None
                
                if button_new.collidepoint(mouse_pos):
                    start_new_game()
                elif button_continue and button_continue.collidepoint(mouse_pos):
                    MENU_STATE = "playing"
                    sound_manager.play_sound('menu_select')
        
        draw_mode_submenu(WINDOW_GAME, font, GAME_MODE)
        # Bỏ pygame.display.update() ở đây

    elif MENU_STATE == "difficulty":
        # Hiển thị menu chọn độ khó và xử lý input
        draw_difficulty_menu(WINDOW_GAME, font, events)
        
        # Bỏ pygame.display.update() ở đây

    elif MENU_STATE == "settings":
        # Hiển thị menu settings (fixed: draw the settings screen, not difficulty screen)
        # Keyboard handling
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    MENU_STATE = "menu"
                    save_settings()
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_s:
                    sound_manager.toggle_sound()
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_a:
                    sound_manager.set_volume(max(0.0, sound_manager.volume - 0.1))
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_d:
                    sound_manager.set_volume(min(1.0, sound_manager.volume + 0.1))
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_q:
                    WIN_SCORE = max(1, WIN_SCORE - 1)
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_e:
                    WIN_SCORE += 1
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_t:
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_m:
                    sound_manager.toggle_sound()
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = pygame.mouse.get_pos()
                # Click volume bar to set volume directly
                volume_bar_rect = pygame.Rect(WINDOW_WIDTH//2 - 50, 210, 200, 20)
                if volume_bar_rect.collidepoint((mx, my)):
                    ratio = (mx - volume_bar_rect.x) / volume_bar_rect.w
                    sound_manager.set_volume(max(0.0, min(1.0, ratio)))
        # Draw settings UI
        draw_settings_menu(WINDOW_GAME, font)

    # --- THÊM MỚI: Hàm vẽ giao diện Shop ---
    elif MENU_STATE == "shop":
        rects, content_h = draw_shop_menu(WINDOW_GAME, font, shop_scroll_y)
        
        for event in events:
            if event.type == pygame.KEYDOWN and event.key == pygame.K_ESCAPE:
                MENU_STATE = "menu"
                shop_scroll_y = 0 # Reset scroll on exit
                sound_manager.play_sound('menu_select')
            elif event.type == pygame.MOUSEWHEEL:
                # Scroll speed
                shop_scroll_y += event.y * 20
                # Clamp scroll
                max_scroll = 0
                min_scroll = -(content_h - WINDOW_HEIGHT) if content_h > WINDOW_HEIGHT else 0
                shop_scroll_y = max(min_scroll, min(max_scroll, shop_scroll_y))
            elif event.type == pygame.MOUSEBUTTONDOWN and event.button == 1:
                mx, my = pygame.mouse.get_pos()
                # Equip skin
                clicked = False
                for skin_id, r in rects["skins"].items():
                    if r.collidepoint((mx, my)):
                        it = find_item("skins", skin_id)
                        if it:
                            if player_data.is_unlocked(it):
                                player_data.equip_item("skin", skin_id)
                                sound_manager.play_sound('menu_select')
                            elif player_data.purchase_item(it):
                                # Purchased successfully, now equip it
                                player_data.equip_item("skin", skin_id)
                                sound_manager.play_sound('goal') # Success sound
                            else:
                                # Not enough coins
                                sound_manager.play_sound('wall_hit') # Fail sound
                        clicked = True
                        break
                # Equip effect
                if not clicked:
                    for eff_id, r in rects["effects"].items():
                        if r.collidepoint((mx, my)):
                            it = find_item("effects", eff_id)
                            if it:
                                if player_data.is_unlocked(it):
                                    player_data.equip_item("effect", eff_id)
                                    sound_manager.play_sound('menu_select')
                                elif player_data.purchase_item(it):
                                    player_data.equip_item("effect", eff_id)
                                    sound_manager.play_sound('goal')
                                else:
                                    sound_manager.play_sound('wall_hit')
                            clicked = True
                            break
                # Back
                if rects.get("back") and rects["back"].collidepoint((mx, my)):
                    MENU_STATE = "menu"
                    shop_scroll_y = 0 # Reset scroll on exit
                    sound_manager.play_sound('menu_select')
        # Redraw to reflect any equip changes
        draw_shop_menu(WINDOW_GAME, font, shop_scroll_y)

    elif MENU_STATE == "game_over":
        # Hiển thị màn hình kết thúc trận
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_SPACE:
                    # Quay về main menu
                    MENU_STATE = "main_menu"
                    match_winner = None
                elif event.key == pygame.K_r:
                    # Restart game với cùng mode
                    match_winner = None
                    score_left = 0
                    score_right = 0
                    player1.reset_position()
                    if GAME_MODE == "1vAI":
                        ai_player.reset_position()
                    else:
                        player2.reset_position()
                    puck.reset("center")
                    MENU_STATE = "playing"
                    # Reset game state
                    coin_tossing = True
                    coin_toss_timer = 60
                    coin_toss_result = coin_toss()
                    serving_player = coin_toss_result
                    waiting_for_serve = True
                    serve_touched = False
                    game_paused = False
                    goal_animation = 0
                elif event.key == pygame.K_ESCAPE:
                    run = False

        # Vẽ màn hình kết thúc
        draw_table(WINDOW_GAME)
        draw_goals(WINDOW_GAME)
               # Vẽ text winner
        over_font = pygame.font.Font(None, 64)
        if match_winner is None:
            over_text = over_font.render("Game Over", True, (255, 255, 255))
        else:
            over_text = over_font.render(f"{match_winner} WINS!", True, (255, 255, 255))
        over_rect = over_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 - 40))
        WINDOW_GAME.blit(over_text, over_rect)

        # Hiển thị điểm cuối trận
        final_score_font = pygame.font.Font(None, 48)
        final_score_text = final_score_font.render(f"Final Score: {score_left} - {score_right}", True, (255, 255, 255))
        final_score_rect = final_score_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
        WINDOW_GAME.blit(final_score_text, final_score_rect)

        info_font = pygame.font.Font(None, 28)
        info_texts = [
            "SPACE: Return to menu",
            "R: Restart game", 
            "ESC: Exit game"
        ]
        
        for i, text in enumerate(info_texts):
            info_surface = info_font.render(text, True, (200, 200, 200))
            info_rect = info_surface.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2 + 50 + i*25))
            WINDOW_GAME.blit(info_surface, info_rect)

        pygame.display.update()
        continue

    elif MENU_STATE == "playing":
        keys = pygame.key.get_pressed()
        
        # Đánh dấu game đã bắt đầu và lưu chế độ
        if not game_started:
            game_started = True
            current_saved_mode = GAME_MODE

        # Auto-save game mỗi 10 giây - sửa lỗi hasattr
        current_time = pygame.time.get_ticks()
        if 'last_autosave' not in globals():
            last_autosave = current_time
        
        if current_time - last_autosave > 10000:  # 10 giây
            save_game()  # Auto-save im lặng
            last_autosave = current_time

        # xác định chế độ hiện tại để khởi tạo khi mới vào hoặc khi đổi chế độ/độ khó
        current_mode_key = f"{GAME_MODE}_{AI_DIFFICULTY}"
        if 'last_mode' not in globals() or globals().get('last_mode') != current_mode_key:
            # reset trận khi chuyển chế độ (chỉ khi không continue)
            if not game_started or (score_left == 0 and score_right == 0):
                last_mode = current_mode_key
                score_left = 0
                score_right = 0
                player1.reset_position()
                player2.reset_position()
                ai_player.reset_position()
                # Khởi tạo tung đồng xu
                coin_tossing = True
                coin_toss_timer = 60
                coin_toss_result = coin_toss()
                serving_player = coin_toss_result
                waiting_for_serve = True
                serve_touched = False
                puck.reset("center")
            else:
                last_mode = current_mode_key

        # Hiển thị và xử lý hiệu ứng tung đồng xu (chặn gameplay trong khi chạy)
        if coin_tossing:
            draw_table(WINDOW_GAME)
            draw_goals(WINDOW_GAME)
            player1.draw(WINDOW_GAME)
            # hiển thị player2/ai tĩnh
            if GAME_MODE == "1vAI":
                ai_player.draw(WINDOW_GAME)
            else:
                player2.draw(WINDOW_GAME)
            puck.draw(WINDOW_GAME)
            draw_hud(WINDOW_GAME, score_left, score_right, font)

            toss_font = pygame.font.Font(None, 56)
            toss_text = toss_font.render("Coin Toss...", True, (255, 255, 255))
            toss_rect = toss_text.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 - 40))
            WINDOW_GAME.blit(toss_text, toss_rect)

            # show result near the end of timer
            if coin_toss_timer <= 20:
                if GAME_MODE == "1vAI":
                    player_name = "AI (Red)" if coin_toss_result == "right" else "Player 1 (Blue)"
                else:
                    player_name = "Player 2 (Red)" if coin_toss_result == "right" else "Player 1 (Blue)"
                
                result_text = toss_font.render(
                    f"{player_name} serves first!",
                    True,
                    (PADDLE_BLUE if coin_toss_result == 'left' else PADDLE_RED)
                )
                result_rect = result_text.get_rect(center=(WINDOW_WIDTH//2, WINDOW_HEIGHT//2 + 20))
                WINDOW_GAME.blit(result_text, result_rect)

            coin_toss_timer -= 1
            pygame.display.update()
            if coin_toss_timer <= 0:
                coin_tossing = False
                # Đảm bảo reset lại puck sau coin toss
                if serving_player == "left":
                    puck.reset("left")
                else:
                    puck.reset("right")
            continue

        # Đảm bảo current_player2 được khởi tạo đúng
        if GAME_MODE == "1vAI":
            current_player2 = ai_player
        else:
            current_player2 = player2

        # --- Xử lý sự kiện ---
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    save_game()  # Lưu game khi thoát
                    MENU_STATE = "main_menu"  # Quay về main menu thay vì menu game
                    sound_manager.play_sound('menu_select')
                elif event.key == pygame.K_F5:
                    if save_game():
                        print("Game saved manually!")
                elif event.key == pygame.K_F9:
                    if load_game():
                        print("Game loaded manually!")
                elif event.key == pygame.K_m:
                    sound_enabled = sound_manager.toggle_sound()

        if not game_paused:
            # Movement logic
            if GAME_MODE == "1vAI":
                player1.move(keys, can_player1_move)
                
                if waiting_for_serve:
                    if serving_player == "left":
                        # Player 1 serve - AI phòng thủ đơn giản
                        target_x = WINDOW_WIDTH - 150
                        target_y = WINDOW_HEIGHT // 2
                        
                        dx = target_x - current_player2.x
                        dy = target_y - current_player2.y
                        
                        if abs(dx) > 3:
                            current_player2.x += 3 if dx > 0 else -3
                        if abs(dy) > 3:
                            current_player2.y += 3 if dy > 0 else -3
                        
                        current_player2.x = max(WINDOW_WIDTH//2 + current_player2.radius + 10, min(WINDOW_WIDTH - current_player2.radius - 30, current_player2.x))
                        current_player2.y = max(current_player2.radius + 30, min(WINDOW_HEIGHT - current_player2.radius - 30, current_player2.y))
                    else:
                        # AI serve
                        current_player2.ai_move(puck, can_player2_move, serve_mode=True)
                else:
                    # Normal gameplay
                    current_player2.ai_move(puck, can_player2_move)
            else:
                # PvP mode - cả hai player đều move bình thường
                player1.move(keys, can_player1_move)
                current_player2.move(keys, can_player2_move)
            
            # Collision detection và serve logic (pre-move)
            if not waiting_for_serve:
                touched1 = puck.collide_with_player(player1)
                touched2 = puck.collide_with_player(current_player2)
            else:
                touched1 = False
                touched2 = False
                if serving_player == "left":
                    touched1 = puck.collide_with_player(player1)
                    if touched1:
                        waiting_for_serve = False
                        serve_touched = True
                elif serving_player == "right":
                    if GAME_MODE == "1v1":
                        touched2 = puck.collide_with_player(current_player2)
                        if touched2:
                            waiting_for_serve = False
                            serve_touched = True
            # Update puck position và check goals
            if not waiting_for_serve:
                goal = puck.update()
                if goal == "goal_left":
                    score_left += 1
                    sound_manager.play_sound('goal')
                    # Reset về vị trí serve cho người bị ghi bàn
                    puck.reset("right")
                    player1.reset_position()
                    current_player2.reset_position()
                    goal_animation = 60
                    game_paused = True
                    # Người bị ghi bàn serve
                    serving_player = "right"
                    waiting_for_serve = True
                    serve_touched = False

                    if score_left >= WIN_SCORE:
                        match_winner = "Player 1"
                        # record matches and wins
                        player_data.record_finished_match()
                        player_data.record_user_win(match_winner, GAME_MODE, AI_DIFFICULTY)
                        MENU_STATE = "game_over"
                        game_paused = True
                elif goal == "goal_right":
                    score_right += 1
                    sound_manager.play_sound('goal')
                    # Reset về vị trí serve cho người bị ghi bàn
                    puck.reset("left")
                    player1.reset_position()
                    current_player2.reset_position()
                    goal_animation = 60
                    game_paused = True
                    # Người bị ghi bàn serve
                    serving_player = "left"
                    waiting_for_serve = True
                    serve_touched = False

                    if score_right >= WIN_SCORE:
                        match_winner = "Player 2" if GAME_MODE == "1v1" else "AI"
                        # record matches and wins
                        player_data.record_finished_match()
                        player_data.record_user_win(match_winner, GAME_MODE, AI_DIFFICULTY)
                        MENU_STATE = "game_over"
                        game_paused = True
            # ...existing code...

        # Vẽ game
        draw_table(WINDOW_GAME)
        draw_goals(WINDOW_GAME)
        
        player1.draw(WINDOW_GAME)
        current_player2.draw(WINDOW_GAME)
        puck.draw(WINDOW_GAME)
        
        draw_hud(WINDOW_GAME, score_left, score_right, font)
        
        # Hiển thị thông tin serve
        if waiting_for_serve and not coin_tossing:
            serve_font = pygame.font.Font(None, 48)
            if serving_player == "left":
                serve_text = "Player 1 (Blue) serves!"
                serve_color = PADDLE_BLUE
            else:
                if GAME_MODE == "1vAI":
                    serve_text = "AI serves!"
                    serve_color = PADDLE_RED
                else:
                    serve_text = "Player 2 (Red) serves!"
                    serve_color = PADDLE_RED
            
            # Background cho serve text
            serve_surface = serve_font.render(serve_text, True, serve_color)
            serve_rect = serve_surface.get_rect(center=(WINDOW_WIDTH//2, 120))
            
            bg_rect = pygame.Rect(serve_rect.x - 20, serve_rect.y - 10, serve_rect.width + 40, serve_rect.height + 20)
            bg_surface = pygame.Surface(bg_rect.size, pygame.SRCALPHA)
            bg_surface.fill((0, 0, 0, 180))
            WINDOW_GAME.blit(bg_surface, bg_rect)
            WINDOW_GAME.blit(serve_surface, serve_rect)

        # Hiệu ứng flash khi ghi bàn
        if goal_animation > 0:
            flash_intensity = goal_animation / 60
            flash_alpha = int(100 * flash_intensity)
            flash_surf = pygame.Surface((WINDOW_WIDTH, WINDOW_HEIGHT), pygame.SRCALPHA)
            
            # Màu flash khác nhau cho mỗi bên
            if serving_player == "left":  # Player trái vừa bị ghi bàn
                flash_color = (255, 100, 100, flash_alpha)  # Đỏ
            else:  # Player phải vừa bị ghi bàn
                flash_color = (100, 150, 255, flash_alpha)  # Xanh
                
            pygame.draw.rect(flash_surf, flash_color, (0, 0, WINDOW_WIDTH, WINDOW_HEIGHT))
            WINDOW_GAME.blit(flash_surf, (0, 0))
            
            # Hiển thị text "GOAL!" 
            if goal_animation > 40:
                goal_font = pygame.font.Font(None, 72)
                goal_text = goal_font.render("GOAL!", True, (255, 255, 255))
                goal_rect = goal_text.get_rect(center=(WINDOW_WIDTH // 2, WINDOW_HEIGHT // 2))
                
                # Vẽ outline cho text
                outline_positions = [(-2, -2), (-2, 2), (2, -2), (2, 2)]
                for dx, dy in outline_positions:
                    outline_surface = goal_font.render("GOAL!", True, (0, 0, 0))
                    WINDOW_GAME.blit(outline_surface, (goal_rect.x + dx, goal_rect.y + dy))
                
                WINDOW_GAME.blit(goal_text, goal_rect)
        
        if goal_animation > 0:
            goal_animation -= 1
            if goal_animation == 0:
                game_paused = False
        
        # Hiển thị chế độ chơi và độ khó
        mode_font = pygame.font.Font(None, 32)
        if GAME_MODE == "1vAI":
            mode_text = f"Player vs AI ({AI_DIFFICULTY})"
        else:
            mode_text = "Player vs Player"
        mode_surface = mode_font.render(mode_text, True, (255, 255, 255))
        WINDOW_GAME.blit(mode_surface, (10, 10))
        
        # Hiển thị ESC để pause game
        esc_font = pygame.font.Font(None, 24)
        esc_text = "ESC: Menu | F5: Quick Save | F9: Quick Load"
        esc_surface = esc_font.render(esc_text, True, (200, 200, 200))
        WINDOW_GAME.blit(esc_surface, (10, WINDOW_HEIGHT - 25))
        
        # Hiển thị điều khiển
        control_texts = ["Blue: WASD", "Red: Arrows", "M: Sound"]
        for i, text in enumerate(control_texts):
            control_surface = esc_font.render(text, True, (200, 200, 200))
            WINDOW_GAME.blit(control_surface, (WINDOW_WIDTH - 100, WINDOW_HEIGHT - 65 + i*20))

        # Hiển thị tên người chơi hiện tại
        if ui_manager.current_user:
            user_font = pygame.font.Font(None, 28)
            user_text = f"Player: {ui_manager.current_user}"
            user_surface = user_font.render(user_text, True, (255, 255, 255))
            WINDOW_GAME.blit(user_surface, (10, 50))

        # Xóa khối vẽ thông báo ở đây
        
        pygame.display.update()
    
    # Vẽ các thành phần chung và cập nhật màn hình một lần ở cuối vòng lặp
    if MENU_STATE != "playing" and MENU_STATE != "game_over":
        draw_global_elements(WINDOW_GAME)
        pygame.display.update()
        
pygame.quit()
# Lưu settings khi thoát game (im lặng)
save_settings()
# Thoát hoàn toàn

exit()