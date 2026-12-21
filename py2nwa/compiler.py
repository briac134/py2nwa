"""AST-based static subset compiler for Python projects targeting EADK."""
import ast, json, pathlib

class CompileError(ValueError): pass

class Transpiler:
    def __init__(self, source, name='Python app', filename='main.py', modules=None):
        self.source=source; self.name=name; self.filename=filename; self.tree=ast.parse(source, filename=filename); self.modules=modules or {}; self.globals={}; self.funcs=[]; self.body=[]; self.ind=0; self.declared=set()
    def err(self,n,msg): raise CompileError(f'{self.filename}:{getattr(n,"lineno",1)}: {msg}')
    def cstr(self,s): return json.dumps(s,ensure_ascii=True)
    def expr(self,n):
        if isinstance(n,ast.Constant):
            if isinstance(n.value,bool): return '1' if n.value else '0'
            if isinstance(n.value,(int,float)): return repr(n.value)
            if isinstance(n.value,str): return self.cstr(n.value)
            if n.value is None: return '0'
        if isinstance(n,ast.Attribute) and isinstance(n.value,ast.Name):
            if n.value.id=='ion' and n.attr.startswith('KEY_'):
                keys={'KEY_LEFT':0,'KEY_UP':1,'KEY_DOWN':2,'KEY_RIGHT':3,'KEY_OK':4,'KEY_BACK':5,'KEY_HOME':6,'KEY_EXE':52}
                if n.attr in keys:return str(keys[n.attr])
                self.err(n,'unsupported ion key constant')
        if isinstance(n,ast.Name):
            if n.id in ('True','False'): return '1' if n.id=='True' else '0'
            return n.id
        if isinstance(n,ast.List): return '{'+','.join(self.expr(x) for x in n.elts)+'}'
        if isinstance(n,ast.Subscript): return f'{self.expr(n.value)}[{self.expr(n.slice)}]'
        if isinstance(n,ast.UnaryOp): return f'({"-" if isinstance(n.op,ast.USub) else "!" if isinstance(n.op,ast.Not) else "+"}{self.expr(n.operand)})'
        if isinstance(n,ast.BinOp):
            if isinstance(n.op,ast.Add) and isinstance(n.left,ast.Constant) and isinstance(n.left.value,str): return 'py_concat('+self.expr(n.left)+','+self.expr(n.right)+')'
            op={ast.Add:'+ ',ast.Sub:'-',ast.Mult:'*',ast.Div:'/',ast.FloorDiv:'/',ast.Mod:'%',ast.Pow:'powf('}.get(type(n.op))
            if isinstance(n.op,ast.Pow): return f'powf({self.expr(n.left)},{self.expr(n.right)})'
            if not op: self.err(n,'unsupported arithmetic operator')
            return f'({self.expr(n.left)} {op} {self.expr(n.right)})'
        if isinstance(n,ast.BoolOp): return '('+(' && ' if isinstance(n.op,ast.And) else ' || ').join(self.expr(x) for x in n.values)+')'
        if isinstance(n,ast.Compare):
            ops={ast.Eq:'==',ast.NotEq:'!=',ast.Lt:'<',ast.LtE:'<=',ast.Gt:'>',ast.GtE:'>='}
            pieces=[]; left=n.left
            for op,right in zip(n.ops,n.comparators):
                if type(op) not in ops: self.err(n,'unsupported comparison')
                pieces.append(f'({self.expr(left)} {ops[type(op)]} {self.expr(right)})'); left=right
            return '('+' && '.join(pieces)+')'
        if isinstance(n,ast.Call):
            f=n.func; args=[self.expr(x) for x in n.args]
            if isinstance(f,ast.Name):
                if f.id=='range': return 'range'
                if f.id in ('int','float','bool'): return args[0] if args else '0'
                if f.id=='str': return f'py_intstr({args[0]})'
                if f.id=='len': return f'({args[0]}_len)'
                return f'{f.id}('+','.join(args)+')'
            if isinstance(f,ast.Attribute) and isinstance(f.value,ast.Name):
                mod,fn=f.value.id,f.attr
                if mod=='kandinsky':
                    if fn=='color' and len(args)>=3: return f'((eadk_color_t)(((({args[0]})&248)<<8)|((({args[1]})&252)<<3)|((({args[2]})&248)>>3)))'
                    mapping={'get_pixel':'py_get_pixel','set_pixel':'py_set_pixel','fill_rect':'py_fill_rect','draw_string':'py_draw_string'}
                    if fn in mapping: return mapping[fn]+'('+','.join(args)+')'
                if mod=='ion' and fn=='keydown': return f'py_keydown({args[0]})'
                if mod=='time' and fn=='sleep': return f'eadk_timing_msleep((uint32_t)({args[0]}*1000))'
                if mod=='time' and fn=='monotonic': return '(eadk_timing_millis()/1000.0f)'
                if mod=='random' and fn in ('randint','randrange','random','choice'): return f'py_{fn}('+','.join(args)+')'
                if mod=='math' and fn in ('sqrt','sin','cos','tan','floor','ceil','fabs'): return f'{fn}f('+','.join(args)+')'
                if fn in self.modules.get(mod,[]): return f'{mod}_{fn}('+','.join(args)+')'
                return f'{mod}_{fn}('+','.join(args)+')'
        if isinstance(n,ast.IfExp): return f'({self.expr(n.test)}?{self.expr(n.body)}:{self.expr(n.orelse)})'
        self.err(n,'unsupported expression '+type(n).__name__)
    def block(self, nodes):
        out=[]
        for n in nodes: out.extend(self.stmt(n))
        return out
    def stmt(self,n):
        p='  '*self.ind
        if isinstance(n,ast.Expr):
            if isinstance(n.value,ast.Constant) and isinstance(n.value.value,str): return []
            return [p+self.expr(n.value)+';']
        if isinstance(n,ast.Assign):
            v=n.value
            if len(n.targets)!=1: self.err(n,'chained assignment not supported')
            target=n.targets[0]
            if isinstance(target,ast.Name) and isinstance(v,ast.List):
                self.declared.add(target.id); return [p+f'static int {target.id}[{max(1,len(v.elts))}]={{'+','.join(self.expr(x) for x in v.elts)+'};']
            if isinstance(target,ast.Name) and isinstance(v,ast.BinOp) and isinstance(v.op,ast.Mult) and isinstance(v.left,ast.List) and isinstance(v.right,ast.Constant) and isinstance(v.right.value,int) and v.right.value>0:
                self.declared.add(target.id); size=v.right.value; init=','.join(self.expr(x) for x in v.left.elts) or '0'; return [p+f'static int {target.id}[{size}]={{'+init+'};']
            if isinstance(target,ast.Name) and target.id not in self.declared:
                self.declared.add(target.id); return [p+'int '+target.id+' = '+self.expr(v)+';']
            return [p+self.expr(target)+' = '+self.expr(v)+';']
        if isinstance(n,ast.AugAssign):
            op={ast.Add:'+ ',ast.Sub:'-',ast.Mult:'*',ast.FloorDiv:'/',ast.Mod:'%'}
            return [p+f'{self.expr(n.target)} {op.get(type(n.op),"+")}= {self.expr(n.value)};']
        if isinstance(n,ast.Return): return [p+'return'+(' '+self.expr(n.value) if n.value else '')+';']
        if isinstance(n,ast.If):
            self.ind+=1; a=self.block(n.body); self.ind-=1; o=[p+f'if ({self.expr(n.test)}) {{']+a+[p+'}']
            if n.orelse:
                # elif flattened as else-if when single If
                if len(n.orelse)==1 and isinstance(n.orelse[0],ast.If):
                    nested=self.stmt(n.orelse[0]); o[-1]=p+'} else '+nested[0].lstrip(); o.extend(nested[1:])
                else:
                    self.ind+=1; b=self.block(n.orelse); self.ind-=1; o[-1]=p+'} else {'; o+=b+[p+'}']
            return o
        if isinstance(n,ast.While):
            self.ind+=1; b=self.block(n.body); self.ind-=1; return [p+f'while ({self.expr(n.test)}) {{']+b+[p+'}']
        if isinstance(n,ast.For):
            if not isinstance(n.target,ast.Name) or not isinstance(n.iter,ast.Call) or not isinstance(n.iter.func,ast.Name) or n.iter.func.id!='range': self.err(n,'for loops must use for name in range(...)')
            args=[self.expr(x) for x in n.iter.args]; start=args[0] if len(args)>1 else '0'; stop=args[1] if len(args)>1 else args[0]; step=args[2] if len(args)>2 else '1'; var=n.target.id
            self.ind+=1;b=self.block(n.body);self.ind-=1
            return [p+f'for (int {var}={start}; ({step}>0 ? {var}<{stop} : {var}>{stop}); {var}+={step}) {{']+b+[p+'}']
        if isinstance(n,ast.Break): return [p+'break;']
        if isinstance(n,ast.Continue): return [p+'continue;']
        if isinstance(n,ast.Pass): return []
        if isinstance(n,(ast.Import,ast.ImportFrom)): return []
        if isinstance(n,ast.FunctionDef):
            args=', '.join('int '+a.arg for a in n.args.args) or 'void'; rt='int' if any(isinstance(x,ast.Return) and x.value for x in ast.walk(n)) else 'void'
            old=self.declared; self.declared={a.arg for a in n.args.args}; self.ind+=1;b=self.block(n.body);self.ind-=1; self.declared=old
            self.funcs.append(f'{rt} {n.name}({args}) {{\n'+'\n'.join(b)+'\n}')
            return []
        self.err(n,'unsupported statement '+type(n).__name__)
    def run(self):
        self.body=self.block(self.tree.body)
        funcs='\n'.join(self.funcs)
        return f'''#include <eadk.h>\n#include <stdint.h>\n#include <stdbool.h>\n{self.metadata()}\n{self.runtime()}\n{funcs}\nint main(void) {{\n eadk_display_push_rect_uniform(eadk_screen_rect, eadk_color_white);\n{chr(10).join(self.body)}\n return 0;\n}}\n'''
    def metadata(self):
        return f'const char eadk_app_name[] __attribute__((section(".rodata.eadk_app_name")))={self.cstr(self.name)};\nconst uint32_t eadk_api_level __attribute__((section(".rodata.eadk_api_level")))=0;'
    def runtime(self):
        return '''static char py_string_buf[128];
static char py_int_buf[16];
static inline const char *py_intstr(int v){int i=15;py_int_buf[i]=0;int neg=v<0;if(neg)v=-v;do{py_int_buf[--i]='0'+v%10;v/=10;}while(v&&i>1);if(neg)py_int_buf[--i]='-';return py_int_buf+i;}
static inline const char *py_concat(const char*a,const char*b){size_t i=0;while(a[i]&&i<60){py_string_buf[i]=a[i];i++;}size_t j=0;while(b[j]&&i<126){py_string_buf[i++]=b[j++];}py_string_buf[i]=0;return py_string_buf;}
static inline eadk_color_t py_color(int r,int g,int b){return ((r&248)<<8)|((g&252)<<3)|((b&248)>>3);}
static inline void py_fill_rect(int x,int y,int w,int h,eadk_color_t c){eadk_display_push_rect_uniform((eadk_rect_t){x,y,w,h},c);}
static inline void py_set_pixel(int x,int y,eadk_color_t c){py_fill_rect(x,y,1,1,c);}
static inline int py_get_pixel(int x,int y){eadk_color_t c=0;eadk_display_pull_rect((eadk_rect_t){x,y,1,1},&c);return c;}
static inline void py_draw_string(const char*s,int x,int y,eadk_color_t c){eadk_display_draw_string(s,(eadk_point_t){x,y},true,c,eadk_color_white);}
static inline int py_keydown(int k){return eadk_keyboard_key_down(eadk_keyboard_scan(),(eadk_key_t)k);}
static inline int py_randint(int a,int b){return a+(int)(eadk_random()%(uint32_t)(b-a+1));}
static inline int py_randrange(int a,int b){return py_randint(a,b-1);}
static inline float py_random(void){return eadk_random()/4294967295.0f;}
static inline int py_choice(int *a){return a[eadk_random()%3];}'''

def transpile(source,name='Python app',filename='main.py',modules=None):
    return Transpiler(source,name,filename,modules).run()
