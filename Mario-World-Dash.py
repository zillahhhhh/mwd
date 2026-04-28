"""
Mario World Dash – Level 1: Korea
A Geometry-Dash-style auto-runner with sprite animation,
Korea-themed background, Phase Dash, and full obstacle system.
Goal: collect all coins then grab the TICKET to finish!

v2: Progressive difficulty every 300 score + Bullet enemies
v3: BG chain Korea(0) → Japan(1000) → Thailand(2000) → China(3000) → Philippines(4000)
    Ticket only appears once Philippines BG is active (score >= 4000)
    Level is much longer — TICKET is placed far out at world pos ~40000
    Score must reach 5000 to unlock the TICKET grab
"""

import pygame
import sys
import math
import random

pygame.init()
pygame.mixer.init()

# ── Screen ──────────────────────────────────────────────────────────────
SCREEN_W, SCREEN_H = 960, 600
screen = pygame.display.set_mode((SCREEN_W, SCREEN_H))
pygame.display.set_caption("Mario World Dash – Level 1: Korea")
clock = pygame.time.Clock()
FPS   = 60

# ── Colors ───────────────────────────────────────────────────────────────
WHITE      = (255, 255, 255)
BLACK      = (  0,   0,   0)
YELLOW     = (255, 220,  50)
RED        = (220,  30,  30)
DARK_RED   = (140,  10,  10)
SKY_BLUE   = ( 80, 160, 240)
DARK_BLUE  = ( 20,  40, 100)
GOLD       = (255, 200,   0)
COIN_YLW   = (255, 230,  80)
ORANGE     = (255, 140,   0)
TEAL       = (  0, 200, 180)
GRAY       = (120, 120, 120)
DARK_GRAY  = ( 60,  60,  60)
GREEN      = ( 50, 200,  80)
PURPLE     = (150,  50, 220)
PINK       = (255, 100, 180)
TICKET_BG  = (255, 245, 200)
TICKET_BDR = (180, 130,  30)
TICKET_RED = (220,  40,  40)
BULLET_COL = (255, 100,  20)
BULLET_GLW = (255, 200,  50)

def load_music(path):
    try:
        pygame.mixer.music.load(path)
        pygame.mixer.music.set_volume(0.5)
        pygame.mixer.music.play(-1)
    except Exception as e:
        print(f"[Music] Could not load '{path}': {e}")

load_music("mwd.mp3")

# ── Fonts ────────────────────────────────────────────────────────────────
def load_font(size, bold=False):
    for name in ["Courier New", "Courier", "monospace"]:
        try:
            f = pygame.font.SysFont(name, size, bold=bold)
            if f:
                return f
        except Exception:
            pass
    return pygame.font.Font(None, size)

font_title  = load_font(68, bold=True)
font_sub    = load_font(30, bold=True)
font_body   = load_font(22)
font_small  = load_font(18)
font_hud    = load_font(24, bold=True)
font_ticket = load_font(11, bold=True)

# ── Helpers ──────────────────────────────────────────────────────────────
def draw_text(surf, text, font, x, y, color=WHITE,
              outline_color=BLACK, center=True, outline=2):
    rend = font.render(text, True, color)
    ornd = font.render(text, True, outline_color)
    rect = rend.get_rect()
    if center:
        rect.centerx = x
        rect.centery = y
    else:
        rect.x, rect.y = x, y
    for dx in range(-outline, outline + 1):
        for dy in range(-outline, outline + 1):
            if dx or dy:
                surf.blit(ornd, rect.move(dx, dy))
    surf.blit(rend, rect)
    return rect


def load_image(path, fallback_size=(64, 64), fallback_color=(200, 50, 50)):
    try:
        img = pygame.image.load(path).convert_alpha()
        return img
    except Exception:
        surf = pygame.Surface(fallback_size, pygame.SRCALPHA)
        surf.fill(fallback_color)
        return surf


def load_bg(path, fallback_color=SKY_BLUE):
    try:
        img = pygame.image.load(path).convert()
        return pygame.transform.scale(img, (SCREEN_W, SCREEN_H))
    except Exception:
        s = pygame.Surface((SCREEN_W, SCREEN_H))
        s.fill(fallback_color)
        pygame.draw.rect(s, (200, 80, 80), (0, SCREEN_H - 160, SCREEN_W, 160))
        return s


# ── Load assets ──────────────────────────────────────────────────────────
korea_bg  = load_bg("Korea-bg.png")
japan_bg  = load_bg("japan-bg.png")
thai_bg   = load_bg("thai-bg.png")
china_bg  = load_bg("china-bg.png")
ph_bg     = load_bg("ph-bg.png")
start_bg  = load_bg("Starting-Background.png")

idle_img  = load_image("idle-mario.png",    (64, 90), (100, 150, 230))
jump_img  = load_image("jump-mario.png",    (64, 90), (230, 180, 50))
walk_sheet= load_image("walking-mario.png", (512, 180), (80, 200, 80))

# ── Slice walk spritesheet (8 frames, 2 rows x 4 cols) ───────────────────
WALK_COLS, WALK_ROWS = 4, 2
WALK_FRAMES = WALK_COLS * WALK_ROWS

def slice_spritesheet(sheet, cols, rows):
    sw, sh = sheet.get_size()
    fw = sw // cols
    fh = sh // rows
    frames = []
    for r in range(rows):
        for c in range(cols):
            frame = sheet.subsurface((c * fw, r * fh, fw, fh))
            frames.append(frame)
    return frames, fw, fh

walk_frames, FRAME_W, FRAME_H = slice_spritesheet(walk_sheet, WALK_COLS, WALK_ROWS)

PLAYER_H = 72
def scale_frame(img, h=PLAYER_H):
    ow, oh = img.get_size()
    scale = h / oh
    nw = max(1, int(ow * scale))
    return pygame.transform.scale(img, (nw, h))

walk_frames = [scale_frame(f) for f in walk_frames]
idle_scaled = scale_frame(idle_img)
jump_scaled = scale_frame(jump_img)

PLAYER_W = idle_scaled.get_width()

