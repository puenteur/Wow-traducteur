import sys
from lupa.lua51 import LuaRuntime
d=sys.argv[1]
lua=LuaRuntime(unpack_returned_tuples=True)
ns=lua.eval('{}')
fn=lua.eval('function(src, ns) local f=assert(loadstring(src)); return f("ChatFR", ns) end')
fn(open(d+'/FrToEn.lua',encoding='utf-8').read(), ns)
for line in sys.stdin:
    line=line.rstrip('\n')
    if line: print(line); print('   -> '+ns.FrToEn(line))
