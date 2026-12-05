import sys, re
from lupa.lua51 import LuaRuntime
d = sys.argv[1]
lua = LuaRuntime(unpack_returned_tuples=True)
ns = lua.eval('{}')
for f in ["Dictionary.lua","Vocabulary.lua","Vocabulary2.lua","Vocabulary3.lua","Vocabulary4.lua"]:
    lua.execute(open(d+'/'+f,encoding='utf-8').read().replace('local _, ns = ...','local _, ns = ...') , ) if False else None
    fn = lua.eval('function(src, ns) local f=assert(loadstring(src)); return f("ChatFR", ns) end')
    fn(open(d+'/'+f,encoding='utf-8').read(), ns)
src = open(d+'/ChatFR.lua',encoding='utf-8').read()
cut = src.index('local function Filter(self, event, msg, ...)')
head = src[:cut]
lua.execute('ChatFRDB={enabled=true, common=true}')
fn = lua.eval('function(src, ns) local f=assert(loadstring(src)); return f("ChatFR", ns) end')
fn(head, ns)
tr = ns.Translate
for line in sys.stdin:
    line=line.rstrip('\n')
    if not line: continue
    out = tr(line)[0]
    print(line); print('   -> '+out)