# ── Constants ────────────────────────────────────────────────────────────
GROUND_Y     = SCREEN_H - 120
GRAVITY      = 0.65
JUMP_VEL     = -15
SCROLL_SPEED = 3
MAX_SCROLL   = 12

PHASE_DURATION  = 70
PHASE_COOLDOWN  = 100

COIN_VAL = 10

# Score milestones for backgrounds
SCORE_JAPAN = 1000
SCORE_THAI  = 2000
SCORE_CHINA = 3000
SCORE_PH    = 4000
SCORE_WIN   = 5000   # must reach this to grab the ticket

# ── Difficulty system ─────────────────────────────────────────────────────
DIFFICULTY_STEP     = 300
BASE_SCROLL_SPEED   = 3.0
MAX_DIFFICULTY_TIER = 8

def get_difficulty_tier(score):
    return min(score // DIFFICULTY_STEP, MAX_DIFFICULTY_TIER)

def get_scroll_speed(score):
    tier = get_difficulty_tier(score)
    return BASE_SCROLL_SPEED + tier * 0.55

def get_bullet_spawn_chance(score):
    tier = get_difficulty_tier(score)
    if tier == 0:
        return 0.0
    return min(0.007 + tier * 0.003, 0.024)

def get_bullet_speed(score):
    tier = get_difficulty_tier(score)
    return 5 + tier * 0.7


# ── Particle ─────────────────────────────────────────────────────────────
class Particle:
    def __init__(self, x, y, color=GOLD):
        self.x = float(x)
        self.y = float(y)
        self.vx = random.uniform(-3, 3)
        self.vy = random.uniform(-5, -1)
        self.life = random.randint(20, 40)
        self.max_life = self.life
        self.color = color
        self.r = random.randint(2, 5)

    def update(self):
        self.x += self.vx
        self.y += self.vy
        self.vy += 0.2
        self.life -= 1

    def draw(self, surf):
        alpha = int(255 * self.life / self.max_life)
        c = (*self.color[:3], alpha)
        s = pygame.Surface((self.r * 2, self.r * 2), pygame.SRCALPHA)
        pygame.draw.circle(s, c, (self.r, self.r), self.r)
        surf.blit(s, (int(self.x) - self.r, int(self.y) - self.r))


# ── Bullet ────────────────────────────────────────────────────────────────
class Bullet:
    W, H = 18, 12

    def __init__(self, speed, score):
        self.x = float(SCREEN_W + 20)
        low  = GROUND_Y - PLAYER_H - 10
        high = GROUND_Y - PLAYER_H * 2 - 10
        self.y = float(random.randint(high, low))
        self.speed = speed
        self.anim  = random.uniform(0, math.pi * 2)
        self.trail_pts = []
        self.alive = True

    def update(self):
        self.anim += 0.18
        self.x -= self.speed
        self.trail_pts.append((int(self.x + self.W), int(self.y + self.H // 2)))
        if len(self.trail_pts) > 12:
            self.trail_pts.pop(0)
        if self.x < -60:
            self.alive = False

    @property
    def rect(self):
        return pygame.Rect(int(self.x) + 2, int(self.y) + 2, self.W - 4, self.H - 4)

    def draw(self, surf):
        for i, (tx, ty) in enumerate(self.trail_pts):
            alpha = int(180 * i / max(1, len(self.trail_pts)))
            r = max(1, 4 - (len(self.trail_pts) - i) // 3)
            ts = pygame.Surface((r * 2, r * 2), pygame.SRCALPHA)
            pygame.draw.circle(ts, (*ORANGE, alpha), (r, r), r)
            surf.blit(ts, (tx - r, ty - r))

        glow_r = self.W + 4
        glow_s = pygame.Surface((glow_r * 2, glow_r * 2), pygame.SRCALPHA)
        g_alpha = int(60 + 30 * math.sin(self.anim))
        pygame.draw.ellipse(glow_s, (*BULLET_GLW, g_alpha),
                            (0, 0, glow_r * 2, glow_r))
        surf.blit(glow_s, (int(self.x) - 4, int(self.y) - 2))

        pygame.draw.ellipse(surf, DARK_GRAY,
                            (int(self.x), int(self.y), self.W, self.H))
        pygame.draw.ellipse(surf, BULLET_COL,
                            (int(self.x) + 2, int(self.y) + 2,
                             self.W - 4, self.H - 4))
        pygame.draw.ellipse(surf, WHITE,
                            (int(self.x) + 4, int(self.y) + 2, 5, 3))

        if self.x > SCREEN_W - 60:
            draw_text(surf, "!", font_small,
                      SCREEN_W - 20, int(self.y) - 18,
                      YELLOW, BLACK, outline=1)


# ── Coin ─────────────────────────────────────────────────────────────────
class Coin:
    W, H = 18, 22

    def __init__(self, world_x, world_y):
        self.world_x = world_x
        self.world_y = world_y
        self.collected = False
        self.anim = 0.0

    def update(self):
        self.anim += 0.12

    def draw(self, surf, scroll_x):
        if self.collected:
            return
        sx = self.world_x - scroll_x
        if sx < -40 or sx > SCREEN_W + 40:
            return
        sy = self.world_y
        squeeze = max(2, int(self.W * 0.5 * abs(math.cos(self.anim))))
        cx = sx + self.W // 2
        pygame.draw.ellipse(surf, GOLD,
                            (cx - squeeze, sy, squeeze * 2, self.H))
        pygame.draw.ellipse(surf, COIN_YLW,
                            (cx - max(1, squeeze - 2),
                             sy + 2, max(2, squeeze * 2 - 4), self.H - 6))


# ── Obstacle base ────────────────────────────────────────────────────────
class Obstacle:
    def __init__(self, world_x, world_y, w, h, kind="spike"):
        self.world_x = world_x
        self.world_y = world_y
        self.w = w
        self.h = h
        self.kind = kind
        self.anim  = 0.0

    def get_rect(self, scroll_x):
        return pygame.Rect(self.world_x - scroll_x,
                           self.world_y, self.w, self.h)

    def update(self):
        self.anim += 0.07

    def draw(self, surf, scroll_x):
        sx = self.world_x - scroll_x
        if sx > SCREEN_W + 60 or sx + self.w < -60:
            return
        r = pygame.Rect(sx, self.world_y, self.w, self.h)

        if self.kind == "spike":
            n = max(1, self.w // 16)
            sw = self.w // n
            for i in range(n):
                bx = sx + i * sw
                pts_tri = [
                    (bx, self.world_y + self.h),
                    (bx + sw // 2, self.world_y),
                    (bx + sw, self.world_y + self.h),
                ]
                pygame.draw.polygon(surf, DARK_RED, pts_tri)
                pygame.draw.polygon(surf, RED,      pts_tri, 2)

        elif self.kind == "platform":
            pygame.draw.rect(surf, (70, 180, 80), r, border_radius=4)
            pygame.draw.rect(surf, (120, 220, 100), r.inflate(-4, -6), border_radius=3)


# ── Player ───────────────────────────────────────────────────────────────
class Player:
    def __init__(self, x, y):
        self.x = float(x)
        self.y = float(y)
        self.vy = 0.0
        self.on_ground = False
        self.walk_idx = 0.0
        self.walk_spd = 0.22

        self.phase_timer   = 0
        self.phase_cd      = 0
        self.is_phasing    = False

        self.coyote_timer  = 0

        self.trail = []
        self.state = "idle"

    @property
    def rect(self):
        return pygame.Rect(int(self.x), int(self.y), PLAYER_W, PLAYER_H)

    @property
    def hitbox(self):
        margin_x = PLAYER_W // 4
        margin_y = PLAYER_H // 6
        return pygame.Rect(int(self.x) + margin_x, int(self.y) + margin_y,
                           PLAYER_W - margin_x * 2, PLAYER_H - margin_y)

    def jump(self):
        if self.on_ground or self.coyote_timer > 0:
            self.vy = JUMP_VEL
            self.on_ground    = False
            self.coyote_timer = 0

    def phase_dash(self):
        if self.phase_cd == 0 and not self.is_phasing:
            self.is_phasing  = True
            self.phase_timer = PHASE_DURATION
            self.phase_cd    = PHASE_COOLDOWN

    def update(self, obstacles, scroll_x):
        if self.phase_cd > 0:
            self.phase_cd -= 1
        if self.phase_timer > 0:
            self.phase_timer -= 1
        else:
            self.is_phasing = False

        self.vy += GRAVITY
        self.y  += self.vy

        was_on_ground = self.on_ground
        self.on_ground = False

        if self.y + PLAYER_H >= GROUND_Y:
            self.y = GROUND_Y - PLAYER_H
            self.vy = 0
            self.on_ground = True

        if not self.on_ground:
            self.state = "jump"
        else:
            self.state = "walk"
            self.walk_idx = (self.walk_idx + self.walk_spd) % WALK_FRAMES

        if was_on_ground and not self.on_ground:
            self.coyote_timer = 10
        elif self.on_ground:
            self.coyote_timer = 0
        elif self.coyote_timer > 0:
            self.coyote_timer -= 1

        self.trail.append((int(self.x), int(self.y),
                           self.phase_timer, self.state,
                           int(self.walk_idx) % WALK_FRAMES))
        if len(self.trail) > 10:
            self.trail.pop(0)

    def get_sprite(self):
        if self.state == "jump":
            return jump_scaled
        elif self.state == "walk":
            return walk_frames[int(self.walk_idx) % WALK_FRAMES]
        else:
            return idle_scaled

    def _sprite_from_trail(self, trail_entry):
        _, _, _, t_state, t_walk_idx = trail_entry
        if t_state == "jump":
            return jump_scaled
        elif t_state == "walk":
            return walk_frames[t_walk_idx % WALK_FRAMES]
        return idle_scaled

    def draw(self, surf):
        img = self.get_sprite()
        px, py = int(self.x), int(self.y)

        if self.is_phasing:
            for i, entry in enumerate(self.trail):
                tx, ty = entry[0], entry[1]
                alpha = int(100 * i / max(1, len(self.trail)))
                ghost = self._sprite_from_trail(entry).copy()
                ghost.set_alpha(alpha)
                surf.blit(ghost, (tx, ty))

            cx = px + PLAYER_W // 2
            cy = py + PLAYER_H // 2
            pulse = (self.phase_timer % 20) / 20.0
            for ring in range(3):
                ring_r = int((PLAYER_W // 2 + 10 + ring * 12) * (0.85 + 0.15 * pulse))
                ring_alpha = int((90 - ring * 25) * (0.7 + 0.3 * pulse))
                glow_s = pygame.Surface((ring_r * 2, ring_r * 2), pygame.SRCALPHA)
                pygame.draw.circle(glow_s,
                                   (0, 200, 255, ring_alpha),
                                   (ring_r, ring_r), ring_r)
                surf.blit(glow_s, (cx - ring_r, cy - ring_r))

            tinted = img.copy()
            tinted.fill((0, 180, 255, 100), special_flags=pygame.BLEND_RGBA_ADD)
            surf.blit(tinted, (px, py))

        else:
            surf.blit(img, (px, py))

        if self.phase_cd > 0:
            pct = 1 - self.phase_cd / PHASE_COOLDOWN
            cx = px + PLAYER_W // 2
            cy = py + PLAYER_H - 6
            arc_r = PLAYER_W // 2 + 6
            arc_rect = pygame.Rect(cx - arc_r, cy - arc_r, arc_r * 2, arc_r * 2)
            pygame.draw.arc(surf, DARK_GRAY, arc_rect,
                            0, math.pi * 2, 3)
            if pct > 0:
                pygame.draw.arc(surf, TEAL, arc_rect,
                                math.pi / 2,
                                math.pi / 2 + math.pi * 2 * pct, 3)


# ── Level generator ──────────────────────────────────────────────────────
def generate_level(total_width=40000):
    """Generate a much longer level. Difficulty ramps hard after x=15000."""
    obstacles = []
    coins     = []
    x = 800

    while x < total_width - 600:
        # position-based tier (separate from score tier)
        pos_tier = min(int(x / 4000), MAX_DIFFICULTY_TIER)
        min_gap  = max(180, 420 - pos_tier * 28)
        max_gap  = max(280, 600 - pos_tier * 38)
        max_spikes = min(1 + pos_tier // 2, 6)

        r = random.random()

        if r < 0.33:
            # spike cluster
            n = random.randint(1, max_spikes)
            spike_w = n * 22
            obstacles.append(Obstacle(x, GROUND_Y - 28, spike_w, 28, "spike"))
            x += spike_w + random.randint(min_gap, max_gap)

        elif r < 0.62:
            # coin row
            n = random.randint(5, 10)
            for ci in range(n):
                coins.append(Coin(x + ci * 32, GROUND_Y - 36))
            x += n * 32 + random.randint(min_gap - 80, max_gap - 60)

        else:
            # coins then spike
            n_coins = random.randint(4, 8)
            for ci in range(n_coins):
                coins.append(Coin(x + ci * 32, GROUND_Y - 36))
            coin_end = x + n_coins * 32
            spike_start = coin_end + random.randint(180, 340)
            n = random.randint(1, max(1, max_spikes - 1))
            spike_w = n * 22
            obstacles.append(Obstacle(spike_start, GROUND_Y - 28, spike_w, 28, "spike"))
            x = spike_start + spike_w + random.randint(min_gap, max_gap)

    return obstacles, coins


# ── HUD ──────────────────────────────────────────────────────────────────
def draw_hud(surf, score, coins_collected, total_coins,
             phase_cd, scroll_x, level_width, difficulty_tier,
             ticket_locked):
    draw_text(surf, f"SCORE  {score:06d}", font_hud,
              20, 12, GOLD, BLACK, center=False, outline=2)
    draw_text(surf, f"COINS  {coins_collected}/{total_coins}", font_hud,
              20, 40, COIN_YLW, BLACK, center=False, outline=2)

    tier_colors = [WHITE, (150,255,150), YELLOW, ORANGE, RED,
                   PINK, PURPLE, TEAL, (255,50,50)]
    tc = tier_colors[min(difficulty_tier, len(tier_colors)-1)]
    draw_text(surf, f"SPEED x{difficulty_tier+1}", font_small,
              20, 68, tc, BLACK, center=False, outline=2)

    # Ticket lock indicator
    if ticket_locked:
        needed = SCORE_WIN - score
        draw_text(surf, f"TICKET LOCKED  ({needed} more!)", font_small,
                  20, 92, RED, BLACK, center=False, outline=1)
    else:
        draw_text(surf, "TICKET UNLOCKED!", font_small,
                  20, 92, (0, 255, 180), BLACK, center=False, outline=1)

    if phase_cd == 0:
        label = "Z = PHASE DASH  [READY]"
        col   = TEAL
    else:
        pct   = 1 - phase_cd / PHASE_COOLDOWN
        label = f"Z = PHASE DASH  [{int(pct*100)}%]"
        col   = GRAY
    rend = font_small.render(label, True, col)
    surf.blit(rend, (SCREEN_W - rend.get_width() - 10, 12))

    bar_w = SCREEN_W - 40
    progress = min(1.0, scroll_x / max(1, level_width - SCREEN_W))
    pygame.draw.rect(surf, DARK_GRAY,  (20, SCREEN_H - 18, bar_w, 10),
                     border_radius=5)
    fill_col = TEAL if not ticket_locked else GRAY
    pygame.draw.rect(surf, fill_col,
                     (20, SCREEN_H - 18, int(bar_w * progress), 10),
                     border_radius=5)
    draw_text(surf, "TICKET", font_small, SCREEN_W - 22, SCREEN_H - 16,
              GOLD if not ticket_locked else GRAY, BLACK, center=False, outline=1)


# ── Difficulty flash banner ────────────────────────────────────────────────
class DifficultyBanner:
    DURATION   = 130
    POP_IN     = 18
    FADE_OUT   = 35

    tier_names  = ["START","FASTER!","FASTER!!","FASTER!!!",
                   "BLAZING!","EXTREME!","INSANE!","ULTRA!!","MAX SPEED!!!"]
    tier_colors = [WHITE,(150,255,150),YELLOW,ORANGE,RED,
                   PINK,PURPLE,TEAL,(255,80,80)]
    bubble_fills = [
        (20,20,40),(10,40,10),(50,40,0),(60,35,0),(55,5,5),
        (55,10,40),(35,10,55),(0,50,45),(60,5,5),
    ]

    def __init__(self):
        self.timer = 0
        self.tier  = 0
        self.orbs  = []

    def trigger(self, tier):
        self.timer = self.DURATION
        self.tier  = tier
        self.orbs = []
        for i in range(6):
            angle = math.radians(i * 60)
            self.orbs.append({
                "base_angle": angle,
                "radius": random.randint(90, 130),
                "speed":  random.uniform(0.04, 0.08) * random.choice([-1,1]),
                "r":      random.randint(5, 10),
                "col":    self.tier_colors[min(tier, len(self.tier_colors)-1)],
            })

    def update(self):
        if self.timer > 0:
            self.timer -= 1
        for o in self.orbs:
            o["base_angle"] += o["speed"]

    def draw(self, surf):
        if self.timer <= 0:
            return

        elapsed = self.DURATION - self.timer
        scale = min(1.0, elapsed / self.POP_IN)
        master_alpha = int(255 * min(1.0, self.timer / self.FADE_OUT))

        label = self.tier_names[min(self.tier, len(self.tier_names)-1)]
        col   = self.tier_colors[min(self.tier, len(self.tier_colors)-1)]
        fill  = self.bubble_fills[min(self.tier, len(self.bubble_fills)-1)]

        text_surf = font_sub.render(label, True, col)
        tw, th = text_surf.get_size()

        BW = int((tw + 60) * scale)
        BH = int((th + 36) * scale)
        if BW < 4 or BH < 4:
            return

        cx = SCREEN_W // 2
        cy = SCREEN_H // 2

        bubble = pygame.Surface((BW + 20, BH + 20 + 16), pygame.SRCALPHA)
        bx, by = 10, 10

        body_surf = pygame.Surface((BW, BH), pygame.SRCALPHA)
        body_surf.fill((0,0,0,0))
        pygame.draw.ellipse(body_surf, (*fill, int(220 * master_alpha / 255)), (0,0,BW,BH))
        bubble.blit(body_surf, (bx, by))

        rim_surf = pygame.Surface((BW, BH), pygame.SRCALPHA)
        rim_surf.fill((0,0,0,0))
        pygame.draw.ellipse(rim_surf, (*col, master_alpha), (0,0,BW,BH), max(1, int(3*scale)))
        bubble.blit(rim_surf, (bx, by))

        if scale >= 0.5:
            scaled_font_size = max(10, int(30 * scale))
            scaled_font = load_font(scaled_font_size, bold=True)
            t_rend = scaled_font.render(label, True, col)
            t_shad = scaled_font.render(label, True, BLACK)
            tx_off = bx + (BW - t_rend.get_width()) // 2
            ty_off = by + (BH - t_rend.get_height()) // 2
            bubble.blit(t_shad, (tx_off + 2, ty_off + 2))
            bubble.blit(t_rend, (tx_off, ty_off))

        bubble.set_alpha(master_alpha)
        surf.blit(bubble, (cx - BW // 2 - 10, cy - BH // 2 - 10))

        for o in self.orbs:
            ox = int(cx + o["radius"] * scale * math.cos(o["base_angle"]))
            oy = int(cy + o["radius"] * scale * math.sin(o["base_angle"]))
            r  = max(2, int(o["r"] * scale))
            orb_s = pygame.Surface((r*2+4, r*2+4), pygame.SRCALPHA)
            pygame.draw.circle(orb_s, (*o["col"], int(60*master_alpha/255)), (r+2,r+2), r+2)
            pygame.draw.circle(orb_s, (*o["col"], master_alpha), (r+2,r+2), r)
            surf.blit(orb_s, (ox-r-2, oy-r-2))


# ── Star helper ──────────────────────────────────────────────────────────
def _draw_star(surf, cx, cy, r, color):
    pts = []
    for i in range(10):
        angle = math.radians(i * 36 - 90)
        rad   = r if i % 2 == 0 else r * 0.45
        pts.append((cx + rad * math.cos(angle),
                    cy + rad * math.sin(angle)))
    pygame.draw.polygon(surf, color, pts)


# ── Ticket (goal) ─────────────────────────────────────────────────────────
class Ticket:
    W, H = 80, 50

    def __init__(self, world_x):
        self.world_x = world_x
        self.base_y  = GROUND_Y - self.H - 30
        self.anim    = 0.0
        self.sparkles = []

    def update(self):
        self.anim += 0.055
        if random.random() < 0.3:
            self.sparkles.append({
                "x": self.world_x + random.randint(0, self.W),
                "y": self.base_y + random.randint(0, self.H),
                "vy": random.uniform(-1.5, -0.3),
                "life": random.randint(18, 35),
                "max": 35,
                "col": random.choice([GOLD, WHITE, COIN_YLW, TEAL]),
            })
        for sp in self.sparkles[:]:
            sp["y"] += sp["vy"]
            sp["life"] -= 1
            if sp["life"] <= 0:
                self.sparkles.remove(sp)

    def draw(self, surf, scroll_x, locked=False):
        sx = self.world_x - scroll_x
        if sx > SCREEN_W + 20 or sx + self.W < -20:
            return

        bob = int(6 * math.sin(self.anim))
        sy  = self.base_y + bob

        body = pygame.Rect(sx, sy, self.W, self.H)

        shadow = pygame.Surface((self.W, self.H), pygame.SRCALPHA)
        shadow.fill((0, 0, 0, 60))
        surf.blit(shadow, (sx + 4, sy + 4))

        bg_col = (180, 170, 140) if locked else TICKET_BG
        pygame.draw.rect(surf, bg_col, body, border_radius=5)

        notch_r = 8
        pygame.draw.circle(surf, (80, 50, 30), (sx, sy + self.H // 2), notch_r)
        pygame.draw.circle(surf, (80, 50, 30), (sx + self.W, sy + self.H // 2), notch_r)

        pygame.draw.rect(surf, TICKET_BDR, body, 2, border_radius=5)

        perf_x = sx + self.W // 3
        for dy in range(4, self.H - 4, 6):
            pygame.draw.line(surf, TICKET_BDR,
                             (perf_x, sy + dy), (perf_x, sy + dy + 3), 1)

        admit = font_ticket.render("ADMIT", True, TICKET_RED)
        surf.blit(admit, (sx + 5, sy + 8))
        one_r = font_ticket.render("ONE", True, TICKET_RED)
        surf.blit(one_r, (sx + 9, sy + 20))

        star_cx = sx + self.W // 3 // 2
        star_cy = sy + self.H - 12
        _draw_star(surf, star_cx, star_cy, 6, GOLD if not locked else GRAY)

        goal_f = load_font(13, bold=True)
        goal_label = "LOCKED!" if locked else "GOAL!"
        goal_col   = GRAY if locked else DARK_RED
        goal_r = goal_f.render(goal_label, True, goal_col)
        gx = sx + self.W // 3 + (self.W - self.W // 3) // 2 - goal_r.get_width() // 2
        surf.blit(goal_r, (gx, sy + 8))

        for i in range(3):
            _draw_star(surf,
                       sx + self.W // 3 + 10 + i * 14,
                       sy + self.H - 12, 4,
                       GOLD if not locked else GRAY)

        if not locked:
            glow_alpha = int(60 + 40 * math.sin(self.anim * 2))
            glow = pygame.Surface((self.W + 20, self.H + 20), pygame.SRCALPHA)
            glow.fill((255, 220, 50, glow_alpha))
            surf.blit(glow, (sx - 10, sy - 10),
                      special_flags=pygame.BLEND_RGBA_ADD)

        for sp in self.sparkles:
            if locked:
                break
            spx = sp["x"] - scroll_x
            if -5 < spx < SCREEN_W + 5:
                alpha = int(255 * sp["life"] / sp["max"])
                sc = (*sp["col"][:3], alpha)
                s2 = pygame.Surface((4, 4), pygame.SRCALPHA)
                pygame.draw.circle(s2, sc, (2, 2), 2)
                surf.blit(s2, (int(spx) - 2, int(sp["y"]) - 2))

        label_col = GRAY if locked else GOLD
        label_text = f"TICKET (need {SCORE_WIN})" if locked else "TICKET"
        draw_text(surf, label_text, font_small,
                  sx + self.W // 2, sy - 14,
                  label_col, BLACK, outline=2)

    def get_rect(self, scroll_x):
        bob = int(6 * math.sin(self.anim))
        return pygame.Rect(self.world_x - scroll_x,
                           self.base_y + bob, self.W, self.H)


# ── Country transition flash ───────────────────────────────────────────────
def do_flash(surf, timer, max_frames, text, color=(255,255,255), text_color=YELLOW):
    if timer <= 0:
        return
    alpha = int(255 * timer / max_frames)
    flash_surf = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    flash_surf.fill((*color, alpha))
    surf.blit(flash_surf, (0, 0))
    draw_text(surf, text, font_sub,
              SCREEN_W // 2, SCREEN_H // 2,
              text_color, DARK_RED, outline=3)


# ── Start screen ─────────────────────────────────────────────────────────
def start_screen():
    load_music("starting.mp3")
    t = 0
    show = True
    blink = 0

    overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
    overlay.fill((0, 0, 20, 160))

    coins_bg = [{"x": random.randint(0, SCREEN_W),
                 "y": float(random.randint(0, SCREEN_H)),
                 "spd": random.uniform(0.4, 1.2),
                 "phase": random.uniform(0, math.pi * 2)}
                for _ in range(16)]

    while True:
        clock.tick(FPS)
        t += 1
        blink += 1
        if blink >= 30:
            blink = 0
            show  = not show

        for c in coins_bg:
            c["y"] -= c["spd"]
            if c["y"] < -30:
                c["y"] = SCREEN_H + 10
                c["x"] = random.randint(0, SCREEN_W)

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    load_music("mwd.mp3")
                    return "play"
                elif event.key == pygame.K_ESCAPE:
                    pygame.quit(); sys.exit()

        screen.blit(start_bg, (0, 0))
        screen.blit(overlay, (0, 0))

        for c in coins_bg:
            wb = int(5 * math.sin(c["phase"] + t * 0.05))
            pygame.draw.ellipse(screen, GOLD,
                                (int(c["x"]) + wb, int(c["y"]), 14, 18))
            pygame.draw.ellipse(screen, COIN_YLW,
                                (int(c["x"]) + wb + 2, int(c["y"]) + 3, 10, 12))

        shimmer = (t * 2) % 360
        gs = pygame.Surface((760, 110), pygame.SRCALPHA)
        gs.fill((255, 200, 0, int(40 + 20 * math.sin(math.radians(shimmer)))))
        screen.blit(gs, (SCREEN_W // 2 - 380, 58))

        for off in range(5, 0, -1):
            draw_text(screen, "MARIO  WORLD  DASH",
                      font_title, SCREEN_W // 2 + off, 90 + off,
                      (max(0, 160 - off * 20), max(0, off * 6), 0),
                      BLACK, outline=0)
        draw_text(screen, "MARIO  WORLD  DASH",
                  font_title, SCREEN_W // 2, 90, YELLOW, DARK_RED, outline=4)

        draw_text(screen, "LEVEL  1  -  KOREA  TO  PHILIPPINES",
                  font_sub, SCREEN_W // 2, 162,
                  (200, 240, 255), DARK_BLUE, outline=2)

        for i in range(8):
            ox = SCREEN_W // 2 - 140 + i * 40
            oy = 192 + int(6 * math.sin(math.radians(shimmer + i * 45)))
            pygame.draw.ellipse(screen, GOLD, (ox, oy, 14, 18))

        if show:
            draw_text(screen, ">>  PRESS  ENTER  TO  START  <<",
                      font_sub, SCREEN_W // 2, SCREEN_H - 210,
                      WHITE, (0, 80, 180), outline=3)

        guide = [
            "SPACE / UP  --  Jump",
            "Z           --  Phase Dash (invincible to spikes AND bullets!)",
            "Every 300 score: FASTER + harder!",
            "BG changes: Japan@1000  Thai@2000  China@3000  PH@4000",
            "Reach SCORE 5000 then grab the TICKET in Philippines!",
        ]
        for gi, gl in enumerate(guide):
            draw_text(screen, gl, font_small,
                      SCREEN_W // 2, SCREEN_H - 158 + gi * 24,
                      (180, 220, 255), BLACK, outline=1)

        draw_text(screen, "ESC = Quit", font_small,
                  SCREEN_W // 2, SCREEN_H - 18,
                  (140, 160, 200), BLACK, outline=1)

        pygame.display.flip()


# ── Game Over / Win screen ────────────────────────────────────────────────
def end_screen(won, score, coins_collected, total_coins):
    t = 0
    win_sparkles = []

    if won:
        try:
            pygame.mixer.music.load("fnd.mp3")
            pygame.mixer.music.set_volume(0.6)
            pygame.mixer.music.play(-1)
        except Exception as e:
            print(f"[Music] Could not load 'fnd.mp3': {e}")

    while True:
        clock.tick(FPS)
        t += 1

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key == pygame.K_RETURN:
                    load_music("mwd.mp3")
                    return "restart"
                elif event.key == pygame.K_ESCAPE:
                    load_music("mwd.mp3")
                    return "quit"

        overlay = pygame.Surface((SCREEN_W, SCREEN_H), pygame.SRCALPHA)
        overlay.fill((0, 0, 0, 200))
        screen.blit(overlay, (0, 0))

        if won:
            TW, TH = 180, 110
            tx = SCREEN_W // 2 - TW // 2
            anim = t * 0.055
            bob  = int(8 * math.sin(anim))
            ty   = 55 + bob

            if random.random() < 0.4:
                win_sparkles.append({
                    "x": float(tx + random.randint(0, TW)),
                    "y": float(ty + random.randint(0, TH)),
                    "vy": random.uniform(-1.8, -0.4),
                    "vx": random.uniform(-0.8, 0.8),
                    "life": random.randint(20, 45),
                    "max": 45,
                    "col": random.choice([GOLD, WHITE, COIN_YLW, TEAL]),
                })
            for sp in win_sparkles[:]:
                sp["x"] += sp["vx"]
                sp["y"] += sp["vy"]
                sp["life"] -= 1
                if sp["life"] <= 0:
                    win_sparkles.remove(sp)

            body = pygame.Rect(tx, ty, TW, TH)
            pygame.draw.rect(screen, TICKET_BG, body, border_radius=10)
            pygame.draw.circle(screen, (30, 20, 10), (tx, ty + TH // 2), 16)
            pygame.draw.circle(screen, (30, 20, 10), (tx + TW, ty + TH // 2), 16)
            pygame.draw.rect(screen, TICKET_BDR, body, 3, border_radius=10)

            perf_x = tx + TW // 3
            for dy in range(8, TH - 8, 11):
                pygame.draw.line(screen, TICKET_BDR,
                                 (perf_x, ty + dy), (perf_x, ty + dy + 6), 2)

            admit_f = load_font(20, bold=True)
            admit_r = admit_f.render("ADMIT", True, TICKET_RED)
            screen.blit(admit_r, (tx + 10, ty + 16))
            one_r = admit_f.render("ONE", True, TICKET_RED)
            screen.blit(one_r, (tx + 18, ty + 42))
            _draw_star(screen, tx + TW // 6, ty + TH - 20, 12, GOLD)

            goal_f = load_font(30, bold=True)
            goal_r = goal_f.render("GOAL!", True, DARK_RED)
            gx = perf_x + (TW - TW // 3) // 2 - goal_r.get_width() // 2
            screen.blit(goal_r, (gx, ty + 18))
            for i in range(3):
                _draw_star(screen, perf_x + 24 + i * 30, ty + TH - 20, 9, GOLD)

            glow_alpha = int(55 + 45 * math.sin(anim * 2))
            glow = pygame.Surface((TW + 40, TH + 40), pygame.SRCALPHA)
            glow.fill((255, 215, 0, glow_alpha))
            screen.blit(glow, (tx - 20, ty - 20),
                        special_flags=pygame.BLEND_RGBA_ADD)

            for sp in win_sparkles:
                alpha = int(255 * sp["life"] / sp["max"])
                sc = (*sp["col"][:3], alpha)
                s2 = pygame.Surface((5, 5), pygame.SRCALPHA)
                pygame.draw.circle(s2, sc, (2, 2), 2)
                screen.blit(s2, (int(sp["x"]) - 2, int(sp["y"]) - 2))

            draw_text(screen, "* TICKET *", font_sub,
                      SCREEN_W // 2, ty - 24,
                      GOLD, DARK_RED, outline=3)

            text_top = ty + TH + 30
            draw_text(screen, "LEVEL  CLEAR!", font_title,
                      SCREEN_W // 2, text_top + 44,
                      YELLOW, DARK_RED, outline=4)
            draw_text(screen, "You grabbed the TICKET in Philippines!", font_sub,
                      SCREEN_W // 2, text_top + 100,
                      TICKET_BG, TICKET_BDR, outline=2)
            score_y = text_top + 148
        else:
            draw_text(screen, "GAME  OVER", font_title,
                      SCREEN_W // 2, SCREEN_H // 2 - 110,
                      RED, DARK_RED, outline=4)
            score_y = SCREEN_H // 2 - 30

        draw_text(screen, f"SCORE   {score:06d}", font_sub,
                  SCREEN_W // 2, score_y, WHITE, BLACK, outline=2)
        draw_text(screen, f"COINS  {coins_collected} / {total_coins}", font_sub,
                  SCREEN_W // 2, score_y + 42, COIN_YLW, BLACK, outline=2)

        if (t // 25) % 2 == 0:
            draw_text(screen, "ENTER = Retry   |   ESC = Quit",
                      font_body, SCREEN_W // 2, score_y + 94,
                      WHITE, BLACK, outline=2)

        pygame.display.flip()


# ── Main game loop ────────────────────────────────────────────────────────
def game_loop():
    # Much longer level world
    LEVEL_WIDTH = 40000
    obstacles, coins = generate_level(LEVEL_WIDTH)
    # Ticket placed near the end of the world
    ticket = Ticket(LEVEL_WIDTH - 300)
    total_coins = len(coins)

    player     = Player(120, GROUND_Y - PLAYER_H)
    scroll_x   = 0.0
    score      = 0
    coins_coll = 0
    particles  = []
    bullets    = []

    bg_scroll  = [0.0, 0.0]
    BG_SPEED   = [0.4, 0.7]

    dist_ticker = 0
    FLASH_FRAMES = 22

    # ── BG transition state ───────────────────────────────────────────────
    # Korea(0) → Japan(1000) → Thailand(2000) → China(3000) → Philippines(4000)
    # Ticket only grabbable at score >= 5000
    bg_japan  = False;  flash_japan  = 0
    bg_thai   = False;  flash_thai   = 0
    bg_china  = False;  flash_china  = 0
    bg_ph     = False;  flash_ph     = 0

    prev_tier       = 0
    diff_banner     = DifficultyBanner()
    bullet_cooldown = 0

    running = True
    while running:
        clock.tick(FPS)

        current_tier = get_difficulty_tier(score)
        scroll_spd   = get_scroll_speed(score)

        if current_tier > prev_tier:
            diff_banner.trigger(current_tier)
            prev_tier = current_tier

        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                pygame.quit(); sys.exit()
            elif event.type == pygame.KEYDOWN:
                if event.key in (pygame.K_SPACE, pygame.K_UP):
                    player.jump()
                elif event.key == pygame.K_z:
                    player.phase_dash()
                elif event.key == pygame.K_ESCAPE:
                    return "quit"

        max_scroll = LEVEL_WIDTH - 200
        scroll_x = min(scroll_x + scroll_spd, max_scroll)

        for i in range(2):
            bg_scroll[i] = (bg_scroll[i] + BG_SPEED[i] + current_tier * 0.15) % SCREEN_W

        player.x = 120
        player.update(obstacles, scroll_x)
        for obs in obstacles:
            obs.update()

        # Coin collection
        for c in coins:
            c.update()
            if not c.collected:
                cr = pygame.Rect(c.world_x - scroll_x, c.world_y, Coin.W, Coin.H)
                if player.hitbox.colliderect(cr):
                    c.collected = True
                    coins_coll  += 1
                    score       += COIN_VAL
                    for _ in range(12):
                        particles.append(
                            Particle(c.world_x - scroll_x + Coin.W // 2,
                                     c.world_y, GOLD))

        # Ticket — only grabbable when score >= SCORE_WIN (5000)
        ticket_locked = score < SCORE_WIN
        ticket.update()
        if not ticket_locked and player.hitbox.colliderect(ticket.get_rect(scroll_x)):
            for _ in range(40):
                particles.append(
                    Particle(player.x + PLAYER_W // 2,
                             player.y + PLAYER_H // 2,
                             random.choice([GOLD, TEAL, WHITE, COIN_YLW])))
            return end_screen(True, score, coins_coll, total_coins)

        # Spike collision
        if not player.is_phasing:
            for obs in obstacles:
                if obs.kind == "spike":
                    if player.hitbox.colliderect(obs.get_rect(scroll_x)):
                        for _ in range(20):
                            particles.append(
                                Particle(player.x + PLAYER_W // 2,
                                         player.y + PLAYER_H // 2, RED))
                        return end_screen(False, score, coins_coll, total_coins)

        # Bullet spawning
        if bullet_cooldown > 0:
            bullet_cooldown -= 1
        spawn_chance = get_bullet_spawn_chance(score)
        if spawn_chance > 0 and bullet_cooldown == 0:
            if random.random() < spawn_chance:
                bullets.append(Bullet(get_bullet_speed(score), score))
                bullet_cooldown = random.randint(60, 120)

        # Bullet update & collision
        for b in bullets[:]:
            b.update()
            if not b.alive:
                bullets.remove(b)
                continue
            if not player.is_phasing and player.hitbox.colliderect(b.rect):
                for _ in range(22):
                    particles.append(
                        Particle(player.x + PLAYER_W // 2,
                                 player.y + PLAYER_H // 2,
                                 random.choice([ORANGE, RED, YELLOW])))
                return end_screen(False, score, coins_coll, total_coins)

        # Fall off screen
        if player.y > SCREEN_H + 50:
            return end_screen(False, score, coins_coll, total_coins)

        # Score from distance
        dist_ticker += 1
        if dist_ticker >= 6:
            dist_ticker = 0
            score += 1

        # Particles
        for p in particles[:]:
            p.update()
            if p.life <= 0:
                particles.remove(p)

        diff_banner.update()

        # BG transition triggers
        if not bg_japan and score >= SCORE_JAPAN:
            bg_japan = True; flash_japan = FLASH_FRAMES
        if flash_japan > 0: flash_japan -= 1

        if not bg_thai and score >= SCORE_THAI:
            bg_thai = True; flash_thai = FLASH_FRAMES
        if flash_thai > 0: flash_thai -= 1

        if not bg_china and score >= SCORE_CHINA:
            bg_china = True; flash_china = FLASH_FRAMES
        if flash_china > 0: flash_china -= 1

        if not bg_ph and score >= SCORE_PH:
            bg_ph = True; flash_ph = FLASH_FRAMES
        if flash_ph > 0: flash_ph -= 1

        # Pick active background
        if bg_ph:
            active_bg = ph_bg
        elif bg_china:
            active_bg = china_bg
        elif bg_thai:
            active_bg = thai_bg
        elif bg_japan:
            active_bg = japan_bg
        else:
            active_bg = korea_bg

        # Draw background (parallax)
        for i in range(2):
            sx_off = -int(bg_scroll[i])
            screen.blit(active_bg, (sx_off, 0))
            screen.blit(active_bg, (sx_off + SCREEN_W, 0))

        # Ground
        pygame.draw.rect(screen, (80, 50, 30),
                         (0, GROUND_Y, SCREEN_W, SCREEN_H - GROUND_Y))
        pygame.draw.rect(screen, (110, 80, 45),
                         (0, GROUND_Y, SCREEN_W, 8))

        for obs in obstacles:
            obs.draw(screen, scroll_x)
        for c in coins:
            c.draw(screen, scroll_x)

        ticket.draw(screen, scroll_x, locked=ticket_locked)

        for b in bullets:
            b.draw(screen)
        player.draw(screen)
        for p in particles:
            p.draw(screen)

        # Flash banners
        if flash_japan > 0 and not bg_thai:
            do_flash(screen, flash_japan, FLASH_FRAMES,
                     "ENTERING  JAPAN!", (255,255,255), YELLOW)
        if flash_thai > 0 and not bg_china:
            do_flash(screen, flash_thai, FLASH_FRAMES,
                     "ENTERING  THAILAND!", (255,255,200), YELLOW)
        if flash_china > 0 and not bg_ph:
            do_flash(screen, flash_china, FLASH_FRAMES,
                     "ENTERING  CHINA!", (255,220,220), RED)
        if flash_ph > 0:
            do_flash(screen, flash_ph, FLASH_FRAMES,
                     "ENTERING  PHILIPPINES!", (220,230,255), (0, 100, 255))

        # Spike warnings
        for obs in obstacles:
            if obs.kind == "spike":
                sx = obs.world_x - scroll_x
                if 0 < sx < SCREEN_W + 180:
                    if sx > SCREEN_W - 5:
                        arrow_pts = [
                            (SCREEN_W - 18, GROUND_Y - 60),
                            (SCREEN_W - 2,  GROUND_Y - 44),
                            (SCREEN_W - 18, GROUND_Y - 28),
                        ]
                        pygame.draw.polygon(screen, RED, arrow_pts)
                        draw_text(screen, "!", font_small,
                                  SCREEN_W - 24, GROUND_Y - 80,
                                  YELLOW, BLACK, outline=1)

        draw_hud(screen, score, coins_coll, total_coins,
                 player.phase_cd, scroll_x, LEVEL_WIDTH,
                 current_tier, ticket_locked)

        diff_banner.draw(screen)
        pygame.display.flip()


# ── Entry point ───────────────────────────────────────────────────────────
def main():
    while True:
        result = start_screen()
        if result == "play":
            result = game_loop()
        if result == "quit":
            break
    pygame.quit()
    sys.exit()


if __name__ == "__main__":
    main()