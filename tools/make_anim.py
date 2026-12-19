#!/usr/bin/env python3
"""Generate lively multi-frame animation assets from user's template videos/images.
Video chars: real frames (blink/breath/hair/arm motion) -> rembg cutout.
Image chars: mesh-warp frames (breathing chest, sway, hair/skirt flutter,
walk leg-shear + arm swing, wave lean + skirt flare).
Output: assets/anim/<id>/{idle,walk,act}_NN.webp + meta.json ; height 560.
"""
import os, json, math, subprocess, shutil, sys
from PIL import Image

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'assets', 'anim')
VID = os.path.expanduser('~/workspace/image-template/video-templates')
CHARS_DIR = os.path.join(ROOT, 'assets', 'characters')
H = 560

# ---------- mesh warp for image characters ----------
def warp(im, phase, action):
    """phase 0..1 loop. Returns warped RGBA on padded canvas."""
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
                fx, fy = gx / W, gy / Hh          # 0..1
                cx = abs(fx - 0.5) * 2             # 0 center, 1 edge
                dx = dy = 0.0
                if action == 'idle':
                    breath = math.sin(p)
                    # breathing: chest expands, shoulders rise
                    chest = math.exp(-((fy - 0.27) / 0.10) ** 2)
                    dx += (fx - 0.5) * W * 0.020 * breath * chest
                    dy -= 3.5 * breath * math.exp(-((fy - 0.20) / 0.12) ** 2)
                    # gentle sway, head moves most
                    dx += math.sin(p * 0.5) * 10 * (1 - fy) ** 1.5
                    # hair / skirt flutter at edges
                    edge = max(0.0, cx - 0.45) / 0.55
                    dx += math.sin(p * 2 + fy * 7) * 7 * edge * (0.3 + fy)
                    dy += math.sin(p * 2 + fx * 9) * 2.5 * edge * fy
                    # hem bounce
                    dy += math.sin(p) * 2 * max(0.0, fy - 0.8) / 0.2
                elif action == 'walk':
                    s = math.sin(p)
                    dx += s * 13 * (0.55 - fy)                       # torso tilt swing
                    leg = max(0.0, fy - 0.52) / 0.48
                    dx += s * 30 * leg ** 1.4                       # legs swing shear
                    dy -= abs(math.cos(p)) * 6 * leg                # step lift
                    arm = math.exp(-((fy - 0.36) / 0.16) ** 2) * max(0.0, cx - 0.4)
                    dx -= s * 18 * arm                              # arms counter-swing
                    dy += math.sin(p * 2) * 3 * (1 - fy)            # bob
                    dx += math.sin(p * 2 + fy * 8) * 4 * max(0.0, cx - 0.5)  # hair bounce
                elif action == 'act':  # wave / jump greeting
                    s = math.sin(p)
                    dx += s * 12 * (1 - fy) ** 1.3                  # lean side to side
                    arm = math.exp(-((fy - 0.30) / 0.20) ** 2) * max(0.0, cx - 0.35)
                    dy -= (0.5 + 0.5 * s) * 16 * arm                # arm lift wave
                    dx += s * 10 * arm
                    skirt = max(0.0, fy - 0.55) / 0.45
                    dx += (fx - 0.5) * W * 0.05 * (0.5 + 0.5 * math.sin(p * 2)) * skirt  # skirt flare
                    dy -= math.sin(p * 2) * 4 * (1 - fy)
                quad.append((gx + dx, gy + dy))
            mesh.append(((int(x0), int(y0), int(x0 + cw), int(y0 + ch)), tuple(v for pt in quad for v in pt)))
    return canvas.transform((W, Hh), Image.MESH, mesh, Image.BICUBIC)

