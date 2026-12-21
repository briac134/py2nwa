import argparse,os,runpy,sys,pathlib
p=argparse.ArgumentParser();p.add_argument('project');p.add_argument('--png',default='screenshot.png');p.add_argument('--keys',default='');a=p.parse_args();os.environ['PY2NWA_KEYS']=a.keys
base=pathlib.Path(__file__).resolve().parent
sys.path[:0]=[str(base),str(pathlib.Path(a.project).resolve())]
runpy.run_path(str(pathlib.Path(a.project).resolve()/'main.py'),run_name='__main__')
import kandinsky;kandinsky.save(a.png);print('PNG:',a.png)
