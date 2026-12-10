import sys
from PIL import Image
fs=sys.argv[2:]
im=Image.new('RGB',(640*min(len(fs),3),480*((len(fs)+2)//3)))
for i,f in enumerate(fs): im.paste(Image.open(f),((i%3)*640,(i//3)*480))
im.save(sys.argv[1])
