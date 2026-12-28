import os,sys,json,re
from pathlib import Path
os.environ.update(HF_HUB_OFFLINE='1',OPENVINO_TELEMETRY_DISABLED='1',DO_NOT_TRACK='1',OMP_NUM_THREADS='3')
def guard(event,args):
 if event in ('socket.connect','socket.getaddrinfo','socket.sendto','socket.bind'):raise PermissionError('Offline')
sys.addaudithook(guard)
home=Path(__file__).parent
folder=Path(sys.argv[2])
job=json.loads((folder/'input.json').read_text(encoding='utf8'))
stage=sys.argv[1]
model=home.parent/'fastsdcpu-main/models/sdxs'
def write():
 import openvino_genai as gen
 pipe=gen.LLMPipeline(str(home/'story'),'CPU',INFERENCE_NUM_THREADS=4,NUM_STREAMS='1')
 instruction="""Write an original short story in natural English for a vertical video. Use exactly six complete sentences, 10 to 15 words per sentence. Make one clearly named main character and keep its species, name, color, clothing and setting consistent throughout. Each sentence shows one visible action that can be animated. Give the character a simple goal, an unexpected problem, a clever attempt and a concrete, happy ending. Use simple everyday words and a vivid location. Tell events directly in past tense. No dialogue, quotation marks, sound effects, interjections, headings, explanations, sentence fragments or extra text."""
 if job.get("skit"):
  instruction="""Write an original, funny, family-friendly Chennai auto-rickshaw skit using the user's premise. Return exactly eight concise spoken dialogue lines, alternating A: then B:, on separate lines. A is a quick-witted passenger. B is a grumpy but kind auto driver. Use rainy Chennai street details, a clear visual misunderstanding and an unexpected punchline. Keep each line under 10 words. Make the last line funny and decisive. No title, stage directions, narration, quoted text or extra lines."""

 if job.get("motion") and not job.get("skit"):instruction+=" Use one main character throughout. Each sentence should describe one visible action such as walking, running, looking, reaching, pointing, jumping, waving or dancing. Vary the action in each sentence."
 prompt='<|im_start|>system\n'+instruction+'<|im_end|>\n<|im_start|>user\n'+job['text']+'<|im_end|>\n<|im_start|>assistant\n'
 result=pipe.generate(prompt,max_new_tokens=250,do_sample=True,temperature=0.57,top_p=0.9,rng_seed=job.get("seed",831),repetition_penalty=1.04,apply_chat_template=False)
 print(result,flush=True)
 (folder/'draft.txt').write_text(str(result),encoding='utf8')
if stage=='write':write()
if stage!='write':
 import openvino as ov,numpy as np
 from PIL import Image
 def compile_part(part,shapes):
  core=ov.Core()
  m=core.read_model(str(model/part/'openvino_model.xml'))
  m.reshape(shapes)
  return core.compile_model(m,'CPU',{'INFERENCE_NUM_THREADS':3,'NUM_STREAMS':'1','PERFORMANCE_HINT':'LATENCY','INFERENCE_PRECISION_HINT':'f32'})
 lines=(folder/'Scenes.txt').read_text(encoding='utf8').splitlines()
 if stage=='text':
  tokdir=model/'tokenizer'
  vocab=json.loads((tokdir/'vocab.json').read_text(encoding='utf8'))
  merges={tuple(w.split()):i for i,w in enumerate((tokdir/'merges.txt').read_text(encoding='utf8').splitlines()[1:])}
  def encode(w):
   parts=list(w);parts[-1]+='</w>'
   while len(parts)>1:
    rank,i=min((merges.get((a,b),10**7),i) for i,(a,b) in enumerate(zip(parts,parts[1:])))
    if rank==10**7:break
    parts[i:i+2]=[parts[i]+parts[i+1]]
   return [vocab.get(a,49407) for a in parts]
  net=compile_part('text_encoder',{'input_ids':[1,77]})
 elif stage=='draw':
  net=compile_part('unet',{'sample':[1,4,64,64],'timestep':[1],'encoder_hidden_states':[1,77,1024]})
  alpha=np.prod(1-np.linspace(.00085**.5,.012**.5,1000)**2)
 elif stage=='finish':net=compile_part('vae_decoder',{'latent_sample':[1,4,64,64]})
 for j,line in enumerate(lines):
  print(stage,j,flush=True)
  file=folder/f'scene-{j+1:02}'
  if stage=='text':

   ids=[49406]+[i for w in re.findall(r"[a-z]+|[0-9]|[^a-z0-9\s]",line.lower()) for i in encode(w)][:75]+[49407]
   inputs=np.array([ids+[0]*(77-len(ids))],dtype='int32')
   r=net([inputs]);np.save(str(file)+'.text.npy',next(x for x in r.values() if x.ndim==3))
  elif stage=='draw':
   x=np.random.default_rng(job.get('seed',831)+j).standard_normal((1,4,64,64),dtype=np.float32)
   pred=net({'sample':x,'timestep':np.array([999],dtype=np.int64),'encoder_hidden_states':np.load(str(file)+'.text.npy')})[0]
   latent=(x-(1-alpha)**.5*pred)/alpha**.5/.18215
   np.save(str(file)+'.latent.npy',latent.astype('float32'))
  elif stage=='finish':
   y=net([np.load(str(file)+'.latent.npy')])[0][0].transpose(1,2,0)
   Image.fromarray(np.clip((y+1)*127.5,0,255).astype('uint8')).save(file.with_suffix('.png'))






