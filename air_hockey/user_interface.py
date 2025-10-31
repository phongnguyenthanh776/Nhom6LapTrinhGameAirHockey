import pygame
import json
import os
from datetime import datetime
import hashlib

def _hash_password(password):
    """Hashes the password using SHA-256."""
    return hashlib.sha256(password.encode('utf-8')).hexdigest()

class UserInterface:
    def __init__(self, surface):
        self.surface = surface
        self.width = surface.get_width()
        self.height = surface.get_height()
        
        # Fonts
        self.font_title = pygame.font.Font(None, 72)
        self.font_info = pygame.font.Font(None, 48)
        self.font_buttons = pygame.font.Font(None, 36)
        self.font_text = pygame.font.Font(None, 32)
        self.font_error = pygame.font.Font(None, 28)
        
        # Colors
        self.color_bg = (45, 85, 135)
        self.color_primary = (100, 150, 255)
        self.color_secondary = (255, 100, 100)
        self.color_neutral = (100, 100, 100)
        self.color_text = (255, 255, 255)
        self.color_muted = (200, 200, 200)
        self.color_border = (200, 200, 200)

        # File paths
        self.user_file = os.path.join(os.path.dirname(__file__), 'users.json')
        
        # State
        self.users = {}
        self.current_user = None
        self.login_error = ""
        self.register_error = ""
        self.registration_success = False # Thêm cờ theo dõi đăng ký thành công

        # Theme colors
        self.theme = {}
        self.load_users()

    def set_theme(self, theme):
        self.theme = theme

    def load_users(self):
        try:
            if os.path.exists(self.user_file):
                with open(self.user_file, 'r') as f:
                    self.users = json.load(f)
            else:
                self.users = {}
        except (json.JSONDecodeError, FileNotFoundError):
            self.users = {}
            self.current_user = None
            self.login_error = "Failed to load user data."

    def save_users(self):
        try:
            with open(self.user_file, 'w') as f:
                json.dump(self.users, f, indent=4)
        except Exception as e:
            self.register_error = f"Error saving user data: {e}"

    def update_user_stats(self, won):
        # This function is now obsolete as stats are managed in main.py's shop_progress
        # It is kept for compatibility to avoid crashes but does nothing.
        pass

    def get_user_stats(self):
        if not self.current_user or self.current_user == "Guest":
            return 0, 0, "N/A", 0
        
        # Import functions from player_data.py to get unified stats
        try:
            from player_data import get_user_matches, get_user_wins, get_user_coins
            matches = get_user_matches()
            wins = get_user_wins()
            coins = get_user_coins()
        except (ImportError, AttributeError):
            # Fallback if import fails
            matches, wins, coins = 0, 0, 0

        if matches > 0:
            win_rate = f"{(wins / matches) * 100:.1f}%"
        else:
            win_rate = "0.0%"
            
        return matches, wins, win_rate, coins

    def show_profile_screen(self, events):
        self.surface.fill(self.theme.get("bg", (45, 85, 135)))
        
        title_font = pygame.font.Font(None, 72)
        title_text = title_font.render("PLAYER PROFILE", True, self.theme.get("title", (255, 255, 255)))
        title_rect = title_text.get_rect(center=(self.surface.get_width() // 2, 80))
        self.surface.blit(title_text, title_rect)

        # Lấy thông tin từ hệ thống shop_progress
        matches_played, games_won, win_rate, coins = self.get_user_stats()
        
        user_info = self.users.get(self.current_user, {})
        creation_date_str = user_info.get("created_at", "Unknown")
        
        # Format the date to be more readable
        creation_date_display = "Unknown"
        if creation_date_str != "Unknown":
            try:
                # Parse ISO format and reformat to DD-MM-YYYY
                dt_object = datetime.fromisoformat(creation_date_str)
                creation_date_display = dt_object.strftime("%d-%m-%Y")
            except ValueError:
                # Fallback for other date formats or parse errors
                creation_date_display = creation_date_str.split('T')[0]


        info_font = pygame.font.Font(None, 48)
        info_texts = [
            f"Player Name: {self.current_user}",
            f"Coins: {coins}",
            f"Games Played: {matches_played}",
            f"Games Won: {games_won}",
            f"Win Rate: {win_rate}",
            f"Account Created: {creation_date_display}"
        ]
        
        start_y = 150
        for i, text in enumerate(info_texts):
            text_surface = info_font.render(text, True, self.theme.get("text", (255, 255, 255)))
            text_rect = text_surface.get_rect(center=(self.surface.get_width() // 2, start_y + i * 50))
            self.surface.blit(text_surface, text_rect)

        # Nút Back
        back_button = pygame.Rect(self.surface.get_width() // 2 - 100, 420, 200, 50)
        pygame.draw.rect(self.surface, self.theme.get("neutral", (100, 100, 100)), back_button, border_radius=5)
        pygame.draw.rect(self.surface, self.theme.get("border", (200, 200, 200)), back_button, 2, border_radius=5)
        
        back_font = pygame.font.Font(None, 36)
        back_text = back_font.render("Back", True, self.theme.get("text", (255, 255, 255)))
        back_rect = back_text.get_rect(center=back_button.center)
        self.surface.blit(back_text, back_rect)

        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_ESCAPE:
                    return "main_menu"
            if event.type == pygame.MOUSEBUTTONDOWN:
                if back_button.collidepoint(event.pos):
                    return "main_menu"
        
        return "profile"

    def show_main_menu(self, events):
        self.surface.fill(self.theme.get("bg", (45, 85, 135)))
        
        title_font = pygame.font.Font(None, 72)
        title_text = title_font.render("AIR HOCKEY", True, self.theme.get("title", (255, 255, 255)))
        title_rect = title_text.get_rect(center=(self.surface.get_width() // 2, 100))
        self.surface.blit(title_text, title_rect)

        # Nút Play
        play_button = pygame.Rect(self.surface.get_width() // 2 - 150, 200, 300, 50)
        pygame.draw.rect(self.surface, self.theme.get("primary", (100, 150, 255)), play_button, border_radius=5)
        pygame.draw.rect(self.surface, self.theme.get("border", (200, 200, 200)), play_button, 2, border_radius=5)
        
        button_font = pygame.font.Font(None, 36)
        play_text = button_font.render("Play Game", True, self.theme.get("text", (255, 255, 255)))
        play_rect = play_text.get_rect(center=play_button.center)
        self.surface.blit(play_text, play_rect)

        # Nút Profile
        profile_button = pygame.Rect(self.surface.get_width() // 2 - 150, 270, 300, 50)
        pygame.draw.rect(self.surface, self.theme.get("secondary", (255, 100, 100)), profile_button, border_radius=5)
        pygame.draw.rect(self.surface, self.theme.get("border", (200, 200, 200)), profile_button, 2, border_radius=5)
        
        profile_text = button_font.render("Profile", True, self.theme.get("text", (255, 255, 255)))
        profile_rect = profile_text.get_rect(center=profile_button.center)
        self.surface.blit(profile_text, profile_rect)

        # Nút Logout
        logout_button = pygame.Rect(self.surface.get_width() // 2 - 150, 340, 300, 50)
        pygame.draw.rect(self.surface, self.theme.get("neutral", (100, 100, 100)), logout_button, border_radius=5)
        pygame.draw.rect(self.surface, self.theme.get("border", (200, 200, 200)), logout_button, 2, border_radius=5)
        
        logout_text = button_font.render("Logout", True, self.theme.get("text", (255, 255, 255)))
        logout_rect = logout_text.get_rect(center=logout_button.center)
        self.surface.blit(logout_text, logout_rect)

        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_p:
                    return "play"
                elif event.key == pygame.K_o:
                    return "profile"
                elif event.key == pygame.K_l:
                    self.current_user = None
                    return "login"
            if event.type == pygame.MOUSEBUTTONDOWN:
                if play_button.collidepoint(event.pos):
                    return "play"
                if profile_button.collidepoint(event.pos):
                    return "profile"
                if logout_button.collidepoint(event.pos):
                    self.current_user = None
                    return "login"
        
        return "main_menu"

    def _draw_text_input(self, rect, text, label, active, is_password=False):
        color = self.theme.get("primary") if active else self.theme.get("border")
        pygame.draw.rect(self.surface, color, rect, 2, border_radius=5)
        
        display_text = text
        if is_password:
            display_text = '*' * len(text)
            
        text_surface = pygame.font.Font(None, 32).render(display_text, True, self.theme.get("text"))
        self.surface.blit(text_surface, (rect.x + 10, rect.y + 10))
        
        label_surface = pygame.font.Font(None, 32).render(label, True, self.theme.get("muted"))
        self.surface.blit(label_surface, (rect.x, rect.y - 30))

    def show_login_screen(self, events):
        if not hasattr(self, 'username_input'):
            self.username_input = ""
            self.password_input = ""
            self.active_field = "username"

        self.surface.fill(self.theme.get("bg", (45, 85, 135)))
        title_font = pygame.font.Font(None, 72)
        title_text = title_font.render("LOGIN", True, self.theme.get("title", (255, 255, 255)))
        self.surface.blit(title_text, title_text.get_rect(center=(self.surface.get_width() // 2, 100)))

        username_rect = pygame.Rect(self.surface.get_width() // 2 - 150, 180, 300, 50)
        password_rect = pygame.Rect(self.surface.get_width() // 2 - 150, 280, 300, 50)
        
        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    self.active_field = "password" if self.active_field == "username" else "username"
                elif event.key == pygame.K_RETURN:
                    if self.login(self.username_input, self.password_input):
                        return "main_menu"
                elif event.key == pygame.K_BACKSPACE:
                    if self.active_field == "username":
                        self.username_input = self.username_input[:-1]
                    else:
                        self.password_input = self.password_input[:-1]
                else:
                    if self.active_field == "username":
                        self.username_input += event.unicode
                    else:
                        self.password_input += event.unicode
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if username_rect.collidepoint(event.pos):
                    self.active_field = "username"
                elif password_rect.collidepoint(event.pos):
                    self.active_field = "password"

        self._draw_text_input(username_rect, self.username_input, "Username", self.active_field == "username")
        self._draw_text_input(password_rect, self.password_input, "Password", self.active_field == "password", is_password=True)

        login_button = pygame.Rect(self.surface.get_width() // 2 - 150, 360, 140, 50)
        register_button = pygame.Rect(self.surface.get_width() // 2 + 10, 360, 140, 50)
        guest_button = pygame.Rect(self.surface.get_width() // 2 - 150, 420, 300, 40)

        # Draw buttons
        pygame.draw.rect(self.surface, self.theme.get("primary"), login_button, border_radius=5)
        pygame.draw.rect(self.surface, self.theme.get("secondary"), register_button, border_radius=5)
        pygame.draw.rect(self.surface, self.theme.get("neutral"), guest_button, border_radius=5)

        font = pygame.font.Font(None, 32)
        self.surface.blit(font.render("Login", True, self.theme.get("text")), login_button.move(45, 12))
        self.surface.blit(font.render("Register", True, self.theme.get("text")), register_button.move(30, 12))
        self.surface.blit(font.render("Continue as Guest", True, self.theme.get("text")), guest_button.move(60, 8))

        if self.login_error:
            error_font = pygame.font.Font(None, 28)
            error_surf = error_font.render(self.login_error, True, (255, 100, 100))
            self.surface.blit(error_surf, error_surf.get_rect(center=(self.surface.get_width() // 2, 150)))

        for event in events:
            if event.type == pygame.MOUSEBUTTONDOWN:
                if login_button.collidepoint(event.pos):
                    if self.login(self.username_input, self.password_input):
                        return "main_menu"
                elif register_button.collidepoint(event.pos):
                    return "register"
                elif guest_button.collidepoint(event.pos):
                    self.current_user = "Guest"
                    return "main_menu"
        
        return "login"

    def show_register_screen(self, events):
        # This is a simplified placeholder.
        if not hasattr(self, 'reg_username'):
            self.reg_username = ""
            self.reg_password = ""
            self.reg_confirm = ""
            self.reg_active = "username"

        self.surface.fill(self.theme.get("bg", (45, 85, 135)))
        title_font = pygame.font.Font(None, 72)
        title_text = title_font.render("REGISTER", True, self.theme.get("title", (255, 255, 255)))
        self.surface.blit(title_text, title_text.get_rect(center=(self.surface.get_width() // 2, 80)))

        # Input fields
        username_rect = pygame.Rect(self.surface.get_width() // 2 - 150, 150, 300, 50)
        password_rect = pygame.Rect(self.surface.get_width() // 2 - 150, 240, 300, 50)
        confirm_rect = pygame.Rect(self.surface.get_width() // 2 - 150, 330, 300, 50)
        
        # Buttons
        register_button = pygame.Rect(self.surface.get_width() // 2 - 150, 410, 140, 50)
        back_button = pygame.Rect(self.surface.get_width() // 2 + 10, 410, 140, 50)

        for event in events:
            if event.type == pygame.KEYDOWN:
                if event.key == pygame.K_TAB:
                    if self.reg_active == "username": self.reg_active = "password"
                    elif self.reg_active == "password": self.reg_active = "confirm"
                    else: self.reg_active = "username"
                elif event.key == pygame.K_RETURN:
                    if self.register(self.reg_username, self.reg_password, self.reg_confirm):
                        return "login"
                elif event.key == pygame.K_BACKSPACE:
                    if self.reg_active == "username": self.reg_username = self.reg_username[:-1]
                    elif self.reg_active == "password": self.reg_password = self.reg_password[:-1]
                    elif self.reg_active == "confirm": self.reg_confirm = self.reg_confirm[:-1]
                else:
                    if self.reg_active == "username": self.reg_username += event.unicode
                    elif self.reg_active == "password": self.reg_password += event.unicode
                    elif self.reg_active == "confirm": self.reg_confirm += event.unicode
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if username_rect.collidepoint(event.pos): self.reg_active = "username"
                elif password_rect.collidepoint(event.pos): self.reg_active = "password"
                elif confirm_rect.collidepoint(event.pos): self.reg_active = "confirm"
                elif register_button.collidepoint(event.pos):
                    if self.register(self.reg_username, self.reg_password, self.reg_confirm):
                        return "login"
                elif back_button.collidepoint(event.pos):
                    return "login"

        self._draw_text_input(username_rect, self.reg_username, "Username", self.reg_active == "username")
        self._draw_text_input(password_rect, self.reg_password, "Password", self.reg_active == "password", True)
        self._draw_text_input(confirm_rect, self.reg_confirm, "Confirm Password", self.reg_active == "confirm", True)

        pygame.draw.rect(self.surface, self.theme.get("primary"), register_button, border_radius=5)
        pygame.draw.rect(self.surface, self.theme.get("neutral"), back_button, border_radius=5)
        
        font = pygame.font.Font(None, 32)
        self.surface.blit(font.render("Register", True, self.theme.get("text")), register_button.move(30, 12))
        self.surface.blit(font.render("Back", True, self.theme.get("text")), back_button.move(45, 12))

        if self.register_error:
            error_font = pygame.font.Font(None, 28)
            error_surf = error_font.render(self.register_error, True, (255, 100, 100))
            self.surface.blit(error_surf, error_surf.get_rect(center=(self.surface.get_width() // 2, 120)))
        
        return "register"

    def login(self, username, password):
        hashed_password = _hash_password(password)
        if username in self.users and self.users[username].get('password') == hashed_password:
            self.current_user = username
            self.login_error = ""
            return True
        self.login_error = "Invalid username or password."
        return False

    def register(self, username, password, confirm_password):
        if not username or not password:
            self.register_error = "Username and password cannot be empty."
            return False
        if password != confirm_password:
            self.register_error = "Passwords do not match."
            return False
        if username in self.users:
            self.register_error = "Username already exists."
            return False
        
        hashed_password = _hash_password(password)
        self.users[username] = {
            'password': hashed_password,
            'created_at': datetime.now().isoformat()
        }
        self.save_users()
        self.register_error = ""
        # Automatically create a shop profile for the new user
        try:
            from player_data import ensure_user_profile
            self.current_user = username # Temporarily set user to create profile
            ensure_user_profile()
            self.current_user = None # Unset after profile creation
        except (ImportError, AttributeError) as e:
            print(f"Could not create shop profile during registration: {e}")

        return True

    def set_login_error(self, message):
        self.login_error = message
