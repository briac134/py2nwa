import argparse, pathlib, subprocess, shutil, sys, os, struct
from .compiler import transpile

PACKAGE_DIR = pathlib.Path(__file__).resolve().parent
REQ={'.rodata.eadk_app_name','.rodata.eadk_api_level','.rodata.eadk_app_icon'}


def elf_info(path):
    b=pathlib.Path(path).read_bytes()
    if b[:4]!=b'\x7fELF' or b[4]!=1 or b[5]!=1: raise ValueError('expected ELF32 little-endian NWA')
    shoff=struct.unpack_from('<I',b,32)[0]; shentsize,shnum,shstrndx=struct.unpack_from('<HHH',b,46)
    sh=[]
    for i in range(shnum): sh.append(struct.unpack_from('<IIIIIIIIII',b,shoff+i*shentsize))
    st=sh[shstrndx]; names=b[st[4]:st[4]+st[5]]
    def sname(off):
        e=names.find(b'\0',off); return names[off:e].decode(errors='replace')
    sections={sname(x[0]):x for x in sh}
    undefined=[]
    for s in sh:
        if s[1]==2: # SHT_SYMTAB
            link=s[6]; strings=sh[link]; sttab=b[strings[4]:strings[4]+strings[5]]
            for off in range(s[4],s[4]+s[5],s[9]):
                no, val, size, info, other, ndx=struct.unpack_from('<IIIBBH',b,off)
                if not ndx and no:
                    end=sttab.find(b'\0',no); name=sttab[no:end].decode(errors='replace')
                    if name: undefined.append(name)
    missing=REQ-set(sections)
    return sections, sorted(set(undefined)), missing


def verify(path):
    sections, undefined, missing=elf_info(path)
    bad=[x for x in undefined if not x.startswith('eadk_')]
    if missing or bad: raise ValueError('invalid NWA: missing sections='+str(sorted(missing))+'; non-EADK undefined='+str(bad))
    print('Sections:', ', '.join(sorted(REQ)))
    print('Undefined symbols:', ', '.join(undefined) if undefined else '(none)')


def main(argv=None):
 p=argparse.ArgumentParser();p.add_argument('project');p.add_argument('-o','--output',required=True);p.add_argument('--name');p.add_argument('--icon');p.add_argument('--backend',choices=['auto','gcc','zig'],default='auto');a=p.parse_args(argv)
 proj=pathlib.Path(a.project).resolve(); out=pathlib.Path(a.output).resolve(); out.parent.mkdir(parents=True,exist_ok=True); wd=proj/'.py2nwa-build';wd.mkdir(exist_ok=True)
 gcc=shutil.which('arm-none-eabi-gcc'); zig=shutil.which('zig')
 if not zig:
  try: import ziglang; zig=[sys.executable,'-m','ziglang']
  except ImportError: zig=None
 backend=a.backend
 if backend=='auto': backend='gcc' if gcc else 'zig' if zig else ''
 if backend=='gcc' and not gcc:p.error('arm-none-eabi-gcc not found')
 if backend=='zig' and not zig:p.error('ziglang missing; pip install ziglang')
 if not backend:p.error('no ARM GCC or Zig backend available')
 icon=pathlib.Path(a.icon).resolve() if a.icon else PACKAGE_DIR/'assets'/'icon.png'; nm=a.name or proj.name
 extra=sorted(x.name for x in proj.glob('*.py') if x.name!='main.py')
 if extra: p.error('multi-file imports are unsupported; project must contain only main.py (found '+', '.join(extra)+')')
 src=(proj/'main.py').read_text(); c=transpile(src,nm,str(proj/'main.py'))
 (wd/'eadk.h').write_bytes((PACKAGE_DIR/'runtime'/'eadk.h').read_bytes()); (wd/'main.c').write_text(c)
 from .icon import nwi
 iconbytes=nwi(icon);(wd/'icon.nwi').write_bytes(iconbytes)
 (wd/'icon.S').write_text('.section .rodata.eadk_app_icon,"a",%progbits\n.global eadk_app_icon\neadk_app_icon:\n.incbin "icon.nwi"\n')
 cpu='cortex_m7' if backend=='zig' else 'cortex-m7'
 common=['-mcpu='+cpu,'-mthumb','-mfpu=fpv5-sp-d16','-mfloat-abi=hard','-Os','-ffreestanding','-nostdlib','-fPIE','-fno-builtin','-fno-unwind-tables','-fno-asynchronous-unwind-tables','-fno-exceptions','-ffunction-sections','-fdata-sections','-I'+str(wd)]
 if backend=='gcc':
  cmd=[gcc]+common+['-c',str(wd/'main.c'),'-o',str(wd/'main.o')]
  subprocess.run(cmd,check=True)
  subprocess.run([gcc,'-mcpu=cortex-m7','-mthumb','-c',str(wd/'icon.S'),'-o',str(wd/'icon.o')],check=True)
  subprocess.run([gcc,'-nostdlib','-r','-Wl,-e,main',str(wd/'main.o'),str(wd/'icon.o'),'-o',str(out)],check=True)
 else:
  z=zig if isinstance(zig,list) else [zig]
  target=['-target','thumb-freestanding-eabihf']
  subprocess.run(z+['cc']+target+common+['-c',str(wd/'main.c'),'-o',str(wd/'main.o')],check=True)
  subprocess.run(z+['cc']+target+['-mcpu=cortex_m7' if backend=='zig' else '-mcpu=cortex-m7','-c',str(wd/'icon.S'),'-o',str(wd/'icon.o')],check=True,cwd=wd)
  subprocess.run(z+['ld.lld','-r','-m','armelf','-e','main','-o',str(out),str(wd/'main.o'),str(wd/'icon.o')],check=True)
 verify(out)
 print(f'Built {out} using {backend}; {out.stat().st_size} bytes; icon NWI {len(iconbytes)} bytes')
if __name__=='__main__':main()
