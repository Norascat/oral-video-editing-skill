# -*- coding: utf-8 -*-
from pathlib import Path
import json, re, subprocess, math, shutil
from font_config import font_candidates, pick_existing_font
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageFile
ImageFile.LOAD_TRUNCATED_IMAGES = True
if not hasattr(Image, 'ANTIALIAS'):
    Image.ANTIALIAS = Image.Resampling.LANCZOS
from moviepy.editor import VideoFileClip, ImageClip, CompositeVideoClip, concatenate_videoclips
import imageio_ffmpeg

ROOT = Path(__file__).resolve().parents[1]
PROJECT = ROOT.parent
INPUT = PROJECT / '01_inputs' / 'source_video.mp4'
ASSET_DIR = ROOT / '02_assets' / 'real_broll'
OUT = ROOT / '02_outputs'
TMP = ROOT / '02_outputs' / '_tmp_auto_broll_v9'
OUT.mkdir(parents=True, exist_ok=True)
TMP.mkdir(parents=True, exist_ok=True)
W, H = 720, 960
FFMPEG = imageio_ffmpeg.get_ffmpeg_exe()
FONT_CUSTOM_DIR = ROOT / '02_assets' / 'fonts' / 'custom'
FONT_SUBTITLE = pick_existing_font(font_candidates(FONT_CUSTOM_DIR, 'subtitle'))
FONT_LABEL = pick_existing_font(font_candidates(FONT_CUSTOM_DIR, 'label'))
FONT_CJK = '/System/Library/Fonts/Hiragino Sans GB.ttc'
FONT_ARIAL = '/System/Library/Fonts/Supplemental/Arial Rounded Bold.ttf'
FONT_FALLBACK = '/System/Library/Fonts/Supplemental/Arial Unicode.ttf'


def subtitle_font_size():
    return 38


def subtitle_y_position(height):
    return int(height * (3 / 4))


def font(size, bold=True, preferred=None):
    paths = []
    if preferred:
        paths.append(str(preferred))
    paths.extend([FONT_CJK, FONT_ARIAL, FONT_FALLBACK, '/System/Library/Fonts/PingFang.ttc', '/System/Library/Fonts/STHeiti Medium.ttc'])
    for path in paths:
        try:
            return ImageFont.truetype(path, size=size, index=1 if bold and path.endswith('.ttc') else 0)
        except Exception:
            pass
    return ImageFont.load_default()

F_TITLE = font(58, preferred=FONT_LABEL)
F_BIG = font(54, preferred=FONT_LABEL)
F_MED = font(38, preferred=FONT_LABEL)
F_SUB = font(subtitle_font_size(), preferred=FONT_SUBTITLE)
F_SMALL = font(24, preferred=FONT_SUBTITLE)
WHITE=(255,255,255); BLACK=(0,0,0); YELLOW=(255,218,70); ORANGE=(255,162,48); GREEN=(70,210,120)


def run(cmd, **kw):
    return subprocess.run(cmd, check=True, text=True, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, **kw)


def parse_silences(video):
    r = run([FFMPEG,'-hide_banner','-i',str(video),'-af','silencedetect=noise=-35dB:d=0.35','-f','null','-'], timeout=60)
    silences=[]; start=None
    for line in r.stdout.splitlines():
        m=re.search(r'silence_start: ([0-9.]+)', line)
        if m: start=float(m.group(1))
        m=re.search(r'silence_end: ([0-9.]+) \| silence_duration: ([0-9.]+)', line)
        if m and start is not None:
            end=float(m.group(1)); dur=float(m.group(2))
            if dur>=0.35:
                silences.append((start,end))
            start=None
    return silences


def speaking_segments(duration, silences, pad=0.08, min_seg=0.28):
    keep=[]; cur=0.0
    for s,e in silences:
        cut_s=max(cur, s+pad)
        if cut_s-cur>=min_seg:
            keep.append((cur, cut_s))
        cur=max(cur, e-pad)
    if duration-cur>=min_seg:
        keep.append((cur,duration))
    # merge tiny gaps after padding
    merged=[]
    for seg in keep:
        if merged and seg[0]-merged[-1][1] < 0.08:
            merged[-1]=(merged[-1][0],seg[1])
        else:
            merged.append(seg)
    return merged


