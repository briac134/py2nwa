import os
KEY_LEFT,KEY_UP,KEY_DOWN,KEY_RIGHT,KEY_OK,KEY_BACK=0,1,2,3,4,5
_script=[x.strip().upper() for x in os.environ.get('PY2NWA_KEYS','').split(',') if x.strip()]; _i=0
_names={'LEFT':KEY_LEFT,'UP':KEY_UP,'DOWN':KEY_DOWN,'RIGHT':KEY_RIGHT,'OK':KEY_OK,'BACK':KEY_BACK}
def keydown(key):
 global _i
 if _i<len(_script):
  k=_names.get(_script[_i],-1); _i+=1; return k==key
 return key==KEY_BACK
