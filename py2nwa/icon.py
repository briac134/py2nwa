"""PNG -> raw LZ4 NWI and ELF icon assembly."""
from PIL import Image
import lz4.block

def nwi(path):
 im=Image.open(path).convert('RGB')
 if im.size != (55,56): raise ValueError('icon must be 55x56 pixels')
 raw=bytearray()
 for r,g,b in im.getdata():
  v=((r>>3)<<11)|((g>>2)<<5)|(b>>3); raw.extend((v&255,v>>8))
 return lz4.block.compress(bytes(raw),store_size=False,mode='default',compression=0)

def asm(path,out):
 data=nwi(path); open(out,'w').write('.section .rodata.eadk_app_icon,"a",%progbits\n.global eadk_app_icon\neadk_app_icon:\n.incbin "'+pathlib.Path(out).with_suffix('.nwi').name+'"\n')
 pathlib.Path(out).with_suffix('.nwi').write_bytes(data)
 return len(data)
import pathlib
