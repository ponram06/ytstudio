import os,sys,re,math,random,subprocess,threading,queue,time,traceback
from pathlib import Path
def offline(event,args):
 if event in ('socket.connect','socket.getaddrinfo','socket.sendto','socket.bind'): raise PermissionError('Offline mode')
sys.addaudithook(offline)
base=Path(__file__).resolve().parent
os.chdir(base)
out=Path.home()/'Videos'/'Shorts Studio'
out.mkdir(parents=True,exist_ok=True)
demo="Why does the Moon look different every night?\nThe Sun always lights up about half of the Moon.\nAs the Moon circles Earth, we see different amounts of that bright half.\nThat's what creates the phases of the Moon."
cancel=threading.Event()
events=queue.Queue()
def progress(n,msg):
 if cancel.is_set():raise InterruptedError
 events.put((n,msg))
import json
def stage_run(folder,stage,low,high,description,total):
 progress(low,description+'...')
 log=folder/'progress.log'
 with log.open('w',encoding='utf8') as output:
  process=subprocess.Popen([sys.executable,str(base/'engine.py'),stage,str(folder)],stdin=subprocess.DEVNULL,stdout=output,stderr=subprocess.STDOUT,creationflags=0x08000000)
  try:
   while process.poll() is None:
    if cancel.wait(.6):raise InterruptedError
    marks=re.findall('^'+stage+r' (\d+)',log.read_text(errors='replace'),re.M)
    if marks:
     i=int(marks[-1]);progress(low+int((high-low)*i/total),f'{description}   {i+1} of {total}')
  finally:
   if process.poll() is None:process.kill();process.wait()
 if process.returncode:
  raise RuntimeError(description+' failed. Close memory-heavy apps and retry. See '+str(log))
def automatic(title,script,voice,theme,photos,folder,mode,style,hero=0,sets=False):
 if mode==2:return make(title,script,voice,theme,photos,folder)
 folder.mkdir(exist_ok=True,parents=True)
 seed=random.randint(1,2000000)
 (folder/'input.json').write_text(json.dumps(dict(text=script,seed=seed,motion=style==0)),encoding='utf8')
 idea=script
 if mode==0:
  stage_run(folder,'write',1,18,'Writing your story',1)
  script=(folder/'draft.txt').read_text(encoding='utf8').strip()
  script=re.sub(r'(?im)^(?:title|story|scene \d+)\s*:\s*','',script)
  script=script.replace('**','').strip()
  if len(script.split())<12:raise ValueError('Please add a character, setting and goal to the prompt.')
  if script[-1] not in '.!?"' and '.' in script:script=script.rsplit('.',1)[0]+'.'
 sentences=[s.strip() for s in re.split(r'\n+|(?<=[.!?])\s+',script) if s.strip()]
 lines=[]
 for s in sentences:
  words=s.split()
  while words:
   n=min(32 if style==0 else 22,len(words))
   while n>1 and len(' '.join(words[:n]))>180:n-=1
   lines.append(' '.join(words[:n]));words=words[n:]
 if not lines or len(lines)>32:raise ValueError('Use 1 to 32 short scenes per video.')
 (folder/'Story.txt').write_text('\n'.join(lines),encoding='utf8')
 anchor=' '.join((idea if not mode else lines[0]).split()[:10])
 anchor=re.sub(r'(?i)^(please )?(write|tell|create|make) (me )?(a |an )?((short |funny )?story |video )?(about |of )?','',anchor)
 rig=None
 if style==0:
  import motion
  rig=(motion.cast(idea+' '+script,hero),idea)
  if not sets:return make(title,'\n'.join(lines),voice,theme,[],folder,True,rig)
 styletext=['cinematic 3D animation, colorful, detailed film still','cinematic photograph, natural lighting, vivid detail','storybook illustration, watercolor, soft sunlight'][max(0,style-1)]
 shots=['wide establishing shot','close up','dramatic low angle','cinematic medium shot','wide view','detailed portrait']
 prompts=[f'{s}, {anchor}, {shots[j%6]}, {styletext}, centered composition' for j,s in enumerate(lines)]
 if rig:
  env=motion.world(idea)
  prompts=[]
  for line in lines:
   env=motion.world(line,env)
   setting={'Space':'lunar valley, planets, starry night','Town':'quiet town streets, colorful little buildings','Coast':'tropical beach, ocean and distant sailboats','Meadow':'green meadow, distant forest and mountains'}[env]
   details=' '.join(re.findall(r'(?i)\b(?:castle|volcano|waterfall|school|temple|village|snow|desert|city|train|cave|mountains?|river|lake|bridge|market|sunset|sunrise|tower|garden|palace|rain|stars|flowers|rainbow|storm|clouds|houses|trees)\b',line))
   prompts.append(f'{details}, {setting}, empty landscape, cinematic animated film background, colorful panoramic establishing shot')
 (folder/'Scenes.txt').write_text('\n'.join(prompts),encoding='utf8')
 for stage,a,b,msg in [('text',18,25,'Planning pictures'),('draw',25,47,'Drawing scenes'),('finish',47,70,'Finishing pictures')]:
  stage_run(folder,stage,a,b,msg,len(lines))
 photos=sorted(folder.glob('scene-*.png'))
 if len(photos)!=len(lines):raise ValueError('A scene is missing. Check the project folder.')
 for file in folder.glob('scene-*.npy'):file.unlink()
 return make(title,'\n'.join(lines),voice,theme,photos,folder,True,rig)

