import json,sys,subprocess,re
from pathlib import Path
root=Path(__file__).resolve().parents[2]
sys.path.insert(0,str(root/'Content'/'Python'))
import isl_demo_video as V
if len(sys.argv)!=2 or sys.argv[1] not in ('review','delivery'):
    raise SystemExit('Pass review or delivery')
final=sys.argv[1]=='delivery'
take='Video7Delivery' if final else 'Video7Review'
D=root/'Saved'/'Temp'
R=root/'Saved'/'MovieRenders'
png=R/(take+'_signs')
P=json.load(open(D/'NewVideo7Rendered_signs.json'))
def stamp(t):
    v=max(0,round(t*100))
    return '%d:%02d:%02d.%02d'%(v//360000,v//6000%60,v//100%60,v%100)
V._t=stamp
def captions(path):
    base=path.with_suffix('.base.ass')
    assert not path.exists() and not base.exists()
    V.write_ass(P,str(base))
    lines=[l.replace('Segoe UI,22','Segoe UI,25').replace('00B8B8B8','00E2E2E2').replace('00808080','00A0A0A0') for l in base.read_text(encoding='utf8').splitlines() if not l.startswith('Dialogue:') or ',English,' in l or (',Label,' in l and 'AVATAR' not in l)]
    def ev(layer,a,z,style,x,y,txt):
        lines.append('Dialogue: %d,%s,%s,%s,,0,0,0,,{\\pos(%d,%d)}%s'%(layer,stamp(a),stamp(z),style,x,y,txt))
    signs=P['signs']
    groups=[]
    for s in signs:
        if groups and s['kind']=='letter' and groups[-1][-1]['kind']=='letter' and s['block']==groups[-1][-1]['block'] and s['word']==groups[-1][-1]['word'] and len(groups[-1])<len(s['word']):
            groups[-1].append(s)
        else:groups.append([s])
    # Keep each word on screen after the hands move on. Reserve separate spaces for consecutive bubbles.
    lanes={}
    runs=[]
    for j,g in enumerate(groups):
        if g[0]['kind']!='letter':continue
        if not runs or g[0]['t0']-.1>groups[runs[-1][-1]][-1]['t1']+1.04:runs.append([])
        runs[-1].append(j)
    for run in runs:
        rows=[[]]
        for j in run:
            half=max(48,round(len(groups[j][0]['word'])*6.8+25))
            if sum(2*h+9 for _,h in rows[-1])+2*half>414:rows.append([])
            rows[-1].append((j,half))
        assert len(rows)<=2,rows
        for r,row in enumerate(rows):
            x=1060-(sum(2*h for _,h in row)+9*(len(row)-1))//2
            for j,h in row:
                lanes[j]=(x+h,113-61*r,h)
                x+=2*h+9
    for i,g in enumerate(groups):
        s=g[0]; w=s['word']; bi=s['block']
        if not i or groups[i-1][0]['block']!=bi:pos=0
        a=max(s['t0']-.1,(groups[i-1][-1]['t1']+s['t0'])/2) if i else s['t0']-.1
        z=(g[-1]['t1']+groups[i+1][0]['t0'])/2 if i+1<len(groups) else g[-1]['t1']+.2
        words=P['blocks'][bi]['gloss'].split()
        size=min(34,int(1350/max(1,len(' '.join(words)))))
        n=len(w.split())
        assert ' '.join(words[pos:pos+n]).lower().strip('.,!?')==w,(w,words,pos)
        hl=words[:pos]+[r'{\c&H3CB4FF&}'+' '.join(words[pos:pos+n])+r'{\c&HFFFFFF&}']+words[pos+n:]
        pos+=n
        ev(1,a,z,'Gloss',420,621,r'{\fs%d}'%size+' '.join(hl))
        if s['kind']=='letter':
            text='-'.join(k['key'].upper() for k in g)
            bx,by,width=lanes[i]
            until=g[-1]['t1']+1.04
            ev(2,a,until,'Gloss',bx,by,r'{\an8\p1\bord0\fad(45,240)\c&HFFFFFF&}m 18 0 l %d 0 b %d 0 %d 8 %d 18 l %d 29 b %d 40 %d 47 %d 47 l %d 47 %d 57 %d 47 18 47 b 7 47 0 40 0 29 l 0 18 b 0 8 7 0 18 0'%(2*width-18,2*width-7,2*width,2*width,2*width,2*width,2*width-7,2*width-18,width+10,width,width-10))
            ev(3,a,until,'Gloss',bx,by+23,r'{\fad(45,240)\fs28\c&H1D1815&}'+w.upper())
        else:text=s['key'].upper()
        ev(1,a,min(z,g[-1]['t1']+.18),'Sign',1060,696,r'{\fs%d}'%min(40,round(610/len(text)))+text)
    path.write_text('\n'.join(lines)+'\n',encoding='utf8')
def encode(out,ass,count,source,zoom):
    assert not out.exists()
    zw,zh=int(1280*zoom)//2*2,int(720*zoom)//2*2
    graph=("color=c=0x15181d:s=1280x720:r=30[bg];"
           "[0:v]scale=840:472,fps=30,tpad=start_mode=clone:start_duration=1.2:stop_mode=clone:stop_duration=1[les];"
           "[0:a]adelay=1200:all=1,apad[aud];"
           "[1:v]scale=%d:%d,crop=440:720:%d:%d,fps=30[av];"
           "[bg][les]overlay=0:0:shortest=1[a];[a][av]overlay=840:0:shortest=1[b];"
           "[b]subtitles='%s'[v]")%(zw,zh,(zw-440)//2,zh-720,ass.name)
    subprocess.run([V.FFMPEG,'-v','error','-n','-i',P['video'],*source,'-filter_complex',graph,'-map','[v]','-map','[aud]','-c:v','libx264','-preset','fast','-crf','16','-pix_fmt','yuv420p','-r','30','-c:a','aac','-b:a','192k','-t',str(count/30),str(out)],cwd=D,check=True)
if __name__=='__main__':
    ass=D/(take+'_'+sys.argv[1]+'.ass')
    captions(ass)
    nums=sorted(int(f.stem.split('_')[-1]) for f in png.glob(take+'_signs_*.png'))
    assert nums==list(range(len(nums))) and len(nums)==9548,len(nums)
    encode(R/('NEW_VIDEO_7_RENDERED.mp4' if final else 'NEW_VIDEO_7_RENDERED_PRONOUNS_PREVIEW.mp4'),ass,len(nums)-8,['-framerate','30','-start_number','8','-i',str(png/(take+'_signs_%04d.png'))],1.15)
