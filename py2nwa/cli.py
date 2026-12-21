import argparse,pathlib,sys,os,subprocess,struct
from .build import main as build_main, verify

def main(argv=None):
 p=argparse.ArgumentParser(prog='py2nwa');s=p.add_subparsers(dest='cmd',required=True)
 b=s.add_parser('build');b.add_argument('project');b.add_argument('-o','--output',required=True);b.add_argument('--name');b.add_argument('--icon');b.add_argument('--backend',choices=['auto','gcc','zig'],default='auto')
 sim=s.add_parser('sim');sim.add_argument('project');sim.add_argument('--png',default='screenshot.png');sim.add_argument('--keys',default='')
 ck=s.add_parser('check');ck.add_argument('nwa')
 a=p.parse_args(argv)
 if a.cmd=='build':
  args=[a.project,'-o',a.output,'--backend',a.backend]
  if a.name:args+=['--name',a.name]
  if a.icon:args+=['--icon',a.icon]
  sys.argv=['py2nwa-build']+args;build_main()
 elif a.cmd=='check':
  try: verify(a.nwa)
  except (OSError,ValueError,IndexError,struct.error) as e: p.error(str(e))
 else:
  simulator=pathlib.Path(__file__).resolve().parent/'simulator'/'run.py'; env=os.environ.copy();env['PYTHONPATH']=str(simulator.parent);subprocess.run([sys.executable,str(simulator),a.project,'--png',a.png,'--keys',a.keys],check=True,env=env)
if __name__=='__main__':main()