def make_base_cut():
    raw=VideoFileClip(str(INPUT))
    sil=parse_silences(INPUT)
    keep=speaking_segments(raw.duration, sil)
    clips=[]
    for s,e in keep:
        clips.append(raw.subclip(s,e))
    cut=concatenate_videoclips(clips, method='compose')
    raw_timeline=[]; t=0
    for s,e in keep:
        raw_timeline.append({'raw_start':round(s,3),'raw_end':round(e,3),'cut_start':round(t,3),'cut_end':round(t+e-s,3)})
        t += e-s
    (ROOT/'01_analysis'/'auto_broll_v2_cut_map.json').write_text(json.dumps({'silences':sil,'segments':raw_timeline,'duration':cut.duration}, ensure_ascii=False, indent=2), encoding='utf-8')
    return cut, raw_timeline


def draw_text(draw, xy, text, fnt, fill=WHITE, sw=3):
    draw.text(xy, text, font=fnt, fill=fill, stroke_width=sw, stroke_fill=BLACK)


def text_size(draw, text, fnt, sw=0):
    b=draw.textbbox((0,0),text,font=fnt,stroke_width=sw)
    return b[2]-b[0], b[3]-b[1]


def wrap_text(draw, text, fnt, maxw):
    lines=[]; cur=''
    for ch in text:
        test=cur+ch
        if text_size(draw,test,fnt,2)[0] <= maxw or not cur:
            cur=test
        else:
            lines.append(cur); cur=ch
    if cur: lines.append(cur)
    return lines


def subtitle_display_text(text):
    protected = re.sub(r'(?<=\d)\.(?=\d)', '§DECIMAL§', text)
    cleaned = re.sub(r'[\s，。！？、；：,.!?;:"“”‘’《》（）()【】\[\]{}…—_·]+', '', protected)
    return cleaned.replace('§DECIMAL§', '.')


