import pygame
import random
import json
import os
import re
from enum import Enum

# 初始化Pygame
pygame.init()

# 游戏常量
WINDOW_WIDTH = 800
WINDOW_HEIGHT = 600
GRID_SIZE = 20
GRID_WIDTH = WINDOW_WIDTH // GRID_SIZE
GRID_HEIGHT = WINDOW_HEIGHT // GRID_SIZE

# 颜色定义 (暗黑风格)
BLACK = (0, 0, 0)
DARK_GRAY = (30, 30, 30)
GRAY = (100, 100, 100)
WHITE = (255, 255, 255)
RED = (255, 50, 50)
GREEN = (50, 200, 50)
BLUE = (50, 50, 255)
YELLOW = (255, 255, 50)
PURPLE = (180, 50, 230)

# 方向枚举
class Direction(Enum):
    UP = (0, -1)
    DOWN = (0, 1)
    LEFT = (-1, 0)
    RIGHT = (1, 0)

# 难度级别 (更新间隔毫秒)
class Difficulty(Enum):
    EASY = 100  # 100ms 更新间隔 (相当于 10 FPS)
    MEDIUM = 67  # 67ms 更新间隔 (相当于约 15 FPS)
    HARD = 50  # 50ms 更新间隔 (相当于 20 FPS)

# 游戏状态
class GameState(Enum):
    MENU = 0
    LOGIN = 1
    SETTINGS = 2
    PLAYING = 3
    GAME_OVER = 4
    SCOREBOARD = 5

# 按钮类
class Button:
    def __init__(self, x, y, width, height, text, font, action=None):
        self.rect = pygame.Rect(x, y, width, height)
        self.text = text
        self.font = font
        self.action = action
        self.color = DARK_GRAY
        self.border_color = GRAY
        self.text_color = WHITE
        
    def draw(self, screen):
        """绘制按钮"""
        pygame.draw.rect(screen, self.color, self.rect)
        pygame.draw.rect(screen, self.border_color, self.rect, 2)
        
        text_surface = self.font.render(self.text, True, self.text_color)
        text_rect = text_surface.get_rect(center=self.rect.center)
        screen.blit(text_surface, text_rect)
        
    def is_clicked(self, pos):
        """检查按钮是否被点击"""
        return self.rect.collidepoint(pos)
        
    def handle_click(self, pos):
        """处理按钮点击"""
        if self.is_clicked(pos) and self.action:
            self.action()
            return True
        return False

