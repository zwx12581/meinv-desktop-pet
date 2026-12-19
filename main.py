import tkinter as tk, random, os, sys, math, time, json
from tkinter import filedialog
from PIL import Image, ImageTk

def res(p):
    base = getattr(sys, '_MEIPASS', os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base, p)
def cfg_path():
    d = os.path.join(os.path.expanduser('~'), '.meinv-pet'); os.makedirs(d, exist_ok=True)
    return os.path.join(d, 'config.json')

PHRASES = ["想我了吗？","陪你一会儿~","点我干嘛呀","今天也要开心哦","我从屏幕边探头啦","拖我去哪都行","双击我会跳一下","右键可以换角色哦","别戳啦，痒~","看着你呢"]
NEAR = ["你靠近啦~","要抱抱吗？","别跑，我追你","嘿嘿，被发现了"]
H = 430

# --- mesh warp (same as tools/make_anim.py) for custom images ---
def warp(im, phase, action):
    pad = 46
    W, Hh = im.width + pad * 2, im.height + 30
    canvas = Image.new('RGBA', (W, Hh), (0, 0, 0, 0))
    canvas.alpha_composite(im, (pad, 15))
    cols, rows = 6, 16
    cw, ch = W / cols, Hh / rows
    p = phase * 2 * math.pi
    mesh = []
    for r in range(rows):
        for c in range(cols):
            x0, y0 = c * cw, r * ch
            quad = []
            for (gx, gy) in [(x0, y0), (x0, y0 + ch), (x0 + cw, y0 + ch), (x0 + cw, y0)]:
                fx, fy = gx / W, gy / Hh
                cx = abs(fx - 0.5) * 2
                dx = dy = 0.0
                if action == 'idle':
                    breath = math.sin(p)
                    chest = math.exp(-((fy - 0.27) / 0.10) ** 2)
                    dx += (fx - 0.5) * W * 0.020 * breath * chest
                    dy -= 3.5 * breath * math.exp(-((fy - 0.20) / 0.12) ** 2)
                    dx += math.sin(p * 0.5) * 10 * (1 - fy) ** 1.5
                    edge = max(0.0, cx - 0.45) / 0.55
                    dx += math.sin(p * 2 + fy * 7) * 7 * edge * (0.3 + fy)
                    dy += math.sin(p * 2 + fx * 9) * 2.5 * edge * fy
                elif action == 'walk':
                    s = math.sin(p)
                    dx += s * 13 * (0.55 - fy)
                    leg = max(0.0, fy - 0.52) / 0.48
                    dx += s * 30 * leg ** 1.4
                    dy -= abs(math.cos(p)) * 6 * leg
                    arm = math.exp(-((fy - 0.36) / 0.16) ** 2) * max(0.0, cx - 0.4)
                    dx -= s * 18 * arm
                    dy += math.sin(p * 2) * 3 * (1 - fy)
                elif action == 'act':
                    s = math.sin(p)
                    dx += s * 12 * (1 - fy) ** 1.3
                    arm = math.exp(-((fy - 0.30) / 0.20) ** 2) * max(0.0, cx - 0.35)
                    dy -= (0.5 + 0.5 * s) * 16 * arm
                    dx += s * 10 * arm
                    skirt = max(0.0, fy - 0.55) / 0.45
                    dx += (fx - 0.5) * W * 0.05 * (0.5 + 0.5 * math.sin(p * 2)) * skirt
                quad.append((gx + dx, gy + dy))
            mesh.append(((int(x0), int(y0), int(x0 + cw), int(y0 + ch)), tuple(v for pt in quad for v in pt)))
    return canvas.transform((W, Hh), Image.MESH, mesh, Image.BICUBIC)

