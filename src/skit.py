from pathlib import Path
import re,sys,os,json,math,random,subprocess,time
import numpy as np
from PIL import Image,ImageDraw,ImageFilter,ImageOps,ImageFont
from functools import lru_cache
from local_lang import translate,textmask,ortopts,base
from duo_stage import Stage,cast,action
def street(sign,photo=None):
 rng=random.Random(67)
 img=Image.fromarray(np.linspace([132,170,185],[255,224,185],1280).astype('uint8')[:,None,:]).resize((720,1280))
 d=ImageDraw.Draw(img)
 def box(x,y,w,h,c,r=0):
  d.rounded_rectangle((x,y,x+w,y+h),r,fill='#'+c)
 def oval(x,y,w,h,c):d.ellipse((x-w,y-h,x+w,y+h),'#'+c)
 for x in [35,175,606,665]:
  d.line((x+20,420,x,117),'#485d54',11)
  for j in range(16):
   a=j*.39;u=100*math.sin(a);v=80*math.cos(a)
   d.polygon([(x,117),(x+u*.58,111+v*.62),(x+u,146+v),(x+u*.6,136+v*.63)],fill='#254f46')
 for x in range(-30,800,126):
  h=rng.randrange(190,342);box(x,h,124,560,'a94734' if x<300 else 'bb6750')
  for y in range(h+38,720,118):
   for a in [x+9,x+68]:
    box(a,y,44,82,'f5d7ad',20);box(a+5,y+7,34,67,'26414a',17);box(a+18,y+12,6,61,'e6be92')
   box(x,y+89,126,11,'f6dcb7')
 for x in (43,538):
  box(x,110,134,368,'b65b45');box(x-10,91,154,34,'f2d4ad');box(x+15,72,104,20,'9b3b2b')
  d.polygon([(x+8,74),(x+65,0),(x+128,74)],'#68322a')
  oval(x+67,181,43,43,'ffe2b3');d.line((x+43,179,x+67,181,x+67,146),'#20283c',5)
 box(0,412,720,48,'fae1b3');box(0,460,720,276,'172d38')
 for x in range(0,751,85):box(x,463,21,260,'d37a51')
 box(0,730,720,550,'617785')
 for j in range(870):
  x=rng.randrange(720);y=rng.randrange(738,1280)
  box(x,y,rng.randrange(7,70),rng.randrange(1,5),rng.choice(['465f6d','9bb3b8','859d9b','537384']))
 if photo:img=ImageOps.fit(Image.open(photo).convert('RGB'),(720,1280))
 img=img.filter(ImageFilter.GaussianBlur(2.9));d=ImageDraw.Draw(img)
 box(84,217,552,81,'fcdfae',5);box(89,222,542,71,'174665',4)
 mask=textmask(sign,34)
 if mask.width>513:mask=mask.resize((513,round(513*mask.height/mask.width)))
 img.paste('#fcf5d9',(360-mask.width//2,256-mask.height//2,360-mask.width//2+mask.width,256-mask.height//2+mask.height),mask)
 for x in [88,646]:d.line((x,296,x,465),'#23414b',7)
 for x in [147,570]:oval(x,949,144,16,'334553')
 return img
def car(pic,x,y):
 im=Image.new('RGBA',(655,595));d=ImageDraw.Draw(im)
 def box(bounds,fill,r=0):d.rounded_rectangle(bounds,r,fill='#'+fill)
 def oval(x,y,a,b,c):d.ellipse((x-a,y-b,x+a,y+b),'#'+c)
 oval(306,537,304,29,'192734ba')
 for x0 in [113,531]:
  oval(x0,486,55,78,'151d25');oval(x0,488,35,52,'606765');oval(x0,488,22,36,'343d41')
 box((17,53,601,449),'182534',56);box((17,275,601,468),'f39806',23)
 box((30,94,357,419),'14202a',12);box((46,245,282,295),'70472c',13);box((64,293,272,367),'b87745',12)
 d.polygon([(335,73),(528,72),(607,265),(341,265)],'#fcae0c')
 d.polygon([(356,94),(515,94),(573,244),(355,244)],'#264358')
 d.polygon([(361,98),(479,98),(380,238),(361,238)],'#4d6b77')
 box((326,251,620,451),'ffba13',23);box((328,285,623,324),'162a38')
 box((4,23,556,86),'1a2430',22);box((15,20,535,38),'39404a',14)
 box((238,0,318,37),'ffb927',11);box((364,330,590,344),'ffdb5a',5)
 for k in [387,572]:
  oval(k,308,26,29,'0d1926');oval(k,308,20,21,'d7e3d7');oval(k,305,13,13,'ffffba')
 box((418,370,549,412),'192935',8);box((429,381,538,403),'ffd544',4)
 d.line((504,250,413,191),'#141e28',6)
 for k in [314,606]:
  d.line((k,168,k-9,239),'#17242f',8);box((k-21,142,k+24,197),'182331',12)
 pic.paste(im,(x,y),im)
def filmset(folder,lines,photos):
 txt=' '.join(lines).lower()
 sign='CHENNAI CENTRAL' if re.search('station|train|central',txt) else ('MADRAS TEA STALL' if 'tea' in txt else 'CHENNAI  •  AUTO STAND')
 return street(sign,photos[0] if photos else None)
@lru_cache(120)
def label(text,size,limit):
 mask=textmask(text,size)
 if mask.width>limit:mask=mask.resize((limit,max(1,int(limit*mask.height/mask.width))),Image.Resampling.LANCZOS)
 return mask
def put(im,s,y,size,color,w=580,center=342):
 m=label(s,size,w);x=center-m.width//2;y=y-m.height//2
 im.paste(color,(x,y,x+m.width,y+m.height),m)
def tile(frame,text,tamil,accent,p):
 words=text.split();mid=min(range(1,len(words)),key=lambda j:abs(len(' '.join(words[:j]))-len(' '.join(words[j:])))) if len(words)>2 else 0
 rows=[' '.join(words[:mid]),' '.join(words[mid:])] if mid and len(text)>18 else [text]
 y=936+int(12*max(0,1-10*p))
 for j,row in enumerate(rows):
  txt=row if tamil else row.upper()
  sz=46 if tamil else 53
  mask=label(txt,sz,560);w=mask.width
  ImageDraw.Draw(frame,'RGBA').rounded_rectangle((342-w//2-17,y-36,342+w//2+17,y+36),14,(4,13,24,226))
  put(frame,txt,y,sz,accent if j==len(rows)-1 else '#ffffff',560)
  y+=74
def video_frame(stage,bg,k,t,u,dur,energy,speaker,shot,rain):
 frac=u/dur;reaction=shot=='reaction';wide=shot=='wide'
 focus=-speaker if reaction else speaker
 close=shot in ('reaction','close','mirror')
 zoom=(.475 if wide else .936 if close else .73)+(.036*frac)
 lens=(0 if wide else focus*.96,zoom,1.42 if wide else 1.96 if close else 1.75)
 key=(k,shot)
 if stage.cache!=key:
  scene=bg.copy();car(scene,95,376)
  if not wide:
   left=0 if focus<0 else 202
   scene=scene.crop((left,210,left+518,1131)).resize((720,1280),Image.Resampling.BILINEAR).filter(ImageFilter.GaussianBlur(6 if close else 3))
  stage.cam=scene;stage.cache=key
 back=stage.cam.copy()
 if wide and k==0 and u<.55:
  back=bg.copy();car(back,95+int(550*(1-u/.55)**3),376)
 f=stage.paint(t,k,frac,dur,energy,speaker,lens,reaction,back)
 if shot=='mirror':
  under=stage.cam.filter(ImageFilter.GaussianBlur(11))
  mask=Image.new('L',(720,1280));ImageDraw.Draw(mask).rounded_rectangle((21,308,699,814),102,255)
  under.paste(f,(0,0),mask);f=under
  ImageDraw.Draw(f).rounded_rectangle((13,301,707,823),103,outline='#17222c',width=18)
 if rain:
  d=ImageDraw.Draw(f,'RGBA')
  for j in range(92):
   a=((j*97+int(350*t))%788)-30;b=(j*163+int(t*(1100+j*9)))%1340-40
   d.line((a,b,a-5,b-26),fill=(212,242,255,39 if j%3 else 67),width=1+(j%4==0))
 return f
sample_en=['Three hundred rupees to the station?','Of course. Look at this rain!','And how much for my bag?','Your bag travels free.','Free? Are you absolutely sure?','Yes! Just put it in the auto.','Great! Take my bag to the station.','Wait! What about you?','I have a bus pass!']
sample_ta=['ஸ்டேஷனுக்குப் போக முன்னூறு ரூபாயா?', 'ஆமாங்க! மழையைப் பாருங்க!', 'சரி, என் பைக்கு எவ்வளவு?', 'பைக்கு காசு கிடையாது.', 'இலவசமா? நிஜமாத்தான் சொல்றீங்களா?', 'ஆமா! பையை ஆட்டோவுல வைங்க.', 'சூப்பர்! பையை ஸ்டேஷன்ல இறக்கி விட்டுடுங்க.', 'ஒரு நிமிஷம்! அப்போ நீங்க?', 'என்கிட்ட பஸ் பாஸ் இருக்கே!']
def is_ta(s):return bool(re.search('[஀-௿]',s))

def fallback(idea):
 q=idea.lower()
 thing='yellow bag' if re.search(r'bag|suitcase|parcel',q) else ('tea cup' if 'tea' in q or 'coffee' in q else 'mango parcel')
 place='railway station' if 'station|train|rail' and re.search(r'station|train|rail',q) else 'market'
 return [
 f'A: Boss, can you take this {thing} to the {place} for free?',
 'B: Free? You want a free ride in my auto?',
 'A: I only need you to carry one tiny thing.',
 f'B: Fine, but what is inside that {thing}?',
 f'A: My bus ticket to the {place}. I am taking the bus.',
 'B: Wait, then why am I carrying your bag?',
 'A: You said the bag rides free. I never said I would.',
 'B: Ayyo! At least let me ride with the bag!',
 ]

def parsed(s,ai=False):
 s=re.sub(r'\s+(?=(?:A|B|1|2|Passenger|Driver)\s*[:：-])','\n',s)
 lines=[];roles=[]
 for item in s.strip().splitlines():
  item=item.strip().strip('*# ').replace('**','')
  if not item or ai and item.lower().startswith(('title:','scene ','here is','setting:')):continue
  match=re.match(r'^(?:\d+[.)]\s*)?(A|B|1|2|Passenger|Driver|Dog 1|Dog 2|Character A|Character B|பயணி|ஓட்டுநர்)\s*[:：-]\s*',item,re.I)
  role=-1 if not roles else -roles[-1]
  if match:
   role=1 if match[1].lower() in ['b','2','driver','dog 2','character b','ஓட்டுநர்'] else -1
   item=item[match.end():]
  if ai:item=re.sub(r'\([^)]*\)|\[[^]]*\]','',item)
  item=item.strip(' *"“”')
  if not item:continue
  if ai and item in lines[-4:]:continue
  lines.append(item);roles.append(role)
  if ai and len(lines)==12:break
 if len(lines)<2:raise ValueError('Please use at least two lines of dialogue, one turn per line, or switch to Story idea.')
 if len(lines)>32 or any(len(x.split())>36 for x in lines):raise ValueError('Use up to 32 short dialogue lines with at most 36 words each.')
 return lines,roles
def speak(lines,roles,ta,voice,check):
 import soundfile as sf
 if ta:
  from piper_tts import PiperVoice,SynthesisConfig
  voices=[]
  for name in ['HemaLatha','ValluvarNeural']:
   v=PiperVoice.load(base/'tamil'/(name+'.onnx'))
   voices.append(v)
 else:
  from kokoro_onnx import Kokoro
  import onnxruntime as ort
  net=ort.InferenceSession(str(base/'kokoro-v1.0.int8.onnx'),sess_options=ortopts(),providers=['CPUExecutionProvider'])
  model=Kokoro.from_session(net,str(base/'voices-v1.0.bin'))
 samples=[];times=[];current=0
 for j,(s,role) in enumerate(zip(lines,roles)):
  check(j/len(lines)*.36,'Voicing turn '+str(j+1)+' / '+str(len(lines)))
  if ta:
   parts=list(voices[int(role==1)].synthesize(s,syn_config=SynthesisConfig(length_scale=.98)))
   if not parts:raise ValueError('No Tamil speech for line '+str(j+1))
   raw=np.concatenate([x.audio_float_array for x in parts]);sr=parts[0].sample_rate
   audio=np.interp(np.arange(0,len(raw),sr/24000),np.arange(len(raw)),raw)
  else:
   audio,sr=model.create(s,voice=voice if role<0 else ('af_heart' if voice.startswith('am') else 'am_michael'),speed=1.055,lang='en-us')
  pos=np.flatnonzero(np.abs(audio)>.009)
  if not len(pos):raise ValueError('No speech at line '+str(j+1))
  audio=audio[max(0,pos[0]-900):pos[-1]+1600].astype('float32')
  audio*=min(.86/(.0001+np.max(abs(audio))),.122/(1e-4+np.sqrt(np.mean(audio**2))))
  lead=6000 if j==0 else 1500
  tail=int(24000*(1.08 if j==len(lines)-1 else .72 if j==len(lines)-2 else .43 if j%3==1 else .23))
  samples.extend([np.zeros(lead),audio,np.zeros(tail)])
  end=current+lead+len(audio)+tail
  times.append((current/24000,(current+lead)/24000,(end-tail)/24000,end/24000))
  current=end
 return np.concatenate(samples).astype('float32'),times
def mix(raw,times):
 rng=np.random.default_rng(53);n=len(raw);x=np.arange(n)/24000
 noise=rng.normal(0,1,n)
 ambient=.003*np.convolve(noise,np.ones(9)/3,'same')+.0015*noise
 ambient+=.007*np.sin(2*np.pi*58*x+np.sin(x*5)*2)*np.exp(-x*.6)
 for j in [1,len(times)-2,len(times)-1]:
  idx=int(times[j][2]*24000)
  t=np.arange(min(n-idx,11000))/24000
  pop=np.sin(2*np.pi*(530*t-452*t*t))*np.exp(-t*14)
  if j==len(times)-1:pop=np.sin(2*np.pi*(175*t+510*t*t))*np.exp(-t*7)
  ambient[idx:idx+len(t)]+=.067*pop
 ambient[-1200:]*=np.linspace(1,0,1200)
 return np.clip(raw+ambient,-.96,.96)
def captions(lines,times):
 segments=[]
 for line,(_,a,b,_) in zip(lines,times):
  words=line.split();groups=[]
  for w in words:
   if not groups or len(groups[-1])>=4 or len(' '.join(groups[-1]+[w]))>27:groups.append([])
   groups[-1].append(w)
  lengths=[sum(len(x)+2 for x in g) for g in groups]
  prev=a
  for g,l in zip(groups,lengths):
   nxt=prev+(b-a)*l/sum(lengths)
   segments.append((prev,nxt,' '.join(g)));prev=nxt
 return segments
def clock(t):
 n=round(t*1000);return f'00:{n//60000:02}:{n//1000%60:02},{n%1000:03}'
def produce(folder,lines,roles,ta,voice,english,actors,photos,check):
 import soundfile as sf
 directory=folder/('Tamil' if ta else 'English');directory.mkdir(exist_ok=True)
 (directory/'Dialogue.txt').write_text('\n'.join(('A: ' if role<0 else 'B: ')+s for role,s in zip(roles,lines)),encoding='utf8')
 raw,times=speak(lines,roles,ta,voice,check)
 length=len(raw)/24000
 if length>180:raise ValueError('Shorten the dialogue to under three minutes.')
 sf.write(directory/'Audio.wav',mix(raw,times),24000)
 caps=captions(lines,times)
 (directory/'Captions.srt').write_text(''.join(f'{i+1}\n{clock(a)} --> {clock(b)}\n{w}\n\n' for i,(a,b,w) in enumerate(caps)),encoding='utf8')
 stage=Stage('Dog','town',english,directory,photos)
 stage.cast=actors;stage.cache=None;stage.prop=None
 stage.actions=[action(line) for line in english]
 bg=filmset(directory,english,photos)
 temp=directory/'render.mp4'
 cmd=[str(base/'ffmpeg.exe'),'-loglevel','error','-y','-f','rawvideo','-pix_fmt','rgb24','-s','720x1280','-r','24','-i','-','-i',str(directory/'Audio.wav'),'-af','highpass=f=55,loudnorm=I=-16:TP=-1.5:LRA=8','-ar','48000','-c:a','aac','-b:a','160k','-c:v','libx264','-threads','3','-preset','veryfast','-crf','17','-pix_fmt','yuv420p','-movflags','+faststart',str(temp)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,creationflags=0x08000000)
 k=c=0;count=math.ceil(length*24);words=' '.join(english).lower()
 try:
  for n in range(count):
   if n%6==0:check(.37+.62*n/count,'Animating   '+str(round(n/24))+' / '+str(math.ceil(length))+' sec')
   t=n/24
   while k<len(lines)-1 and t>=times[k][3]:k+=1
   while c<len(caps)-1 and t>=caps[c][1]:c+=1
   start,a,b,end=times[k];u=t-start;dur=end-start
   amp=min(1,np.sqrt(np.mean(raw[n*1000:(n+1)*1000]**2))*8)
   shot='wide' if (k==0 and u<1.25) or (k%5==0 and u<.8) else ('close' if k%3!=1 else 'mid')
   if k==len(lines)-1 and t>b+.08:shot='reaction'
   elif k==len(lines)-2 and t>b+.06:shot='wide'
   elif k==len(lines)//2 and .0<u<min(1.5,dur*.72):shot='mirror'
   elif dur>2.4 and u>dur*.76 and k<len(lines)-1:shot='reaction'
   stage.prop='bag' if re.search('bag|suitcase|parcel',words) and roles[k]==-1 else 'tea' if re.search(r'\btea\b|coffee',words) else None
   f=video_frame(stage,bg,k,t,u,dur,amp,roles[k],shot,True)
   aa,bb,words_now=caps[c]
   if aa<=t<=bb:tile(f,words_now,ta,'#ffdb64' if roles[k]<0 else '#72ffef',t-aa)
   if n==12:f.save(directory/'Cover.jpg',quality=93)
   proc.stdin.write(f.tobytes())
  proc.stdin.close()
  if proc.wait():raise RuntimeError('Unable to export. Check disk space.')
  target=directory/'Short.mp4';temp.rename(target);return target
 finally:
  if proc.poll() is None:proc.kill();proc.wait()
  if temp.exists():temp.unlink()
  stage.close()
def build(title,script,voice,theme,photos,folder,mode,style,hero,sets,language,partner,progress,stage_run):
 folder.mkdir(exist_ok=True,parents=True)
 if mode==2:raise ValueError('Use Story idea or My script for Chennai comedy.')
 progress(1,'Preparing dialogue')
 raw=script
 source_ta=is_ta(script)
 if mode==0:
  if source_ta:
   raw=' '.join(translate([script],False))
  job={'text':raw,'skit':True,'seed':random.randint(100,500000)}
  (folder/'input.json').write_text(json.dumps(job),encoding='utf8')
  stage_run(folder,'write',2,12,'Writing two-character comedy',1)
  raw=(folder/'draft.txt').read_text(encoding='utf8')
  source_ta=False
  try:lines,roles=parsed(raw,True)
  except ValueError:lines=[];roles=[]
  if len(lines)<6:raw='\n'.join(fallback(script))
 lines,roles=parsed(raw,mode==0)
 progress(13,'Preparing bilingual script')
 if source_ta:
  tamil=lines;english=translate(lines,False)
 else:
  english=lines;tamil=None
 if lines==sample_ta or lines==sample_en:
  english=sample_en;tamil=sample_ta
 if language in (1,2) and not tamil:
  clean=[re.sub(r'(?i)\bauto\b(?! rickshaw)','auto rickshaw',s) for s in english]
  tamil=translate(clean,True)
  tamil=[x.replace('ஆட்டோ ரிக்ஷா','ஆட்டோ').replace('தானியங்கி ரிக்ஷா','ஆட்டோ').replace('தானியங்கி வண்டி','ஆட்டோ') for x in tamil]
 if language in (1,2) and not all(is_ta(x) for x in tamil):
  raise ValueError('A line could not be translated to Tamil. Try a complete sentence for each speaker.')
 if any(not x for x in english):raise ValueError('A line translated to empty text. Use complete sentences.')
 actor=cast(' '.join(english),hero) if hero else 'Dog'
 cast_list=[actor,cast('',partner) if partner else 'Dog']
 (folder/'Project.txt').write_text(title+'\n'+script+'\n\nA = '+actor+'   B = '+cast_list[1],encoding='utf8')
 scenery=[]
 if sets:
  (folder/'Scenes.txt').write_text('Rainy Chennai street, Indian railway station exterior, palm trees, reflective wet asphalt, cinematic street photography, empty background',encoding='utf8')
  for step,n in zip(['text','draw','finish'],[14,16,18]):stage_run(folder,step,n,n+2,'Building street backdrop',1)
  scenery=[folder/'scene-01.png']
  for temp in folder.glob('scene-01.*.npy'):temp.unlink()
 choices=[False,True] if language==2 else [bool(language)]
 for j,ta in enumerate(choices):
  def report(p,msg):progress(20+int(79*(j+p)/len(choices)),('Tamil   ' if ta else 'English   ')+msg)
  result=produce(folder,tamil if ta else english,roles,ta,voice,english,cast_list,scenery,report)
 return result