def subtitle_asset(text, path):
    im=Image.new('RGBA',(W,128),(0,0,0,0)); d=ImageDraw.Draw(im)
    lines=wrap_text(d,subtitle_display_text(text),F_SUB,W-96)[:2]
    total_h=len(lines)*38
    y=(128-total_h)//2
    for line in lines:
        tw,th=text_size(d,line,F_SUB,2)
        draw_text(d,((W-tw)//2,y),line,F_SUB,WHITE,3)
        y+=38
    im.save(path)
    return path

def label_asset(lines, path, accent=()):
    im=Image.new('RGBA',(W,220),(0,0,0,0)); d=ImageDraw.Draw(im)
    widths=[text_size(d,line,F_BIG,4)[0] for line in lines]
    box_w=min(W-80, max(widths)+56)
    box_h=64*len(lines)+24
    d.rounded_rectangle(((W-box_w)//2,0,(W+box_w)//2,box_h), radius=20, fill=(0,0,0,150))
    y=14
    for i,line in enumerate(lines):
        f=YELLOW if i in accent else WHITE
        tw,th=text_size(d,line,F_BIG,4)
        x=(W-tw)//2
        draw_text(d,(x,y),line,F_BIG,f,4)
        y += 62
    im.save(path); return path

def hook_asset(path):
    # use a real b-roll image background if possible
    bg_path = sorted(ASSET_DIR.glob('*.jpg'))[0]
    im=Image.open(bg_path).convert('RGB')
    im = fit_crop(im, W,H).filter(ImageFilter.GaussianBlur(1.0)).convert('RGBA')
    d=ImageDraw.Draw(im)
    d.rectangle((0,0,W,H), fill=(0,0,0,90))
    d.text((46,70),'LIVING ROOM',font=F_SMALL,fill=(230,230,230))
    d.line((46,108,172,108),fill=ORANGE,width=7)
    draw_text(d,(46,158),'沙发选好了',F_TITLE,WHITE,5)
    draw_text(d,(46,235),'茶几怎么配？',F_TITLE,YELLOW,5)
    d.rounded_rectangle((56,348,512,432),radius=24,fill=(255,255,255,235))
    d.text((86,365),'3个公式不出错',font=F_BIG,fill=(25,25,25))
    d.rounded_rectangle((48,742,672,862),radius=26,fill=(0,0,0,150))
    draw_text(d,(78,775),'照着公式搭，客厅更高级',F_SUB,WHITE,2)
    im.convert('RGB').save(path,quality=94); return path


def fit_crop(im, w, h):
    iw,ih=im.size
    scale=max(w/iw,h/ih)
    nw,nh=int(iw*scale),int(ih*scale)
    im=im.resize((nw,nh),Image.Resampling.LANCZOS)
    left=(nw-w)//2; top=(nh-h)//2
    return im.crop((left,top,left+w,top+h))


def broll_card(image_path, path, title, subtitle=None, badge=None):
    im=Image.open(image_path).convert('RGB')
    im=fit_crop(im,W,H).convert('RGBA')
    overlay=Image.new('RGBA',(W,H),(0,0,0,0)); od=ImageDraw.Draw(overlay)
    od.rectangle((0,0,W,150),fill=(0,0,0,75)); od.rectangle((0,H-210,W,H),fill=(0,0,0,95))
    im=Image.alpha_composite(im,overlay)
    d=ImageDraw.Draw(im)
    d.rounded_rectangle((36,38,180,82), radius=15, fill=(0,0,0,150))
    d.text((55,48),'客厅搭配',font=F_SMALL,fill=WHITE)
    d.line((38,104,158,104),fill=ORANGE,width=6)
    if badge:
        d.rounded_rectangle((W-270,42,W-40,90), radius=16, fill=(255,255,255,225))
        d.text((W-250,53),badge,font=F_SMALL,fill=(30,30,30))
    x=46; y=128
    for i,line in enumerate(title):
        draw_text(d,(x,y),line,F_BIG,YELLOW if i==0 else WHITE,5); y+=58
    if subtitle:
        d.rounded_rectangle((42,746,678,870),radius=24,fill=(0,0,0,145))
        draw_text(d,(70,770),subtitle,F_SUB,WHITE,2)
    im.convert('RGB').save(path,quality=94)
    return path


def pure_broll_image(image_path, path):
    im=Image.open(image_path).convert('RGB')
    im=fit_crop(im,W,H)
    im.save(path,quality=94)
    return path

def ken_burns_clip(image_path, start, end, index):
    p = pure_broll_image(image_path, TMP / 'assets' / f'ai_broll_{index:02d}.jpg')
    duration = max(0.05, end - start)
    return (ImageClip(str(p))
        .set_start(start)
        .set_duration(duration)
        .resize(lambda t: 1.0 + 0.045 * (t / duration))
        .set_position(('center', 'center'))
        .on_color(size=(W, H), color=(0, 0, 0), pos=('center', 'center'), col_opacity=0))

def portrait_base(clip):
    # Fill 720x960 directly; no blurred side background. Source is narrower, so crop vertically after width scale.
    base=clip.resize(width=W)
    if base.h > H:
        base=base.crop(y_center=base.h/2, height=H)
    elif base.h < H:
        base=base.resize(height=H).crop(x_center=base.w/2, width=W)
    return base.set_audio(clip.audio).set_duration(clip.duration)

def make_video():
    cut,_=make_base_cut()
    dur=cut.duration
    base=portrait_base(cut)
    assets=TMP/'assets'; assets.mkdir(exist_ok=True)
    
    preferred_names = [
        '01_Coffee_tables_in_front_of_a_comfy_sofa_Unsplash_jpg.jpg',
        '10_Coffee_table_corner_in_a_London_apartment_Unsplash_jpg.jpg',
        '07_Furnished_living_room_Unsplash_jpg.jpg',
        '12_Living_room_Unsplash_jpg.jpg',
        '03_Leather_sofa_in_a_caf_Unsplash_jpg.jpg',
        '02_Take_a_seat_Unsplash_jpg.jpg',
        '13_EA_June_RelaxedModernLaunch_round_table.jpg',
    ]
    imgs=[Path('/Users/nora_guo/Documents/CodexCat/03_Task/02_Business/01_cover_video_pipeline/03_video_module/02_assets/ai_broll_v8')/name for name in ['01_large_sofa_small_round_table.png','02_irregular_sofa_round_table.png','03_dark_sofa_light_table.png']]
    layers=[base]
    # B-roll now comes from AI-generated editorial images to keep style unified.
    ai_dir = Path('/Users/nora_guo/Documents/CodexCat/03_Task/02_Business/01_cover_video_pipeline/03_video_module/02_assets/ai_broll_v8')
    ai_imgs = [
        ai_dir / '01_large_sofa_small_round_table.png',
        ai_dir / '02_irregular_sofa_round_table.png',
        ai_dir / '03_dark_sofa_light_table.png',
    ]
    schedule = [
        (3.91, 8.40, ai_imgs[0]),
        (13.14, 18.75, ai_imgs[1]),
        (20.36, 26.09, ai_imgs[2]),
            ]
    for idx, (start, end, image_path) in enumerate(schedule):
        if start >= dur:
            continue
        end = min(end, dur)
        layers.append(ken_burns_clip(image_path, start, end, idx))

    # ASR timestamps from whisper.cpp; text corrected to the intended script.
    subtitles=[
        (0.00,1.20,'沙发选好了'),
        (1.20,3.24,'茶几怎么配？3个公式'),
        (3.24,3.92,'不出错。'),
        (3.92,4.84,'公式一'),
        (4.84,6.64,'大沙发配小茶几。'),
        (6.64,8.40,'沙发2.5米以上'),
        (8.40,9.56,'茶几直径'),
        (9.56,10.76,'不超过80cm。'),
        (10.76,11.64,'茶几太大'),
        (11.64,13.12,'整个客厅堵得慌。'),
        (13.12,13.84,'公式二'),
        (13.84,16.24,'异形沙发配圆形茶几。'),
        (16.24,17.52,'打破方正感'),
        (17.52,18.72,'空间更灵动'),
        (18.72,20.40,'不会到处都是直角。'),
        (20.40,21.28,'公式三'),
        (21.28,23.20,'深色沙发配浅色'),
        (23.20,24.16,'色茶几。'),
        (24.16,26.00,'明暗对比，层次分明'),
        (26.00,27.36,'不会一坨暗色'),
        (27.36,28.08,'压在那里。'),
        (28.08,29.60,'沙发茶几的搭配'),
        (29.60,31.04,'是客厅的灵魂。'),
        (31.04,32.16,'私信“搭配”'),
        (32.16,34.24,'我发你一份沙发茶几'),
        (34.24,35.55,'搭配对照表。'),
    ]
    labels=[
        (3.92,6.64,['公式一','大沙发配小茶几'],(0,)),
        (13.12,16.24,['公式二','异形沙发配圆茶几'],(0,)),
        (20.40,24.16,['公式三','深色配浅色'],(0,)),
        (31.04,34.24,['私信“搭配”','领取对照表'],(0,)),
    ]
    for i,(s,e,text) in enumerate(subtitles):
        if s>=dur: continue
        p=subtitle_asset(text, assets/f'sub_{i:02d}.png')
        layers.append(ImageClip(str(p)).set_start(s).set_duration(min(e,dur)-s).set_position(('center', subtitle_y_position(H))))
    for i,(s,e,lines,accent) in enumerate(labels):
        if s>=dur: continue
        p=label_asset(lines,assets/f'label_{i:02d}.png',accent)
        layers.append(ImageClip(str(p)).set_start(s).set_duration(min(e,dur)-s).set_position(('center',112)))
    final=CompositeVideoClip(layers,size=(W,H)).set_duration(dur).set_audio(base.audio)
    silent=OUT/'sofa_table_auto_broll_v9_pre_audio.mp4'
    final.write_videofile(str(silent),fps=30,codec='libx264',audio_codec='aac',preset='medium',bitrate='5200k',threads=4)
    processed=OUT/'sofa_table_auto_broll_v9_final.mp4'
    # audio cleanup: highpass, fft denoise, compression, loudness normalization; keep video stream untouched.
    af='highpass=f=90,afftdn=nf=-28,compand=attacks=0.02:decays=0.18:points=-80/-80|-45/-35|-24/-16|-8/-5|0/-1,loudnorm=I=-16:TP=-1.5:LRA=9'
    run([FFMPEG,'-y','-hide_banner','-i',str(silent),'-c:v','copy','-af',af,'-c:a','aac','-b:a','160k',str(processed)], timeout=120)
    print(processed)

if __name__=='__main__':
    make_video()