class Pet:
    def __init__(self):
        self.root = tk.Tk(); self.root.overrideredirect(True)
        self.root.attributes('-topmost', True)
        try: self.root.attributes('-transparentcolor', '#010203')
        except Exception: pass
        self.root.configure(bg='#010203')
        self.sw = self.root.winfo_screenwidth(); self.sh = self.root.winfo_screenheight()
        # animated characters from assets/anim/<id>/meta.json
        self.chars = []
        adir = res('assets/anim')
        order = ['v1','v2','v3','pink','office','beach','standard']
        if os.path.isdir(adir):
            for cid in order + sorted(os.listdir(adir)):
                mp = os.path.join(adir, cid, 'meta.json')
                if os.path.exists(mp) and cid not in [c[0] for c in self.chars]:
                    meta = json.load(open(mp, encoding='utf-8'))
                    self.chars.append((cid, meta['name'], os.path.join(adir, cid), meta))
        self.cfg = {}
        try: self.cfg = json.load(open(cfg_path(), encoding='utf-8'))
        except Exception: pass
        self.canvas = tk.Canvas(self.root, width=320, height=H + 46, bg='#010203', highlightthickness=0)
        self.canvas.pack()
        self.img_id = None; self.bubble = None; self.btext = None
        self.frames = {}; self.flip_cache = {}
        self.action = 'idle'; self.frame_i = 0; self.frame_dir = 1; self.act_until = 0
        self.facing = -1; self.lean_x = 0
        idx = self.cfg.get('char_idx', 0)
        if self.cfg.get('custom') and os.path.exists(self.cfg['custom']):
            self.load_custom(self.cfg['custom'])
        else:
            self.load_char(max(0, min(idx, len(self.chars) - 1)))
        self.x = self.sw - self.w - 30; self.y = self.sh - H - 90
        self.mode = 'peek'; self.t0 = time.time(); self.dir = -1; self.drag = None; self.moved = False
        self.near_cool = 0; self.follow = False; self.peek_phase = 0
        self.place()
        self.canvas.bind('<Button-1>', self.down); self.canvas.bind('<B1-Motion>', self.move)
        self.canvas.bind('<ButtonRelease-1>', self.up); self.canvas.bind('<Double-Button-1>', self.jump)
        self.canvas.bind('<Button-3>', self.menu)
        self.root.after(30, self.tick)
        self.root.after(110, self.anim_tick)
    def save_cfg(self):
        try: json.dump(self.cfg, open(cfg_path(), 'w', encoding='utf-8'))
        except Exception: pass
    def _set_frames(self, pil_frames):
        self.frames = {}
        self.flip_cache = {}
        self.w = 0
        for action, imgs in pil_frames.items():
            scaled = []
            for im in imgs:
                w = int(im.width * H / im.height)
                scaled.append(im.resize((w, H), Image.LANCZOS))
                self.w = max(self.w, w)
            self.frames[action] = scaled
        self.canvas.configure(width=self.w)
        self.frame_i = 0; self.frame_dir = 1
        self.show_frame()
    def load_char(self, idx):
        self.char_idx = idx
        cid, name, cdir, meta = self.chars[idx]
        pil = {}
        for action in ('idle', 'walk', 'act'):
            pil[action] = [Image.open(os.path.join(cdir, f)).convert('RGBA') for f in meta[action]]
        self.cfg['char_idx'] = idx; self.cfg.pop('custom', None); self.save_cfg()
        self._set_frames(pil)
    def load_custom(self, path):
        im = Image.open(path).convert('RGBA')
        if im.getbbox(): im = im.crop(im.getbbox())
        im = im.resize((int(im.width * 530 / im.height), 530), Image.LANCZOS)
        pil = {a: [warp(im, i / n, a) for i in range(n)]
               for a, n in [('idle', 24), ('walk', 16), ('act', 16)]}
        self.char_idx = -1
        self._set_frames(pil)
    def show_frame(self):
        frames = self.frames.get(self.action) or self.frames['idle']
        i = max(0, min(self.frame_i, len(frames) - 1))
        key = (self.action, i, self.facing)
        photo = self.flip_cache.get(key)
        if photo is None:
            im = frames[i]
            if self.facing > 0:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            photo = ImageTk.PhotoImage(im)
            self.flip_cache[key] = photo
        if self.img_id is None:
            self.img_id = self.canvas.create_image(self.w // 2, 46, anchor='n', image=photo)
        else:
            self.canvas.itemconfig(self.img_id, image=photo)
            self.canvas.coords(self.img_id, self.w // 2 + self.lean_x, 46)
        self._photo = photo
    def anim_tick(self):
        # choose action by mode; act is one-shot greeting
        if time.time() < self.act_until:
            want = 'act'
        elif self.mode == 'walk' and not self.drag:
            want = 'walk'
        else:
            want = 'idle'
        if want != self.action:
            self.action = want; self.frame_i = 0; self.frame_dir = 1
        frames = self.frames.get(self.action) or self.frames['idle']
        self.frame_i += self.frame_dir
        if self.frame_i >= len(frames) - 1:
            self.frame_i = len(frames) - 1; self.frame_dir = -1
        elif self.frame_i <= 0:
            self.frame_i = 0; self.frame_dir = 1
        self.show_frame()
        self.root.after(80 if self.action == 'act' else 110, self.anim_tick)
    def place(self): self.root.geometry(f"+{int(self.x)}+{int(self.y)}")
    def say(self, text=None):
        text = text or random.choice(PHRASES)
        if self.bubble:
            try: self.canvas.delete(self.bubble); self.canvas.delete(self.btext)
            except Exception: pass
        bw = max(120, min(self.w, 14 * len(text) + 30)); cx = self.w // 2
        self.bubble = self.canvas.create_oval(cx - bw // 2, 2, cx + bw // 2, 42, fill='white', outline='#ff9ec6', width=2)
        self.btext = self.canvas.create_text(cx, 22, text=text, font=('Microsoft YaHei', 10), fill='#333')
        self.canvas.tag_raise(self.bubble); self.canvas.tag_raise(self.btext)
        self.root.after(2600, self.clear_bubble)
    def clear_bubble(self):
        try: self.canvas.delete(self.bubble); self.canvas.delete(self.btext)
        except Exception: pass
        self.bubble = self.btext = None
    def greet(self):
        self.act_until = time.time() + 2.2
    def down(self, e): self.drag = (e.x_root - self.x, e.y_root - self.y); self.moved = False
    def move(self, e):
        if self.drag:
            nx, ny = e.x_root - self.drag[0], e.y_root - self.drag[1]
            if abs(nx - self.x) + abs(ny - self.y) > 4: self.moved = True
            self.x += (nx - self.x) * 0.65; self.y += (ny - self.y) * 0.65
            self.mode = 'idle'; self.place()
    def up(self, e):
        if not self.moved:
            self.say(); self.greet(); self.bounce()
        else:
            self.say("放这里呀？")
        self.drag = None
    def jump(self, e): self.bounce(26); self.greet(); self.say("嘿！")
    def bounce(self, amp=14):
        y0 = self.y
        for i in range(13):
            self.root.after(i * 28, lambda i=i: setattr(self, 'y', y0 - abs(math.sin(i / 12 * math.pi)) * amp) or self.place())
    def pick_custom(self):
        p = filedialog.askopenfilename(title='选择图片（透明PNG效果最好）', filetypes=[('图片', '*.png *.jpg *.jpeg *.webp *.bmp')])
        if p:
            self.cfg['custom'] = p; self.save_cfg()
            self.load_custom(p); self.say("新造型好看吗？"); self.greet()
    def menu(self, e):
        m = tk.Menu(self.root, tearoff=0)
        sub = tk.Menu(m, tearoff=0)
        for i, (cid, name, _, _) in enumerate(self.chars):
            sub.add_command(label=('✓ ' if i == self.char_idx else '') + name,
                            command=lambda i=i: (self.load_char(i), self.say("换好啦~"), self.greet()))
        m.add_cascade(label='换角色/换图片', menu=sub)
        m.add_command(label='自选图片…', command=self.pick_custom)
        m.add_separator()
        m.add_command(label='探头', command=lambda: (setattr(self, 'mode', 'peek'), setattr(self, 't0', time.time()), setattr(self, 'peek_phase', 0)))
        m.add_command(label='走动', command=lambda: setattr(self, 'mode', 'walk'))
        m.add_command(label='挥手', command=lambda: (self.greet(), self.say("嗨~看我看我")))
        m.add_command(label='跟随鼠标' if not self.follow else '停止跟随', command=lambda: setattr(self, 'follow', not self.follow))
        m.add_command(label='停下', command=lambda: setattr(self, 'mode', 'idle'))
        m.add_separator(); m.add_command(label='退出', command=self.root.destroy)
        m.tk_popup(e.x_root, e.y_root)
    def tick(self):
        t = time.time() - self.t0
        mx, my = self.root.winfo_pointerxy()
        cx, cy = self.x + self.w / 2, self.y + H / 2
        dx, dy = mx - cx, my - cy; dist = math.hypot(dx, dy)
        # gaze/head follow: face + lean toward mouse
        if not self.drag and self.mode != 'walk':
            self.facing = 1 if dx > 30 else (-1 if dx < -30 else self.facing)
            self.lean_x = max(-10, min(10, dx / 35))
        if dist < 220 and not self.drag and time.time() > self.near_cool and self.mode == 'idle':
            self.near_cool = time.time() + 6
            if random.random() < 0.35:
                self.x += -80 if dx > 0 else 80; self.say("抓不到我~")
            else:
                self.x += dx * 0.25; self.say(random.choice(NEAR)); self.greet()
            self.x = max(0, min(self.sw - self.w, self.x)); self.place()
        if self.follow and not self.drag:
            tx, ty = mx - self.w / 2, my - H + 40
            self.facing = 1 if tx > self.x else -1
            self.x += (tx - self.x) * 0.06; self.y += (ty - self.y) * 0.06; self.place()
        elif self.mode == 'peek' and not self.drag:
            # slide in from right edge, peek, then walk out
            if self.peek_phase == 0:
                self.x = self.sw - 60; self.peek_phase = 1; self.t0 = time.time()
            target = self.sw - self.w - 30
            self.facing = -1
            self.x += (target - self.x) * 0.07
            self.y = self.sh - H - 90
            if t > 2.4:
                self.mode = 'walk'; self.say("我来陪你啦~"); self.greet()
            self.place()
        elif self.mode == 'walk' and not self.drag:
            self.x += self.dir * 1.7
            self.y = self.sh - H - 90
            self.facing = self.dir
            if self.x < 10: self.dir = 1
            if self.x > self.sw - self.w - 10: self.dir = -1
            self.place()
            if random.random() < 0.0012:
                self.mode = 'idle'
                self.root.after(random.randint(4000, 8000), lambda: setattr(self, 'mode', 'walk'))
        self.root.after(30, self.tick)

if __name__ == '__main__':
    Pet().root.mainloop()