def save_frames(frames, outdir, action):
    names = []
    for i, fr in enumerate(frames):
        # trim to common height H, keep canvas width as-is
        if fr.height != H:
            fr = fr.resize((max(1, int(fr.width * H / fr.height)), H), Image.LANCZOS)
        name = f'{action}_{i:02d}.webp'
        fr.save(os.path.join(outdir, name), 'WEBP', quality=82, method=4)
        names.append(name)
    return names

def image_char(cid, name, src_png):
    im = Image.open(src_png).convert('RGBA')
    im = im.crop(im.getbbox())
    im = im.resize((int(im.width * 530 / im.height), 530), Image.LANCZOS)
    outdir = os.path.join(OUT, cid); os.makedirs(outdir, exist_ok=True)
    meta = {'name': name}
    for action, n in [('idle', 24), ('walk', 16), ('act', 16)]:
        frames = [warp(im, i / n, action) for i in range(n)]
        meta[action] = save_frames(frames, outdir, action)
    json.dump(meta, open(os.path.join(outdir, 'meta.json'), 'w'), ensure_ascii=False)
    print(cid, name, 'done')

# ---------- video characters: real frames ----------
def video_char(cid, name, video, idle_seg, act_seg):
    from rembg import remove, new_session
    session = new_session('u2net_human_seg')
    outdir = os.path.join(OUT, cid); os.makedirs(outdir, exist_ok=True)
    meta = {'name': name}
    tmp = f'/tmp/petanim_{cid}'; shutil.rmtree(tmp, ignore_errors=True); os.makedirs(tmp)
    for action, (start, dur) in [('idle', idle_seg), ('act', act_seg)]:
        subprocess.run(['ffmpeg', '-v', 'error', '-y', '-ss', str(start), '-t', str(dur),
                        '-i', video, '-vf', 'fps=6,scale=-2:720', f'{tmp}/{action}_%03d.png'], check=True)
        cut = []
        for f in sorted(os.listdir(tmp)):
            if not f.startswith(action):
                continue
            im = Image.open(os.path.join(tmp, f)).convert('RGB')
            out = remove(im, session=session)
            bbox = out.getbbox()
            if bbox:
                cut.append(out.crop(bbox))
        # align: common canvas, bottom-aligned, centered
        cw = max(c.width for c in cut); ch = max(c.height for c in cut)
        frames = []
        for c in cut:
            canvas = Image.new('RGBA', (cw + 20, ch + 10), (0, 0, 0, 0))
            canvas.alpha_composite(c, ((cw - c.width) // 2 + 10, ch - c.height + 5))
            frames.append(canvas)
        meta[action] = save_frames(frames, outdir, action)
        print(cid, action, len(frames), 'frames')
    meta['walk'] = meta['idle']  # walk = dance frames while moving
    json.dump(meta, open(os.path.join(outdir, 'meta.json'), 'w'), ensure_ascii=False)
    print(cid, name, 'done')

if __name__ == '__main__':
    os.makedirs(OUT, exist_ok=True)
    if not os.environ.get('SKIP_VIDEO'):
        video_char('v1', '圣诞舞娘', f'{VID}/template-video-1.mp4', (2.0, 4.0), (6.0, 3.0))
        video_char('v2', '白裙挥手', f'{VID}/template-video-2.mp4', (0.3, 4.2), (0.3, 2.5))
        video_char('v3', '蓝白比基尼舞', f'{VID}/template-video-3.mp4', (1.0, 4.0), (5.0, 3.0))
    image_char('pink', '粉裙模板', os.path.join(CHARS_DIR, '粉裙模板.png'))
    image_char('office', '职业装', os.path.join(CHARS_DIR, '职业装.png'))
    image_char('beach', '海滩比基尼', os.path.join(CHARS_DIR, '海滩比基尼.png'))
    image_char('standard', '标准模板', os.path.join(CHARS_DIR, '标准模板.png'))
    total = sum(os.path.getsize(os.path.join(d, f)) for d, _, fs in os.walk(OUT) for f in fs)
    print(f'TOTAL {total/1e6:.1f} MB')
