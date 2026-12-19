import tkinter as tk, random, os, sys, math, time
from PIL import Image, ImageTk

def res(p):
    base=getattr(sys,'_MEIPASS',os.path.dirname(os.path.abspath(__file__)))
    return os.path.join(base,p)

PHRASES=["想我了吗？","陪你一会儿~","点我干嘛呀","今天也要开心哦","我从屏幕边探头啦","拖我去哪都行","双击我会跳一下","右键可以让我休息"]
H=430
class Pet:
    def __init__(self):
        self.root=tk.Tk(); self.root.overrideredirect(True)
        self.root.attributes('-topmost',True)
        try: self.root.attributes('-transparentcolor','#010203')
        except: pass
        self.root.configure(bg='#010203')
        self.sw=self.root.winfo_screenwidth(); self.sh=self.root.winfo_screenheight()
        imgs=[]
        for n in ['assets/girl.png','assets/girl_flip.png']:
            im=Image.open(res(n)); w=int(im.width*H/im.height)
            imgs.append(ImageTk.PhotoImage(im.resize((w,H))))
        self.imgs=imgs; self.w=imgs[0].width()
        self.canvas=tk.Canvas(self.root,width=self.w,height=H+46,bg='#010203',highlightthickness=0)
        self.canvas.pack()
        self.img_id=self.canvas.create_image(self.w//2,46,anchor='n',image=imgs[0])
        self.bubble=None; self.btext=None
        self.x=self.sw-self.w-30; self.y=self.sh-H-90
        self.mode='peek'; self.t0=time.time(); self.dir=-1; self.drag=None; self.moved=False
        self.place()
        self.canvas.bind('<Button-1>',self.down); self.canvas.bind('<B1-Motion>',self.move)
        self.canvas.bind('<ButtonRelease-1>',self.up); self.canvas.bind('<Double-Button-1>',self.jump)
        self.canvas.bind('<Button-3>',self.menu)
        self.root.after(30,self.tick)
    def place(self): self.root.geometry(f"+{int(self.x)}+{int(self.y)}")
    def say(self,text=None):
        text=text or random.choice(PHRASES)
        if self.bubble: self.canvas.delete(self.bubble); self.canvas.delete(self.btext)
        self.bubble=self.canvas.create_oval(4,2,self.w-4,42,fill='white',outline='#ff9ec6',width=2)
        self.btext=self.canvas.create_text(self.w//2,22,text=text,font=('Microsoft YaHei',10),fill='#333')
        self.root.after(2600,lambda:(self.canvas.delete(self.bubble),self.canvas.delete(self.btext)))
    def down(self,e): self.drag=(e.x_root-self.x,e.y_root-self.y); self.moved=False
    def move(self,e):
        if self.drag:
            nx,ny=e.x_root-self.drag[0],e.y_root-self.drag[1]
            if abs(nx-self.x)+abs(ny-self.y)>4: self.moved=True
            self.x,self.y=nx,ny; self.mode='idle'; self.place()
    def up(self,e):
        if not self.moved: self.say(); self.bounce()
        self.drag=None
    def jump(self,e): self.bounce(26); self.say("嘿！")
    def bounce(self,amp=14):
        y0=self.y
        for i in range(13):
            self.root.after(i*28,lambda i=i: setattr(self,'y',y0-abs(math.sin(i/12*math.pi))*amp) or self.place())
    def menu(self,e):
        m=tk.Menu(self.root,tearoff=0)
        m.add_command(label='探头',command=lambda:setattr(self,'mode','peek') or setattr(self,'t0',time.time()))
        m.add_command(label='走动',command=lambda:setattr(self,'mode','walk'))
        m.add_command(label='停下',command=lambda:setattr(self,'mode','idle'))
        m.add_separator(); m.add_command(label='退出',command=self.root.destroy)
        m.tk_popup(e.x_root,e.y_root)
    def tick(self):
        t=time.time()-self.t0
        if self.mode=='peek':
            # slide in from right edge, pause, then walk
            target=self.sw-self.w-30
            self.x+=(target-self.x)*0.08
            if t>2.2: self.mode='walk'; self.say("我来陪你啦~")
            self.place()
        elif self.mode=='walk':
            self.x+=self.dir*1.6
            self.y=self.sh-H-90+math.sin(time.time()*6)*3
            if self.x<10: self.dir=1
            if self.x>self.sw-self.w-10: self.dir=-1
            self.canvas.itemconfig(self.img_id,image=self.imgs[0 if self.dir<0 else 1])
            self.place()
            if random.random()<0.0015: self.mode='idle'; self.root.after(random.randint(3000,7000),lambda:setattr(self,'mode','walk'))
        self.root.after(30,self.tick)

if __name__=='__main__':
    Pet().root.mainloop()