def make(title,script,voice,theme,photos,folder,illustrated=False,rig=None,speech=None,tamil=False):
 def tick(n,msg):progress(18+int(n*.81) if rig and not photos else 70+int(n*.29) if illustrated else n,msg)
 import numpy as np,onnxruntime as ort,soundfile as sf
 from kokoro_onnx import Kokoro
 from PIL import Image,ImageOps,ImageDraw,ImageFont
 from functools import lru_cache
 tick(2,'Loading the offline voice...')
 opt=ort.SessionOptions();opt.intra_op_num_threads=3;opt.inter_op_num_threads=1
 if tamil:
  from piper_tts import PiperVoice,SynthesisConfig
  piper=PiperVoice.load(base/'tamil'/'ValluvarNeural.onnx')
  k=None
 else:
  session=ort.InferenceSession(str(base/'kokoro-v1.0.int8.onnx'),sess_options=opt,providers=['CPUExecutionProvider'])
  k=Kokoro.from_session(session,str(base/'voices-v1.0.bin'))
 lines=[]
 for line in (script.splitlines() if illustrated else re.split(r'\n+|(?<=[.!?])\s+',script)):
  words=line.split()
  while words:
   n=min(32 if rig else 22,len(words))
   while n>1 and len(' '.join(words[:n]))>180:n-=1
   lines.append(' '.join(words[:n]));words=words[n:]
 folder.mkdir(parents=True,exist_ok=True)
 (folder/'Script.txt').write_text(script,encoding='utf8')
 segments=[];fps=24
 with sf.SoundFile(str(folder/'Voice.wav'),'w',24000,1) as wav:
  for i,line in enumerate(speech if speech is not None else lines):
   tick(5+int(40*i/len(lines)),f'Recording sentence {i+1} of {len(lines)}')
   spoken=(speech[i] if speech is not None and i<len(speech) else line)
   if tamil:
    chunks=list(piper.synthesize(spoken,syn_config=SynthesisConfig(length_scale=1.0)))
    if not chunks:raise ValueError('Tamil voice failed on line '+str(i+1))
    audio=chunks[0].audio_float_array if len(chunks)==1 else np.concatenate([x.audio_float_array for x in chunks])
    rate=chunks[0].sample_rate
    if rate!=24000:audio=np.interp(np.arange(0,len(audio),rate/24000),np.arange(len(audio)),audio).astype('float32')
    data=audio
   else:data,rate=k.create(spoken,voice=voice,speed=1.06,lang='en-us')
   if len(data)<200:raise ValueError('Check the wording of sentence '+str(i+1))
   start=wav.tell()/rate;wav.write(data);wav.write(np.zeros(4800));end=wav.tell()/rate
   words=line.split();count=math.ceil(len(words)/5)
   cuts=[round(j*len(words)/count) for j in range(count+1)]
   weights=[sum(len(w)+3 for w in words[:a]) for a in cuts]
   for j in range(count):
    a,b=[start+(end-start)*w/weights[-1] for w in weights[j:j+2]]
    segments.append((a,b,' '.join(words[cuts[j]:cuts[j+1]]),i,start,end))
 if k:del k,session
 if end>180:raise ValueError('This narration exceeds three minutes. Shorten your script and try again.')
 def stamp(t):
  m=round(t*1000);return f'00:{m//60000:02}:{m//1000%60:02},{m%1000:03}'
 (folder/'Captions.srt').write_text(''.join(f'{i+1}\n{stamp(a)} --> {stamp(b)}\n{s}\n\n' for i,(a,b,s,*_) in enumerate(segments)),encoding='utf8')
 @lru_cache(None)
 def font(size):return ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',size)
 def center(y,s,size,color):
  while size>10 and d.textlength(s,font=font(size))>570:size-=1
  if tamil:
   from local_lang import textmask
   mask=textmask(s.upper(),size)
   if mask.width>570:mask=mask.resize((570,max(1,round(mask.height*570/mask.width))),Image.Resampling.LANCZOS)
   x=340-mask.width//2;y0=y-mask.height//2
   d.text((340,y),s,font=font(size),anchor='mm',fill='#051127',stroke_width=2,stroke_fill='#051127')
   f.paste(color,(x,y0,x+mask.width,y0+mask.height),mask)
  else:d.text((340,y),s,font=font(size),anchor='mm',fill=color,stroke_width=2,stroke_fill='#09152b')
 colors={'Orbit':('#060e29','#324887','#72f5dc'),'Sunset':('#381947','#f78c65','#ffde76'),'Ocean':('#042536','#008fa3','#7fffea')}
 top,mid,accent=colors[theme]
 bg=Image.new('RGB',(720,1280));g=ImageDraw.Draw(bg)
 from PIL import ImageColor
 for y in range(1280):
  u=max(0,1-abs(y-530)/600)
  g.line((0,y,720,y),tuple(int(a+(b-a)*u) for a,b in zip(ImageColor.getrgb(top),ImageColor.getrgb(mid))))
 rand=random.Random(10)
 for _ in range(160):
  x=rand.randrange(720);y=rand.randrange(720);r=rand.choice([1,1,2]);g.ellipse((x-r,y-r,x+r,y+r),'#dbeafe')
 fade=Image.new('L',(1,1280));fade.putdata([int(min(235,max(0,(y-540)*.8,(300-y)*.62))) for y in range(1280)])
 fade=fade.resize(bg.size);shade=Image.new('RGB',bg.size,'#051127')
 stage=None
 if rig:
  from motion import Stage
  stage=Stage(*rig,lines,folder,photos)
  energy=np.abs(sf.read(str(folder/'Voice.wav'),dtype='float32')[0])
  fademask=Image.new('L',(1,900));fademask.putdata([int(min(255,max(0,(y-768)*2.0,(100-y)*1.95))) for y in range(900)])
  fademask=fademask.resize((720,900))
 target=folder/'Short.mp4';temp=folder/'rendering.mp4'
 cmd=[str(base/'ffmpeg.exe'),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','24','-i','-','-i',str(folder/'Voice.wav'),'-af','loudnorm=I=-16:TP=-1.5:LRA=8','-ar','48000','-c:a','aac','-b:a','144k','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=0x08000000)
 idx=0;last=-1
 try:
  for n in range(math.ceil(end*fps)):
   t=n/fps
   if n%6==0:tick(46+int(53*t/end),'Rendering video   '+str(round(t))+' / '+str(math.ceil(end))+' sec')
   while idx+1<len(segments) and t>=segments[idx][1]:idx+=1
   a,b,s,i,start,stop=segments[idx];p=(t-start)/(stop-start)
   if stage:
    sample=energy[n*1000:(n+1)*1000];mouth=min(1,float(sample.mean())*12) if len(sample) else 0
    frame=stage.frame(t,i,p,stop-start,mouth)
    f=Image.new('RGB',(720,1280),top);frame.paste(top,(0,0,720,900),fademask)
    f.paste(frame);d=ImageDraw.Draw(f)
   elif illustrated:
    if last!=i:
     with Image.open(photos[i]) as pic:photo=pic.convert('RGB').resize((810,810),Image.Resampling.LANCZOS)
     last=i
    u=(1-math.cos(math.pi*p))/2
    z=int(25*(u if i%2==0 else 1-u))
    crop=photo.crop((z,z,810-z,810-z)).resize((720,720),Image.Resampling.BILINEAR)
    f=bg.copy();f.paste(crop,(0,68));d=ImageDraw.Draw(f)
    d.rectangle((0,788,720,1280),top)
    d.rectangle((0,788,720,794),accent)
    d.rectangle((0,0,720,68),top)
   elif photos:
    if i!=last:
     with Image.open(photos[i%len(photos)]) as pic:photo=ImageOps.fit(ImageOps.exif_transpose(pic).convert('RGB'),(810,1440))
     last=i
    z=int((p if i%2 else 1-p)*42);f=photo.crop((z,2*z,810-z,1440-2*z)).resize(bg.size,Image.Resampling.BILINEAR)
    f.paste(shade,mask=fade);d=ImageDraw.Draw(f)
   else:
    f=bg.copy();d=ImageDraw.Draw(f)
    if theme=='Orbit':
     x=346+int(23*math.sin(t));y=439+int(20*math.cos(t))
     for r in [195,240,292]:d.ellipse((x-r,y-r,x+r,y+r),outline='#657fae',width=2)
     for j in range(3):
      u=t*(.62-j*.13)+j*2;r=195+45*j+(7 if j==2 else 0);dx=x+r*math.cos(u);dy=y+r*math.sin(u)
      d.ellipse((dx-10,dy-10,dx+10,dy+10),accent)
     for r in range(153,0,-2):
      h=153-r;dx=x-h*.54;dy=y-h*.61
      d.ellipse((dx-r,dy-r,dx+r,dy+r),(50+h,86+h,154+int(h*.6)))
     for dx,dy,r in [(-65,-43,27),(47,66,36),(70,-24,14),(-40,81,12),(-92,22,10)]:
      d.ellipse((x+dx-r,y+dy-r,x+dx+r,y+dy+r),'#879dcb')
    else:
     y=411+30*math.sin(t*.45);d.ellipse((208,y-136,480,y+136),'#ffdf9b')
     for j,c in enumerate(['#385e8a','#234066','#142a4d','#091938'] if theme=='Sunset' else ['#0fb5b2','#088694','#045275','#052741']):
      pts=[(x,502+j*66+(70 if theme=='Sunset' else 33)*math.sin(x*.012+j*3+t*(j+1)*.22)+23*math.sin(x*.019+t)) for x in range(0,725,4)]
      d.polygon(pts+[(720,1280),(0,1280)],c)
   center(34 if illustrated else 133,title.upper(),32 if illustrated else 41,'white')
   if not illustrated:d.rounded_rectangle((284,183,396,189),3,accent)
   words=s.upper().split();rows=[words] if len(words)<3 else [words[:len(words)//2],words[len(words)//2:]]
   yy=(944 if stage else 914 if illustrated else 865)-42*(len(rows)-1)+int(20*max(0,1-(t-a)*7)**2)
   for j,row in enumerate(rows):center(yy+j*89,' '.join(row),76,accent if j==len(rows)-1 else 'white')
   d.rounded_rectangle((79,1060,601,1066),3,'#516277');d.line((79,1063,79+522*t/end,1063),accent,6)
   if n==2:f.save(folder/'Cover.jpg',quality=95)
   proc.stdin.write(f.tobytes())
  proc.stdin.close()
  if proc.wait():raise RuntimeError('Video encoding failed. Check free disk space.')
  temp.rename(target)
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
  if stage:stage.close()
  if temp.exists():temp.unlink()
 return target
if __name__=='__main__' and '--motiontest' in sys.argv:
 print(automatic('Signal from the Moon','A little red robot walked across the moon.\nHe looked for a signal among the stars.\nA light flashed, and he jumped for joy!\nHe waved to the ship that would take him home.','am_michael','Orbit',[],Path(sys.argv[-1]),1,0))
 sys.exit()
if __name__=='__main__' and '--storytest' in sys.argv:
 print(automatic('The Moon Seed','A little red robot walks across the moon, jumps over a crater and waves to a rescue ship.','am_michael','Orbit',[],Path(sys.argv[-1]),0,0))
 sys.exit()
if __name__=='__main__' and '--test' in sys.argv:
 print(make('The changing Moon',demo,'am_michael','Orbit',[],Path(sys.argv[-1])))
 sys.exit()
import tkinter as tk
from tkinter import ttk,filedialog,messagebox
root=tk.Tk();root.title('Shorts Studio   /   Offline');root.geometry('770x'+str(min(775,max(600,root.winfo_screenheight()-110))));root.minsize(680,585)
bg='#0c1526';fg='#f4f7fc';mint='#70f1d5';panel='#192940'
root.configure(bg=bg);root.option_add('*Font','{Segoe UI} 10')
def daily_batch(check):
 import local_lang
 global progress
 original_progress=progress
 picks=random.sample([
  'A clever fox borrows a moonlight lantern to guide a lost turtle home.',
  'A shy monkey enters a Chennai dance contest to win a mango for a friend.',
  'A little robot mistakes a lighthouse for the moon and helps a ship find shore.',
  'A brave street dog returns a dropped lunch bag to a child in a rainy Chennai market.',
  'A curious cat follows a glowing seed through a sleepy village to find its owner.',
  'A tiny elephant helps a lost kite find its way back to the festival.',
  'A quick-witted crow solves a water mystery in a sunny neighborhood.',
  'A rabbit catches the last bus by helping a sleepy conductor.'
 ],2)
 day=out/time.strftime('%Y-%m-%d')
 run=day/('Run '+time.strftime('%H-%M-%S'))
 run.mkdir(parents=True,exist_ok=True)
 first=None
 for index,idea in enumerate(picks,1):
  if cancel.is_set():raise InterruptedError
  block=run/f'Video {index:02d}';en=block/'English';ta=block/'Tamil'
  title='Daily story '+str(index)
  check((index-1)*50+2,'Writing story '+str(index)+' of 2')
  progress=lambda n,msg,offset=(index-1)*50: check(min(99,offset+max(1,int(n*.48))),msg)
  english=automatic(title,idea,'am_michael','Orbit',[],en,0,0,0,False)
  script=(en/'Story.txt').read_text(encoding='utf8').splitlines()
  tamil=local_lang.translate(script,True)
  actor=__import__('motion').cast(idea+' '+' '.join(script),0)
  rig=(actor,idea)
  ta.mkdir(parents=True,exist_ok=True)
  local_lang.translate([title],True)
  make('இன்றைய கதை', '\n'.join(script),'am_michael','Orbit',sorted(en.glob('scene-*.png')),ta,True,rig,tamil,True)
  # Keep upload/review files and remove only regenerable render intermediates.
  for folder in (en,ta):
   for name in ('Voice.wav','input.json','draft.txt','progress.log','Animation.txt'):
    artifact=folder/name
    if artifact.is_file():artifact.unlink()
   for image in folder.glob('scene-*.png'):image.unlink()
  if first is None:first=english
  check(index*50,'Finished story '+str(index)+' of 2')
 progress=original_progress
 (run/'UPLOAD.txt').write_text('Upload the English MP4 and Tamil MP4 from each Video folder to YouTube and Instagram.\nReview the generated story, translation, captions and video before posting.',encoding='utf8')
 return first,run
def row():
 f=tk.Frame(root,bg=bg);f.pack(fill='x',padx=22,pady=3);return f
def label(f,s,size=10,c=fg):
 l=tk.Label(f,text=s,font=('Segoe UI',size,'bold'),fg=c,bg=bg);l.pack(side='left');return l
def button(f,s,fun,main=False):
 b=tk.Button(f,text=s,command=fun,relief='flat',bg=mint if main else panel,fg=bg if main else fg,padx=13,pady=6,cursor='hand2',font=('Segoe UI',10,'bold'));b.pack(side='left',padx=(0,8));return b
def choice(f,values):
 c=ttk.Combobox(f,values=values,state='readonly',width=13);c.current(0);c.pack(side='left',padx=10);return c
f=row();label(f,'Shorts Studio',21);label(f,'     OFFLINE   /   9:16',10,mint)
f=row();label(f,'Create from    ');mode=choice(f,['Story idea','My script','Manual']);mode.configure(width=15)
hint=label(f,'Write and illustrate a story',9,mint)
f=row();label(f,'Title (optional)     ');title=tk.Entry(f,bg=panel,fg=fg,insertbackground=mint,relief='flat',font=('Segoe UI',13));title.pack(side='left',fill='x',expand=True,ipady=5)
f=row();entrylabel=label(f,'Your story idea in English');count=label(f,'',10,mint)
box=tk.Text(root,height=6,wrap='word',bg=panel,fg=fg,insertbackground=mint,relief='flat',padx=14,pady=10,font=('Nirmala UI',12),undo=True)
box.pack(fill='both',expand=True,padx=24)
def update(*_):
 n=len(box.get('1.0','end').split());count.config(text=f'      {n} words' if mode.current()==0 else f'      {n} words   /   ~{round(n*.41)} sec')
box.bind('<KeyRelease>',update);box.bind('<<Paste>>',lambda e:root.after(100,update))
def fill(example):
 title.delete(0,'end');box.delete('1.0','end')
 if example and style.current()==4 and mode.current()!=2:
  import skit
  title.insert(0,'The Free Ride')
  if mode.current()==0:box.insert('1.0','A passenger asks a Chennai auto driver to carry her bag for free. She takes the bus and leaves him with the bag.')
  else:box.insert('1.0','\n'.join(('A: ' if j%2==0 else 'B: ')+x for j,x in enumerate(skit.sample_ta if lang.current()!=0 else skit.sample_en)))
 elif example and mode.current()==0:
  box.insert('1.0','A little red robot walks across the moon, jumps over a crater and waves to a rescue ship.');title.insert(0,'Moon Rescue')
 elif example:title.insert(0,'The changing Moon');box.insert('1.0',demo)
 update()
f=row();button(f,'Try example',lambda:fill(True));button(f,'Clear',lambda:fill(False));tips=label(f,'  Try walk, jump, wave or dance',10,'#abc2df')
f=row();label(f,'Voice');voice=choice(f,['Michael','Heart','Bella','Eric']);label(f,'   Picture style');style=choice(f,['Moving 3D','3D cartoon','Photo look','Watercolor','Chennai comedy']);style.configure(width=18);style.current(4)
actors=['Auto cast','Robot','Explorer','Fox','Rabbit','Cat','Bear','Monkey','Dog']
f=row();label(f,'Lead character');hero=choice(f,actors)
sets=tk.BooleanVar(value=False)
ai=tk.Checkbutton(f,text='AI backgrounds (slower)',variable=sets,bg=bg,activebackground=bg,activeforeground=fg,fg=fg,selectcolor=panel)
ai.pack(side='left')
duorow=row();label(duorow,'Export');lang=choice(duorow,['English','Tamil','Both']);lang.current(2)
label(duorow,'Second role');other=choice(duorow,actors);other.current(8)
photos=[]
def pick():
 files=filedialog.askopenfilenames(filetypes=[('Images','*.png *.jpg *.jpeg *.webp')])
 if files:photos[:]=sorted(files);photoLabel.config(text=f'{len(files)} photos • one per sentence, repeating')
def reset():
 photos.clear();photoLabel.config(text='Animated theme')
f=row();theme=choice(f,['Orbit','Sunset','Ocean']);add=button(f,'Add photos',pick);clear=button(f,'Reset',reset);photoLabel=label(f,'Animated theme',9,mint)
def change(*_):
 m=mode.current()
 entrylabel.config(text='Your story idea in English' if m==0 else 'English voiceover script')
 hint.config(text=['AI writes and illustrates the story','AI illustrates your words','Use themes or your own photos'][m])
 tips.config(text='  Try walk, jump, wave or dance' if m==0 else '  Aim for 60–90 words')
 style.config(state='disabled' if m==2 else 'readonly')
 for b in (add,clear):b.config(state='normal' if m==2 else 'disabled')
 duo=m!=2 and style.current()==4
 if duo:
  entrylabel.config(text='Story idea in Tamil or English' if m==0 else 'One speaker per line • A: ... then B: ...')
  tips.config(text='  Two characters • Chennai street comedy')
  hint.config(text='AI writes a skit' if m==0 else 'Use your own dialogue')
  if not duorow.winfo_manager():duorow.pack(fill='x',padx=24,pady=4,before=theme.master)
 else:duorow.pack_forget()
 theme.config(state='disabled' if duo else 'readonly')
 voice.config(state='disabled' if duo and lang.current()==1 else 'readonly')
 moving=m!=2 and style.current() in (0,4)
 hero.config(state='readonly' if moving else 'disabled');ai.config(state='normal' if moving else 'disabled')
 if m!=2:photoLabel.config(text='Animated scenes' if moving else 'Automatic pictures')
 else:photoLabel.config(text=f'{len(photos)} photos' if photos else 'Animated theme')
 update()
lang.bind('<<ComboboxSelected>>',change);mode.bind('<<ComboboxSelected>>',change);style.bind('<<ComboboxSelected>>',change);change()
f=row();status=label(f,'Ready   /   Saves to Videos → Shorts Studio',10)
bar=ttk.Progressbar(root,maximum=100);bar.pack(fill='x',padx=22,pady=3)
busy=False;lastfile=None
def run():
 global busy
 script=box.get('1.0','end').strip();name=title.get().strip() or ' '.join(re.sub(r'(?i)^(please )?(write|tell|create|make) (me )?(a |an )?((short |funny )?story |video )?(about |of )?', '',script).split()[:6]).strip('.,!?')[:42] or 'Short story'
 if mode.current()==0 and len(script.split())>100:
  messagebox.showinfo('Story idea','Keep the idea under 100 words or choose My script to narrate it as written.');return
 duo=mode.current()!=2 and style.current()==4
 if not re.search('[a-zA-Z஀-௿]' if duo else '[a-zA-Z]',script) or len(script.split())>420 or len(name)>45 or any(len(w)>60 for w in script.split()):
  messagebox.showinfo('Check your text','Use up to 420 words and a title up to 45 characters. Enter Tamil or English for Chennai comedy, English for other modes.');return
 dest=out/(time.strftime('%Y-%m-%d %H-%M-%S ')+re.sub('[^a-zA-Z0-9 _-]','',name).strip()+' '+str(time.time_ns())[-5:])
 args=(name,script,['am_michael','af_heart','af_bella','am_eric'][voice.current()],theme.get(),photos.copy(),dest,mode.current(),style.current(),hero.current(),sets.get())
 options=(lang.current(),other.current())
 cancel.clear();busy=True;start.config(state='disabled');stop.config(state='normal');play.config(state='disabled');status.config(text='Starting offline renderer...');bar['value']=0
 def worker():
  try:
   if duo:
    import skit
    result=skit.build(*args,*options,progress,stage_run)
   else:result=automatic(*args)
   events.put(('done',result))
  except InterruptedError:events.put(('stop','Cancelled'))
  except Exception as e:
   (base/'last-error.txt').write_text(traceback.format_exc(),encoding='utf8');events.put(('error',str(e)))
 threading.Thread(target=worker,daemon=True).start()
def poll():
 global lastfile,busy
 while not events.empty():
  code,msg=events.get()
  if isinstance(code,int):bar['value']=code;status.config(text=msg);continue
  busy=False;start.config(state='normal');stop.config(state='disabled')
  batchButton.config(state='normal')
  if code=='batch':
   lastfile,folder=msg;play.config(state='normal');status.config(text='Done   /   2 English and 2 Tamil videos saved today');bar['value']=100
   os.startfile(folder)
  elif code=='done':
   lastfile=msg;play.config(state='normal');status.config(text='Ready   /   '+('Both languages in Open folder' if msg.parent.name=='Tamil' and (msg.parent.parent/'English'/'Short.mp4').exists() else str(msg.parent.name)[:53]));bar['value']=100
  else:
   bar['value']=0;status.config(text='Cancelled' if code=='stop' else 'Export failed')
   if code=='error':messagebox.showerror('Shorts Studio',msg)
 root.after(160,poll)
def batch():
 global busy
 cancel.clear();busy=True;start.config(state='disabled');batchButton.config(state='disabled');stop.config(state='normal');play.config(state='disabled');status.config(text='Starting today’s two stories...');bar['value']=0
 def worker():
  try:events.put(('batch',daily_batch(progress)))
  except InterruptedError:events.put(('stop','Cancelled'))
  except Exception as e:
   (base/'last-error.txt').write_text(traceback.format_exc(),encoding='utf8');events.put(('error',str(e)))
 threading.Thread(target=worker,daemon=True).start()
f=row();batchButton=button(f,"Create today's 2 videos",batch,True);start=button(f,'Create one video',run);stop=button(f,'Cancel',cancel.set);play=button(f,'Play MP4',lambda:os.startfile(lastfile));button(f,'Open folder',lambda:os.startfile((lastfile.parent.parent if lastfile.parent.name in ('English','Tamil') else lastfile.parent) if lastfile else out))
stop.config(state='disabled');play.config(state='disabled')
root.protocol('WM_DELETE_WINDOW',lambda:cancel.set() if busy else root.destroy())
fill(False);poll()
if '--check' in sys.argv:
 root.withdraw();fill(True);root.update();assert title.get() and voice.current()==0;assert mode.current()==0;mode.current(1);change();mode.current(2);change();root.after(100,root.destroy)
root.mainloop()

