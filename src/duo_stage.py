import math,random,re
from math import sin,cos,pi,sqrt
import numpy as np,moderngl as gl
from PIL import Image,ImageDraw,ImageFilter,ImageOps
from functools import lru_cache
from pathlib import Path
actors=['Auto cast','Robot','Explorer','Fox','Rabbit','Cat','Bear','Monkey','Dog']
def cast(text,option):
 if option:return actors[option]
 m=re.search(r'\b(robot|bot|android|fox|rabbit|bunny|hare|cat|kitten|bear|panda|monkey|ape|dog|puppy|boy|girl|man|woman|explorer)\b',text.lower())
 a=m[1] if m else ''
 return {'bot':'Robot','android':'Robot','bunny':'Rabbit','hare':'Rabbit','kitten':'Cat','puppy':'Dog','ape':'Monkey','panda':'Bear'}.get(a,a.title() if a.title() in actors else 'Explorer')
def action(s):
 for key,words in [('dance','danc|celebrat|cheer'),('wave',r'\bwav(?:e|ing)|hello|goodbye|greet'),('jump',r'jump|leap|bounc|\bhop(?:s|ped|ping)?\b|sprang|vault|dodge|dodging'),('run',r'\brun|\bran\b|sprint|chas|rush|racing|raced|dash|hurried|jog|bolted'),('walk','walk|stroll|hik|explor|march|travel|trudg|stepp|wander|trek|tiptoe|approached|strode|set off|crossed'),('reach',r'pick|bent|kneel|\bplant(?:ed|ing)?\b|touch|grab|reach|\bdig|dug|found'),('point','point|show|ahead|spotted|look up'),('sad','sad|cried|lost|afraid|scared'),('look','look|search|wonder|saw|watch|listen|hear|gaze|gazing|stare|staring|glanc|scann|noticed')]:
  if re.search(words,s.lower()):return key
 return 'talk'
def world(text,default='Meadow'):
 for tag,words in [('Space','moon|planet|space|starship|rocket|lunar|astronaut'),('Town','town|road|market|street|city|house|shop|train|school|village'),('Coast','ocean|shore|sea |beach|island|boat'),('Meadow','forest|tree|garden|field|mountain|farm|jungle|park')]:
  if re.search(words,text.lower()):return tag
 return default
@lru_cache(None)
def color(h):return tuple(x/255 for x in bytes.fromhex(h))
def rot(a=0,b=0,c=0):
 x,y,z=cos(a),cos(b),cos(c);u,v,w=sin(a),sin(b),sin(c)
 return np.array([[x*z+u*v*w,u*v*z-x*w,u*y],[y*w,y*z,-v],[x*v*w-u*z,x*v*z+u*w,x*y]])
