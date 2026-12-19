import tkinter as tk, random, os, sys, math, time, json, threading, urllib.request
from tkinter import simpledialog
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
PEEK = ["在干嘛呢？让我看看~","偷偷看你一下","嘿嘿，被我抓到了","你在忙什么呀","就看一眼，就一眼","嘘…别出声","我躲在这里呢","看到你啦！","是不是在想我？"]
CAUGHT = ["哎呀，被发现啦！","啊！你看到我了","嘿嘿，溜了溜了"]
def time_phrase():
    h=time.localtime().tm_hour
    if h<6: return random.choice(["这么晚还不睡呀…","夜里也要陪着你","困了就休息哦"])
    if h<11: return random.choice(["早上好呀~","今天也要元气满满","吃早饭了吗？"])
    if h<14: return random.choice(["中午啦，歇一会儿","记得吃饭哦","午休一下嘛"])
    if h<19: return random.choice(["下午好，在忙什么？","要不要喝口水","我看着你工作呢"])
    return random.choice(["晚上好呀~","今天辛苦啦","陪你放松一会儿"])
H = 640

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
        order = ['anime','v1','v2','v3','pink','office','beach','standard']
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
        if not self.cfg.get('anime_default'):
            idx = 0; self.cfg['anime_default'] = True; self.cfg.pop('custom', None)
        if self.cfg.get('custom') and os.path.exists(self.cfg['custom']):
            self.load_custom(self.cfg['custom'])
        else:
            self.load_char(max(0, min(idx, len(self.chars) - 1)))
        self.x = self.sw + 50; self.y = self.sh - H - 90
        self.mode = 'peekcycle'; self.t0 = time.time(); self.dir = -1; self.drag = None; self.moved = False
        self.near_cool = 0; self.follow = False
        self.tilt = 0; self.tilt_base = 0; self.edge = 'right'
        self.phase = 'hidden'; self.phase_t0 = time.time(); self.phase_dur = 1.2
        self.from_pos = (self.x, self.y); self.to_pos = (self.x, self.y)
        self.peek_pos = self.full_pos = self.hidden_pos = (self.x, self.y)
        self.said_peek = False; self.retreat_at = 0
        self.affection = self.cfg.get('affection', 0); self.clicks = 0; self.last_click = 0
        self.last_mouse = (0,0); self.last_active = time.time(); self.mouse_speed = 0
        self.hearts = []; self.look_seq = 0
        self.place(); self.root.withdraw()
        self.canvas.bind('<Button-1>', self.down); self.canvas.bind('<B1-Motion>', self.move)
        self.canvas.bind('<ButtonRelease-1>', self.up); self.canvas.bind('<Double-Button-1>', self.jump)
        self.canvas.bind('<Button-3>', self.menu)
        self.root.after(30, self.tick)
        self.root.after(110, self.anim_tick)
    def save_cfg(self):
        try: json.dump(self.cfg, open(cfg_path(), 'w', encoding='utf-8'))
        except Exception: pass
    def llm_cfg(self):
        return (self.cfg.get('api_base') or 'http://localhost:11434/v1').rstrip('/'), self.cfg.get('model') or ''
    def llm_say(self, prompt, fallback):
        # async OpenAI-compatible chat; any failure -> local phrase
        if getattr(self,'llm_busy',False): self.say(fallback); return
        self.llm_busy=True; self.say('想一想…')
        base,model=self.llm_cfg()
        def work():
            text=None
            try:
                m=model
                if not m:
                    with urllib.request.urlopen(base+'/models',timeout=4) as r:
                        m=json.load(r)['data'][0]['id']
                body=json.dumps({'model':m,'messages':[
                    {'role':'system','content':'你是桌面精灵美女，活泼调皮，用中文一两句话回复，不超过60字。'},
                    {'role':'user','content':prompt}],'max_tokens':120,'temperature':0.8}).encode()
                req=urllib.request.Request(base+'/chat/completions',data=body,headers={'Content-Type':'application/json','Authorization':'Bearer local'})
                with urllib.request.urlopen(req,timeout=30) as r:
                    text=json.load(r)['choices'][0]['message']['content'].strip()[:120]
            except Exception:
                text=None
            self.llm_busy=False
            self.root.after(0,lambda: self.say(text or fallback))
        threading.Thread(target=work,daemon=True).start()
    def chat(self):
        q=simpledialog.askstring('和她聊天','跟她说什么？',parent=self.root)
        if q: self.llm_say(q,random.choice(PHRASES)); self.greet()
    def llm_settings(self):
        base,model=self.llm_cfg()
        b=simpledialog.askstring('本地大模型','API地址（OpenAI兼容）\nOllama默认 http://localhost:11434/v1\nMuse Glimmer本地服务填它的地址+/v1',initialvalue=base,parent=self.root)
        if b is None: return
        m=simpledialog.askstring('本地大模型','模型名（留空自动取第一个）',initialvalue=model,parent=self.root)
        if m is None: return
        self.cfg['api_base']=b.strip() or 'http://localhost:11434/v1'; self.cfg['model']=m.strip(); self.save_cfg()
        self.say('设置好啦，点我试试~')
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
        bucket = int(round(getattr(self, 'tilt', 0) / 5) * 5)
        key = (self.action, i, self.facing, bucket)
        photo = self.flip_cache.get(key)
        if photo is None:
            if len(self.flip_cache) > 500: self.flip_cache.clear()
            im = frames[i]
            if self.facing > 0:
                im = im.transpose(Image.FLIP_LEFT_RIGHT)
            if bucket:
                im = im.rotate(-bucket, resample=Image.BICUBIC, expand=True)
                if im.height > H:
                    im = im.resize((int(im.width * H / im.height), H), Image.LANCZOS)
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
        elif getattr(self, 'phase', '') in ('crawl_in', 'crawl_out', 'come_out') and self.mode == 'peekcycle' and not self.drag:
            want = 'walk'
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
        by = H + 2 if getattr(self, 'edge', '') in ('top', 'tl', 'tr') else 2
        self.bubble = self.canvas.create_oval(cx - bw // 2, by, cx + bw // 2, by + 40, fill='white', outline='#ff9ec6', width=2)
        self.btext = self.canvas.create_text(cx, by + 20, text=text, font=('Microsoft YaHei', 10), fill='#333')
        self.canvas.tag_raise(self.bubble); self.canvas.tag_raise(self.btext)
        # typewriter reveal
        full = text
        for i in range(1, len(full)+1):
            self.root.after(i*45, lambda i=i: self.btext and self.canvas.itemconfig(self.btext, text=full[:i]))
        self.root.after(2600 + len(full)*45, self.clear_bubble)
    def clear_bubble(self):
        try: self.canvas.delete(self.bubble); self.canvas.delete(self.btext)
        except Exception: pass
        self.bubble = self.btext = None
    def spawn_hearts(self, n=6):
        for _ in range(n):
            x = self.w//2 + random.randint(-70,70); y = 120 + random.randint(-30,40)
            hid = self.canvas.create_text(x, y, text='♥', font=('Microsoft YaHei', random.randint(14,26)), fill='#ff6fa5')
            self.hearts.append([hid, x, y, random.uniform(-.6,.6), random.uniform(1.2,2.4), time.time()+1.6])
    def greet(self):
        self.act_until = time.time() + 2.2
    def down(self, e):
        self.drag = (e.x_root - self.x, e.y_root - self.y); self.moved = False
    def move(self, e):
        if self.drag:
            nx, ny = e.x_root - self.drag[0], e.y_root - self.drag[1]
            if abs(nx - self.x) + abs(ny - self.y) > 4:
                self.moved = True
                if self.mode == 'peekcycle': self.mode = 'idle'; self.tilt = 0; self.retreat_at = 0
            self.x += (nx - self.x) * 0.65; self.y += (ny - self.y) * 0.65
            self.mode = 'idle'; self.place()
    def up(self, e):
        if not self.moved:
            now = time.time()
            self.clicks = self.clicks+1 if now-self.last_click < 1.6 else 1; self.last_click = now
            self.affection += 1; self.cfg['affection'] = self.affection; self.save_cfg()
            if self.clicks >= 4:
                self.say("好啦好啦，超喜欢你♥"); self.spawn_hearts(10); self.greet(); self.bounce(22); self.clicks = 0
            elif self.mode == 'peekcycle' and getattr(self, 'phase', '') in ('peek_hold', 'crawl_in', 'full_hold') and self.affection < 30:
                self.say(random.choice(CAUGHT)); self.retreat_at = time.time() + 0.9
            elif self.mode == 'peekcycle' and getattr(self, 'phase', '') in ('peek_hold', 'crawl_in'):
                self.say("不躲啦，出来陪你♥"); self.spawn_hearts(); self.set_phase('come_out', 1.0, self.full_pos); self.greet()
            else:
                self.llm_say('用户点了一下你，跟他打个招呼',random.choice([time_phrase()]+PHRASES)); self.greet(); self.bounce()
                if random.random() < .5: self.spawn_hearts(4)
        else:
            self.say("放这里呀？")
            self.root.after(5000, self.resume_peek)
        self.drag = None
    def jump(self, e):
        # double-click: come all the way out and wave instead of retreating
        self.retreat_at = 0
        if self.mode == 'peekcycle' and self.phase in ('peek_hold', 'crawl_in'):
            self.set_phase('come_out', 1.1, self.full_pos); self.say("被你逮住啦，那就出来陪你♥"); self.spawn_hearts(8); self.greet()
        else:
            self.bounce(26); self.greet(); self.say("嘿！")
    def resume_peek(self):
        if not self.drag and self.mode == 'idle':
            self.mode = 'peekcycle'; self.phase = 'hidden'; self.phase_t0 = time.time(); self.phase_dur = 0.5
            self.root.withdraw()
    def bounce(self, amp=14):
        y0 = self.y
        for i in range(13):
            self.root.after(i * 28, lambda i=i: setattr(self, 'y', y0 - abs(math.sin(i / 12 * math.pi)) * amp) or self.place())
    def pick_custom(self):
        p = filedialog.askopenfilename(title='选择图片（透明PNG效果最好）', filetypes=[('图片', '*.png *.jpg *.jpeg *.webp *.bmp')])
        if p:
            self.cfg['custom'] = p; self.save_cfg()
            self.load_custom(p); self.say("新造型好看吗？"); self.greet()

    def set_phase(self, name, dur, to_pos=None):
        self.phase = name; self.phase_t0 = time.time(); self.phase_dur = dur
        self.from_pos = (self.x, self.y)
        if to_pos is not None: self.to_pos = to_pos
    def start_peek(self):
        # suddenly crawl out from a random edge or corner, only part visible
        Wd, Ht = self.w, H + 46
        edge = random.choice(['left','right','left','right','top','bottom','tl','tr','bl','br'])
        self.edge = edge; self.said_peek = False
        y = random.randint(0, max(0, self.sh - Ht - 30))
        x = random.randint(0, max(0, self.sw - Wd))
        if edge == 'left':
            self.hidden_pos = (-Wd - 10, y); self.peek_pos = (-Wd * 0.46, y); self.full_pos = (8, y)
            self.tilt_base = -16; self.facing = 1
        elif edge == 'right':
            self.hidden_pos = (self.sw + 10, y); self.peek_pos = (self.sw - Wd * 0.54, y); self.full_pos = (self.sw - Wd - 8, y)
            self.tilt_base = 16; self.facing = -1
        elif edge == 'top':
            self.hidden_pos = (x, -Ht - 10); self.peek_pos = (x, -Ht * 0.50); self.full_pos = (x, 6)
            self.tilt_base = 180; self.facing = 1
        elif edge == 'bottom':
            self.hidden_pos = (x, self.sh + 10); self.peek_pos = (x, self.sh - Ht * 0.60); self.full_pos = (x, self.sh - Ht - 8)
            self.tilt_base = 0; self.facing = random.choice([1, -1])
        elif edge == 'tl':
            self.hidden_pos = (-Wd, -Ht); self.peek_pos = (-Wd * 0.42, -Ht * 0.42); self.full_pos = (8, 8)
            self.tilt_base = -38; self.facing = 1
        elif edge == 'tr':
            self.hidden_pos = (self.sw, -Ht); self.peek_pos = (self.sw - Wd * 0.58, -Ht * 0.42); self.full_pos = (self.sw - Wd - 8, 8)
            self.tilt_base = 38; self.facing = -1
        elif edge == 'bl':
            self.hidden_pos = (-Wd, self.sh); self.peek_pos = (-Wd * 0.42, self.sh - Ht * 0.58); self.full_pos = (8, self.sh - Ht - 8)
            self.tilt_base = -24; self.facing = 1
        else:  # br
            self.hidden_pos = (self.sw, self.sh); self.peek_pos = (self.sw - Wd * 0.58, self.sh - Ht * 0.58); self.full_pos = (self.sw - Wd - 8, self.sh - Ht - 8)
            self.tilt_base = 24; self.facing = -1
        self.x, self.y = self.hidden_pos; self.tilt = self.tilt_base
        self.root.deiconify(); self.root.attributes('-topmost', True); self.place()
        self.set_phase('crawl_in', 1.15, self.peek_pos)
    def peek_tick(self):
        now = time.time(); p = min(1.0, (now - self.phase_t0) / max(0.01, self.phase_dur))
        if self.retreat_at and now >= self.retreat_at and self.phase not in ('crawl_out', 'hidden'):
            self.retreat_at = 0; self.set_phase('crawl_out', 0.75, self.hidden_pos); return
        if self.phase == 'hidden':
            if p >= 1: self.start_peek()
            return
        # crawl phases: ease-out (sudden pop, then slow crawl) + bobbing + sway
        if self.phase in ('crawl_in', 'come_out', 'crawl_out'):
            e = 1 - (1 - p) ** 3 if self.phase != 'crawl_out' else p * p
            fx, fy = self.from_pos; tx, ty = self.to_pos
            bob = math.sin(now * 16) * 4 * (1 - p)
            self.x = fx + (tx - fx) * e; self.y = fy + (ty - fy) * e + bob
            sway = math.sin(now * 9) * 5
            target_tilt = self.tilt_base if self.phase != 'come_out' else self.tilt_base * 0.35
            self.tilt = target_tilt + (sway if abs(self.tilt_base) < 90 else sway * 0.4)
            self.place()
            if self.phase == 'crawl_in' and p > 0.75 and not self.said_peek:
                self.said_peek = True; self.say(random.choice(PEEK+[time_phrase()]))
            if p >= 1:
                if self.phase == 'crawl_in':
                    self.set_phase('peek_hold', random.uniform(3.5, 6.5))
                elif self.phase == 'come_out':
                    self.greet(); self.set_phase('full_hold', random.uniform(2.5, 4.5))
                else:
                    self.root.withdraw(); self.clear_bubble()
                    idle=time.time()-self.last_active; self.set_phase('hidden', random.uniform(3,7) if idle>25 else random.uniform(8,16))
            return
        if self.phase in ('peek_hold', 'full_hold'):
            # look around mischievously: lean + tilt sway, gaze toward mouse
            mx, my = self.root.winfo_pointerxy()
            self.lean_x = max(-12, min(12, (mx - (self.x + self.w / 2)) / 30))
            base = self.tilt_base if self.phase == 'peek_hold' else self.tilt_base * 0.35
            self.tilt = base + math.sin(now * 2.2) * 6 + math.sin(now*0.9)*4; self.lean_x += math.sin(now*1.7)*3
            self.y += math.sin(now * 3.1) * 0.35
            self.place()
            # cursor sneaks close -> she notices and slips away
            if self.phase == 'peek_hold' and math.hypot(mx - (self.x + self.w/2), my - (self.y + H/2)) < 150 and random.random() < 0.02:
                self.say(random.choice(CAUGHT)); self.retreat_at = now + 0.7; return
            if p >= 1:
                if self.phase == 'peek_hold' and random.random() < 0.35:
                    self.say("好啦好啦，我出来陪你~"); self.greet()
                    self.set_phase('come_out', 1.2, self.full_pos)
                else:
                    self.set_phase('crawl_out', 0.85, self.hidden_pos)
            return
    def menu(self, e):
        m = tk.Menu(self.root, tearoff=0)
        sub = tk.Menu(m, tearoff=0)
        for i, (cid, name, _, _) in enumerate(self.chars):
            sub.add_command(label=('✓ ' if i == self.char_idx else '') + name,
                            command=lambda i=i: (self.load_char(i), self.say("换好啦~"), self.greet()))
        m.add_cascade(label='换角色/换图片', menu=sub)
        m.add_command(label='自选图片…', command=self.pick_custom)
        m.add_separator()
        m.add_command(label='立即爬出来偷看', command=lambda: (setattr(self, 'mode', 'peekcycle'), self.start_peek()))
        m.add_command(label='躲起来', command=lambda: (setattr(self, 'mode', 'peekcycle'), self.set_phase('crawl_out', 0.7, self.hidden_pos)))
        m.add_command(label='沿边走动', command=lambda: (setattr(self, 'mode', 'walk'), setattr(self, 'tilt', 0)))
        m.add_command(label='和她聊天…', command=self.chat)
        m.add_command(label='本地大模型设置…', command=self.llm_settings)
        m.add_command(label='挥手', command=lambda: (self.greet(), self.say("嗨~看我看我")))
        m.add_command(label='跟随鼠标' if not self.follow else '停止跟随', command=lambda: setattr(self, 'follow', not self.follow))
        m.add_command(label='停下常驻', command=lambda: (setattr(self, 'mode', 'idle'), setattr(self, 'tilt', 0)))
        m.add_command(label=f'好感度 ♥ {self.affection}', command=lambda: (self.say(time_phrase()), self.spawn_hearts(8)))
        m.add_separator(); m.add_command(label='退出', command=self.root.destroy)
        m.tk_popup(e.x_root, e.y_root)
    def tick(self):
        t = time.time() - self.t0
        mx, my = self.root.winfo_pointerxy()
        moved = math.hypot(mx-self.last_mouse[0], my-self.last_mouse[1])
        self.mouse_speed = self.mouse_speed*0.8 + moved*0.2
        if moved > 3: self.last_active = time.time()
        self.last_mouse = (mx, my)
        for hh in list(self.hearts):
            hh[1] += hh[3]; hh[2] -= hh[4]
            try: self.canvas.coords(hh[0], hh[1], hh[2])
            except Exception: pass
            if time.time() > hh[5]:
                try: self.canvas.delete(hh[0])
                except Exception: pass
                self.hearts.remove(hh)
        cx, cy = self.x + self.w / 2, self.y + H / 2
        dx, dy = mx - cx, my - cy; dist = math.hypot(dx, dy)
        # gaze/head follow: face + lean toward mouse
        if not self.drag and self.mode not in ('walk', 'peekcycle'):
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
        elif self.mode == 'peekcycle' and not self.drag:
            self.peek_tick()
        elif self.mode == 'walk' and not self.drag:
            self.x += self.dir * 1.7
            self.y = self.sh - H - 90
            self.facing = self.dir
            if self.x < 10: self.dir = 1
            if self.x > self.sw - self.w - 10: self.dir = -1
            self.place()
            if random.random() < 0.0012:
                self.mode = 'peekcycle'; self.phase = 'hidden'; self.phase_t0 = time.time(); self.phase_dur = random.uniform(4, 9)
                self.root.withdraw()
        self.root.after(30, self.tick)

if __name__ == '__main__':
    Pet().root.mainloop()