class SnakeGame:
    def __init__(self):
        self.screen = pygame.display.set_mode((WINDOW_WIDTH, WINDOW_HEIGHT))
        pygame.display.set_caption("贪吃蛇游戏")
        self.clock = pygame.time.Clock()
        
        # 使用系统字体以支持中文显示
        try:
            # 尝试使用系统中文字体
            self.font = pygame.font.SysFont("simhei", 36)  # 黑体
            self.small_font = pygame.font.SysFont("simhei", 24)
        except:
            # 如果无法加载中文字体，则使用默认字体
            self.font = pygame.font.Font(None, 36)
            self.small_font = pygame.font.Font(None, 24)
        
        # 添加游戏更新计时器，用于控制蛇的移动速度
        self.last_update_time = 0
        self.update_interval = 0  # 根据难度设置更新间隔（毫秒）
        
        # 游戏变量
        self.snake = []
        self.food = None
        self.direction = Direction.RIGHT
        self.next_direction = Direction.RIGHT
        self.score = 0
        self.high_score = 0
        self.user_high_scores = {}  # 初始化游戏状态
        self.game_state = GameState.MENU
        self.difficulty = Difficulty.MEDIUM
        self.update_interval = self.difficulty.value  # 设置初始更新间隔
        self.username = ""
        self.password = ""
        self.input_active = ""
        self.logged_in = False  # 登录状态
        self.show_login_error = False  # 是否显示登录错误
        self.users = {}  # 用户数据存储
        self.is_registering = False  # 是否正在注册
        self.running = True  # 游戏运行状态
        
        # 加载最高分
        self.load_high_score()
        
        # 加载用户数据
        self.load_users()
        
        # 加载用户最高分
        self.load_user_high_scores()
        
        # 初始化游戏
        self.reset_game()
        
    def reset_game(self):
        """重置游戏状态"""
        # 初始化蛇的位置（屏幕中央）
        self.snake = [
            (GRID_WIDTH // 2, GRID_HEIGHT // 2),
            (GRID_WIDTH // 2 - 1, GRID_HEIGHT // 2),
            (GRID_WIDTH // 2 - 2, GRID_HEIGHT // 2)
        ]
        self.direction = Direction.RIGHT
        self.next_direction = Direction.RIGHT
        self.score = 0
        self.spawn_food()
        
    def spawn_food(self):
        """生成食物"""
        while True:
            self.food = (
                random.randint(0, GRID_WIDTH - 1),
                random.randint(0, GRID_HEIGHT - 1)
            )
            # 确保食物不会生成在蛇身上
            if self.food not in self.snake:
                break
                
    def update_snake(self):
        """更新蛇的位置"""
        # 获取蛇头位置
        head_x, head_y = self.snake[0]
        dx, dy = self.next_direction.value
        new_head = (head_x + dx, head_y + dy)
        
        # 检查是否撞到墙壁
        if (new_head[0] < 0 or new_head[0] >= GRID_WIDTH or 
            new_head[1] < 0 or new_head[1] >= GRID_HEIGHT):
            return False
        
        # 检查是否撞到自己
        if new_head in self.snake:
            return False
            
        # 更新方向
        self.direction = self.next_direction
        
        # 将新头部添加到蛇身
        self.snake.insert(0, new_head)
        
        # 检查是否吃到食物
        if new_head == self.food:
            self.score += 10
            self.spawn_food()
        else:
            # 移除尾部
            self.snake.pop()
            
        return True
        
    def handle_login_or_register(self):
        """处理登录或注册"""
        # 校验用户名和密码
        if not self.validate_username(self.username):
            self.show_login_error = True
            return
            
        if not self.validate_password(self.password):
            self.show_login_error = True
            return
            
        if self.is_registering:
            # 注册逻辑
            if self.username in self.users:
                # 用户名已存在
                self.show_login_error = True
            else:
                # 注册新用户
                self.users[self.username] = self.password
                self.logged_in = True
                self.show_login_error = False
                self.save_users()  # 保存用户数据
                # 初始化用户的最高分
                self.user_high_scores[self.username] = 0
                self.save_high_score()  # 保存最高分数据
                self.game_state = GameState.MENU
                self.is_registering = False
        else:
            # 登录逻辑
            if self.username in self.users and self.users[self.username] == self.password:
                # 登录成功
                self.logged_in = True
                self.show_login_error = False
                # 加载用户的最高分
                if self.username in self.user_high_scores:
                    self.high_score = self.user_high_scores[self.username]
                else:
                    self.user_high_scores[self.username] = 0
                    self.high_score = 0
                self.game_state = GameState.MENU
            else:
                # 登录失败
                self.show_login_error = True
                
    def validate_username(self, username):
        """校验用户名格式"""
        # 用户名长度3-20个字符，只能包含字母、数字和下划线
        pattern = r'^[a-zA-Z0-9_]{3,20}$'
        return re.match(pattern, username) is not None
        
    def validate_password(self, password):
        """校验密码格式"""
        # 密码长度6-20个字符
        return 6 <= len(password) <= 20
                
    def handle_mouse_click(self, pos):
        """处理鼠标点击事件"""
        x, y = pos
        
        # 根据当前游戏状态处理点击
        if self.game_state == GameState.MENU:
            # 使用按钮处理点击事件
            if hasattr(self, 'menu_buttons'):
                for button in self.menu_buttons:
                    if button.is_clicked(pos):
                        button.handle_click(pos)
                        break
                        
        elif self.game_state == GameState.LOGIN:
            # 检测输入框点击
            if 310 <= x <= 510 and 145 <= y <= 180:  # 用户名输入框区域
                self.input_active = "username"
            elif 310 <= x <= 510 and 195 <= y <= 230:  # 密码输入框区域
                self.input_active = "password"
            # 使用按钮处理点击事件
            elif hasattr(self, 'login_buttons'):
                for button in self.login_buttons:
                    if button.is_clicked(pos):
                        button.handle_click(pos)
                        break
            else:
                # fallback到原来的处理方式
                if 145 <= y <= 180:  # 用户名输入框区域
                    self.input_active = "username"
                elif 195 <= y <= 230:  # 密码输入框区域
                    self.input_active = "password"
                elif 290 <= y <= 325:  # 切换登录/注册按钮
                    self.is_registering = not self.is_registering
                    self.show_login_error = False  # 清除错误信息
                elif 400 <= y <= 440:  # 返回主菜单按钮
                    self.game_state = GameState.MENU
                    self.is_registering = False
                
        elif self.game_state == GameState.SETTINGS:
            # 使用按钮处理点击事件
            if hasattr(self, 'difficulty_buttons'):
                for button in self.difficulty_buttons:
                    if button.is_clicked(pos):
                        button.handle_click(pos)
                        break
            if hasattr(self, 'settings_back_button') and self.settings_back_button.is_clicked(pos):
                self.settings_back_button.handle_click(pos)
                
            # fallback到原来的处理方式
            if 200 <= y <= 230:  # 简单难度
                self.difficulty = Difficulty.EASY
                self.update_interval = self.difficulty.value
            elif 240 <= y <= 270:  # 中等难度
                self.difficulty = Difficulty.MEDIUM
                self.update_interval = self.difficulty.value
            elif 280 <= y <= 310:  # 困难难度
                self.difficulty = Difficulty.HARD
                self.update_interval = self.difficulty.value
            elif 390 <= y <= 430:  # 返回按钮区域
                self.game_state = GameState.MENU
                
        elif self.game_state == GameState.GAME_OVER:
            # 使用按钮处理点击事件
            if hasattr(self, 'game_over_buttons'):
                for button in self.game_over_buttons:
                    if button.is_clicked(pos):
                        button.handle_click(pos)
                        break
                        
            # fallback到原来的处理方式
            # 检查重新开始区域 (340-380)
            if 340 <= y <= 380:
                self.reset_game()
                self.game_state = GameState.PLAYING
            # 检查返回主菜单区域 (390-430)
            elif 390 <= y <= 430:
                self.game_state = GameState.MENU
                
        elif self.game_state == GameState.SCOREBOARD:
            # 使用按钮处理点击事件
            if hasattr(self, 'scoreboard_back_button') and self.scoreboard_back_button.is_clicked(pos):
                self.scoreboard_back_button.handle_click(pos)
                
            # fallback到原来的处理方式
            # 检查返回主菜单区域
            if 400 <= y <= 440:
                self.game_state = GameState.MENU
                
    def handle_events(self):
        """处理事件"""
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.running = False
                
            elif event.type == pygame.MOUSEBUTTONDOWN:
                if event.button == 1:  # 左键点击
                    self.handle_mouse_click(event.pos)
                    
            elif event.type == pygame.KEYDOWN:
                if self.game_state == GameState.PLAYING:
                    # 方向键控制
                    if event.key == pygame.K_UP and self.direction != Direction.DOWN:
                        self.next_direction = Direction.UP
                    elif event.key == pygame.K_DOWN and self.direction != Direction.UP:
                        self.next_direction = Direction.DOWN
                    elif event.key == pygame.K_LEFT and self.direction != Direction.RIGHT:
                        self.next_direction = Direction.LEFT
                    elif event.key == pygame.K_RIGHT and self.direction != Direction.LEFT:
                        self.next_direction = Direction.RIGHT
                    # WASD键控制
                    elif event.key == pygame.K_w and self.direction != Direction.DOWN:
                        self.next_direction = Direction.UP
                    elif event.key == pygame.K_s and self.direction != Direction.UP:
                        self.next_direction = Direction.DOWN
                    elif event.key == pygame.K_a and self.direction != Direction.RIGHT:
                        self.next_direction = Direction.LEFT
                    elif event.key == pygame.K_d and self.direction != Direction.LEFT:
                        self.next_direction = Direction.RIGHT
                    elif event.key == pygame.K_ESCAPE:
                        self.game_state = GameState.MENU
                        
                elif self.game_state == GameState.LOGIN:
                    if event.key == pygame.K_BACKSPACE:
                        if self.input_active == "username":
                            self.username = self.username[:-1]
                        elif self.input_active == "password":
                            self.password = self.password[:-1]
                    elif event.key == pygame.K_RETURN:
                        if self.username and self.password:
                            self.handle_login_or_register()
                    elif event.key == pygame.K_ESCAPE:
                        self.game_state = GameState.MENU
                        self.is_registering = False  # 重置注册状态
                    else:
                        if self.input_active == "username":
                            self.username += event.unicode
                        elif self.input_active == "password":
                            self.password += event.unicode
                            
                elif self.game_state == GameState.MENU:
                    if event.key == pygame.K_1:
                        self.game_state = GameState.LOGIN
                    elif event.key == pygame.K_2:
                        self.game_state = GameState.SETTINGS
                    elif event.key == pygame.K_3:
                        self.start_game_if_logged_in()
                    elif event.key == pygame.K_4:
                        self.game_state = GameState.SCOREBOARD
                    elif event.key == pygame.K_ESCAPE:
                        self.running = False
                        
                elif self.game_state == GameState.GAME_OVER:
                    if event.key == pygame.K_RETURN:
                        self.game_state = GameState.MENU
                    elif event.key == pygame.K_r:
                        self.reset_game()
                        self.game_state = GameState.PLAYING
                        
                elif self.game_state == GameState.SETTINGS:
                    if event.key == pygame.K_1:
                        self.difficulty = Difficulty.EASY
                        self.update_interval = self.difficulty.value
                    elif event.key == pygame.K_2:
                        self.difficulty = Difficulty.MEDIUM
                        self.update_interval = self.difficulty.value
                    elif event.key == pygame.K_3:
                        self.difficulty = Difficulty.HARD
                        self.update_interval = self.difficulty.value
                    elif event.key == pygame.K_ESCAPE:
                        self.game_state = GameState.MENU
                        
                elif self.game_state == GameState.SCOREBOARD:
                    if event.key == pygame.K_ESCAPE:
                        self.game_state = GameState.MENU
                        
        return self.running
        
    def update(self):
        """更新游戏状态"""
        if self.game_state == GameState.PLAYING:
            if not self.update_snake():
                # 游戏结束
                if self.score > self.high_score:
                    self.high_score = self.score
                    # 更新用户最高分记录
                    if hasattr(self, 'logged_in') and self.logged_in and self.username:
                        self.user_high_scores[self.username] = self.high_score
                    self.save_high_score()
                self.game_state = GameState.GAME_OVER
                
    def draw_grid(self):
        """绘制网格线"""
        for x in range(0, WINDOW_WIDTH, GRID_SIZE):
            pygame.draw.line(self.screen, DARK_GRAY, (x, 0), (x, WINDOW_HEIGHT))
        for y in range(0, WINDOW_HEIGHT, GRID_SIZE):
            pygame.draw.line(self.screen, DARK_GRAY, (0, y), (WINDOW_WIDTH, y))
            
    def draw_snake(self):
        """绘制蛇"""
        for i, (x, y) in enumerate(self.snake):
            rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
            if i == 0:  # 蛇头
                pygame.draw.rect(self.screen, GREEN, rect)
                pygame.draw.rect(self.screen, WHITE, rect, 1)
            else:  # 蛇身
                pygame.draw.rect(self.screen, BLUE, rect)
                pygame.draw.rect(self.screen, GRAY, rect, 1)
                
    def draw_food(self):
        """绘制食物"""
        if self.food:
            x, y = self.food
            rect = pygame.Rect(x * GRID_SIZE, y * GRID_SIZE, GRID_SIZE, GRID_SIZE)
            pygame.draw.rect(self.screen, RED, rect)
            pygame.draw.rect(self.screen, WHITE, rect, 1)
            
    def draw_menu(self):
        """绘制主菜单"""
        self.screen.fill(BLACK)
        
        title = self.font.render("贪吃蛇游戏", True, GREEN)
        title_rect = title.get_rect(center=(WINDOW_WIDTH//2, 80))
        self.screen.blit(title, title_rect)
        
        # 显示登录状态
        if hasattr(self, 'logged_in') and self.logged_in:
            status_text = self.small_font.render(f"已登录: {self.username}", True, GREEN)
        else:
            status_text = self.small_font.render("未登录", True, RED)
        status_rect = status_text.get_rect(center=(WINDOW_WIDTH//2, 120))
        self.screen.blit(status_text, status_rect)
        
        # 创建主菜单按钮
        self.menu_buttons = [
            Button(WINDOW_WIDTH//2 - 100, 160, 200, 40, "1. 登录", self.small_font, 
                   lambda: setattr(self, 'game_state', GameState.LOGIN)),
            Button(WINDOW_WIDTH//2 - 100, 210, 200, 40, "2. 设置", self.small_font, 
                   lambda: setattr(self, 'game_state', GameState.SETTINGS)),
            Button(WINDOW_WIDTH//2 - 100, 260, 200, 40, "3. 开始游戏", self.small_font, 
                   lambda: self.start_game_if_logged_in()),
            Button(WINDOW_WIDTH//2 - 100, 310, 200, 40, "4. 分数榜", self.small_font, 
                   lambda: setattr(self, 'game_state', GameState.SCOREBOARD)),
            Button(WINDOW_WIDTH//2 - 100, 360, 200, 40, "ESC. 退出", self.small_font, 
                   lambda: setattr(self, 'running', False))
        ]
        
        # 绘制按钮
        for button in self.menu_buttons:
            button.draw(self.screen)
            
        # 如果未登录，显示提示信息
        if not (hasattr(self, 'logged_in') and self.logged_in):
            hint_text = self.small_font.render("提示: 请先登录或注册", True, YELLOW)
            hint_rect = hint_text.get_rect(center=(WINDOW_WIDTH//2, 430))
            self.screen.blit(hint_text, hint_rect)
            
        # 显示当前难度
        difficulty_text = self.small_font.render(f"当前难度: {self.difficulty.name}", True, YELLOW)
        difficulty_rect = difficulty_text.get_rect(center=(WINDOW_WIDTH//2, 470))
        self.screen.blit(difficulty_text, difficulty_rect)
        
        # 显示最高分（仅在登录后显示）
        if hasattr(self, 'logged_in') and self.logged_in:
            high_score_text = self.small_font.render(f"您的最高分: {self.high_score}", True, YELLOW)
            high_score_rect = high_score_text.get_rect(center=(WINDOW_WIDTH//2, 500))
            self.screen.blit(high_score_text, high_score_rect)
            
    def start_game_if_logged_in(self):
        """检查是否已登录，如果已登录则开始游戏"""
        if hasattr(self, 'logged_in') and self.logged_in:
            self.reset_game()
            self.game_state = GameState.PLAYING
        else:
            # 如果未登录，显示提示信息
            self.show_login_error = True
        
    def draw_login(self):
        """绘制登录/注册界面"""
        self.screen.fill(BLACK)
        
        if self.is_registering:
            title = self.font.render("用户注册", True, GREEN)
        else:
            title = self.font.render("用户登录", True, GREEN)
        title_rect = title.get_rect(center=(WINDOW_WIDTH//2, 80))
        self.screen.blit(title, title_rect)
        
        # 用户名输入框
        username_label = self.small_font.render("用户名:", True, WHITE)
        username_rect = username_label.get_rect(midright=(WINDOW_WIDTH//2 - 100, 160))
        self.screen.blit(username_label, username_rect)
        
        # 绘制用户名输入框（根据焦点状态改变颜色）
        username_rect_bg = pygame.Rect(WINDOW_WIDTH//2 - 90, 145, 200, 35)
        if self.input_active == "username":
            pygame.draw.rect(self.screen, GREEN, username_rect_bg, 2)  # 焦点状态用绿色边框
        else:
            pygame.draw.rect(self.screen, DARK_GRAY, username_rect_bg, 2)
        username_input = self.small_font.render(self.username, True, WHITE)
        username_input_rect = username_input.get_rect(midleft=(WINDOW_WIDTH//2 - 85, 162))
        self.screen.blit(username_input, username_input_rect)
        
        # 密码输入框
        password_label = self.small_font.render("密码:", True, WHITE)
        password_rect = password_label.get_rect(midright=(WINDOW_WIDTH//2 - 100, 210))
        self.screen.blit(password_label, password_rect)
        
        # 绘制密码输入框（根据焦点状态改变颜色）
        password_rect_bg = pygame.Rect(WINDOW_WIDTH//2 - 90, 195, 200, 35)
        if self.input_active == "password":
            pygame.draw.rect(self.screen, GREEN, password_rect_bg, 2)  # 焦点状态用绿色边框
        else:
            pygame.draw.rect(self.screen, DARK_GRAY, password_rect_bg, 2)
        password_display = "*" * len(self.password)
        password_input = self.small_font.render(password_display, True, WHITE)
        password_input_rect = password_input.get_rect(midleft=(WINDOW_WIDTH//2 - 85, 212))
        self.screen.blit(password_input, password_input_rect)
        
        # 显示登录/注册错误信息
        if self.show_login_error:
            if self.is_registering:
                # 根据错误类型显示不同信息
                if not self.validate_username(self.username):
                    error_text = self.small_font.render("用户名格式错误(3-20字符,字母数字下划线)", True, RED)
                elif not self.validate_password(self.password):
                    error_text = self.small_font.render("密码长度错误(6-20字符)", True, RED)
                elif self.username in self.users:
                    error_text = self.small_font.render("注册失败：用户名已存在", True, RED)
                else:
                    error_text = self.small_font.render("注册失败", True, RED)
            else:
                # 登录错误
                if not self.validate_username(self.username) or not self.validate_password(self.password):
                    error_text = self.small_font.render("用户名或密码格式错误", True, RED)
                else:
                    error_text = self.small_font.render("登录失败：用户名或密码错误", True, RED)
            error_rect = error_text.get_rect(center=(WINDOW_WIDTH//2, 250))
            self.screen.blit(error_text, error_rect)
        
        # 创建登录界面按钮
        self.login_buttons = [
            Button(WINDOW_WIDTH//2 - 100, 290, 200, 35, 
                   "已有账号？点击登录" if self.is_registering else "没有账号？点击注册", 
                   self.small_font, 
                   lambda: self.toggle_register_login()),
            Button(WINDOW_WIDTH//2 - 100, 400, 200, 40, "返回主菜单 (ESC)", 
                   self.small_font, 
                   lambda: self.return_to_menu())
        ]
        
        # 绘制按钮
        for button in self.login_buttons:
            button.draw(self.screen)
            
    def toggle_register_login(self):
        """切换注册/登录状态"""
        self.is_registering = not self.is_registering
        self.show_login_error = False  # 清除错误信息
        
    def return_to_menu(self):
        """返回主菜单"""
        self.game_state = GameState.MENU
        self.is_registering = False
        
    def draw_settings(self):
        """绘制设置界面"""
        self.screen.fill(BLACK)
        
        title = self.font.render("游戏设置", True, GREEN)
        title_rect = title.get_rect(center=(WINDOW_WIDTH//2, 80))
        self.screen.blit(title, title_rect)
        
        difficulty_title = self.small_font.render("选择难度:", True, WHITE)
        difficulty_rect = difficulty_title.get_rect(center=(WINDOW_WIDTH//2, 150))
        self.screen.blit(difficulty_title, difficulty_rect)
        
        difficulties = [
            f"1. 简单 (更新间隔: {Difficulty.EASY.value}ms)",
            f"2. 中等 (更新间隔: {Difficulty.MEDIUM.value}ms)",
            f"3. 困难 (更新间隔: {Difficulty.HARD.value}ms)"
        ]
        
        # 创建难度选择按钮
        self.difficulty_buttons = []
        for i, difficulty in enumerate(difficulties):
            def make_action(d):
                def action():
                    self.difficulty = d
                    self.update_interval = d.value
                return action
            button = Button(WINDOW_WIDTH//2 - 150, 180 + i * 50, 300, 40, difficulty, self.small_font,
                           make_action([Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD][i]))
            self.difficulty_buttons.append(button)
            
        # 绘制难度按钮
        for i, button in enumerate(self.difficulty_buttons):
            # 设置当前选中难度的按钮颜色
            if self.difficulty == [Difficulty.EASY, Difficulty.MEDIUM, Difficulty.HARD][i]:
                button.text_color = YELLOW
            else:
                button.text_color = WHITE
            button.draw(self.screen)
            
        current_difficulty = self.small_font.render(f"当前难度: {self.difficulty.name}", True, YELLOW)
        current_rect = current_difficulty.get_rect(center=(WINDOW_WIDTH//2, 350))
        self.screen.blit(current_difficulty, current_rect)
        
        # 创建返回按钮
        self.settings_back_button = Button(WINDOW_WIDTH//2 - 100, 390, 200, 40, "返回主菜单 (ESC)", self.small_font,
                                          lambda: setattr(self, 'game_state', GameState.MENU))
        self.settings_back_button.draw(self.screen)
        
    def draw_game(self):
        """绘制游戏画面"""
        self.screen.fill(BLACK)
        self.draw_grid()
        self.draw_snake()
        self.draw_food()
        
        # 显示分数
        score_text = self.small_font.render(f"分数: {self.score}", True, WHITE)
        self.screen.blit(score_text, (10, 10))
        
        # 显示最高分
        high_score_text = self.small_font.render(f"最高分: {self.high_score}", True, YELLOW)
        self.screen.blit(high_score_text, (10, 40))
        
        # 显示难度
        difficulty_text = self.small_font.render(f"难度: {self.difficulty.name}", True, WHITE)
        self.screen.blit(difficulty_text, (WINDOW_WIDTH - 150, 10))
        
        # 显示控制提示
        controls = self.small_font.render("方向键控制, ESC返回菜单", True, GRAY)
        controls_rect = controls.get_rect(bottomright=(WINDOW_WIDTH - 10, WINDOW_HEIGHT - 10))
        self.screen.blit(controls, controls_rect)
        
    def draw_game_over(self):
        """绘制游戏结束画面"""
        self.screen.fill(BLACK)
        
        game_over = self.font.render("游戏结束", True, RED)
        game_over_rect = game_over.get_rect(center=(WINDOW_WIDTH//2, 150))
        self.screen.blit(game_over, game_over_rect)
        
        score_text = self.small_font.render(f"最终分数: {self.score}", True, WHITE)
        score_rect = score_text.get_rect(center=(WINDOW_WIDTH//2, 220))
        self.screen.blit(score_text, score_rect)
        
        high_score_text = self.small_font.render(f"最高分: {self.high_score}", True, YELLOW)
        high_score_rect = high_score_text.get_rect(center=(WINDOW_WIDTH//2, 260))
        self.screen.blit(high_score_text, high_score_rect)
        
        if self.score == self.high_score and self.score > 0:
            new_record = self.small_font.render("新纪录!", True, YELLOW)
            new_record_rect = new_record.get_rect(center=(WINDOW_WIDTH//2, 300))
            self.screen.blit(new_record, new_record_rect)
        
        # 创建游戏结束界面按钮
        self.game_over_buttons = [
            Button(WINDOW_WIDTH//2 - 100, 340, 200, 40, "重新开始 (R)", self.small_font,
                   lambda: self.restart_game()),
            Button(WINDOW_WIDTH//2 - 100, 390, 200, 40, "返回主菜单 (ENTER)", self.small_font,
                   lambda: setattr(self, 'game_state', GameState.MENU))
        ]
        
        # 绘制按钮
        for button in self.game_over_buttons:
            button.draw(self.screen)
            
    def restart_game(self):
        """重新开始游戏"""
        self.reset_game()
        self.game_state = GameState.PLAYING
        
    def draw_scoreboard(self):
        """绘制分数榜"""
        self.screen.fill(BLACK)
        
        title = self.font.render("分数榜", True, GREEN)
        title_rect = title.get_rect(center=(WINDOW_WIDTH//2, 80))
        self.screen.blit(title, title_rect)
        
        # 显示个人最高分（仅在登录后显示）
        if hasattr(self, 'logged_in') and self.logged_in:
            score_text = self.small_font.render(f"您的最高分: {self.high_score}", True, YELLOW)
            score_rect = score_text.get_rect(center=(WINDOW_WIDTH//2, 180))
            self.screen.blit(score_text, score_rect)
            y_start = 220
        else:
            y_start = 180
            
        # 显示全局排行榜
        if self.user_high_scores:
            # 获取排行榜（按分数排序）
            sorted_scores = sorted(self.user_high_scores.items(), key=lambda x: x[1], reverse=True)
            y_pos = y_start
            rank_title = self.small_font.render("全局排行榜:", True, WHITE)
            rank_title_rect = rank_title.get_rect(center=(WINDOW_WIDTH//2, y_pos))
            self.screen.blit(rank_title, rank_title_rect)
            
            y_pos += 30
            for i, (user, score) in enumerate(sorted_scores[:5]):  # 显示前5名
                # 确定用户名颜色（当前用户为黄色，其他为白色）
                color = YELLOW if (hasattr(self, 'logged_in') and self.logged_in and user == self.username) else WHITE
                rank_text = self.small_font.render(f"{i+1}. {user}: {score}", True, color)
                rank_rect = rank_text.get_rect(center=(WINDOW_WIDTH//2, y_pos))
                self.screen.blit(rank_text, rank_rect)
                y_pos += 30
        
        # 创建返回按钮
        self.scoreboard_back_button = Button(WINDOW_WIDTH//2 - 100, 400, 200, 40, "返回主菜单 (ESC)", self.small_font,
                                            lambda: setattr(self, 'game_state', GameState.MENU))
        self.scoreboard_back_button.draw(self.screen)
        
    def draw(self):
        """绘制游戏"""
        if self.game_state == GameState.MENU:
            self.draw_menu()
        elif self.game_state == GameState.LOGIN:
            self.draw_login()
        elif self.game_state == GameState.SETTINGS:
            self.draw_settings()
        elif self.game_state == GameState.PLAYING:
            self.draw_game()
        elif self.game_state == GameState.GAME_OVER:
            self.draw_game_over()
        elif self.game_state == GameState.SCOREBOARD:
            self.draw_scoreboard()
            
        pygame.display.flip()
        
    def load_high_score(self):
        """从文件加载最高分"""
        try:
            if os.path.exists("high_score.json"):
                with open("high_score.json", "r") as f:
                    data = json.load(f)
                    self.high_score = data.get("high_score", 0)
                    # 加载用户最高分数据
                    self.user_high_scores = data.get("user_high_scores", {})
            else:
                self.high_score = 0
                self.user_high_scores = {}
        except:
            self.high_score = 0
            self.user_high_scores = {}
            
    def save_high_score(self):
        """保存最高分到文件"""
        try:
            with open("high_score.json", "w") as f:
                data = {
                    "high_score": self.high_score,
                    "user_high_scores": self.user_high_scores
                }
                json.dump(data, f)
        except:
            pass  # 如果保存失败就忽略
            
    def load_users(self):
        """从文件加载用户数据"""
        try:
            if os.path.exists("users.json"):
                with open("users.json", "r") as f:
                    self.users = json.load(f)
        except:
            self.users = {}  # 如果加载失败就使用空字典
            
    def save_users(self):
        """保存用户数据到文件"""
        try:
            with open("users.json", "w") as f:
                json.dump(self.users, f)
        except:
            pass  # 如果保存失败就忽略
            
    def load_user_high_scores(self):
        """加载用户最高分数据（兼容旧版本）"""
        # 数据已经在load_high_score中加载，这里只是保持接口一致性
        pass
            
    def run(self):
        """运行游戏主循环"""
        while self.running:
            current_time = pygame.time.get_ticks()
            
            # 处理事件
            self.running = self.handle_events()
            
            # 更新游戏状态（根据更新间隔）
            if self.game_state == GameState.PLAYING:
                if current_time - self.last_update_time >= self.update_interval:
                    self.update()
                    self.last_update_time = current_time
            else:
                self.update()
            
            # 绘制游戏
            self.draw()
            
            # 固定渲染帧率为60 FPS以获得流畅的视觉效果
            self.clock.tick(60)
                
        pygame.quit()
        
# 游戏入口点
if __name__ == "__main__":
    game = SnakeGame()
    game.run()