I=rot()
class Stage:
 def __init__(self,who,idea,lines,folder,photos):
  self.actor=who;self.idea=idea;self.lines=lines;self.photos=photos
  self.worlds=[];env=world(idea);self.actions=[]
  for line in lines:
   env=world(line,env);self.worlds.append(env);self.actions.append(action(line))
  (folder/'Animation.txt').write_text(who+'\n'+'\n'.join(f'{i+1}. {v} / {self.actions[i]} / {lines[i]}' for i,v in enumerate(self.worlds)),encoding='utf8')
  self.tint=next((c for k,c in [('blue','2484da'),('green','19ab83'),('yellow','ffb315'),('purple','955ce9'),('pink','fa6491'),('orange','ff7424')] if k in idea.lower().split()),'ee3933')
  ctx=self.ctx=gl.create_standalone_context()
  self.fb=ctx.simple_framebuffer((720,1280),components=3)
  self.fb.use()
  self.tex=ctx.texture((720,1280),3)
  self.tex.use(0);self.index=-1
  self.back=ctx.program(vertex_shader="""#version 330
  out vec2 uv;
  void main(){uv=vec2((gl_VertexID<<1)&2,gl_VertexID&2);gl_Position=vec4(uv*2.-1.,0.,1.);}
  """,fragment_shader="""#version 330
  uniform sampler2D image; in vec2 uv;out vec4 frag;
  uniform vec2 shadow;uniform float jump;
  void main(){
   vec3 c=texture(image,vec2(uv.x,1.-uv.y)).rgb;
   vec2 p=(uv-shadow)*vec2(5.7,28.);
   c*=1.-.56*exp(-dot(p,p))/(1.+jump);
   frag=vec4(c,1.);
  }""")
  self.quad=ctx.vertex_array(self.back,[])
  self.prog=ctx.program(vertex_shader="""#version 330
  in vec3 pos,org,X,Y,Z,tint;
  in float shine;
  uniform vec3 lens;
  out vec3 normal,col;out float gloss;
  void main(){
   mat3 m=mat3(X,Y,Z);
   vec3 p=org+m*pos;
   float d=1.-p.z*.08;
   gl_Position=vec4((p.x-lens.x)*lens.y,(p.y-lens.z-.09*p.z)*lens.y*.5625,-p.z*.13,d);
   normal=normalize(X*pos.x/dot(X,X)+Y*pos.y/dot(Y,Y)+Z*pos.z/dot(Z,Z));
   col=tint;gloss=shine;
  }""",fragment_shader="""#version 330
  in vec3 normal,col;in float gloss;out vec4 frag;
  void main(){
   vec3 n=normalize(normal),l=normalize(vec3(-.52,.85,.63)),v=normalize(vec3(0,.12,1));
   float light=max(dot(n,l),0.);
   vec3 c=col*(vec3(.56,.61,.72)+vec3(.60,.53,.43)*light+.09*n.y);
   c+=vec3(.21,.38,.52)*pow(1.-abs(dot(n,v)),3.)+.20*max(dot(n,vec3(.7,.6,-.48)),0.);
   c+=gloss*pow(max(dot(n,normalize(l+v)),0.),52.);
   if(gloss<0.)c=col;
   frag=vec4(c,1.);
  }""")
  vertices=[];ids=[]
  for r in range(19):
   a=pi*r/18
   for u in range(29):
    b=u*2*pi/28;vertices.append([sin(a)*cos(b),cos(a),sin(a)*sin(b)])
    if r*u:
     q=len(vertices)-1;ids.extend([q-30,q-1,q,q-30,q,q-29])
  self.instances=ctx.buffer(reserve=1024*19*4)
  self.mesh=ctx.vertex_array(self.prog,[(ctx.buffer(np.array(vertices,'f4')),'3f','pos'),(self.instances,'3f 3f 3f 3f 3f 1f /i','org','X','Y','Z','tint','shine')],ctx.buffer(np.array(ids,'i4')))
 def frame(self,t,i,p,duration,volume):
  role,active,lens,emotion=self.shot
  act=self.actions[i] if active else "listen";who=self.actor;bot=who=='Robot';human=who=='Explorer'
  items=[]
  def ball(point,size,c,m=I,shine=.17):
   a,b,h=size if isinstance(size,tuple) else (size,)*3
   items.append((*point,*(m[:,0]*a),*(m[:,1]*b),*(m[:,2]*h),*color(c),shine))
  def link(a,b,r,c):
   vec=b-a;l=np.linalg.norm(vec);q=vec/max(.00001,l);axis=np.array([q[1],-q[0],0.])
   if np.linalg.norm(axis)<.001:axis=np.array([1.,0,0])
   axis/=np.linalg.norm(axis)
   ball((a+b)/2,(r,l*.54+r*.38,r),c,np.column_stack([axis,q,np.cross(axis,q)]))
  def bend(a,b,guide,r,coat,end):
   v=b-a;v/=max(.0001,np.linalg.norm(v));n=guide-np.dot(guide,v)*v
   joint=(a+b)/2+n/max(.0001,np.linalg.norm(n))*sqrt(max(.001,.415**2-np.dot(b-a,b-a)/4))
   link(a,joint,r,coat);ball(joint,r*.92,'203451');link(joint,b,r*1.06,end)
  u=p*duration;progress=p*p*(3-2*p);walking=act in ('walk','run');running=act=='run'
  stride=round(max(1,duration*(1.8 if running else 1.1)));phase=2*pi*p*stride
  leap=max(0,1-((p-.48)/.27)**2) if act=='jump' else 0
  jump=.68*leap
  reach=sin(pi*p)**2 if act=='reach' else 0
  dance=sin(8*u) if act=='dance' else 0
  x=(-1.12+2.24*progress) if walking else .19*dance
  y=jump+.035*sin(t*4)-.23*reach+(.09*abs(sin(phase)) if walking else .07*abs(dance))
  yaw=.99 if walking else .3*sin(t*1.4)+.34*reach
  lean=.11*dance+.05*sin(t*3)
  x=role*.955+(x*.17 if walking else 0)
  yaw=-role*(.37+.14*sin(2*t))+.07*sin(t*5)
  if emotion and not active:y+=.09*sin(pi*p)
  R=rot(yaw,0,lean*.72)
  origin=np.array([x,y,0.])
  def point(a,b,c):return origin+R@np.array([a,b,c])
  coat='b4482b' if role<0 else '147f9a';ink='142339';ivory='fff3db';gold='ffbe35'
  fur={'Fox':'ec7129','Rabbit':'e5d8c9','Cat':'e9a056','Bear':'ac6946','Dog':'c99053','Monkey':'794434','Explorer':'bc774e','Robot':coat}[who]
  if role>0 and who=='Dog':fur='fff1d1'
  for side in (-1,1):
   step=-cos(phase)*side if walking else 0;lift=max(0,sin(phase)*side) if walking else 0
   foot=point(side*.218,.145-y+jump+lift*(.35 if running else .215)+leap*(.24 if side>0 else .04),step*.36+.12*leap)
   bend(point(.197*side,.865,0),foot,R[:,2],.115,ink,'51718d' if bot else '354969')
   ball(foot+R[:,2]*.066,(.176,.145,.266),coat,R)
   ball(foot+R[:,2]*.066-[0,.086,0],(.178,.063,.267),ink,R)
  ball(point(0,1.194,0),(.515,.607,.407),coat,R,.09)
  ball(point(0,.814,0),(.462,.28,.365),'fff0c8' if role<0 else '303748',R)
  for j in range(3):ball(point(0,1.12+j*.15,.397),.029,'f6dd98')
  for side in (-1,1):
   ball(point(side*.15,1.59,.233),(.218,.11,.08),'ffcb67' if role<0 else 'fff3de',R@rot(0,0,-side*.52))
  for side in [-1,1]:
   shoulder=point(side*.435,1.467,0)
   a=.16+.12*sin(t*3+side);forward=.20
   if walking:a=.16;forward=-.59*side*cos(phase)+.14
   if act=='wave' and side==1:a=2.12+.34*sin(10*u);forward=.34
   if act=='dance':a=1.53+side*dance
   if act=='point' and side==1:a=1.86;forward=.22
   if act=='reach' and side==1:a=.5;forward=.56
   if act=='talk' and side==-role:a=.61+.36*sin(5*u);forward=.53
   if not active and emotion and side==role:a=2.44+.21*sin(u*5);forward=.49
   if act=='jump':a=.12+2.27*leap
   length=sqrt(.765**2-forward**2)
   hand=shoulder+R@np.array([side*length*sin(a),-length*cos(a),forward])
   bend(shoulder,hand,R@np.array([.52*side,-.4,-1]),.121,coat,fur)
   ball(shoulder,.173,coat);ball(hand,.165,ivory if bot else fur)
   ball(hand+R@np.array([-.085*side,.045,.09]),.084,ivory if bot else fur)
   if side==-role and active and act in ('reach','point','talk'):
    if self.prop=='tea':
     ball(hand+[0,.125,.04],(.135,.187,.135),'fedb91')
     ball(hand+[0,.281,.04],(.114,.033,.114),'7e3918')
     for j in range(3):ball(hand+[.04*sin(t*5+j),.36+.08*j+.03*sin(4*t),.04],(.026,.04,.028),'eee5ce')
    if self.prop=='bag':
     for side2 in [-1,1]:link(hand,hand+[side2*.13,-.25,.08],.021,'ef9b23')
     ball(hand+[0,-.43,.077],(.244,.302,.16),'ffbf25')
     ball(hand+[0,-.45,.224],(.12,.125,.022),'df5338')
  look=.52*sin(u*2) if act=='look' else .11*sin(t*2.3)
  head=point(0,2.225+.045*sin(7*t)*active,.03+.23*reach)
  M=R@rot(look,.35*reach+(.26 if act=='sad' else .05*cos(t*3)),lean+.08*sin(t*2))
  def H(a,b,c):return head+M@np.array([a,b,c])
  ball(head,(.731,.651,.645),fur,M,.36 if bot else .1)
  if who=='Dog':
   if role>0:
    ball(H(-.29,.118,.495),(.264,.293,.124),'83462e',M)
    ball(H(.28,.161,.48),(.244,.205,.121),'a65033',M)
   else:
    ball(H(0,.49,0),(.76,.161,.69),'ffbb28',M)
    ball(H(.075,.42,.47),(.65,.051,.36),'f28622',M)
  if bot:
   ball(H(0,.015,.361),(.664,.495,.363),'0e2037',M,.29)
   link(H(0,.56,0),H(.06*sin(t*4),.875,0),.036,ink)
   ball(H(.06*sin(t*4),.875,0),.095,gold)
  if human:
   ball(H(0,.28,-.07),(.747,.475,.666),'341e25',M)
   for n in range(5):ball(H(-.45+n*.21,.425+.08*sin(n),.37),.21,'391e22')
  if who=='Monkey':ball(H(0,-.065,.34),(.635,.485,.37),'edb379',M)
  blink=max(.055,min(1,abs((t+.63)%3.15-1.57)*10))
  for side in (-1,1):
   if not bot:
    ball(H(.26*side,.297+.059*volume+.064*emotion,.556),(.122,.033,.04),'452728',M@rot(0,0,.18*side*sin(5*t)))
   if bot:
    ball(H(side*.686,.01,0),(.138,.248,.235),ink,M);ball(H(side*.773,.01,0),(.072,.17,.17),coat,M)
   elif who=='Rabbit':
    ear=M@rot(0,0,-side*.22+.11*sin(t*4))
    ball(H(.34*side,.748,-.1),(.183,.535,.143),fur,ear);ball(H(.34*side,.77,-.035),(.109,.417,.107),'f19d99',ear)
   elif who in ('Fox','Cat'):
    for j in range(9):ball(H(side*(.418+.022*j),.397+.055*j,-.052),(.279-.029*j,.174-.015*j,.17-.015*j),fur,M)
    ball(H(.493*side,.545,.057),(.11,.182,.049),'f19a86',M@rot(0,0,-.34*side))
   elif who=='Dog':ball(H(side*.656,.19,0),(.207,.406,.163),'663427',M@rot(0,0,side*.26))
   else:
    dy=.47 if who=='Bear' else .015
    ball(H(.61*side,dy,0),.235 if not human else .149,fur,M)
    if not human:ball(H(.61*side,dy,.122),.147,'e6977d',M)
   ez=.699 if bot else (.676 if who=='Monkey' else .603)
   ball(H(.258*side,.063,ez),(.104,.155*blink*(1+.18*emotion),.068),'67fafa' if bot else '171627',M,-1 if bot else .16)
   if blink>.65:ball(H(.258*side-.026,.117,ez+.05),.026,'ffffff',M,-1)
  nose=.702 if bot or who=='Monkey' else .612
  if not bot and not human:
   ball(H(0,-.188,nose),(.306,.21,.131),ivory,M)
   ball(H(0,-.124,nose+.122),(.109,.069,.068),ink,M);nose+=.12
  ball(H(0,-.254,nose+.016),(.122,.016+.078*volume+.018*emotion,.048),'8ff9fb' if bot else '351822',M,-1)
  if act=='reach':
   ball((.95,.142+.045*sin(4*t),.37),(.108,.156,.1),'ffec59',I,-1)
  return items
 def paint(self,t,i,p,duration,volume,speaker,lens,emotion,back):
  self.tex.write(back.tobytes());self.tex.use(0)
  items=[]
  for role in (-1,1):
   self.shot=(role,role==speaker,lens,emotion)
   self.actor=self.cast[0 if role<0 else 1]
   items.extend(self.frame(t,i,p,duration,volume if role==speaker else .01))
  self.prog['lens'].value=lens
  self.back['shadow'].value=(-2.,-2.);self.back['jump'].value=0.
  self.fb.clear();self.ctx.disable(gl.DEPTH_TEST);self.quad.render(vertices=3)
  self.ctx.enable(gl.DEPTH_TEST);self.instances.write(np.array(items,'f4').tobytes());self.mesh.render(instances=len(items))
  return Image.frombytes('RGB',(720,1280),self.fb.read(components=3)).transpose(Image.Transpose.FLIP_TOP_BOTTOM)
 def close(self):
  self.ctx.release()

