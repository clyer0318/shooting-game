import tkinter as tk
import random
import time
import os

# --- 遊戲參數 ---
WIDTH = 380
HEIGHT = 400
PLAYER_SPEED = 7
BULLET_SPEED = 10
OBJECT_SPEED = 3   
BOSS_SPEED = 2     
BOSS_HP_MAX = 50   
SPAWN_RATE = 25    
GAME_DURATION = 40
POWERUP_DURATION = 5 

class ShootingGame:
    def __init__(self, root):
        self.root = root
        self.root.title("Tkinter 射擊遊戲 - 極限挑戰版")
        
        self.base_path = os.path.dirname(os.path.abspath(__file__))
        print(f"專案路徑: {self.base_path}") # [除錯] 印出路徑

        # 1. 建立畫布
        self.canvas = tk.Canvas(root, width=WIDTH, height=HEIGHT, bg="black")
        self.canvas.pack()

        # 初始化變數
        self.player = None
        self.score_text = None
        self.time_text = None
        self.highscore_text = None
        self.powerup_text = None 
        self.game_running = False
        self.is_paused = False
        self.keys = {"Left": False, "Right": False}
        
        self.powerups = []          
        self.double_shot_active = False 
        self.double_shot_end_time = 0   
        
        self.high_score = self.load_high_score()

        self.boss = None
        self.boss_hp = 0
        self.boss_hp_bar = None
        self.boss_hp_bg = None
        self.boss_dir = 1 
        self.boss_defeated = False 
        
        self.bg_img_ref = None
        self.rules_img_ref = None 
        self.fighter_img_ref = None 
        self.bullet_img_ref = None
        self.enemy_img_ref = None  
        self.trap_img_ref = None   
        self.boss_img_ref = None
        self.powerup_img_ref = None 
        
        self.root.bind("<KeyPress>", self.on_key_press)
        self.root.bind("<KeyRelease>", self.on_key_release)

        self.start_btn = tk.Button(
            root, text="開始遊戲", font=("Arial", 20, "bold"), bg="lightgray",
            command=self.start_game
        )

        self.show_rules()

    def load_high_score(self):
        try:
            path = os.path.join(self.base_path, "highscore.txt")
            if os.path.exists(path):
                with open(path, "r") as f:
                    return int(f.read())
            return 0
        except:
            return 0

    def save_high_score(self):
        if self.score > self.high_score:
            self.high_score = self.score
            try:
                with open(os.path.join(self.base_path, "highscore.txt"), "w") as f:
                    f.write(str(self.high_score))
            except:
                pass

    def show_rules(self):
        self.canvas.delete("all")
        img_path = os.path.join(self.base_path, "rules.png")
        if os.path.exists(img_path):
            try:
                self.rules_img_ref = tk.PhotoImage(file=img_path)
                self.canvas.create_image(WIDTH/2, HEIGHT/2, image=self.rules_img_ref, anchor="center")
            except:
                self.draw_text_rules()
        else:
            self.draw_text_rules()

        self.canvas.create_text(WIDTH/2, HEIGHT-90, text=f"最高紀錄: {self.high_score}", fill="gold", font=("Arial", 16, "bold"))
        self.start_btn.config(text="開始遊戲")
        self.start_btn.place(x=WIDTH/2, y=HEIGHT-40, anchor="center")

    def draw_text_rules(self):
        self.canvas.create_text(WIDTH/2, 50, text="【極限分挑戰】", fill="red", font=("Arial", 24, "bold"))
        rules = (
            " <左右鍵> 移動 | <空白鍵> 射擊\n"
            " <P鍵> 暫停遊戲\n\n"
            "  擊中敵機 +10 分\n"
            "  擊中炸彈 -10 分\n"
            "  擊中彈藥 獲得雙發射擊！\n\n"
            "  分數達 100 召喚魔王\n"
            "  擊敗魔王獲得 +500 分！\n\n"
            f"  限時 {GAME_DURATION} 秒，挑戰最高分！"
        )
        self.canvas.create_text(WIDTH/2, 190, text=rules, fill="white", font=("Arial", 13), justify="center")

    def start_game(self):
        self.start_btn.place_forget()
        self.canvas.delete("all") 

        self.score = 0
        self.start_time = time.time()
        self.game_running = True
        self.is_paused = False
        
        self.bullets = []
        self.enemies = []
        self.traps = []
        self.powerups = [] 
        self.boss_bullets = []
        self.explosions = [] 
        
        self.double_shot_active = False
        self.double_shot_end_time = 0

        self.boss = None
        self.boss_hp = BOSS_HP_MAX
        self.boss_defeated = False 

        self.load_images()
        self.init_background()

        fighter_path = os.path.join(self.base_path, "airplane.png")
        if os.path.exists(fighter_path):
            try:
                original_img = tk.PhotoImage(file=fighter_path)
                self.fighter_img_ref = original_img.zoom(2) 
                self.player = self.canvas.create_image(
                    WIDTH/2, 370, image=self.fighter_img_ref, anchor="center", tags="player"
                )
            except:
                self.create_default_fighter()
        else:
            self.create_default_fighter()

        self.score_text = self.canvas.create_text(10, 10, text=f"Score: 0", fill="white", font=("Arial", 12), anchor="nw")
        self.time_text = self.canvas.create_text(WIDTH-10, 10, text=f"Time: {GAME_DURATION}", fill="white", font=("Arial", 12), anchor="ne")
        self.highscore_text = self.canvas.create_text(WIDTH/2, 10, text=f"HI: {self.high_score}", fill="gold", font=("Arial", 12), anchor="n")
        
        self.powerup_text = self.canvas.create_text(WIDTH-10, 30, text="", fill="#00FF00", font=("Arial", 12, "bold"), anchor="ne")
        self.pause_text = self.canvas.create_text(WIDTH/2, HEIGHT/2, text="PAUSED", fill="yellow", font=("Arial", 30, "bold"), state='hidden')

        self.update_game()

    def load_images(self):
        """ 載入圖片 (含除錯訊息) """
        def load_img(filename, zoom=1, subsample=1):
            path = os.path.join(self.base_path, filename)
            # [除錯] 印出正在嘗試載入的檔案
            print(f"嘗試載入: {filename} -> {path}")
            
            if os.path.exists(path):
                try:
                    img = tk.PhotoImage(file=path)
                    if zoom > 1: img = img.zoom(zoom)
                    if subsample > 1: img = img.subsample(subsample)
                    print(f"  [成功] 載入 {filename}")
                    return img
                except Exception as e:
                    print(f"  [失敗] 格式錯誤或無法讀取: {e}")
                    return None
            else:
                print(f"  [失敗] 找不到檔案")
                return None

        self.bg_img_ref = load_img("background.png")
        self.bullet_img_ref = load_img("bullet.png", subsample=4)
        self.enemy_img_ref = load_img("enemy.png", zoom=2)
        self.trap_img_ref = load_img("trap.png", zoom=2)
        self.boss_img_ref = load_img("boss.png", zoom=3)
        
        # [修改] 這裡嘗試載入 supplies.png，並加入 subsample=4 (縮小4倍)
        # 如果您的圖片很大，這個 subsample 很重要！
        self.powerup_img_ref = load_img("supplies.png", subsample=4) 

    def init_background(self):
        if self.bg_img_ref:
            self.bg1 = self.canvas.create_image(WIDTH/2, HEIGHT/2, image=self.bg_img_ref, tags="bg")
            self.bg2 = self.canvas.create_image(WIDTH/2, -HEIGHT/2, image=self.bg_img_ref, tags="bg")
        else:
            for _ in range(50):
                x = random.randint(0, WIDTH)
                y = random.randint(0, HEIGHT)
                s = random.randint(1, 3)
                self.canvas.create_oval(x, y, x+s, y+s, fill="white", outline="", tags="bg_star")
            self.bg1 = None

    def scroll_background(self):
        if self.bg1:
            self.canvas.move(self.bg1, 0, 2)
            self.canvas.move(self.bg2, 0, 2)
            if self.canvas.coords(self.bg1)[1] >= HEIGHT * 1.5:
                self.canvas.move(self.bg1, 0, -HEIGHT * 2)
            if self.canvas.coords(self.bg2)[1] >= HEIGHT * 1.5:
                self.canvas.move(self.bg2, 0, -HEIGHT * 2)
        else:
            for star in self.canvas.find_withtag("bg_star"):
                self.canvas.move(star, 0, 2)
                if self.canvas.coords(star)[1] > HEIGHT:
                    self.canvas.move(star, 0, -HEIGHT)

    def create_default_fighter(self):
        points = [190, 340, 205, 360, 240, 375, 215, 385, 220, 400, 190, 390, 160, 400, 165, 385, 140, 375, 175, 360]
        self.player = self.canvas.create_polygon(points, fill="#C0C0C0", outline="white", width=2, tags="player")
        self.canvas.create_oval(185, 355, 195, 370, fill="#00FFFF", tags="player")

    def create_explosion(self, x, y, color):
        particles = []
        for _ in range(8):
            dx = random.randint(-5, 5)
            dy = random.randint(-5, 5)
            p = self.canvas.create_oval(x-2, y-2, x+2, y+2, fill=color, outline=color)
            particles.append({"id": p, "dx": dx, "dy": dy, "life": 10})
        self.explosions.extend(particles)

    def update_explosions(self):
        for p in list(self.explosions):
            self.canvas.move(p["id"], p["dx"], p["dy"])
            p["life"] -= 1
            if p["life"] <= 0:
                self.canvas.delete(p["id"])
                self.explosions.remove(p)

    def on_key_press(self, event):
        if not self.game_running: return
        key = event.keysym
        if key.lower() == 'p':
            self.toggle_pause()
            return
        if self.is_paused: return
        if key in self.keys:
            self.keys[key] = True
        elif key == "space":
            self.shoot()

    def on_key_release(self, event):
        if not self.game_running: return
        key = event.keysym
        if key in self.keys:
            self.keys[key] = False

    def toggle_pause(self):
        self.is_paused = not self.is_paused
        if self.is_paused:
            self.canvas.itemconfig(self.pause_text, state='normal')
            self.pause_start_time = time.time()
        else:
            self.canvas.itemconfig(self.pause_text, state='hidden')
            pause_duration = time.time() - self.pause_start_time
            self.start_time += pause_duration
            if self.double_shot_active: 
                self.double_shot_end_time += pause_duration
            self.update_game()

    def shoot(self):
        if not self.player: return
        bbox = self.canvas.bbox(self.player)
        if not bbox: return
        
        if self.double_shot_active:
            positions = [bbox[0] + 5, bbox[2] - 5]
        else:
            positions = [(bbox[0] + bbox[2]) / 2]
            
        start_y = bbox[1] 
        
        for pos_x in positions:
            if self.bullet_img_ref:
                bullet = self.canvas.create_image(pos_x, start_y, image=self.bullet_img_ref, anchor='s', tags="bullet")
            else:
                bullet = self.canvas.create_rectangle(pos_x-5, start_y-20, pos_x+5, start_y, fill="yellow", outline="orange", tags="bullet")
            self.bullets.append(bullet)

    def spawn_boss(self):
        self.canvas.create_text(WIDTH/2, HEIGHT/2, text="WARNING: BOSS APPROACHING!", fill="red", font=("Arial", 16, "bold"), tags="warning")
        self.root.after(1500, lambda: self.canvas.delete("warning"))
        x, y = WIDTH/2, 60
        if self.boss_img_ref:
            self.boss = self.canvas.create_image(x, y, image=self.boss_img_ref, tags="boss")
        else:
            self.boss = self.canvas.create_oval(x-40, y-20, x+40, y+20, fill="purple", outline="white", width=3, tags="boss")
            self.canvas.create_oval(x-15, y-10, x+15, y+10, fill="lime", tags="boss")
        self.boss_hp_bg = self.canvas.create_rectangle(x-50, y-40, x+50, y-35, fill="gray", tags="boss_hp")
        self.boss_hp_bar = self.canvas.create_rectangle(x-50, y-40, x+50, y-35, fill="red", tags="boss_hp")

    def update_boss(self):
        if not self.boss: return
        self.canvas.move("boss", self.boss_dir * BOSS_SPEED, 0)
        self.canvas.move("boss_hp", self.boss_dir * BOSS_SPEED, 0)
        bbox = self.canvas.bbox(self.boss)
        if not bbox: return
        if bbox[0] <= 10 or bbox[2] >= WIDTH - 10:
            self.boss_dir *= -1
        if random.random() < 0.05:
            bx = (bbox[0] + bbox[2]) / 2
            by = bbox[3]
            bullet = self.canvas.create_oval(bx-5, by, bx+5, by+10, fill="red", outline="white", tags="boss_bullet")
            self.boss_bullets.append(bullet)

    def spawn_object(self):
        if self.boss: return

        if random.randint(1, SPAWN_RATE) == 1:
            x_pos = random.randint(30, WIDTH - 30)
            rand_val = random.random()
            
            # 10% 機率生成道具
            if rand_val < 0.1:
                # [關鍵檢查] 這裡會決定是產生圖片還是黃色圓圈
                if self.powerup_img_ref:
                    pu = self.canvas.create_image(x_pos, 0, image=self.powerup_img_ref, tags="powerup")
                else:
                    pu = self.canvas.create_oval(x_pos-15, 0, x_pos+15, 30, fill="gold", outline="white", tags="powerup")
                    self.canvas.create_text(x_pos, 15, text="S", font=("Arial", 14, "bold"), fill="black", tags="powerup_text")
                self.powerups.append(pu)
                
            elif rand_val < 0.4: 
                if self.trap_img_ref:
                    trap = self.canvas.create_image(x_pos, 0, image=self.trap_img_ref, tags="trap")
                else:
                    trap = self.canvas.create_oval(x_pos-15, 0, x_pos+15, 30, fill="red", outline="darkred", tags="trap")
                self.traps.append(trap)
            else: 
                if self.enemy_img_ref:
                    enemy = self.canvas.create_image(x_pos, 0, image=self.enemy_img_ref, tags="enemy")
                else:
                    enemy = self.canvas.create_rectangle(x_pos-15, 0, x_pos+15, 20, fill="cyan", outline="blue", tags="enemy")
                self.enemies.append(enemy)

    def check_collision(self):
        if not self.player: return

        for bullet in list(self.bullets):
            bbox = self.canvas.bbox(bullet)
            if not bbox: continue
            hits = self.canvas.find_overlapping(*bbox)
            for item in hits:
                tags = self.canvas.gettags(item)
                if "boss" in tags:
                    self.canvas.delete(bullet)
                    if bullet in self.bullets: self.bullets.remove(bullet)
                    self.boss_hp -= 1
                    boss_box = self.canvas.bbox(self.boss)
                    if boss_box:
                        cx = (boss_box[0] + boss_box[2]) / 2
                        bar_width = 100 * (self.boss_hp / BOSS_HP_MAX)
                        self.canvas.coords(self.boss_hp_bar, cx - 50, boss_box[1]-20, cx - 50 + bar_width, boss_box[1]-15)
                    self.create_explosion((bbox[0]+bbox[2])/2, bbox[1], "orange")
                    
                    if self.boss_hp <= 0:
                        self.score += 500 
                        self.create_explosion(cx, boss_box[1]+20, "white")
                        self.canvas.delete("boss")
                        self.canvas.delete("boss_hp")
                        self.boss = None
                        self.boss_defeated = True 
                        self.canvas.create_text(WIDTH/2, HEIGHT/2, text="+500 PTS!", fill="gold", font=("Arial", 24, "bold"), tags="temp_msg")
                        self.root.after(1000, lambda: self.canvas.delete("temp_msg"))
                    break
                
                obj_bbox = self.canvas.bbox(item)
                if obj_bbox: ex, ey = (obj_bbox[0]+obj_bbox[2])/2, (obj_bbox[1]+obj_bbox[3])/2
                else: ex, ey = 0, 0

                if "enemy" in tags:
                    self.score += 10
                    self.create_explosion(ex, ey, "cyan")
                    self.canvas.delete(item)
                    if item in self.enemies: self.enemies.remove(item)
                    self.canvas.delete(bullet)
                    if bullet in self.bullets: self.bullets.remove(bullet)
                    break 
                elif "trap" in tags:
                    self.score -= 10
                    self.create_explosion(ex, ey, "red")
                    self.canvas.delete(item)
                    if item in self.traps: self.traps.remove(item)
                    self.canvas.delete(bullet)
                    if bullet in self.bullets: self.bullets.remove(bullet)
                    self.flash_screen()
                    break
                
                elif "powerup" in tags:
                    self.double_shot_active = True
                    self.double_shot_end_time = time.time() + POWERUP_DURATION
                    self.create_explosion(ex, ey, "gold")
                    self.canvas.delete(item)
                    if item in self.powerups: self.powerups.remove(item)
                    self.canvas.delete(bullet)
                    if bullet in self.bullets: self.bullets.remove(bullet)
                    break

        bbox = self.canvas.bbox(self.player)
        if not bbox: return
        cx = (bbox[0] + bbox[2]) / 2
        cy = (bbox[1] + bbox[3]) / 2
        hitbox = (cx-10, cy-10, cx+10, cy+10)
        hits = self.canvas.find_overlapping(*hitbox)
        
        for item in hits:
            tags = self.canvas.gettags(item)
            if "player" in tags or "bullet" in tags: continue 
            
            if "boss_bullet" in tags:
                self.score -= 20
                self.create_explosion(cx, cy, "red")
                self.canvas.delete(item)
                if item in self.boss_bullets: self.boss_bullets.remove(item)
                self.flash_screen()
            elif "trap" in tags:
                self.score -= 10
                self.create_explosion(cx, cy, "orange")
                self.canvas.delete(item)
                if item in self.traps: self.traps.remove(item)
                self.flash_screen()

        self.canvas.itemconfig(self.score_text, text=f"Score: {self.score}")

    def flash_screen(self):
        self.canvas.configure(bg="#550000")
        self.root.after(100, lambda: self.canvas.configure(bg="black"))

    def move_and_clean(self, obj_list):
        for obj in list(obj_list):
            self.canvas.move(obj, 0, OBJECT_SPEED)
            coords = self.canvas.coords(obj)
            if not coords:
                if obj in obj_list: obj_list.remove(obj)
                continue
            current_y = coords[1]
            if current_y > HEIGHT + 50:
                self.canvas.delete(obj)
                obj_list.remove(obj)

    def update_game(self):
        if not self.game_running or self.is_paused: return 

        elapsed_time = time.time() - self.start_time
        remaining_time = GAME_DURATION - int(elapsed_time)
        
        if remaining_time <= 0:
            self.save_high_score()
            self.game_over("TIME'S UP!", "white")
            return
        
        self.canvas.itemconfig(self.time_text, text=f"Time: {max(0, remaining_time)}")
        
        if self.double_shot_active:
            left_time = self.double_shot_end_time - time.time()
            if left_time > 0:
                self.canvas.itemconfig(self.powerup_text, text=f"DOUBLE: {int(left_time)+1}s")
            else:
                self.double_shot_active = False
                self.canvas.itemconfig(self.powerup_text, text="")
        else:
            self.canvas.itemconfig(self.powerup_text, text="")

        if self.score >= 100 and not self.boss and not self.boss_defeated:
            self.spawn_boss()

        self.scroll_background()
        self.move_player()
        
        if self.boss:
            self.update_boss()
        else:
            self.spawn_object()
        
        for b in list(self.bullets):
            self.canvas.move(b, 0, -BULLET_SPEED)
            coords = self.canvas.coords(b)
            if not coords:
                if b in self.bullets: self.bullets.remove(b)
                continue
            limit_y = coords[1] if len(coords) == 2 else coords[3]
            if limit_y < -50:
                self.canvas.delete(b)
                self.bullets.remove(b)

        for b in list(self.boss_bullets):
            self.canvas.move(b, 0, 5)
            coords = self.canvas.coords(b)
            if not coords:
                if b in self.boss_bullets: self.boss_bullets.remove(b)
                continue
            if coords[3] > HEIGHT + 20:
                self.canvas.delete(b)
                self.boss_bullets.remove(b)

        self.move_and_clean(self.enemies)
        self.move_and_clean(self.traps)
        self.move_and_clean(self.powerups) 
        
        self.update_explosions()
        self.check_collision()
        
        self.root.after(30, self.update_game)

    def move_player(self):
        bbox = self.canvas.bbox(self.player)
        if not bbox: return
        if self.keys["Left"] and bbox[0] > 0:
            self.canvas.move("player", -PLAYER_SPEED, 0)
        if self.keys["Right"] and bbox[2] < WIDTH:
            self.canvas.move("player", PLAYER_SPEED, 0)

    def game_over(self, reason, color="red"):
        self.game_running = False
        self.canvas.create_text(WIDTH/2, HEIGHT/2 - 20, text=reason, fill=color, font=("Arial", 30, "bold"))
        self.canvas.create_text(WIDTH/2, HEIGHT/2 + 30, text=f"Final Score: {self.score}", fill="white", font=("Arial", 20))
        self.start_btn.config(text="再來一局", command=self.start_game)
        self.start_btn.place(x=WIDTH/2, y=HEIGHT/2 + 80, anchor="center")

if __name__ == '__main__':
    window = tk.Tk()
    window.title('射擊遊戲 - 極限挑戰版')
    window.geometry(f'{WIDTH}x{HEIGHT}')
    window.resizable(False, False)
    game = ShootingGame(window)
    window.mainloop()