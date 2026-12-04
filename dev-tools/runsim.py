import sys
from lupa.lua51 import LuaRuntime
d=sys.argv[1]
fresh = len(sys.argv)>2 and sys.argv[2]=='fresh'
lua=LuaRuntime(unpack_returned_tuples=True)
lua.execute(open('/home/claude/tools/wowsim.lua',encoding='utf-8').read())
ns=lua.eval('{}')
loader=lua.eval('function(src, name, ns) local f, e = loadstring(src, name); if not f then error(e) end; return f("ChatFR", ns) end')
if not fresh:
    # SavedVariables like Yohann's (mode local + replace)
    lua.execute('ChatFRDB = { enabled=true, mode="local", replacechat=true, journal=true, combatlog=true, theme="Waymark", linktips=true, skipfr=true, skipme=true, setupShown=true, v18=true, lastVer="1.9", tradNotice="1.9.4" }; ChatFRJournal = {}')
for f in ["Dictionary.lua","Vocabulary.lua","Vocabulary2.lua","Vocabulary3.lua","Vocabulary4.lua","FrToEn.lua","Bridge.lua","ChatFR.lua"]:
    try: loader(open(d+'/'+f,encoding='utf-8').read(), f, ns)
    except Exception as e: print('LOAD ERROR', f, e)
L=lua.eval
fire=L('SIM_fire'); slash=L('SIM_slash'); timers=L('SIM_timers')
fire('ADDON_LOADED','ChatFR'); fire('ADDON_LOADED','Blizzard_CombatLog')
fire('PLAYER_LOGIN'); fire('PLAYER_ENTERING_WORLD', True, False); timers(); timers()
chat=[('CHAT_MSG_CHANNEL','LF Portal from IF to DARNASSUSS','Kexo-Forever','',"2. Commerce - Français 41",'Kexo','',2,2,'Commerce','',0,'Player-1-1'),
      ('CHAT_MSG_GUILD','cc','Mya-Forever','','','Mya','',0,0,'','',0,'Player-1-2'),
      ('CHAT_MSG_WHISPER','hi how are you','Krypexx98-Forever','','','Krypexx98','',0,0,'','',0,'Player-1-3'),
      ('CHAT_MSG_SAY','anyone [[39] Get Me Out of Here! (6132)] ?','Big-Forever','','','Big','',0,0,'','',0,'Player-1-4'),
      ('CHAT_MSG_SYSTEM','|Hplayer:Mya|h[Mya]|h vient de se connecter.'),
      ('CHAT_MSG_CHANNEL','BANDA ZLIH BUREKA REGRUTUJE! 200+ članova','Pushi-Forever','',"2. Commerce - Français 41",'Pushi','',2,2,'Commerce','',0,'Player-1-5'),
      ('CHAT_MSG_LOOT','Vous recevez le butin : [Etoffe de soie].'),('CHAT_MSG_COMBAT_XP_GAIN','X meurt, vous gagnez 376 points d\'expérience.')]
for c in chat: fire(*c)
timers()
# combat log copy
L('function() if COMBATLOG == nil then COMBATLOG = ChatFrame2 end; ChatFrame2:AddMessage("Votre Boule de feu touche X 266 (Feu).",1,1,1); ChatFrame1:AddMessage("Ligne du tchat de WoW",1,1,1) end')()
for m in ["", "menu", "mode", "trad", "journal", "journal ?", "clear", "pont", "hide", "show", "help", "xyz"]:
    slash('CHATFR', m); timers()
for m in ["je m'appelle yohann j'ai 39 ans", "/g salut tout le monde", "/w Krypexx98 salut ça va", "/gr on y va", "/2 vends sac", "/r merci", "/zz test"]:
    slash('CHATFREN', m); timers()
n=L('SIM_clickall')(3); timers(); n2=L('SIM_clickall')(2); timers()
err, missing, nframes, reloads = L('SIM_report')()
print('cadres crees:', nframes, '| scripts declenches:', n+n2, '| ReloadUI:', reloads)
errs=list(err.values())
print('ERREURS:', len(errs))
seen=set()
for e in errs:
    if e not in seen: seen.add(e); print('  -', e[:300])
miss=sorted(missing.items(), key=lambda x:-x[1])
print('GLOBALS INCONNUS (bouchons):', ', '.join(f"{k}" for k,v in miss))
