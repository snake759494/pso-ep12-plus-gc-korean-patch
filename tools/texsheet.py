import os, hashlib, re, sys
from PIL import Image, ImageDraw
D='texall'; O='texsheet'; os.makedirs(O, exist_ok=True)
seen={}; keep=[]
for f in sorted(os.listdir(D)):
    base=f.split('__')[0]
    if re.search(r'(_e|_eng|_f|_g|_s|_u|_e_trial|_eng_trial)\.(prs|gvm|GVM)$', base) : continue
    im=Image.open(os.path.join(D,f))
    if im.width<32 or im.height<16: continue
    h=hashlib.md5(im.tobytes()).hexdigest()
    if h in seen: continue
    seen[h]=f; keep.append(f)
print(len(keep))
N=20; T=300
for s in range(0,len(keep),N):
    sh=Image.new('RGB',(T*5,(T+14)*4),(0,0,0)); d=ImageDraw.Draw(sh)
    for i,f in enumerate(keep[s:s+N]):
        im=Image.open(os.path.join(D,f)); im.thumbnail((T,T))
        x=(i%5)*T; y=(i//5)*(T+14)
        sh.paste(im,(x,y+14)); d.text((x+2,y),'%d %s'%(s+i,f[:46]),fill=(255,255,0))
    sh.save(os.path.join(O,'s%03d.png'%(s//N)))
open(os.path.join(O,'list.txt'),'w').write('\n'.join(keep))
