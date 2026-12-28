from pathlib import Path
import os,re,sys,json,numpy as np
from functools import lru_cache
from PIL import Image, ImageDraw, ImageFont,ImageFilter
base=Path(__file__).resolve().parent
def ortopts():
 import onnxruntime as ort
 opt=ort.SessionOptions();opt.intra_op_num_threads=3;opt.inter_op_num_threads=1
 return opt
def translate(lines,to_tamil):
 import sentencepiece as sp,onnxruntime as ort
 root=base/('en-indic' if to_tamil else 'indic-en')
 def load(name):return json.loads((root/name).read_text(encoding='utf8'))
 src=load('dict.SRC.json');tgt={v:k for k,v in load('dict.TGT.json').items()}
 tokens=sp.SentencePieceProcessor(model_file=str(root/'model.SRC'))
 def model(name):return ort.InferenceSession(str(root/(name+'_model.onnx')),ortopts(),providers=['CPUExecutionProvider'])
 enc,dec,step=map(model,['encoder','decoder','decoder_with_past'])
 tags=['eng_Latn','tam_Taml'] if to_tamil else ['tam_Taml','eng_Latn']
 def code(c,forward):
  if forward:
   if c=='।':return '.'
   if c in '०१२३४५६७८९':return str(ord(c)-0x966)
   if not 0x901<=ord(c)<=0x97f:return c
   for cluster in ['कखगघ','चछझ','टठडढ','तथदध','पफबभ','शष']:
    if c in cluster:c=cluster[0] if cluster!='शष' else 'ष';break
   return chr(ord(c)+0x280)
  return chr(ord(c)-0x280) if 0xb81<=ord(c)<=0xbff else c
 out=[]
 for line in lines:
  txt=re.sub(r'([,.!?;:])',r' \1 ',line).strip()
  if not to_tamil:txt=''.join(code(c,False) for c in txt)
  seq=tags+tokens.encode(txt,out_type=str)[:248]+['</s>']
  ids=np.array([[src.get(t,3) for t in seq]],dtype=np.int64);mask=np.ones_like(ids)
  states=enc.run(None,dict(input_ids=ids,attention_mask=mask))[0]
  feed=dict(input_ids=np.array([[2]],dtype=np.int64),encoder_attention_mask=mask,encoder_hidden_states=states)
  words=[]
  for n in range(110):
   net=step if n else dec
   vals=net.run(None,feed);idx=int(vals[0][0,-1].argmax())
   if idx==2:break
   words.append(tgt.get(idx,''))
   feed={'input_ids':np.array([[idx]],dtype=np.int64),'encoder_attention_mask':mask}
   feed.update({x.name.replace('present.','past_key_values.'):v for x,v in zip(net.get_outputs()[1:],vals[1:])})
  result=''.join(words).replace('▁',' ').strip()
  if to_tamil:result=''.join(code(c,True) for c in result)
  out.append(re.sub(r' +([.,!?;:])',r'\1',result))
 return out
@lru_cache(16)
def fonts(px):
 import uharfbuzz as hb,freetype as ft
 font='C:/Windows/Fonts/Nirmala.ttc'
 face=ft.Face(font,index=0);face.set_pixel_sizes(0,px)
 hbfont=hb.Font(hb.Face(Path(font).read_bytes(),0));hbfont.scale=(px*64,px*64)
 return face,hbfont
@lru_cache(96)
def textmask(text,px):
 import uharfbuzz as hb,freetype as ft
 if not re.search('[஀-௿]',text):
  font=ImageFont.truetype('C:/Windows/Fonts/arialbd.ttf',px)
  l,t,r,b=font.getbbox(text)
  im=Image.new('L',(max(1,r-l+4),max(1,b-t+4)));ImageDraw.Draw(im).text((2-l,2-t),text,255,font=font)
  return im
 face,hfont=fonts(px);buf=hb.Buffer();buf.add_str(text);buf.guess_segment_properties();hb.shape(hfont,buf)
 w=int(sum(p.x_advance for p in buf.glyph_positions)/64)+2*px
 im=Image.new('L',(w,px*3));x=px
 from PIL import ImageChops
 for info,pos in zip(buf.glyph_infos,buf.glyph_positions):
  face.load_glyph(info.codepoint,ft.FT_LOAD_RENDER);g=face.glyph;b=g.bitmap
  if b.width:
   tile=Image.frombytes('L',(b.width,b.rows),bytes(b.buffer))
   u=round(x+pos.x_offset/64)+g.bitmap_left;v=round(px*1.6-pos.y_offset/64)-g.bitmap_top
   im.paste(ImageChops.lighter(tile,im.crop((u,v,u+b.width,v+b.rows))),(u,v))
  x+=pos.x_advance/64
 return im.crop(im.getbbox()).filter(ImageFilter.MaxFilter(3))
if __name__=='__main__':
 sys.stdout.reconfigure(encoding='utf8')
 a=translate(['How much to the railway station?','I only have ten rupees.','Please stop the auto!'],True);print(a);print(translate(a,False))
 m=textmask('ஆட்டோவை நிறுத்துங்க!',49);m.save(sys.argv[1])
