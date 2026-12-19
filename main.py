import tkinter as tk, random, os, sys, math, time, json
from tkinter import filedialog
from PIL import Image, ImageTk

def res(p):
    base=getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base,p)
def cfg_path():
    d=os.path.join(os.path.expanduser('~'),'.meinv-pet'); os.makedirs(d,exist_ok=True)
    return os.path.join(d,'config.json')

PHRASES=["想我了吗？","陪你一会儿~","点我干嘛呀","今天也要开心哦","我从屏幕边探头啦","拖我去哪都行","双击我会跳一下","右键可以换角色哦","别戳啦，痒~","看着你呢"]
NEAR=["你靠近啦~","要抱抱吗？","别跑，我追你","嘿嘿，被发现了"]
H=430
class Pet:
    def __init__(self):
        self.root=tk.Tk(); self.root.overrideredirect(True)
        self.root.attributes('-topmost',True)
        try: self.root.attributes('-transparentcolor','#010203')
        except Exception: pass
        self.root.configure(bg='#010203')
        self.sw=self.root.winfo_screenwidth(); self.sh=self.root.winfo_screenheight()
        # characters: built-in template cutouts + original
        self.chars=[]
        cdir=res('assets/characters')
        if os.path.isdir(cdir):
            for f in sorted(os.listdir(cdir)):
                if f.lower().endswith('.png'): self.chars.append((os.path.splitext(f)[0],os.path.join(cdir,f)))
        self.chars.insert(0,('粉裙精灵',res('assets/girl.png')))
        self.cfg={}
        try: self.cfg=json.load(open(cfg_path(),encoding='utf-8'))
        except Exception: pass
        self.char_idx=self.cfg.get('char_idx',0)
        if self.cfg.get('custom') and os.path.exists(self.cfg['custom']):
            self.chars.append(('我的图片',self.cfg['custom'])); self.char_idx=len(self.chars)-1
        self.char_idx=max(0,min(self.char_idx,len(self.chars)-1))
        self.canvas=tk.Canvas(self.root,width=300,height=H+46,bg='#010203',highlightthickness=0)
        self.canvas.pack()
        self.img_id=None; self.bubble=None; self.btext=None
        self.load_char(self.char_idx)
        self.x=self.sw-self.w-30; self.y=self.sh-H-90
        self.mode='peek'; self.t0=time.time(); self.dir=-1; self.drag=None; self.moved=False
        self.lean=0.0; self.near_cool=0; self.follow=False
        self.place()
        self.canvas.bind('<Button-1>',self.down); self.canvas.bind('<B1-Motion>',self.move)
        self.canvas.bind('<ButtonRelease-1>',self.up); self.canvas.bind('<Double-Button-1>',self.jump)
        self.canvas.bind('<Button-3>',self.menu)
        self.root.after(30,self.tick)
    def save_cfg(self):
        try: json.dump(self.cfg,open(cfg_path(),'w',encoding='utf-8'))
        except Exception: pass
    def load_char(self,idx):
        self.char_idx=idx; name,path=self.chars[idx]
        im=Image.open(path).convert('RGBA')
        w=int(im.width*H/im.height)
        if w>420: w=420
        base=im.resize((w,H))
        self.base=base; self.w=w
        self.imgs=[ImageTk.PhotoImage(base),ImageTk.PhotoImage(base.transpose(Image.FLIP_LEFT_RIGHT))]
        self.canvas.configure(width=w)
        if self.img_id: self.canvas.delete(self.img_id)
        self.img_id=self.canvas.create_image(w//2,46,anchor='n',image=self.imgs[0])
        self.cfg['char_idx']=idx; self.save_cfg()
    def place(self): self.root.geometry(f"+{int(self.x)}+{int(self.y)}")
    def say(self,text=None):
        text=text or random.choice(PHRASES)
        if self.bubble:
            try: self.canvas.delete(self.bubble); self.canvas.delete(self.btext)
            except Exception: pass
        bw=max(120,min(self.w,14*len(text)+30)); cx=self.w//2
        self.bubble=self.canvas.create_oval(cx-bw//2,2,cx+bw//2,42,fill='white',outline='#ff9ec6',width=2)
        self.btext=self.canvas.create_text(cx,22,text=text,font=('Microsoft YaHei',10),fill='#333')
        self.canvas.tag_raise(self.bubble); self.canvas.tag_raise(self.btext)
        self.root.after(2600,self.clear_bubble)
    def clear_bubble(self):
        try: self.canvas.delete(self.bubble); self.canvas.delete(self.btext)
        except Exception: pass
        self.bubble=self.btext=None
    def down(self,e): self.drag=(e.x_root-self.x,e.y_root-self.y); self.moved=False
    def move(self,e):
        if self.drag:
            nx,ny=e.x_root-self.drag[0],e.y_root-self.drag[1]
            if abs(nx-self.x)+abs(ny-self.y)>4: self.moved=True
            # drag follow with slight lag/lean
            self.lean=max(-1,min(1,(nx-self.x)/40))
            self.x+=(nx-self.x)*0.65; self.y+=(ny-self.y)*0.65
            self.mode='idle'; self.place()
    def up(self,e):
        if not self.moved: self.say(); self.bounce()
        else: self.say("放这里呀？")
        self.drag=None; self.lean=0
    def jump(self,e): self.bounce(26); self.say("嘿！")
    def bounce(self,amp=14):
        y0=self.y
        for i in range(13):
            self.root.after(i*28,lambda i=i: setattr(self,'y',y0-abs(math.sin(i/12*math.pi))*amp) or self.place())
    def pick_custom(self):
        p=filedialog.askopenfilename(title='选择图片（透明PNG效果最好）',filetypes=[('图片','*.png *.jpg *.jpeg *.webp *.bmp')])
        if p:
            self.cfg['custom']=p
            # replace or append custom entry
            self.chars=[c for c in self.chars if c[0]!='我的图片']+[('我的图片',p)]
            self.load_char(len(self.chars)-1); self.say("新造型好看吗？")
    def menu(self,e):
        m=tk.Menu(self.root,tearoff=0)
        sub=tk.Menu(m,tearoff=0)
        for i,(name,_) in enumerate(self.chars):
            sub.add_command(label=('✓ ' if i==self.char_idx else '')+name,command=lambda i=i:(self.load_char(i),self.say("换好啦~")))
        m.add_cascade(label='换角色/换图片',menu=sub)
        m.add_command(label='自选图片…',command=self.pick_custom)
        m.add_separator()
        m.add_command(label='探头',command=lambda:(setattr(self,'mode','peek'),setattr(self,'t0',time.time())))
        m.add_command(label='走动',command=lambda:setattr(self,'mode','walk'))
        m.add_command(label='跟随鼠标' if not self.follow else '停止跟随',command=lambda:setattr(self,'follow',not self.follow))
        m.add_command(label='停下',command=lambda:setattr(self,'mode','idle'))
        m.add_separator(); m.add_command(label='退出',command=self.root.destroy)
        m.tk_popup(e.x_root,e.y_root)
    def tick(self):
        t=time.time()-self.t0
        mx,my=self.root.winfo_pointerxy()
        cx,cy=self.x+self.w/2,self.y+H/2
        dx,dy=mx-cx,my-cy; dist=math.hypot(dx,dy)
        # face/lean toward mouse: flip + slight offset
        if not self.drag and self.mode!='walk':
            self.canvas.itemconfig(self.img_id,image=self.imgs[0 if dx<0 else 1])
            self.canvas.coords(self.img_id,self.w//2+max(-8,min(8,dx/40)),46+max(-4,min(6,dy/80)))
        # mouse near: approach playfully (or dodge occasionally)
        if dist<220 and not self.drag and time.time()>self.near_cool and self.mode=='idle':
            self.near_cool=time.time()+6
            if random.random()<0.35:
                self.x+= -80 if dx>0 else 80; self.say("抓不到我~")
            else:
                self.x+=dx*0.25; self.say(random.choice(NEAR))
            self.x=max(0,min(self.sw-self.w,self.x)); self.place()
        if self.follow and not self.drag:
            tx,ty=mx-self.w/2,my-H+40
            self.x+=(tx-self.x)*0.06; self.y+=(ty-self.y)*0.06; self.place()
        elif self.mode=='peek':
            target=self.sw-self.w-30
            self.x+=(target-self.x)*0.08
            if t>2.2: self.mode='walk'; self.say("我来陪你啦~")
            self.place()
        elif self.mode=='walk' and not self.drag:
            self.x+=self.dir*1.6
            self.y=self.sh-H-90+math.sin(time.time()*6)*3
            if self.x<10: self.dir=1
            if self.x>self.sw-self.w-10: self.dir=-1
            self.canvas.itemconfig(self.img_id,image=self.imgs[0 if self.dir<0 else 1])
            self.place()
            if random.random()<0.0015:
                self.mode='idle'; self.root.after(random.randint(3000,7000),lambda:setattr(self,'mode','walk'))
        self.root.after(30,self.tick)

if __name__=='__main__':
    Pet().root.mainloop()
