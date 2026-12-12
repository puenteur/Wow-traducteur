-- ChatFR : annote le tchat avec la traduction francaise des abreviations
-- courantes, et active /chatlog pour le programme compagnon (translator.py).

local ADDON_NAME, ns = ...
-- Langue de l'addon : celle du jeu. WoW en francais -> francais, sinon anglais.
-- /cfr lang en | fr | auto force la langue (pour tester sans changer la langue du jeu), apres /reload.
local function IsEN()
  local forced = ChatFRDB and ChatFRDB.lang
  if forced == "en" then return true elseif forced == "fr" then return false end
  return not (GetLocale and GetLocale() == "frFR")
end
local function L(fr, en) if IsEN() then return en end return fr end
ns.L, ns.IsEN = L, IsEN
-- lien direct du traducteur (rappel dans les reglages, annonce, /cfr trad)
local TRAD_URL = "github.com/puenteur/Wow-traducteur/releases/latest/download/WoW-Traducteur.zip"

-- Mots qui existent aussi en francais : jamais annotes seuls.
local FRENCH = {}
for w in ([[a an on as or me but de mine port sec tour camp base bar bars mail cap
rare common normal magic balance arms combat rage mana pet boss ah fin son plan place four main]]):gmatch("%S+") do
  FRENCH[w] = true
end

-- Petits mots anglais courants : annotes seulement si /cfr mots est actif.
local COMMON = {}
for w in ([[the i and if then else in at of to for from by like than that this these those
it its their they them we us our you your yours he his him she her hers my myself so with
within about around near close far under above below over into onto through across toward
towards away off out up down here there left right back is are was were be do does did
have has had can could would should will must not no yes yeah yep yup yea ye nope nah ok
okay kk alright fine sure true correct well dont don't doesnt doesn't didnt didn't isnt
isn't arent aren't wasnt wasn't werent weren't havent haven't hasnt hasn't wouldnt
wouldn't couldnt couldn't shouldnt shouldn't cant can't cannot won't wont lets let's
ill i'll ive i've id i'd im i'm youre you're we're]]):gmatch("%S+") do
  COMMON[w] = true
end

-- Dictionnaire : "expression=traduction", charge depuis Dictionary.lua
local DICT, MAXN, FRSUB = {}, 1, {}
local SAME = {}   -- 2.0.6 : mots identiques dans les deux langues (mage=mage) : "mages" n'est pas "mag" + es
-- 2.0.6 : termes du jeu (dictionnaire WoW, Dictionary.lua) : traduits meme ecrits avec une Majuscule
ns.GAME = {}
for line in ((ns.RAW or "") .. "\n" .. (ns.RAW4 or "")):gmatch("[^\r\n]+") do
  local k = line:match("^([^=%-][^=]-)=")
  if k and not k:find(" ") then ns.GAME[k:lower()] = true end
end
for line in ((ns.RAW or "") .. "\n" .. (ns.RAW2 or "") .. "\n" .. (ns.RAW3 or "") .. "\n" .. (ns.RAW4 or "") .. "\n" .. (ns.RAW5 or "")):gmatch("[^\r\n]+") do
  if line:sub(1, 2) ~= "--" then
    local k, v = line:match("^(.-)=(.+)$")
    if k and v then
      k = k:lower()
      local words = select(2, k:gsub("%S+", ""))
      if words <= 1 and FRENCH[k] and k ~= v:lower() then FRSUB[k] = v end
      local skip = (words <= 1 and (FRENCH[k] or (#k < 2 and not COMMON[k]))) or k == v:lower()
      if words <= 1 and k == v:lower() then SAME[k] = true end
      if not skip then
        DICT[k] = v
        if words > MAXN then MAXN = words end
      end
    end
  end
end

local EVENTS = {
  "CHAT_MSG_SAY", "CHAT_MSG_YELL", "CHAT_MSG_EMOTE",
  "CHAT_MSG_PARTY", "CHAT_MSG_PARTY_LEADER",
  "CHAT_MSG_RAID", "CHAT_MSG_RAID_LEADER", "CHAT_MSG_RAID_WARNING",
  "CHAT_MSG_INSTANCE_CHAT", "CHAT_MSG_INSTANCE_CHAT_LEADER",
  "CHAT_MSG_GUILD", "CHAT_MSG_OFFICER",
  "CHAT_MSG_CHANNEL", "CHAT_MSG_WHISPER", "CHAT_MSG_BN_WHISPER",
  "CHAT_MSG_COMMUNITIES_CHANNEL",
}

local stats = { hit = 0, total = 0 }
local unknown = {}   -- mots non traduits du dernier message

-- Recherche d'un mot seul : exact, puis sans 's, pluriel, -ing, -ed
local function Lookup1(l)
  local t = DICT[l]
  if t then return t, l end
  local b = l:gsub("'s$", "")
  if b ~= l and DICT[b] then return DICT[b], b end
  if #l > 3 then
    if l:sub(-1) == "s" and SAME[l:sub(1, -2)] then return nil end   -- "mages", "tanks"... : deja bons
    local cands = {}
    if l:sub(-3) == "ies" then cands[#cands + 1] = l:sub(1, -4) .. "y" end
    if l:sub(-1) == "s" then cands[#cands + 1] = l:sub(1, -2) end   -- 2.0.6 : "-s" avant "-es"
    if l:sub(-2) == "es" then cands[#cands + 1] = l:sub(1, -3) end
    for _, c in ipairs(cands) do
      local ct = DICT[c]
      if ct and #c >= 3 then
        -- pluriel : on ajoute un "s" si c'est un seul mot simple
        if not ct:find("[%s/]") and not ct:find("[sxz]$") then ct = ct .. "s" end
        return ct, c
      end
    end
    local v = {}
    if l:sub(-3) == "ing" then
      local st = l:sub(1, -4)
      v = { st, st .. "e", (#st > 2 and st:sub(-1) == st:sub(-2, -2)) and st:sub(1, -2) or st }
    elseif l:sub(-2) == "ed" then
      local st = l:sub(1, -3)
      v = { st, l:sub(1, -2), (#st > 2 and st:sub(-1) == st:sub(-2, -2)) and st:sub(1, -2) or st }
    end
    for _, c in ipairs(v) do
      if #c >= 3 and DICT[c] then return DICT[c], c end
    end
  end
end

-- 2.0.6 : petits ajustements
-- mots en MAJUSCULES colles a un "/" : villes et emplacements ("SW/IF/Darnassus", "NECK/OH")
local SLASHCAP = { IF = "Forgefer", OH = "main gauche", MH = "main droite" }
-- noms propres a ne jamais traduire quand ils ont une Majuscule (Forever = le serveur)
local KEEPCAP = { forever = true }
-- 2.0.6 : avec une Majuscule (pas en debut de message) c'est un nom de lieu : "WTB Port IF --> Darn"
local CAPNAME = { darn = "Darnassus" }
-- 2.0.7 : en minuscules, ce n'est pas l'abreviation du jeu : "ah ok" (pas l'hotel des ventes), "bb" = bye bye
-- (pas Baie-du-Butin). En MAJUSCULES (AH, BB) : l'abreviation, comme avant. false = laisser tel quel.
local LOWERWORD = { ah = false, bb = "\195\160 plus" }
local IFNEAR = { port = true, portal = true, portals = true, ports = true, from = true, to = true, at = true, ["in"] = true }
-- caracteristiques collees a un nombre : "25agi", "15str", "65sp"
local STATSUF = { agil = true, agi = true, str = true, int = true, sta = true, stam = true, spi = true, sp = true, ap = true,
                  heal = true, hp = true, mp = true, crit = true, def = true }
-- "the" devant un pluriel anglais -> "les"
local function PluralNext(l)
  if not l or #l < 4 or l:sub(-1) ~= "s" or l:find("ss$") or l:find("'s$") or l:find("us$") or l:find("is$") then return false end
  return DICT[l] ~= nil or DICT[l:sub(1, -2)] ~= nil or (l:find("es$") and DICT[l:sub(1, -3)] ~= nil)
end
-- francais : "de le" -> "du", "a les" -> "aux", "le ecran" -> "l'ecran"...
local function FrenchFix(t)
  -- d'abord l'elision ("le ecran" -> "l'ecran", "le hotel" -> "l'hotel"), puis "de le" -> "du", "a le" -> "au"
  t = t:gsub("%f[%a]([lL])[ea] (h\195\180tel)", "%1'%2")
  -- (pas apres un tiret : "remets-le en anglais" reste tel quel)
  t = (" " .. t):gsub("([^%-%a'])([lL][ea]) ([aeiouyAEIOUY\195])", function(p, a, v) return p .. a:sub(1, 1) .. "'" .. v end)
  t = t:gsub("([^%-%a'])([dD]e) ([aeiouyAEIOUY])", function(p, a, v) return p .. a:sub(1, 1) .. "'" .. v end):sub(2)
  t = t:gsub("%f[%a]le le ", "le "):gsub("%f[%a]la la ", "la "):gsub("%f[%a]les les ", "les ")   -- "the highest" -> "le le plus haut"
  t = t:gsub("%f[%a]de le ", "du "):gsub("%f[%a]de les ", "des "):gsub("\195\160 le ", "au "):gsub("\195\160 les ", "aux ")
  return t
end

-- 2.0.8 : majuscules russes -> minuscules (string.lower ne touche pas a l'alphabet cyrillique) :
-- "ЛФГ" se cherche comme "лфг" dans le dictionnaire
local function RuLower(w)
  if not w:find("[\208\209]") then return w end
  return (w:gsub("\208([\128-\175])", function(c)
    local b = c:byte()
    if b == 129 then return "\209\145" end                         -- Ё -> ё
    if b >= 144 and b <= 159 then return "\208" .. string.char(b + 32) end   -- А..П -> а..п
    if b >= 160 and b <= 175 then return "\209" .. string.char(b - 32) end   -- Р..Я -> р..я
    return "\208" .. c
  end))
end

-- Annote un morceau de texte (sans liens) : plus longue expression d'abord
local function AnnotateChunk(chunk, sub)
  local toks = {}
  for st, w, en in chunk:gmatch("()([%w'\128-\255]+)()") do   -- 2.0.6 : lettres accentuees = dans le mot
    local prev = toks[#toks]
    local sep = prev and chunk:sub(prev.e, st - 1) or ""
    toks[#toks + 1] = { s = st, e = en, l = RuLower(w:lower()), w = w,
      cap = (prev ~= nil and w:find("^%u%l+$") ~= nil and not sep:find("[%.!?]")) }
  end
  if #toks == 0 then return chunk end
  local out, last, i = {}, 1, 1
  while i <= #toks do
    local hitN, hitT
    for n = math.min(MAXN, #toks - i + 1), 1, -1 do
      local key
      if n == 1 then
        key = toks[i].l
      else
        local parts, ok = { toks[i].l }, true
        for k = i + 1, i + n - 1 do
          local sp = chunk:sub(toks[k - 1].e, toks[k].s - 1)
          if not (sp:match("^%s+$") or sp == "-") then
            ok = false
            break
          end
          parts[#parts + 1] = toks[k].l
        end
        if ok then key = table.concat(parts, " ") end
      end
      local t, kk
      local tk = toks[i]
      if n == 1 and SLASHCAP[tk.w] and (chunk:sub(tk.e, tk.e) == "/" or chunk:sub(tk.s - 1, tk.s - 1) == "/") then
        t, kk = SLASHCAP[tk.w], key           -- 2.0.6 : "SW/IF/Darnassus", "NECK/OH" (en majuscules, colle a un /)
      elseif n == 1 and tk.w == "IF" and ((toks[i - 1] and IFNEAR[toks[i - 1].l]) or chunk:sub(tk.e, tk.e + 3):find(">")
                                          or chunk:sub(math.max(1, tk.s - 4), tk.s - 1):find("[>@]")
                                          or (chunk:sub(tk.s - 1, tk.s - 1) == "(" and chunk:sub(tk.e, tk.e) == ")")) then
        t, kk = "Forgefer", key               -- "Port IF -->", "from IF", "IF > Darna", 2.0.9 : "(IF)" (pas "(si)")
      elseif n == 1 and key == "up" and #toks == 1 and chunk:find("^%s+[Uu][Pp][%s!.]*$") then
        t, kk = "dispo", key                  -- 2.0.7 : "[Transmutation d'arcanite] up" = dispo (pas "haut")
      elseif n == 1 and LOWERWORD[key] ~= nil and tk.w == key then
        if LOWERWORD[key] == false then break end
        t, kk = LOWERWORD[key], key
      elseif n == 1 and i > 1 and CAPNAME[key] and tk.w:find("^%u") then
        t, kk = CAPNAME[key], key
      elseif n == 1 and KEEPCAP[key] and tk.w:find("^%u") then
        break                                 -- 2.0.6 : "Forever" = le serveur, jamais traduit
      elseif n == 1 and sub and (key == "a" or key == "an") then
        t, kk = "un", key
      elseif n == 1 and sub and key == "the" and toks[i + 1] and PluralNext(toks[i + 1].l) then
        t, kk = "les", key                    -- 2.0.6 : "the materials" = les materiaux (pas "le")
      elseif n == 1 then
        t, kk = Lookup1(key)
        if not t and sub and FRSUB[key] then t, kk = FRSUB[key], key end
        if not t then                         -- 2.0.6 : "25agi", "15str", "65sp" -> "25 agilite"...
          local num, st = key:match("^(%d+)(%a+)$")
          if num and STATSUF[st] and DICT[st] then
            t, kk = num .. " " .. (DICT[st]:match("^(.-)%s*/") or DICT[st]), key
          end
        end
      else
        t, kk = DICT[key], key
      end
      if t and not (n == 1 and (COMMON[kk] or COMMON[key]) and not (sub or ChatFRDB.common)) then
        hitN, hitT = n, t
        break
      end
    end
    -- nom propre (majuscule en milieu de phrase) : on ne traduit que les vrais noms FR
    -- 2.0.6 : sauf les termes du jeu ("Enchant Gloves - Skinning" : Skinning = depecage, pas un nom)
    if hitN == 1 and sub and toks[i].cap and not hitT:find("^%u") and not (ns.GAME and ns.GAME[toks[i].l]) then
      hitN = nil
    end
    if hitN then
      if sub then stats.hit = stats.hit + hitN; stats.total = stats.total + hitN end
      local lt = toks[i + hitN - 1]
      if sub then
        -- remplacement : on garde la 1re variante ("le/la/les" -> "le")
        local first = hitT:match("^(.-)%s*/%s*") or hitT
        out[#out + 1] = chunk:sub(last, toks[i].s - 1)
        out[#out + 1] = first
      else
        out[#out + 1] = chunk:sub(last, lt.e - 1)
        out[#out + 1] = " (=" .. hitT .. ")"
      end
      last = lt.e
      i = i + hitN
    else
      if sub then
        local tk = toks[i]
        -- 2.0.8 : "9def", "24hp", "70armor" (stats avec chiffres) ne comptent pas comme mots inconnus
        if not tk.cap and #tk.l >= 2 and not tk.l:find("%d") then
          stats.total = stats.total + 1
          if #tk.l >= 3 and tk.l:find("^%a[%a']*$") and not COMMON[tk.l] and not FRENCH[tk.l] then
            unknown[#unknown + 1] = tk.l
          end
        end
      end
      i = i + 1
    end
  end
  out[#out + 1] = chunk:sub(last)
  local res = table.concat(out)
  if sub then res = FrenchFix(res) end
  return res
end

-- 2.0.6 : lien de quete Questie ecrit en texte "[[39] Get Me Out of Here! (6132)]" : le nom de la quete
-- est remplace par son nom dans la langue du jeu (le jeu le donne grace au numero 6132)
local function QuestName(id)
  local q = C_QuestLog
  if not q then return nil end
  local name
  if q.GetTitleForQuestID then
    local ok, t = pcall(q.GetTitleForQuestID, id)
    if ok and type(t) == "string" and t ~= "" then name = t end
  end
  if not name and q.GetQuestInfo then
    local ok, t = pcall(q.GetQuestInfo, id)
    if ok and type(t) == "string" and t ~= "" then name = t end
  end
  -- pas encore connu du jeu : on le demande pour la prochaine fois
  if not name and q.RequestLoadQuestByID then pcall(q.RequestLoadQuestByID, id) end
  return name
end
local function QuestieFR(seg)
  local lvl, nm, id = seg:match("^%[%[([^%]]*)%] (.-) %((%d+)%)%]$")
  if not id then return seg end
  local fr = QuestName(tonumber(id))
  if not fr or fr == nm then return seg end
  return "[[" .. lvl .. "] " .. fr .. " (" .. id .. ")]"
end

-- Annote le texte en laissant intacts les liens (objets, joueurs, etc.)
-- 2.0.9 : adresse de site ("austere.online", "discord.gg/abc") : laissee telle quelle ("austere.en ligne" avant)
local TLD = {}
for w in ("com net org online gg io fr eu tv de uk co me app xyz be ch info link site club"):gmatch("%S+") do TLD[w] = true end
local function FindURL(text, pos)
  local from = pos
  while true do
    local s, e, tld = text:find("[%w][%w%-]*%.(%a+)[%w/%-%._]*", from)
    if not s then return nil end
    local dot = text:find(".", s, true)
    local t = text:sub(dot + 1):match("^%a+")
    if t and TLD[t:lower()] then return s, e end
    from = e + 1
  end
end

local function Annotate(text, sub)
  local out, pos = {}, 1
  while true do
    local s, e = text:find("|H.-|h.-|h", pos)
    local sb, eb = text:find("%b[]", pos)              -- [Objet] ecrit a la main : laisse tel quel
    if sb and (not s or sb < s) then s, e = sb, eb end
    local sa, ea = text:find("|[AT].-|[at]", pos)       -- 2.0.6 : icones (|A...|a, |T...|t) : jamais traduites
    if sa and (not s or sa < s) then s, e = sa, ea end
    local sg, eg = text:find("<%u[^<>%[%]|]-%a>", pos)  -- 2.0.6 : nom de guilde <The Salt Mine> : laisse tel quel
    if sg and (eg - sg) <= 40 and (not s or sg < s) then s, e = sg, eg end
    local su, eu = FindURL(text, pos)
    if su and (not s or su < s) then s, e = su, eu end
    local sn, en = text:find("|cn[^:]*:", pos)         -- nouveaux codes couleur ("|cnIQ2:")
    if sn and (not s or sn < s) then s, e = sn, en end
    local s2, e2 = text:find("|c%x%x%x%x%x%x%x%x", pos)
    local s3, e3 = text:find("|r", pos, true)
    if s2 and (not s or s2 < s) then s, e = s2, e2 end
    if s3 and (not s or s3 < s) then s, e = s3, e3 end
    local chunk = s and text:sub(pos, s - 1) or text:sub(pos)
    out[#out + 1] = AnnotateChunk(chunk, sub)
    if not s then break end
    local seg = text:sub(s, e)
    if sub and seg:sub(1, 2) == "[[" then
      local okQ, q = pcall(QuestieFR, seg)
      if okQ and q then seg = q end
    end
    out[#out + 1] = seg
    pos = e + 1
  end
  return table.concat(out)
end
ns.Annotate = Annotate

-- Version "traduite" : remplace les mots/expressions connus par leur equivalent FR
-- 2.0.6 : message en allemand ("Ich suche nach...") : pas de mot a mot ("die" n'est pas "mourir")
local GERMAN = {}
for w in ("ich mir mich meine meinen nach nicht und kann suche wir ist der das eine einen auch noch schon bitte danke gibt habe hab jemand bin"):gmatch("%S+") do GERMAN[w] = true end
local FOREIGN_CHARS = { "\196\141", "\196\135", "\197\161", "\197\190", "\196\145", "\197\130", "\196\133", "\196\153",
                        "\197\145", "\197\177", "\196\159", "\196\177", "\197\159", "\196\140", "\197\160", "\197\189" }
-- c caron, c aigu, s caron, z caron, d barre (serbe/croate), l barre, a/e ogonek (polonais), o/u double aigu
-- (hongrois), g breve, i sans point, s cedille (turc), C/S/Z caron majuscules
local SLAVIC = {}
for w in ("za je su smo sa od svih klasa ekipa aktivne aktivna regrutuje dobra trazimo igraca jest nie tak dla sie jak"):gmatch("%S+") do SLAVIC[w] = true end
local function LooksGerman(text)
  -- 2.0.6 : aussi les langues d'Europe de l'Est / turc (lettres speciales ou petits mots courants)
  for _, c in ipairs(FOREIGN_CHARS) do if text:find(c, 1, true) then return true end end
  local sl = 0
  for w in text:lower():gmatch("%a+") do
    if SLAVIC[w] then sl = sl + 1; if sl >= 3 then return true end end
  end
  local n = 0
  for w in text:lower():gmatch("%a+") do
    if GERMAN[w] then n = n + 1; if n >= 2 then return true end end
  end
  return false
end

local function Translate(text)
  stats.hit, stats.total = 0, 0
  unknown = {}
  if text:lower():match("^%s*cc+%s*[!%.]*%s*$") then return "coucou", 1, 1 end   -- 2.0.6 : "cc" seul = coucou
  if LooksGerman(text) then
    -- seulement les raccourcis du tchat ("/w me")
    return (text:gsub("/w me%f[%A]", "/chuchote-moi")), 0, 0
  end
  local out = Annotate(text, true)
  return out, stats.hit, stats.total
end
ns.Translate = Translate

-- Mots perso : /cfr add mot=traduction
local function AddWord(k, v)
  k = k:lower()
  if k == "" or v == "" or k == v:lower() then return false end
  DICT[k] = v
  local words = select(2, k:gsub("%S+", ""))
  if words > MAXN then MAXN = words end
  return true
end
ns.AddWord = AddWord

local LooksFrench   -- definie plus bas (detection simple d'un message en francais)

local function Filter(self, event, msg, ...)
  if not ChatFRDB or not ChatFRDB.enabled or not ChatFRDB.chatnotes then return false end
  if type(msg) ~= "string" then return false end
  -- Retail 12.x : certaines valeurs peuvent etre "secretes" (non lisibles)
  if issecretvalue and issecretvalue(msg) then return false end
  -- 2.0.6 : comme le traducteur, pas d'annotation sur tes propres messages ni sur ceux deja en francais
  local author = ...
  if ChatFRDB.skipme and type(author) == "string" and not (issecretvalue and issecretvalue(author))
     and UnitName and author:gsub("%-.*$", "") == UnitName("player") then
    return false
  end
  if ChatFRDB.skipfr and LooksFrench and LooksFrench(msg) then return false end
  local ok, new = pcall(Annotate, msg)
  if ok and new ~= msg then
    return false, new, ...
  end
  return false
end

for _, ev in ipairs(EVENTS) do
  ChatFrame_AddMessageEventFilter(ev, Filter)
end

local function Say(text)
  print("|cff33ccffChatFR|r: " .. text)
end

---------------------------------------------------------------------------
-- Fenetre ChatFR : copie annotee du tchat, deplacable et redimensionnable
---------------------------------------------------------------------------
local win, msgs, msgsC     -- msgsC : 2.0.6, onglet "Combat" (copie du journal de combat du jeu)
local curTab = "chat"

local function SavePos()
  local p, _, rp, x, y = win:GetPoint()
  ChatFRDB.pos = { p, rp, x, y, win:GetWidth(), win:GetHeight() }
end

local settingsPanel

-- 2.0.8 : police et contour du texte de la fenetre ChatFR (Reglages -> Police et couleurs)
local FONT_FACES = {
  { key = "jeu" },                                           -- police du tchat du jeu (par defaut)
  { key = "friz", file = "Fonts\\FRIZQT__.TTF", name = "Friz Quadrata" },
  { key = "arialn", file = "Fonts\\ARIALN.TTF", name = "Arial Narrow" },
  { key = "morpheus", file = "Fonts\\MORPHEUS.TTF", name = "Morpheus" },
  { key = "skurri", file = "Fonts\\skurri.ttf", name = "Skurri" },
}
local FONT_OUTLINES = { "", "OUTLINE", "THICKOUTLINE" }
local fontFamN = 0
ns.FONT_FACES, ns.FONT_OUTLINES = FONT_FACES, FONT_OUTLINES

local function ApplyFont()
  if not msgs or not ChatFontNormal or not ChatFontNormal.GetFont then return end
  local path, size, flags = ChatFontNormal:GetFont()
  local sz = (ChatFRDB and ChatFRDB.fontsize) or size or 14
  local face, fl = ChatFRDB and ChatFRDB.fontface, ChatFRDB and ChatFRDB.fontoutline
  local file
  for _, f in ipairs(FONT_FACES) do if f.key == face then file = f.file end end
  if not file and fl == nil then                 -- reglages d'origine : exactement comme avant
    if path then
      msgs:SetFont(path, sz, flags)
      if msgsC then msgsC:SetFont(path, sz, flags) end
    end
    return
  end
  if fl == nil then fl = flags or "" end
  file = file or path
  if not file then return end
  -- famille de polices : la police choisie pour l'alphabet latin, celles du jeu pour le russe et l'asie
  local obj
  if CreateFontFamily then
    local members = {}
    for _, a in ipairs({ "roman", "korean", "simplifiedchinese", "traditionalchinese", "russian" }) do
      local f = file
      if a ~= "roman" and ChatFontNormal.GetFontObjectForAlphabet then
        local ok, o = pcall(ChatFontNormal.GetFontObjectForAlphabet, ChatFontNormal, a)
        if ok and o and o.GetFont then f = o:GetFont() or f end
      end
      members[#members + 1] = { alphabet = a, file = f, height = sz, flags = fl }
    end
    fontFamN = fontFamN + 1
    local ok, o = pcall(CreateFontFamily, "ChatFRFont" .. fontFamN, members)
    if ok and o then obj = o end
  end
  for _, m in ipairs({ msgs, msgsC }) do
    if m then
      if obj then m:SetFontObject(obj) else m:SetFont(file, sz, fl) end
      if m.SetShadowOffset then m:SetShadowColor(0, 0, 0, 1); m:SetShadowOffset(1, -1) end
    end
  end
end

local function ResetPos()
  ChatFRDB.pos = nil
  win:ClearAllPoints()
  win:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 20, -120)
  win:SetSize(420, 240)
end

-- 2.0.6 : themes des fenetres de ChatFR (memes couleurs que les 12 themes du traducteur, fonds unis,
-- sans logo). Les textes enregistres dans "themed" prennent la couleur du theme.
local THEMES = {
  { "Sombre", bg = { 0.06, 0.08, 0.09 }, border = { 0.16, 0.20, 0.25 }, accent = { 0.12, 0.44, 0.62 }, fg = { 0.90, 0.90, 0.90 } },
  { "Alliance", bg = { 0.05, 0.10, 0.18 }, border = { 0.79, 0.64, 0.15 }, accent = { 0.79, 0.64, 0.15 }, fg = { 0.91, 0.93, 0.97 } },
  { "Horde", bg = { 0.09, 0.02, 0.02 }, border = { 0.69, 0.12, 0.09 }, accent = { 0.85, 0.25, 0.18 }, fg = { 0.96, 0.89, 0.86 } },
  { "Ombre", bg = { 0.02, 0.02, 0.02 }, border = { 0.23, 0.23, 0.23 }, accent = { 0.95, 0.95, 0.95 }, fg = { 0.95, 0.95, 0.95 } },
  { "Druide", bg = { 0.06, 0.10, 0.06 }, border = { 0.36, 0.54, 0.18 }, accent = { 0.45, 0.70, 0.25 }, fg = { 0.91, 0.95, 0.86 } },
  { "Arcane", bg = { 0.13, 0.04, 0.16 }, border = { 0.82, 0.38, 0.94 }, accent = { 0.82, 0.38, 0.94 }, fg = { 0.97, 0.90, 1.00 } },
  { "Sables", bg = { 0.23, 0.17, 0.08 }, border = { 0.91, 0.74, 0.33 }, accent = { 0.91, 0.74, 0.33 }, fg = { 1.00, 0.96, 0.85 } },
  { "Clair de lune", bg = { 0.10, 0.11, 0.15 }, border = { 0.75, 0.77, 0.86 }, accent = { 0.66, 0.68, 0.90 }, fg = { 0.93, 0.93, 0.97 } },
  { "Aurora", bg = { 0.05, 0.07, 0.15 }, border = { 0.15, 0.46, 0.44 }, accent = { 0.27, 0.95, 0.78 }, fg = { 0.95, 0.96, 1.00 } },
  { "Beacon", bg = { 0.00, 0.00, 0.00 }, border = { 0.50, 0.50, 0.50 }, accent = { 1.00, 0.83, 0.00 }, fg = { 1.00, 1.00, 1.00 } },
  { "Vellum", bg = { 0.94, 0.90, 0.81 }, border = { 0.35, 0.24, 0.13 }, accent = { 0.48, 0.14, 0.10 }, fg = { 0.16, 0.11, 0.07 } },
  { "Waymark", bg = { 0.10, 0.08, 0.06 }, border = { 0.79, 0.65, 0.42 }, accent = { 0.90, 0.73, 0.40 }, fg = { 0.96, 0.94, 0.90 } },
}
local themed, themedMuted, themedAccent = {}, {}, {}
local noticeFrame
local function CurTheme()
  local name = ChatFRDB and ChatFRDB.theme
  for _, th in ipairs(THEMES) do if th[1] == name then return th end end
  return THEMES[1]
end
local function ApplyTheme()
  local th = CurTheme()
  local bg, bd, ac, fg = th.bg, th.border, th.accent, th.fg
  local mu = { fg[1] * 0.6 + bg[1] * 0.4, fg[2] * 0.6 + bg[2] * 0.4, fg[3] * 0.6 + bg[3] * 0.4 }
  -- theme clair (Vellum) : seul le panneau de reglages prend le fond clair ; la fenetre du tchat et
  -- les nouveautes gardent un fond sombre (leurs textes sont clairs, aux couleurs du jeu)
  local light = (bg[1] + bg[2] + bg[3]) > 1.5
  local dbg = light and { 0, 0, 0 } or bg
  if ns.RethemeSettings then pcall(ns.RethemeSettings) end
  if noticeFrame and noticeFrame.SetBackdropColor then
    noticeFrame:SetBackdropColor(dbg[1], dbg[2], dbg[3], 0.95)
    noticeFrame:SetBackdropBorderColor(bd[1], bd[2], bd[3], 1)
  end
  if ns.RefreshTabs then pcall(ns.RefreshTabs) end
  if ns.RethemeMinimap then pcall(ns.RethemeMinimap) end
  if win and win.SetBackdropColor then
    win:SetBackdropColor(dbg[1], dbg[2], dbg[3], (ChatFRDB and ChatFRDB.alpha) or 0.92)
    win:SetBackdropBorderColor(bd[1], bd[2], bd[3], 0.9)
  end
  for _, fs in ipairs(themed) do fs:SetTextColor(fg[1], fg[2], fg[3]) end
  for _, fs in ipairs(themedMuted) do fs:SetTextColor(mu[1], mu[2], mu[3]) end
  for _, fs in ipairs(themedAccent) do fs:SetTextColor(ac[1], ac[2], ac[3]) end
end
ns.ApplyTheme = ApplyTheme

local function MakeCheck(parent, y, label, get, set)
  local ok, cb = pcall(CreateFrame, "CheckButton", nil, parent, "UICheckButtonTemplate")
  if not ok or not cb then
    cb = CreateFrame("CheckButton", nil, parent)
    cb:SetNormalTexture("Interface\\Buttons\\UI-CheckBox-Up")
    cb:SetPushedTexture("Interface\\Buttons\\UI-CheckBox-Down")
    cb:SetHighlightTexture("Interface\\Buttons\\UI-CheckBox-Highlight")
    cb:SetCheckedTexture("Interface\\Buttons\\UI-CheckBox-Check")
  end
  cb:SetSize(24, 24)
  cb:SetPoint("TOPLEFT", 8, y)
  local fs = cb:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  fs:SetPoint("LEFT", cb, "RIGHT", 2, 0)
  fs:SetText(label)
  themed[#themed + 1] = fs
  cb:SetChecked(get())
  cb:SetScript("OnClick", function(self) set(self:GetChecked() and true or false) end)
  ns.allChecks = ns.allChecks or {}
  ns.allChecks[#ns.allChecks + 1] = { cb, get }
  return cb
end

local function MakeSlider(parent, y, label, fmt, minv, maxv, step, get, set)
  local fs = parent:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  fs:SetPoint("TOPLEFT", 12, y)
  themed[#themed + 1] = fs
  local sl = CreateFrame("Slider", nil, parent)
  sl:SetOrientation("HORIZONTAL")
  sl:SetSize(190, 14)
  sl:SetPoint("TOPLEFT", 12, y - 16)
  local bg = sl:CreateTexture(nil, "BACKGROUND")
  bg:SetAllPoints()
  bg:SetColorTexture(1, 1, 1, 0.15)
  sl:SetThumbTexture("Interface\\Buttons\\UI-SliderBar-Button-Horizontal")
  sl:SetMinMaxValues(minv, maxv)
  sl:SetValueStep(step)
  if sl.SetObeyStepOnDrag then sl:SetObeyStepOnDrag(true) end
  sl:SetValue(get())
  fs:SetText(label .. L(" : ", ": ") .. string.format(fmt, get()))
  sl:SetScript("OnValueChanged", function(self, v)
    fs:SetText(label .. L(" : ", ": ") .. string.format(fmt, v))
    set(v)
  end)
  return sl
end

local function MakeButton(parent, y, label, onclick)
  local ok, b = pcall(CreateFrame, "Button", nil, parent, "UIPanelButtonTemplate")
  if not ok or not b then b = CreateFrame("Button", nil, parent) end
  b:SetSize(266, 22)
  b:SetPoint("TOPLEFT", 12, y)
  b:SetText(label)
  b:SetScript("OnClick", onclick)
  return b
end

local function BuildSettings(title, close)
  -- Roue de reglages (icone d'engrenage) dans la barre de titre
  local gear = CreateFrame("Button", nil, title)
  gear:SetSize(14, 14)
  gear:SetPoint("RIGHT", close, "LEFT", -4, 0)
  gear:SetNormalTexture("Interface\\Icons\\INV_Misc_Gear_01")
  gear:SetHighlightTexture("Interface\\Buttons\\ButtonHilight-Square")

  -- 2.0.6 : nouvelle fenetre de reglages : menu a gauche, page a droite, interrupteurs.
  -- Les rubriques affichees dependent du mode choisi (ChatFR seul / avec WoW Traducteur).
  local W, H, SB = 680, 440, 180
  local en = IsEN()
  local DISK = "Interface\\CHARACTERFRAME\\TempPortraitAlphaMask"   -- disque blanc (bouts arrondis)
  local P = CreateFrame("Frame", "ChatFRSettings", UIParent, "BackdropTemplate")
  settingsPanel = P
  P:SetSize(W, H)
  P:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
  P:SetFrameStrata("DIALOG")
  P:SetClampedToScreen(true)
  P:SetMovable(true)
  P:EnableMouse(true)
  P:RegisterForDrag("LeftButton")
  P:SetScript("OnDragStart", function(self) self:StartMoving() end)
  P:SetScript("OnDragStop", function(self) self:StopMovingOrSizing() end)
  P:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
  P:Hide()
  tinsert(UISpecialFrames, "ChatFRSettings")      -- Echap ferme la fenetre

  local skin = { side = {}, lines = {}, fg = {}, mu = {}, ac = {}, switches = {}, boxes = {}, menu = {} }

  -- ===== colonne de gauche =====
  local side = CreateFrame("Frame", nil, P)
  side:SetPoint("TOPLEFT", 1, -1)
  side:SetPoint("BOTTOMLEFT", 1, 1)
  side:SetWidth(SB)
  local sbg = side:CreateTexture(nil, "BACKGROUND")
  sbg:SetAllPoints()
  skin.side[#skin.side + 1] = sbg
  local sline = side:CreateTexture(nil, "BORDER")
  sline:SetPoint("TOPRIGHT")
  sline:SetPoint("BOTTOMRIGHT")
  sline:SetWidth(1)
  skin.lines[#skin.lines + 1] = sline

  local brand = side:CreateFontString(nil, "OVERLAY", "GameFontNormalHuge")
  brand:SetPoint("TOPLEFT", 20, -20)
  brand:SetText("ChatFR")
  skin.ac[#skin.ac + 1] = brand
  local brandSub = side:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  brandSub:SetPoint("TOPLEFT", brand, "BOTTOMLEFT", 1, -2)
  brandSub:SetText(L("Réglages", "Settings"))
  skin.mu[#skin.mu + 1] = brandSub
  local l1 = side:CreateTexture(nil, "BORDER")
  l1:SetPoint("TOPLEFT", 16, -70)
  l1:SetPoint("TOPRIGHT", -16, -70)
  l1:SetHeight(1)
  skin.lines[#skin.lines + 1] = l1

  -- bas de la colonne : mode choisi + "Changer", puis la version
  local ver = "2.0.5"
  pcall(function()
    local gm = (C_AddOns and C_AddOns.GetAddOnMetadata) or GetAddOnMetadata
    ver = gm(ADDON_NAME, "Version") or ver
  end)
  local verFs = side:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  verFs:SetPoint("BOTTOMLEFT", 20, 16)
  verFs:SetText(L("Version ", "Version ") .. ver)
  skin.mu[#skin.mu + 1] = verFs
  local l2 = side:CreateTexture(nil, "BORDER")
  l2:SetPoint("BOTTOMLEFT", 16, 92)
  l2:SetPoint("BOTTOMRIGHT", -16, 92)
  l2:SetHeight(1)
  skin.lines[#skin.lines + 1] = l2
  local modeCap = side:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  modeCap:SetPoint("BOTTOMLEFT", 20, 66)
  modeCap:SetText(L("Mode", "Mode"))
  skin.mu[#skin.mu + 1] = modeCap
  local modeVal = side:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
  modeVal:SetPoint("TOPLEFT", modeCap, "BOTTOMLEFT", 0, -4)
  modeVal:SetWidth(SB - 34)
  modeVal:SetJustifyH("LEFT")
  if modeVal.SetWordWrap then modeVal:SetWordWrap(false) end
  skin.fg[#skin.fg + 1] = modeVal
  local modeBtn = CreateFrame("Button", nil, side)
  modeBtn:SetSize(64, 18)
  modeBtn:SetPoint("RIGHT", side, "BOTTOMRIGHT", -14, 72)
  local modeBtnFs = modeBtn:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  modeBtnFs:SetPoint("RIGHT")
  modeBtnFs:SetText(L("Changer", "Change"))
  skin.ac[#skin.ac + 1] = modeBtnFs
  modeBtn:SetScript("OnClick", function()
    P:Hide()
    if ns.ShowModeChooser then ns.ShowModeChooser() end
  end)
  local function ModeText()
    local m = ChatFRDB.mode
    if m == "local" then return L("ChatFR seul", "ChatFR only")
    elseif m == "trad" then return L("Avec WoW Traducteur", "With WoW Traducteur") end
    return L("Tout afficher", "Show everything")
  end

  -- ===== partie de droite =====
  local content = CreateFrame("Frame", nil, P)
  content:SetPoint("TOPLEFT", SB + 1, -1)
  content:SetPoint("BOTTOMRIGHT", -1, 1)
  local crumb = content:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  crumb:SetPoint("TOPLEFT", 24, -20)
  skin.mu[#skin.mu + 1] = crumb
  local desc = content:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
  desc:SetPoint("TOPLEFT", crumb, "BOTTOMLEFT", 0, -6)
  desc:SetWidth(W - SB - 70)
  desc:SetJustifyH("LEFT")
  skin.fg[#skin.fg + 1] = desc
  local sclose = CreateFrame("Button", nil, content, "UIPanelCloseButton")
  sclose:SetSize(24, 24)
  sclose:SetPoint("TOPRIGHT", -4, -4)
  sclose:SetScript("OnClick", function() P:Hide() end)
  local l3 = content:CreateTexture(nil, "BORDER")
  l3:SetPoint("TOPLEFT", 0, -70)
  l3:SetPoint("TOPRIGHT", 0, -70)
  l3:SetHeight(1)
  skin.lines[#skin.lines + 1] = l3

  -- interrupteur (pastille arrondie)
  local function MakeSwitch(parent)
    local s = CreateFrame("Frame", nil, parent)
    s:SetSize(36, 18)
    s.l = s:CreateTexture(nil, "ARTWORK"); s.l:SetTexture(DISK); s.l:SetSize(18, 18); s.l:SetPoint("LEFT")
    s.r = s:CreateTexture(nil, "ARTWORK"); s.r:SetTexture(DISK); s.r:SetSize(18, 18); s.r:SetPoint("RIGHT")
    s.m = s:CreateTexture(nil, "ARTWORK"); s.m:SetPoint("LEFT", 9, 0); s.m:SetPoint("RIGHT", -9, 0); s.m:SetHeight(18)
    s.k = s:CreateTexture(nil, "OVERLAY"); s.k:SetTexture(DISK); s.k:SetSize(14, 14)
    function s:Set(on)
      local th = CurTheme()
      local c = on and th.accent or { th.fg[1] * 0.3 + th.bg[1] * 0.7, th.fg[2] * 0.3 + th.bg[2] * 0.7, th.fg[3] * 0.3 + th.bg[3] * 0.7 }
      self.l:SetVertexColor(c[1], c[2], c[3]); self.r:SetVertexColor(c[1], c[2], c[3])
      self.m:SetColorTexture(c[1], c[2], c[3], 1)
      local light = (th.bg[1] + th.bg[2] + th.bg[3]) > 1.5
      if light and not on then self.k:SetVertexColor(1, 1, 1) else self.k:SetVertexColor(1, 1, 1) end
      self.k:ClearAllPoints()
      if on then self.k:SetPoint("RIGHT", -2, 0) else self.k:SetPoint("LEFT", 2, 0) end
      self.on = on
    end
    skin.switches[#skin.switches + 1] = s
    return s
  end

  -- "liste" : un bouton qui passe au choix suivant
  -- 2.0.6 : reglage par pas : [ - ]  14  [ + ]
  local function MakeStep(parent)
    local f = CreateFrame("Frame", nil, parent)
    f:SetSize(112, 22)
    local function btn(txt)
      local b = CreateFrame("Button", nil, f, "BackdropTemplate")
      b:SetSize(26, 22)
      b:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
      b.fs = b:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
      b.fs:SetPoint("CENTER", 0, 1)
      b.fs:SetText(txt)
      skin.fg[#skin.fg + 1] = b.fs
      skin.boxes[#skin.boxes + 1] = b
      return b
    end
    f.minus = btn("-")
    f.minus:SetPoint("LEFT")
    f.plus = btn("+")
    f.plus:SetPoint("RIGHT")
    f.val = f:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    f.val:SetPoint("CENTER")
    skin.fg[#skin.fg + 1] = f.val
    return f
  end

  local function MakeCycle(parent)
    local b = CreateFrame("Button", nil, parent, "BackdropTemplate")
    b:SetSize(170, 22)
    b:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
    b.fs = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    b.fs:SetPoint("LEFT", 10, 0)
    b.fs:SetPoint("RIGHT", -22, 0)
    b.fs:SetJustifyH("LEFT")
    skin.fg[#skin.fg + 1] = b.fs
    local arr = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    arr:SetPoint("RIGHT", -8, 0)
    arr:SetText(">")
    skin.mu[#skin.mu + 1] = arr
    skin.boxes[#skin.boxes + 1] = b
    return b
  end

  -- ===== reglages =====
  local function T(label, d, get, set, cond) return { kind = "switch", label = label, desc = d, get = get, set = set, cond = cond } end
  local function C(label, d, text, click, cond) return { kind = "cycle", label = label, desc = d, text = text, click = click, cond = cond } end
  local function NotEN() return not en end
  local S = {
    enabled = T(L("Addon actif", "Addon enabled"), L("Met ChatFR en marche ou en pause.", "Turns ChatFR on or off."),
      function() return ChatFRDB.enabled end, function(v) ChatFRDB.enabled = v end),
    window = T(L("Fenêtre du tchat ChatFR", "ChatFR chat window"), L("Le tchat avec les mots traduits.", "The chat with translated words."),
      function() return not ChatFRDB.hidden end,
      function(v) ChatFRDB.hidden = not v; if win then if v then win:Show() else win:Hide() end end end),
    replace = T(L("Remplacer le tchat de WoW", "Replace the WoW chat"), L("La fenêtre ChatFR prend la place de l'onglet Général.", "The ChatFR window takes the General tab's place."),
      function() return ChatFRDB.replacechat end,
      function(v)
        ChatFRDB.replacechat = v
        if v then ChatFRDB.replacePlaced = nil else ChatFRDB.keepPlaced = nil end
        -- 2.0.6 : dans les deux sens, rechargement de l'interface (sinon le tchat de WoW reste decale)
        if ns.RestoreWoWChat then pcall(ns.RestoreWoWChat, v) end
      end),
    combat = T(L("Journal de combat", "Combat log"), L("Onglet « Combat » dans la fenêtre ChatFR.", "\"Combat\" tab in the ChatFR window."),
      function() return ChatFRDB.combatlog ~= false end,
      function(v)
        ChatFRDB.combatlog = v
        if v and ns.HookCombatLog then pcall(ns.HookCombatLog) end
        if ns.SetTab then pcall(ns.SetTab, v and curTab or "chat") end
      end),
    fontsize = { kind = "step", label = L("Taille du texte", "Text size"), desc = L("Fenêtre ChatFR (onglets Tchat et Combat).", "ChatFR window (Chat and Combat tabs)."),
      text = function()
        local _, sz = ChatFontNormal and ChatFontNormal:GetFont()
        return tostring(math.floor((ChatFRDB.fontsize or sz or 14) + 0.5))
      end,
      step = function(d)
        local _, sz = ChatFontNormal and ChatFontNormal:GetFont()
        local v = math.floor((ChatFRDB.fontsize or sz or 14) + 0.5) + d
        ChatFRDB.fontsize = math.max(9, math.min(24, v))
        ApplyFont()
      end },
    fontface = C(L("Police", "Font"), L("Police du texte de la fenêtre ChatFR.", "Font of the ChatFR window text."),
      function()
        for _, f in ipairs(ns.FONT_FACES) do
          if f.key == (ChatFRDB.fontface or "jeu") then return f.name or L("Celle du tchat", "Chat's font") end
        end
        return L("Celle du tchat", "Chat's font")
      end,
      function()
        local list, cur = ns.FONT_FACES, ChatFRDB.fontface or "jeu"
        for i, f in ipairs(list) do
          if f.key == cur then ChatFRDB.fontface = list[i % #list + 1].key; break end
        end
        if ChatFRDB.fontface == "jeu" then ChatFRDB.fontface = nil end
        ApplyFont()
      end),
    fontoutline = C(L("Contour du texte", "Text outline"), L("Plus lisible sur un fond transparent.", "Easier to read on a transparent background."),
      function()
        local o = ChatFRDB.fontoutline
        if o == nil then return L("Comme le jeu", "Like the game") end
        return ({ [""] = L("Aucun", "None"), OUTLINE = L("Fin", "Thin"), THICKOUTLINE = L("Épais", "Thick") })[o] or o
      end,
      function()
        local seq = { [""] = "OUTLINE", OUTLINE = "THICKOUTLINE", THICKOUTLINE = false }
        local o = ChatFRDB.fontoutline
        if o == nil then ChatFRDB.fontoutline = ""
        elseif seq[o] == false then ChatFRDB.fontoutline = nil
        else ChatFRDB.fontoutline = seq[o] end
        ApplyFont()
      end),
    alpha = { kind = "step", label = L("Opacité du fond", "Background opacity"), desc = L("0 % : fond transparent, on voit le jeu derrière.", "0 %: transparent background, you see the game behind."),
      text = function() return tostring(math.floor((ChatFRDB.alpha or 0.92) * 100 + 0.5)) .. " %" end,
      step = function(d)
        local v = math.floor((ChatFRDB.alpha or 0.92) * 10 + 0.5) + d
        ChatFRDB.alpha = math.max(0, math.min(10, v)) / 10
        ApplyTheme()
      end },
    autohide = T(L("Masquer pendant les fenêtres du jeu", "Hide while game windows are open"), L("Sac, carte, banque... : la fenêtre se cache.", "Bags, map, bank...: the window hides."),
      function() return ChatFRDB.autohide end, function(v) ChatFRDB.autohide = v end),
    chatnotes = T(L("Annotations dans le tchat de WoW", "Notes in the WoW chat"), L("Les mots traduits aussi dans le tchat du jeu.", "Translated words in the game chat too."),
      function() return ChatFRDB.chatnotes end, function(v) ChatFRDB.chatnotes = v end, NotEN),
    common = T(L("Traduire aussi les petits mots", "Also translate small words"), L("the, and, for, with... (/cfr mots)", "the, and, for, with... (/cfr mots)"),
      function() return ChatFRDB.common end, function(v) ChatFRDB.common = v end, NotEN),
    skipfr = T(L("Pas de traduction si déjà en français", "Skip messages already in French"), L("Les messages en français restent tels quels.", "French messages are left as they are."),
      function() return ChatFRDB.skipfr end, function(v) ChatFRDB.skipfr = v end, NotEN),
    skipme = T(L("Pas de traduction de mes messages", "Skip my own messages"), L("Tes propres messages restent tels quels.", "Your own messages are left as they are."),
      function() return ChatFRDB.skipme end, function(v) ChatFRDB.skipme = v end, NotEN),
    linktips = T(L("Fiche au survol des liens", "Card on hovering links"), L("Objet ou quête : la fiche s'ouvre sous la souris.", "Item or quest: its card opens under the mouse."),
      function() return ChatFRDB.linktips end, function(v) ChatFRDB.linktips = v end),
    log = T(L("Enregistrer le tchat (log)", "Save the chat (log)"), L("Fichier lu par WoW Traducteur.", "File read by WoW Traducteur."),
      function() return LoggingChat and LoggingChat() end,
      function(v) ChatFRDB.autolog = v; if LoggingChat then LoggingChat(v) end end),
    minimap = T(L("Bouton de la minicarte", "Minimap button"), L("Clic gauche : réglages. Clic droit : fenêtre.", "Left click: settings. Right click: window."),
      function() return not ChatFRDB.mmhide end,
      function(v)
        ChatFRDB.mmhide = not v
        local b = _G.ChatFRMinimapButton
        if b then if v then b:Show() else b:Hide() end end
      end),
    bridge = T(L("Bande de cases", "Strip of squares"), L("Petites cases de couleur lues par le traducteur.", "Small colored squares read by the translator."),
      function() return ChatFRDB.bridge end,
      function(v) ChatFRDB.bridge = v; if ns.BridgeSetShown then ns.BridgeSetShown(v) end end),
    theme = C(L("Thème", "Theme"), L("Couleurs des fenêtres de ChatFR.", "Colors of ChatFR's windows."),
      function() return CurTheme()[1] end,
      function()
        local cur, idx = CurTheme(), 1
        for i, th in ipairs(THEMES) do if th == cur then idx = i end end
        ChatFRDB.theme = THEMES[idx % #THEMES + 1][1]
        ApplyTheme()
      end),
  }
  local CORNER_NAME = { TOPLEFT = L("Haut gauche", "Top left"), TOPRIGHT = L("Haut droite", "Top right"),
                        BOTTOMRIGHT = L("Bas droite", "Bottom right"), BOTTOMLEFT = L("Bas gauche", "Bottom left") }
  local CORNER_NEXT = { TOPLEFT = "TOPRIGHT", TOPRIGHT = "BOTTOMRIGHT", BOTTOMRIGHT = "BOTTOMLEFT", BOTTOMLEFT = "TOPLEFT" }
  S.corner = C(L("Coin de la bande", "Strip corner"), L("Où placer la bande de cases.", "Where to put the strip."),
    function() return CORNER_NAME[ChatFRDB.bridgecorner or "BOTTOMLEFT"] or CORNER_NAME.BOTTOMLEFT end,
    function()
      ChatFRDB.bridgecorner = CORNER_NEXT[ChatFRDB.bridgecorner or "BOTTOMLEFT"] or "BOTTOMLEFT"
      if ns.BridgeLayout then ns.BridgeLayout() end
    end)
  -- 2.0.8 : fond transparent du traducteur -> le tchat de WoW ne doit plus se voir derriere
  S.hidewow = T(L("Cacher le tchat de WoW", "Hide the WoW chat"),
    L("Le traducteur affiche le tchat à la place (la case pour écrire reste).",
      "The translator shows the chat instead (the typing box stays)."),
    function() return ChatFRDB.hideWoWChat end,
    function(v)
      ChatFRDB.hideWoWChat = v
      if v then
        if ns.ApplyHideWoWChat then pcall(ns.ApplyHideWoWChat) end
      elseif ns.RestoreWoWChat then
        pcall(ns.RestoreWoWChat)                -- rechargement (bouton securise) pour le remettre en place
      end
    end)
  local function BR(key, label, d)
    return T(label, d, function() return ChatFRDB[key] end, function(v) ChatFRDB[key] = v end)
  end

  -- rubriques : mode = "local" / "trad" (nil : les deux). Dans "Essentiel", chaque ligne a aussi son mode.
  local SECTIONS = {
    { id = "gen", label = L("Général", "General"), desc = L("L'addon, la minicarte, le thème et les liens.", "The addon, the minimap, the theme and links."),
      group = L("Général", "General"), rows = { { S.enabled }, { S.minimap }, { S.theme }, { S.linktips } } },
    { id = "win", mode = "local", label = L("Fenêtre du tchat", "Chat window"), desc = L("La fenêtre ChatFR et sa place à l'écran.", "The ChatFR window and where it goes."),
      group = L("Fenêtre", "Window"), rows = { { S.window }, { S.replace }, { S.combat }, { S.autohide } } },
    { id = "look", mode = "local", label = L("Police", "Font"), desc = L("Police, contour, taille du texte et opacité du fond.", "Font, outline, text size and background opacity."),
      group = L("Texte", "Text"), rows = { { S.fontface }, { S.fontoutline }, { S.fontsize }, { S.alpha } } },
    { id = "col", mode = "local", label = L("Couleurs", "Colors"), desc = L("Couleur de chaque canal (comme dans le tchat de WoW).", "Each channel's color (like in the WoW chat)."),
      group = L("Couleurs", "Colors"), rows = {} },
    { id = "tr", mode = "local", label = L("Traduction", "Translation"), desc = L("La traduction mot à mot de ChatFR (sans Internet).", "ChatFR's word-by-word translation (no Internet)."),
      group = L("Traduction mot à mot", "Word by word"), rows = { { S.chatnotes }, { S.common }, { S.skipfr }, { S.skipme } } },
    { id = "wt", mode = "trad", label = L("WoW Traducteur", "WoW Translator"), desc = L("Le programme à télécharger, et ce que ChatFR lui transmet.", "The program to download, and what ChatFR passes to it."),
      group = L("Liaison avec le traducteur", "Link with the translator"), rows = { { S.log }, { S.bridge }, { S.corner }, { S.hidewow } } },
    { id = "msg", mode = "trad", label = L("Messages envoyés", "Messages sent"), desc = L("Messages du jeu envoyés en plus au traducteur.", "Game messages also sent to the translator."),
      group = L("En plus du tchat", "Besides the chat"),
      rows = { { BR("brNpc", L("PNJ", "NPCs"), L("Ce que disent les personnages du jeu.", "What game characters say.")) },
               { BR("brSystem", L("Messages système", "System messages"), L("Messages jaunes du jeu.", "Yellow game messages.")) },
               { BR("brLoot", L("Butin et argent", "Loot and money"), L("Objets et pièces ramassés.", "Items and coins looted.")) },
               { BR("brXp", L("Expérience", "Experience"), L("Points d'expérience gagnés.", "Experience gained.")) },
               { BR("brRep", L("Réputation", "Reputation"), L("Réputation gagnée ou perdue.", "Reputation gained or lost.")) },
               { BR("brSkill", L("Compétences", "Skills"), L("Métiers et armes qui montent.", "Professions and weapons going up.")) } } },
  }

  local pages, menuBtns, widgets = {}, {}, {}
  local ROWH = 42
  local function Visible(r, sec)
    local def, m = r[1], r[2]
    if def.cond and not def.cond() then return false end
    if m and ChatFRDB.mode and m ~= ChatFRDB.mode then return false end
    return true
  end

  for _, sec in ipairs(SECTIONS) do
    local pg = CreateFrame("Frame", nil, content)
    pg:SetPoint("TOPLEFT", 0, -71)
    pg:SetPoint("BOTTOMRIGHT")
    pg:Hide()
    pages[sec.id] = pg
    -- cadre du groupe, avec son titre pose sur le bord
    local box = CreateFrame("Frame", nil, pg, "BackdropTemplate")
    box:SetPoint("TOPLEFT", 20, -26)
    box:SetPoint("TOPRIGHT", -20, -26)
    box:SetBackdrop({ edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
    skin.boxes[#skin.boxes + 1] = box
    box.noBg = true
    local gtBg = box:CreateTexture(nil, "ARTWORK")       -- cache le bord derriere le titre
    skin.side[#skin.side + 1] = gtBg
    gtBg.isPanelBg = true
    local gt = box:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    gt:SetPoint("LEFT", box, "TOPLEFT", 18, 0)
    gt:SetText(sec.group)
    skin.fg[#skin.fg + 1] = gt
    gtBg:SetPoint("TOPLEFT", gt, "TOPLEFT", -8, 2)
    gtBg:SetPoint("BOTTOMRIGHT", gt, "BOTTOMRIGHT", 8, -2)
    pg.box = box
    pg.rows = {}
    for _, r in ipairs(sec.rows) do
      local def = r[1]
      local row = CreateFrame("Button", nil, box)
      row:SetHeight(ROWH)
      local hl = row:CreateTexture(nil, "BACKGROUND")
      hl:SetAllPoints()
      hl:SetColorTexture(1, 1, 1, 0.04)
      hl:Hide()
      local lab = row:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
      lab:SetPoint("TOPLEFT", 16, -7)
      lab:SetText(def.label)
      skin.fg[#skin.fg + 1] = lab
      local dd = row:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
      dd:SetPoint("TOPLEFT", lab, "BOTTOMLEFT", 0, -3)
      dd:SetWidth(270)
      dd:SetJustifyH("LEFT")
      if dd.SetWordWrap then dd:SetWordWrap(false) end
      dd:SetText(def.desc or "")
      skin.mu[#skin.mu + 1] = dd
      local sep = row:CreateTexture(nil, "BORDER")
      sep:SetPoint("BOTTOMLEFT", 12, 0)
      sep:SetPoint("BOTTOMRIGHT", -12, 0)
      sep:SetHeight(1)
      skin.lines[#skin.lines + 1] = sep
      row.sep = sep
      local w = { def = def }
      if def.kind == "switch" then
        w.ctl = MakeSwitch(row)
        w.ctl:SetPoint("RIGHT", -16, 0)
        w.refresh = function() w.ctl:Set(def.get() and true or false) end
        row:SetScript("OnClick", function()
          def.set(not (def.get() and true or false))
          for _, x in ipairs(widgets) do x.refresh() end
        end)
      elseif def.kind == "step" then
        w.ctl = MakeStep(row)
        w.ctl:SetPoint("RIGHT", -16, 0)
        w.refresh = function() w.ctl.val:SetText(def.text()) end
        w.ctl.minus:SetScript("OnClick", function() def.step(-1); w.refresh() end)
        w.ctl.plus:SetScript("OnClick", function() def.step(1); w.refresh() end)
      else
        w.ctl = MakeCycle(row)
        w.ctl:SetPoint("RIGHT", -16, 0)
        w.refresh = function() w.ctl.fs:SetText(def.text()) end
        local function click() def.click(); for _, x in ipairs(widgets) do x.refresh() end end
        w.ctl:SetScript("OnClick", click)
        row:SetScript("OnClick", click)
      end
      row:SetScript("OnEnter", function() hl:Show() end)
      row:SetScript("OnLeave", function() hl:Hide() end)
      widgets[#widgets + 1] = w
      pg.rows[#pg.rows + 1] = { row = row, r = r }
    end
    -- 2.0.6 : page Police et couleurs : couleur de chaque canal (meme reglage que les couleurs du tchat
    -- de WoW : la couleur change aussi dans le tchat du jeu). Clic sur un canal : palette de couleurs.
    if sec.id == "col" then                   -- 2.0.8 : rubrique a part (avant : sous la police, elle depassait)
      local card = CreateFrame("Frame", nil, pg, "BackdropTemplate")
      card:SetHeight(230)
      card:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
      skin.boxes[#skin.boxes + 1] = card
      local ct = card:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
      ct:SetPoint("TOPLEFT", 16, -12)
      ct:SetText(L("Couleur des canaux", "Channel colors"))
      skin.ac[#skin.ac + 1] = ct
      local chint = card:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
      chint:SetPoint("LEFT", ct, "RIGHT", 10, 0)
      chint:SetText(L("(clique sur un canal)", "(click a channel)"))
      skin.mu[#skin.mu + 1] = chint
      if ResetChatColors then
        local rb = CreateFrame("Button", nil, card, "BackdropTemplate")
        rb:SetSize(130, 20)
        rb:SetPoint("TOPRIGHT", -14, -9)
        rb:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
        rb.fs = rb:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
        rb.fs:SetPoint("CENTER")
        rb.fs:SetText(L("Couleurs d'origine", "Default colors"))
        skin.fg[#skin.fg + 1] = rb.fs
        skin.boxes[#skin.boxes + 1] = rb
        rb:SetScript("OnClick", function()
          pcall(ResetChatColors)
          ChatFRDB.colors = nil
          for _, x in ipairs(widgets) do x.refresh() end
        end)
      end
      local CHANS = {
        { "SAY", L("Dire", "Say") }, { "YELL", L("Crier", "Yell") },
        { "PARTY", L("Groupe", "Party"), "PARTY_LEADER" }, { "RAID", L("Raid", "Raid"), "RAID_LEADER" },
        { "RAID_WARNING", L("Avertissement de raid", "Raid warning") }, { "INSTANCE_CHAT", L("Instance", "Instance"), "INSTANCE_CHAT_LEADER" },
        { "GUILD", L("Guilde", "Guild") }, { "OFFICER", L("Officier", "Officer") },
        { "WHISPER", L("Chuchotement", "Whisper"), "WHISPER_INFORM" }, { "EMOTE", L("Emote", "Emote"), "TEXT_EMOTE" },
        { "CHANNEL1", "1" }, { "CHANNEL2", "2" }, { "CHANNEL3", "3" }, { "CHANNEL4", "4" },
      }
      local function SetColor(e, r, g, b)
        ChatFRDB.colors = ChatFRDB.colors or {}
        for k = 1, 3 do
          local ct2 = (k == 1) and e[1] or ((k == 3) and e[3] or nil)
          if ct2 then
            ChatFRDB.colors[ct2] = { r, g, b }
            if ChangeChatColor then
              pcall(ChangeChatColor, ct2, r, g, b)       -- le jeu met lui-meme a jour ses couleurs
            else
              local info = ChatTypeInfo and ChatTypeInfo[ct2]
              if info then info.r, info.g, info.b = r, g, b end
            end
          end
        end
      end
      local function PickColor(r, g, b, onChange)
        local cpf = ColorPickerFrame
        if not cpf then return end
        local function cur() return cpf:GetColorRGB() end
        if cpf.SetupColorPickerAndShow then
          cpf:SetupColorPickerAndShow({ r = r, g = g, b = b, hasOpacity = false,
            swatchFunc = function() onChange(cur()) end, cancelFunc = function() onChange(r, g, b) end })
        else
          cpf:Hide()
          cpf.hasOpacity, cpf.opacityFunc, cpf.previousValues = false, nil, { r, g, b }
          cpf.func = function() onChange(cur()) end
          cpf.cancelFunc = function() onChange(r, g, b) end
          cpf:SetColorRGB(r, g, b)
          cpf:Show()
        end
      end
      local items = {}
      for i, e in ipairs(CHANS) do
        local col, line = (i - 1) % 2, math.floor((i - 1) / 2)
        local it = CreateFrame("Button", nil, card)
        it:SetHeight(24)
        it:SetPoint("TOPLEFT", card, "TOPLEFT", 14 + col * 220, -40 - line * 26)
        it:SetWidth(210)
        local hl = it:CreateTexture(nil, "BACKGROUND")
        hl:SetAllPoints()
        hl:SetColorTexture(1, 1, 1, 0.05)
        hl:Hide()
        local edge = it:CreateTexture(nil, "BORDER")
        edge:SetSize(18, 18)
        edge:SetPoint("LEFT", 4, 0)
        edge:SetColorTexture(0, 0, 0, 1)
        local sw = it:CreateTexture(nil, "ARTWORK")
        sw:SetSize(16, 16)
        sw:SetPoint("CENTER", edge, "CENTER")
        local lab = it:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
        lab:SetPoint("LEFT", edge, "RIGHT", 8, 0)
        lab:SetPoint("RIGHT", it, "RIGHT", -4, 0)
        lab:SetJustifyH("LEFT")
        if lab.SetWordWrap then lab:SetWordWrap(false) end
        local function color()
          local info = ChatTypeInfo and ChatTypeInfo[e[1]]
          if info and info.r then return info.r, info.g, info.b end
          return 1, 1, 1
        end
        it.refresh = function()
          local r, g, b = color()
          sw:SetColorTexture(r, g, b, 1)
          lab:SetTextColor(r, g, b)
          local name = e[2]
          local n = e[1]:match("^CHANNEL(%d)$")
          if n then
            local cname = GetChannelName and select(2, GetChannelName(tonumber(n)))
            if type(cname) == "string" and cname ~= "" then name = n .. ". " .. (cname:match("^(.-) %- ") or cname)
            else name = L("Canal ", "Channel ") .. n end
          end
          lab:SetText(name)
        end
        it:SetScript("OnEnter", function() hl:Show() end)
        it:SetScript("OnLeave", function() hl:Hide() end)
        it:SetScript("OnClick", function()
          local r, g, b = color()
          PickColor(r, g, b, function(nr, ng, nb)
            SetColor(e, nr, ng, nb)
            it.refresh()
          end)
        end)
        items[#items + 1] = it
      end
      widgets[#widgets + 1] = { refresh = function() for _, it in ipairs(items) do it.refresh() end end }
      pg.card = card
    end
    -- 2.0.6 : page WoW Traducteur : rappel du programme a telecharger sur GitHub, lien a copier
    if sec.id == "wt" then
      local card = CreateFrame("Frame", nil, pg, "BackdropTemplate")
      card:SetHeight(128)
      card:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
      skin.boxes[#skin.boxes + 1] = card
      local ct = card:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
      ct:SetPoint("TOPLEFT", 16, -12)
      ct:SetText(L("Télécharger WoW Traducteur", "Download WoW Traducteur"))
      skin.ac[#skin.ac + 1] = ct
      local cd = card:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
      cd:SetPoint("TOPLEFT", ct, "BOTTOMLEFT", 0, -6)
      cd:SetPoint("RIGHT", card, "RIGHT", -16, 0)
      cd:SetJustifyH("LEFT")
      cd:SetText(L("WoW Traducteur est un petit programme gratuit, à part, à lancer à côté du jeu. Il ne s'installe pas avec l'addon : il se télécharge sur GitHub avec ce lien.",
                   "WoW Traducteur is a small free program, separate from the game, to run next to it. It doesn't come with the addon: download it from GitHub with this link."))
      skin.mu[#skin.mu + 1] = cd
      local eb = CreateFrame("EditBox", nil, card, "InputBoxTemplate")
      eb:SetHeight(22)
      eb:SetPoint("TOPLEFT", cd, "BOTTOMLEFT", 6, -10)
      eb:SetPoint("RIGHT", card, "RIGHT", -16, 0)
      eb:SetAutoFocus(false)
      eb:SetFontObject(GameFontHighlightSmall)
      eb:SetText(TRAD_URL)
      eb:SetCursorPosition(0)
      eb:SetScript("OnTextChanged", function(self, user) if user then self:SetText(TRAD_URL); self:HighlightText() end end)
      eb:SetScript("OnEditFocusGained", function(self) self:HighlightText() end)
      eb:SetScript("OnMouseUp", function(self) self:SetFocus(); self:HighlightText() end)
      eb:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
      eb:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
      local ch = card:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
      ch:SetPoint("TOPLEFT", eb, "BOTTOMLEFT", -6, -6)
      ch:SetText(L("Clique sur le lien, Ctrl+C, puis colle-le dans ton navigateur (Ctrl+V).",
                   "Click the link, Ctrl+C, then paste it in your browser (Ctrl+V)."))
      skin.mu[#skin.mu + 1] = ch
      pg.card = card
    end
  end

  -- place les lignes visibles d'une page (le groupe prend la bonne hauteur)
  local function LayoutPage(sec)
    local pg = pages[sec.id]
    local y, last = -14, nil
    for _, it in ipairs(pg.rows) do
      if Visible(it.r, sec) then
        it.row:ClearAllPoints()
        it.row:SetPoint("TOPLEFT", 0, y)
        it.row:SetPoint("TOPRIGHT", 0, y)
        it.row:Show()
        it.row.sep:Show()
        last = it.row
        y = y - ROWH
      else
        it.row:Hide()
      end
    end
    if last then last.sep:Hide() end
    pg.box:SetHeight(-y + 10)
    if pg.card then
      pg.card:ClearAllPoints()
      if last then
        pg.box:Show()
        pg.card:SetPoint("TOPLEFT", pg.box, "BOTTOMLEFT", 0, -16)
        pg.card:SetPoint("TOPRIGHT", pg.box, "BOTTOMRIGHT", 0, -16)
      else
        pg.box:Hide()                    -- "ChatFR seul" : pas de reglage de liaison, juste le lien
        pg.card:SetPoint("TOPLEFT", 20, -26)
        pg.card:SetPoint("TOPRIGHT", -20, -26)
      end
    end
  end

  local current
  local function ShowSection(id)
    ChatFRDB.setsec = id
    current = id
    for _, sec in ipairs(SECTIONS) do
      local on = sec.id == id
      if on then
        pages[sec.id]:Show()
        crumb:SetText(L("Réglages  >  ", "Settings  >  ") .. sec.label)
        desc:SetText(sec.desc)
      else
        pages[sec.id]:Hide()
      end
      local mb = menuBtns[sec.id]
      if mb then
        if on then mb.bar:Show(); mb.sel:Show() else mb.bar:Hide(); mb.sel:Hide() end
        mb.active = on
      end
    end
    if ns.RethemeSettings then ns.RethemeSettings() end
  end

  -- menu de gauche
  for _, sec in ipairs(SECTIONS) do
    local b = CreateFrame("Button", nil, side)
    b:SetSize(SB, 32)
    b.sel = b:CreateTexture(nil, "BACKGROUND")
    b.sel:SetAllPoints()
    b.sel:Hide()
    b.bar = b:CreateTexture(nil, "ARTWORK")
    b.bar:SetPoint("TOPLEFT", 16, -7)
    b.bar:SetPoint("BOTTOMLEFT", 16, 7)
    b.bar:SetWidth(2)
    b.bar:Hide()
    b.fs = b:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    b.fs:SetPoint("LEFT", 28, 0)
    b.fs:SetText(sec.label)
    b:SetScript("OnClick", function() ShowSection(sec.id) end)
    b:SetScript("OnEnter", function(self) if not self.active then self.sel:Show() end end)
    b:SetScript("OnLeave", function(self) if not self.active then self.sel:Hide() end end)
    menuBtns[sec.id] = b
  end

  local function Refresh()
    modeVal:SetText(ModeText())
    local y, firstOk, curOk = -82, nil, false
    for _, sec in ipairs(SECTIONS) do
      local b = menuBtns[sec.id]
      if not sec.mode or not ChatFRDB.mode or sec.mode == ChatFRDB.mode then
        b:ClearAllPoints()
        b:SetPoint("TOPLEFT", 0, y)
        b:Show()
        y = y - 34
        firstOk = firstOk or sec.id
        if sec.id == (current or ChatFRDB.setsec) then curOk = true end
        LayoutPage(sec)
      else
        b:Hide()
      end
    end
    for _, w in ipairs(widgets) do w.refresh() end
    ShowSection(curOk and (current or ChatFRDB.setsec) or firstOk)
  end
  ns.RefreshSettings = Refresh

  -- couleurs du theme
  function ns.RethemeSettings()
    local th = CurTheme()
    local bg, ac, fg = th.bg, th.accent, th.fg
    local function mix(a, t) return a[1] * (1 - t) + fg[1] * t, a[2] * (1 - t) + fg[2] * t, a[3] * (1 - t) + fg[3] * t end
    P:SetBackdropColor(bg[1], bg[2], bg[3], 0.97)
    P:SetBackdropBorderColor(mix(bg, 0.25))
    for _, t in ipairs(skin.side) do
      if t.isPanelBg then t:SetColorTexture(bg[1], bg[2], bg[3], 1)
      else local r, g, b = mix(bg, 0.05); t:SetColorTexture(r, g, b, 1) end
    end
    for _, t in ipairs(skin.lines) do local r, g, b = mix(bg, 0.14); t:SetColorTexture(r, g, b, 1) end
    for _, fs in ipairs(skin.fg) do fs:SetTextColor(fg[1], fg[2], fg[3]) end
    for _, fs in ipairs(skin.mu) do fs:SetTextColor(mix(bg, 0.6)) end
    for _, fs in ipairs(skin.ac) do fs:SetTextColor(ac[1], ac[2], ac[3]) end
    for _, b in ipairs(skin.boxes) do
      if not b.noBg then b:SetBackdropColor(mix(bg, 0.06)) end
      b:SetBackdropBorderColor(mix(bg, 0.22))
    end
    for _, b in pairs(menuBtns) do
      b.bar:SetColorTexture(ac[1], ac[2], ac[3], 1)
      local r, g, bl = mix(bg, 0.09)
      b.sel:SetColorTexture(r, g, bl, 1)
      if b.active then b.fs:SetTextColor(ac[1], ac[2], ac[3]) else b.fs:SetTextColor(fg[1], fg[2], fg[3]) end
    end
    for _, s in ipairs(skin.switches) do if s.on ~= nil then s:Set(s.on) end end
  end

  P:SetScript("OnShow", function() pcall(Refresh) end)
  -- 2.0.6 : /cfr trad : ouvre les reglages sur la page WoW Traducteur (lien a copier)
  function ns.OpenTradPage()
    current, ChatFRDB.setsec = "wt", "wt"
    P:ClearAllPoints()
    P:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
    if P:IsShown() then pcall(Refresh) else P:Show() end
  end
  Refresh()
  ApplyTheme()

  gear:SetScript("OnClick", function()
    if P:IsShown() then P:Hide() else P:Show() end
  end)
end

local function CreateWindow()
  win = CreateFrame("Frame", "ChatFRWindow", UIParent, "BackdropTemplate")
  win:SetSize(420, 240)
  win:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 20, -120)
  win:SetFrameStrata("HIGH")
  win:SetClampedToScreen(true)
  win:SetMovable(true)
  win:SetResizable(true)
  if win.SetResizeBounds then win:SetResizeBounds(300, 100, 900, 700) end   -- 300 : place pour les onglets
  win:EnableMouse(true)
  win:SetBackdrop({
    bgFile = "Interface\\Buttons\\WHITE8x8",
    edgeFile = "Interface\\Buttons\\WHITE8x8",
    edgeSize = 1,
  })
  win:SetBackdropColor(0, 0, 0, ChatFRDB.alpha or 0.92)
  win:SetBackdropBorderColor(0.2, 0.6, 0.9, 0.9)

  -- Barre de titre (glisser pour deplacer)
  local title = CreateFrame("Frame", nil, win)
  title:SetPoint("TOPLEFT")
  title:SetPoint("TOPRIGHT")
  title:SetHeight(18)
  title:EnableMouse(true)
  title:RegisterForDrag("LeftButton")
  title:SetScript("OnDragStart", function() win:StartMoving() end)
  title:SetScript("OnDragStop", function() win:StopMovingOrSizing(); SavePos() end)
  local tt = title:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
  tt:SetPoint("LEFT", 6, 0)
  tt:SetText("ChatFR")

  local close = CreateFrame("Button", nil, title, "UIPanelCloseButton")
  close:SetSize(18, 18)
  close:SetPoint("RIGHT", 2, 0)
  close:SetScript("OnClick", function() win:Hide(); ChatFRDB.hidden = true end)
  local okS, errS = pcall(BuildSettings, title, close)
  if not okS then Say(L("reglages indisponibles : ", "settings unavailable: ") .. tostring(errS)) end

  -- 2.0.6 : bouton "Traduire FR -> EN" : ouvre la case du tchat avec "/en " ; tu ecris ta phrase en
  -- francais, Entree -> la traduction anglaise remplace ta phrase dans la case, tu relis, Entree.
  local okT, tr = pcall(CreateFrame, "Button", nil, title, "UIPanelButtonTemplate")
  if okT and tr then
    tr:SetSize(78, 16)
    tr:SetPoint("RIGHT", -44, 0)
    tr:SetText(L("Traduire EN", "Translate EN"))
    if tr.GetFontString and tr:GetFontString() then tr:GetFontString():SetFontObject(GameFontHighlightSmall) end
    tr:SetScript("OnClick", function() if ns.OpenEnglishBox then ns.OpenEnglishBox() end end)
    tr:SetScript("OnEnter", function(self)
      GameTooltip:SetOwner(self, "ANCHOR_TOP")
      GameTooltip:SetText(L("Répondre en anglais", "Reply in English"))
      GameTooltip:AddLine(L("1. Clique ici : une case « Français » s'ouvre en bas\n2. Écris ta phrase en français, Entrée\n3. Elle arrive en anglais dans la case du tchat\n4. Relis, Entrée : c'est envoyé",
                            "1. Click here: a French box opens at the bottom\n2. Type your sentence in French, Enter\n3. It arrives in English in the chat box\n4. Check it, Enter: it is sent"), 1, 1, 1)
      GameTooltip:Show()
    end)
    tr:SetScript("OnLeave", function() GameTooltip:Hide() end)
  end

  -- Zone de messages (une par onglet : "Tchat" et "Combat")
  local function NewMsgFrame(maxLines)
    local m = CreateFrame("ScrollingMessageFrame", nil, win)
    m:SetPoint("TOPLEFT", 6, -22)
    m:SetPoint("BOTTOMRIGHT", -6, 6)
    m:SetFontObject(ChatFontNormal)
    m:SetJustifyH("LEFT")
    m:SetFading(false)
    m:SetMaxLines(maxLines)
    -- liens cliquables comme dans le tchat du jeu : pseudo (chuchoter / menu), [canal] (repondre dedans),
    -- objets et quetes (fiche au clic ; au survol si l'option est cochee)
    if m.SetHyperlinksEnabled then m:SetHyperlinksEnabled(true) end
    m:SetScript("OnHyperlinkClick", function(self, link, text, button)
      if SetItemRef then pcall(SetItemRef, link, text, button, DEFAULT_CHAT_FRAME) end
    end)
    m:SetScript("OnHyperlinkEnter", function(self, link)
      if not (ChatFRDB and ChatFRDB.linktips) or type(link) ~= "string" or not GameTooltip then return end
      local kind = link:match("^([^:]+)")
      if kind ~= "item" and kind ~= "quest" and kind ~= "spell" and kind ~= "enchant" and kind ~= "achievement" then return end
      GameTooltip:SetOwner(self, "ANCHOR_CURSOR")
      if pcall(GameTooltip.SetHyperlink, GameTooltip, link) then GameTooltip:Show() else GameTooltip:Hide() end
    end)
    m:SetScript("OnHyperlinkLeave", function(self)
      if GameTooltip and GameTooltip:GetOwner() == self then GameTooltip:Hide() end
    end)
    m:EnableMouseWheel(true)
    m:SetScript("OnMouseWheel", function(self, delta)
      if delta > 0 then self:ScrollUp() else self:ScrollDown() end
    end)
    return m
  end
  msgs = NewMsgFrame(300)
  msgsC = NewMsgFrame(500)
  msgsC:Hide()
  ApplyFont()

  -- 2.0.6 : onglets "Tchat" / "Combat" dans la barre de titre. Le nom de l'onglet "Tchat" prend la
  -- couleur du theme avec un point quand un message arrive pendant qu'on regarde le combat.
  local tabs, chatUnread = {}, false
  local function MakeTab(key, label)
    local b = CreateFrame("Button", nil, title)
    b:SetHeight(18)
    b.fs = b:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    b.fs:SetPoint("CENTER", 0, 1)
    b.label = label
    b.fs:SetText(label)
    b:SetWidth((b.fs:GetStringWidth() or 30) + 14)
    b.line = b:CreateTexture(nil, "ARTWORK")
    b.line:SetPoint("BOTTOMLEFT", 3, 1)
    b.line:SetPoint("BOTTOMRIGHT", -3, 1)
    b.line:SetHeight(2)
    b:SetScript("OnClick", function() if ns.SetTab then ns.SetTab(key) end end)
    b:RegisterForDrag("LeftButton")             -- glisser un onglet deplace aussi la fenetre
    b:SetScript("OnDragStart", function() win:StartMoving() end)
    b:SetScript("OnDragStop", function() win:StopMovingOrSizing(); SavePos() end)
    tabs[key] = b
    return b
  end
  local tChat = MakeTab("chat", L("Tchat", "Chat"))
  tChat:SetPoint("LEFT", tt, "RIGHT", 8, 0)
  local tComb = MakeTab("combat", L("Combat", "Combat"))
  tComb:SetPoint("LEFT", tChat, "RIGHT", 2, 0)
  function ns.RefreshTabs()
    local th = CurTheme()
    local bg, ac, fg = th.bg, th.accent, th.fg
    if (bg[1] + bg[2] + bg[3]) > 1.5 then bg, fg = { 0, 0, 0 }, { 0.9, 0.9, 0.9 } end   -- fenetre sombre meme en Vellum
    local on = ChatFRDB.combatlog ~= false
    if on then tChat:Show(); tComb:Show() else tChat:Hide(); tComb:Hide() end
    for key, b in pairs(tabs) do
      local sel = (key == curTab)
      if sel then
        b.fs:SetTextColor(fg[1], fg[2], fg[3])
        b.line:SetColorTexture(ac[1], ac[2], ac[3], 1)
        b.line:Show()
      else
        b.fs:SetTextColor(fg[1] * 0.55 + bg[1] * 0.45, fg[2] * 0.55 + bg[2] * 0.45, fg[3] * 0.55 + bg[3] * 0.45)
        b.line:Hide()
      end
    end
    if chatUnread and curTab ~= "chat" then
      tChat.fs:SetText(tChat.label .. " \226\128\162")
      tChat.fs:SetTextColor(ac[1], ac[2], ac[3])
    else
      tChat.fs:SetText(tChat.label)
    end
  end
  function ns.SetTab(key)
    if key ~= "combat" or ChatFRDB.combatlog == false then key = "chat" end
    curTab = key
    if key == "chat" then chatUnread = false; msgsC:Hide(); msgs:Show()
    else msgs:Hide(); msgsC:Show() end
    pcall(ns.RefreshTabs)
  end
  hooksecurefunc(msgs, "AddMessage", function()
    if curTab ~= "chat" and not chatUnread then chatUnread = true; pcall(ns.RefreshTabs) end
  end)
  pcall(ns.RefreshTabs)

  -- Poignee de redimensionnement
  local grip = CreateFrame("Button", nil, win)
  grip:SetSize(14, 14)
  grip:SetPoint("BOTTOMRIGHT", -1, 1)
  grip:SetNormalTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Up")
  grip:SetPushedTexture("Interface\\ChatFrame\\UI-ChatIM-SizeGrabber-Down")
  grip:SetScript("OnMouseDown", function() win:StartSizing("BOTTOMRIGHT") end)
  grip:SetScript("OnMouseUp", function() win:StopMovingOrSizing(); SavePos() end)

  -- Position sauvegardee
  local p = ChatFRDB.pos
  if p then
    win:ClearAllPoints()
    win:SetPoint(p[1], UIParent, p[2], p[3], p[4])
    win:SetSize(math.max(300, p[5] or 420), p[6] or 240)   -- 2.0.6 : 300 mini (onglets)
  end
  if ChatFRDB.hidden then win:Hide() end
end

---------------------------------------------------------------------------
-- Bouton de la minicarte (clic gauche : fenetre, clic droit : reglages,
-- glisser : deplacer autour de la minicarte)
---------------------------------------------------------------------------
local mmBtn

local function PlaceMinimapButton()
  if not mmBtn then return end
  local a = math.rad(ChatFRDB.mmangle or 215)
  local r = (Minimap:GetWidth() / 2) + 5
  mmBtn:ClearAllPoints()
  mmBtn:SetPoint("CENTER", Minimap, "CENTER", math.cos(a) * r, math.sin(a) * r)
end

local function ToggleWindow()
  if win:IsShown() then
    win:Hide(); ChatFRDB.hidden = true
  else
    win:Show(); ChatFRDB.hidden = false
  end
end

local function CreateMinimapButton()
  if not Minimap then return end
  mmBtn = CreateFrame("Button", "ChatFRMinimapButton", Minimap)
  mmBtn:SetSize(31, 31)
  mmBtn:SetFrameStrata("MEDIUM")
  mmBtn:SetFrameLevel(8)
  mmBtn:SetHighlightTexture("Interface\\Minimap\\UI-Minimap-ZoomButton-Highlight")
  -- 2.0.6 : pastille ronde a la couleur du theme avec "FR" (a la place de l'icone carree du parchemin)
  local okB = pcall(function()
    local back = mmBtn:CreateTexture(nil, "BACKGROUND")
    back:SetSize(24, 24)
    back:SetPoint("CENTER", 0, 1)
    back:SetTexture("Interface\\Minimap\\UI-Minimap-Background")
    local disc = mmBtn:CreateTexture(nil, "ARTWORK")
    disc:SetSize(20, 20)
    disc:SetPoint("CENTER", 0, 1)
    disc:SetColorTexture(1, 1, 1, 1)
    local mask = mmBtn:CreateMaskTexture()
    mask:SetTexture("Interface\\CharacterFrame\\TempPortraitAlphaMask", "CLAMPTOBLACKADDITIVE", "CLAMPTOBLACKADDITIVE")
    mask:SetAllPoints(disc)
    disc:AddMaskTexture(mask)
    -- petit reflet en haut, pour un rendu plus doux
    local shine = mmBtn:CreateTexture(nil, "ARTWORK", nil, 1)
    shine:SetSize(20, 10)
    shine:SetPoint("TOP", disc, "TOP", 0, 0)
    shine:SetColorTexture(1, 1, 1, 0.14)
    shine:AddMaskTexture(mask)
    local fr = mmBtn:CreateFontString(nil, "OVERLAY")
    local font = (GameFontNormal and GameFontNormal:GetFont()) or "Fonts\\FRIZQT__.TTF"
    fr:SetFont(font, 10, "")
    fr:SetPoint("CENTER", disc, "CENTER", 0, 0)
    fr:SetText("FR")
    function ns.RethemeMinimap()
      local ac = CurTheme().accent
      disc:SetVertexColor(ac[1], ac[2], ac[3], 1)
      -- texte noir sur une couleur claire, blanc sur une couleur foncee
      if (ac[1] * 0.3 + ac[2] * 0.59 + ac[3] * 0.11) > 0.55 then fr:SetTextColor(0.08, 0.08, 0.08)
      else fr:SetTextColor(1, 1, 1) end
    end
    ns.RethemeMinimap()
  end)
  if not okB then   -- client sans masques : ancienne icone
    local icon = mmBtn:CreateTexture(nil, "ARTWORK")
    icon:SetSize(20, 20)
    icon:SetPoint("CENTER", 0, 1)
    icon:SetTexture("Interface\\Icons\\INV_Misc_Note_01")
    icon:SetTexCoord(0.08, 0.92, 0.08, 0.92)
  end
  local border = mmBtn:CreateTexture(nil, "OVERLAY")
  border:SetSize(53, 53)
  border:SetPoint("TOPLEFT")
  border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
  mmBtn:RegisterForClicks("LeftButtonUp", "RightButtonUp")
  mmBtn:RegisterForDrag("LeftButton")
  mmBtn:SetScript("OnClick", function(_, button)
    -- clic gauche = reglages ; clic droit = fenetre du tchat ChatFR (ou /cfr show)
    if button == "RightButton" then
      if win then ToggleWindow() end
      return
    end
    if settingsPanel then
      if settingsPanel:IsShown() then settingsPanel:Hide() else settingsPanel:Show() end
    end
  end)
  mmBtn:SetScript("OnDragStart", function(self)
    self:SetScript("OnUpdate", function()
      local mx, my = Minimap:GetCenter()
      local cx, cy = GetCursorPosition()
      local sc = Minimap:GetEffectiveScale()
      ChatFRDB.mmangle = math.deg(math.atan2(cy / sc - my, cx / sc - mx))
      PlaceMinimapButton()
    end)
  end)
  mmBtn:SetScript("OnDragStop", function(self) self:SetScript("OnUpdate", nil) end)
  mmBtn:SetScript("OnEnter", function(self)
    GameTooltip:SetOwner(self, "ANCHOR_LEFT")
    GameTooltip:SetText("ChatFR")
    GameTooltip:AddLine(L("Complément de WoW Traducteur (programme à télécharger)", "Companion of WoW Traducteur (program to download)"), 1, 1, 1)
    GameTooltip:AddLine(L("Clic : réglages", "Click: settings"), 1, 1, 1)
    GameTooltip:AddLine(L("Clic droit : fenêtre du tchat ChatFR", "Right-click: ChatFR chat window"), 1, 1, 1)
    GameTooltip:AddLine(L("Glisser : déplacer le bouton", "Drag: move the button"), 1, 1, 1)
    GameTooltip:Show()
  end)
  mmBtn:SetScript("OnLeave", function() GameTooltip:Hide() end)
  PlaceMinimapButton()
  if ChatFRDB.mmhide then mmBtn:Hide() end
end

---------------------------------------------------------------------------
-- Masquage automatique quand une fenetre du jeu est ouverte
---------------------------------------------------------------------------
local PANELS = { "SpellBookFrame", "PlayerSpellsFrame", "CharacterFrame", "WorldMapFrame",
  "GameMenuFrame", "AuctionHouseFrame", "AuctionFrame", "MerchantFrame", "MailFrame",
  "SendMailFrame", "BankFrame", "AccountBankPanel", "QuestFrame", "GossipFrame", "TradeFrame",
  "ProfessionsFrame", "TradeSkillFrame", "CraftFrame", "CollectionsJournal", "EncounterJournal",
  "PVEFrame", "PVPUIFrame", "FriendsFrame", "ClassTalentFrame", "TalentFrame", "HelpFrame",
  "AchievementFrame", "CommunitiesFrame", "GuildFrame", "ReputationFrame", "InspectFrame",
  "ItemUpgradeFrame", "BarberShopFrame", "ChannelFrame", "KeyBindingFrame", "SettingsPanel",
  "InterfaceOptionsFrame", "VideoOptionsFrame", "LootFrame", "TaxiFrame", "TabardFrame",
  "ClassTrainerFrame", "AddonList", "CalendarFrame", "TimeManagerFrame", "ItemSocketingFrame",
  "ScrappingMachineFrame", "ArtifactFrame", "GarrisonLandingPage", "OrderHallTalentFrame" }

local autoHidden = false
local function AnyPanelOpen()
  for i = 1, #PANELS do
    local fr = _G[PANELS[i]]
    if fr and fr.IsShown and fr:IsShown() then return true end
  end
  return false
end

---------------------------------------------------------------------------
-- 2.0.6 : "Remplacer le tchat de WoW" (option, desactivee par defaut)
-- La fenetre ChatFR recopie TOUT ce que l'onglet General du tchat de WoW affiche (meme mise en forme :
-- canaux, couleurs, liens, pseudos cliquables), plus la traduction des annotations en dessous.
-- Le tchat de WoW est rendu invisible (il continue de tourner) ; la case pour ecrire passe sous ChatFR.
-- Pour revenir au tchat de WoW : decocher l'option puis /reload.
---------------------------------------------------------------------------
local replaceOn = false
-- traductions en attente de leur ligne (le jeu n'ecrit pas toujours la ligne avant notre traduction :
-- les chuchotements arrivent apres) : on met la traduction juste SOUS la bonne ligne
local pendingTr, lastMirror = {}, ""
local recentMirror = {}   -- 2.0.6 : dernieres lignes recopiees (pour ne rien afficher deux fois)
local function AddTrLine(fr) msgs:AddMessage("   |cff7fd4ff-> " .. fr .. "|r") end
local HIDE_FRAMES = { "ChatFrame1Tab", "GeneralDockManager", "ChatFrame1ResizeButton" }
-- les boutons a gauche du tchat (contacts, vocal, menu du tchat...) restent visibles, a cote de ChatFR
local SIDE_FRAMES = { "ChatFrame1ButtonFrame", "ChatFrameMenuButton", "ChatFrameChannelButton",
                      "ChatFrameToggleVoiceDeafenButton", "ChatFrameToggleVoiceMuteButton", "QuickJoinToastButton",
                      "FriendsMicroButton", "SocialsMicroButton" }

local function PlaceSideButtons()
  if not (replaceOn and win) then return end
  for _, n in ipairs(SIDE_FRAMES) do
    local f = _G[n]
    if f then
      if f.SetIgnoreParentAlpha then f:SetIgnoreParentAlpha(true) end
      if f.SetAlpha then f:SetAlpha(1) end
    end
  end
  local bf = _G.ChatFrame1ButtonFrame
  if bf then
    bf:ClearAllPoints()
    bf:SetPoint("TOPRIGHT", win, "TOPLEFT", -2, 0)
    bf:SetPoint("BOTTOMRIGHT", win, "BOTTOMLEFT", -2, 0)
    if bf.Show then bf:Show() end
  end
end

local function PlaceEditBox()
  local eb = _G.ChatFrame1EditBox
  if not (replaceOn and eb and win) then return end
  eb:ClearAllPoints()
  eb:SetPoint("TOPLEFT", win, "BOTTOMLEFT", -4, 2)
  eb:SetPoint("TOPRIGHT", win, "BOTTOMRIGHT", 4, 2)
end

-- 2.0.6 : la premiere fois que ChatFR remplace le tchat, sa fenetre prend la place et la taille exactes
-- du tchat de WoW (cadre General). Ensuite le joueur la deplace ou l'agrandit comme il veut.
local function PlaceLikeWoWChat(cf)
  if not (cf and cf.GetLeft and win) then return end
  local l, b, w, h = cf:GetLeft(), cf:GetBottom(), cf:GetWidth(), cf:GetHeight()
  if not (l and b and w and h) or w < 50 or h < 30 then return end
  local s = (cf.GetEffectiveScale and cf:GetEffectiveScale() or 1) / (win:GetEffectiveScale() or 1)
  -- zone de texte de ChatFR : 6 px de marge a gauche, a droite et en bas, 22 px de barre en haut
  win:ClearAllPoints()
  win:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", l * s - 6, b * s - 6)
  win:SetSize(math.max(300, w * s + 12), math.max(100, h * s + 28))
  SavePos()
  ChatFRDB.replacePlaced = true
end

-- 2.0.6 : "Garder les deux" : la fenetre ChatFR se met juste AU-DESSUS du tchat de WoW (meme gauche, meme
-- largeur), pour ne pas le recouvrir. Une seule fois ; ensuite le joueur la place ou il veut.
local function PlaceAboveWoWChat(cf)
  cf = cf or _G.ChatFrame1
  if not (cf and cf.GetLeft and win) then return end
  local l, b, w, h = cf:GetLeft(), cf:GetBottom(), cf:GetWidth(), cf:GetHeight()
  if not (l and b and w and h) or w < 50 then return end
  local s = (cf.GetEffectiveScale and cf:GetEffectiveScale() or 1) / (win:GetEffectiveScale() or 1)
  local height = math.max(140, math.min(220, h * s + 28))
  win:ClearAllPoints()
  -- au-dessus des onglets du tchat de WoW (environ 30 px)
  win:SetPoint("BOTTOMLEFT", UIParent, "BOTTOMLEFT", l * s - 6, (b + h) * s + 34)
  win:SetSize(math.max(300, w * s + 12), height)
  SavePos()
  ChatFRDB.keepPlaced = true
end
ns.PlaceAboveWoWChat = PlaceAboveWoWChat

local function ApplyReplaceChat()
  replaceOn = ChatFRDB and ChatFRDB.replacechat and true or false
  if not replaceOn or not win then return end
  local cf = _G.ChatFrame1
  if cf and not ChatFRDB.replacePlaced then pcall(PlaceLikeWoWChat, cf) end
  if cf then
    cf:SetAlpha(0)
    if cf.EnableMouse then cf:EnableMouse(false) end
    if cf.EnableMouseWheel then cf:EnableMouseWheel(false) end
    if cf.SetHyperlinksEnabled then cf:SetHyperlinksEnabled(false) end   -- pas de liens invisibles cliquables
  end
  for _, n in ipairs(HIDE_FRAMES) do
    local f = _G[n]
    if f and f.Hide then pcall(f.Hide, f) end
  end
  local eb = _G.ChatFrame1EditBox
  if eb then
    if eb.SetIgnoreParentAlpha then eb:SetIgnoreParentAlpha(true) else eb:SetParent(UIParent) end
    PlaceEditBox()
  end
  PlaceSideButtons()
  msgs:SetMaxLines(1000)
  ChatFRDB.hidden = false
  win:Show()
end
ns.ApplyReplaceChat = ApplyReplaceChat

-- 2.0.8 : mode "avec WoW Traducteur" + option "Cacher le tchat de WoW" : l'onglet General devient invisible
-- (pour le fond transparent du traducteur). Les messages arrivent toujours (journal, bande de cases),
-- la case pour ecrire reste visible. Meme methode que "Remplacer le tchat de WoW".
-- Un cadre invisible qui capte encore la souris bloque la molette (zoom de la camera) et les clics :
-- le tchat cache, sa barre de defilement, ses boutons "aller en bas" / redimensionner... ne la captent
-- plus. Sauf la case pour ecrire (geree a part) et les boutons du cote (menu du tchat, vocal), visibles.
local function NoMouse(f, depth)
  if not f or depth > 5 then return end
  local n = (f.GetName and f:GetName()) or ""
  if n:find("EditBox", 1, true) or n:find("ButtonFrame", 1, true) then return end
  if f.EnableMouse then pcall(f.EnableMouse, f, false) end
  if f.EnableMouseWheel then pcall(f.EnableMouseWheel, f, false) end
  if f.GetChildren then
    for _, c in ipairs({ f:GetChildren() }) do NoMouse(c, depth + 1) end
  end
end

local function HideOneChat(cf)
  if not cf or not cf.SetAlpha then return end
  cf:SetAlpha(0)
  NoMouse(cf, 0)
  if cf.SetHyperlinksEnabled then cf:SetHyperlinksEnabled(false) end   -- pas de liens invisibles cliquables
end
local hideTicker
local hideHooked
local function ApplyHideWoWChat()
  if not ChatFRDB or ChatFRDB.mode == "local" or not ChatFRDB.hideWoWChat then return end
  -- tous les onglets ranges avec General (journal de combat, commerce...) ; les fenetres detachees restent
  local dock = _G.GENERAL_CHAT_DOCK and _G.GENERAL_CHAT_DOCK.DOCKED_CHAT_FRAMES
  if type(dock) == "table" and #dock > 0 then
    for _, cf in ipairs(dock) do HideOneChat(cf) end
  else
    HideOneChat(_G.ChatFrame1)
  end
  -- onglets (General, Journal de combat...) : caches, et recaches si le jeu les reaffiche
  local tabs = {}                          -- (pas GeneralDockManager : des boutons du tchat peuvent etre dedans)
  if type(dock) == "table" then
    for _, cf in ipairs(dock) do
      local n = cf.GetName and cf:GetName()
      if n then tabs[#tabs + 1] = _G[n .. "Tab"] end
    end
  end
  for _, t in ipairs(tabs) do
    if t and t.Hide then
      t:Hide()
      if not t.chatfrHideHook and t.HookScript then
        t.chatfrHideHook = true
        t:HookScript("OnShow", function(self)
          if ChatFRDB and ChatFRDB.hideWoWChat and ChatFRDB.mode ~= "local" then self:Hide() end
        end)
      end
    end
  end
  -- boutons du cote (bulle = menu du tchat, haut-parleur = vocal / lecture a voix haute) : restent visibles
  for _, n in ipairs({ "ChatFrame1ButtonFrame", "ChatFrameMenuButton", "ChatFrameChannelButton",
                       "ChatFrameToggleVoiceDeafenButton", "ChatFrameToggleVoiceMuteButton",
                       "TextToSpeechButtonFrame", "TextToSpeechButton", "QuickJoinToastButton" }) do
    local b = _G[n]
    if b and b.SetIgnoreParentAlpha then
      b:SetIgnoreParentAlpha(true)
      if b.EnableMouse and b:IsObjectType("Button") then b:EnableMouse(true) end
    end
  end
  NoMouse(_G.GeneralDockManager, 0)                       -- la zone des onglets (caches) ne capte rien
  -- le jeu reactive parfois la souris du tchat (survol, changement d'onglet) : on repasse toutes les 2 s
  if not hideTicker and C_Timer and C_Timer.NewTicker then
    hideTicker = C_Timer.NewTicker(2, function()
      if not ChatFRDB or ChatFRDB.mode == "local" or not ChatFRDB.hideWoWChat then return end
      local d = _G.GENERAL_CHAT_DOCK and _G.GENERAL_CHAT_DOCK.DOCKED_CHAT_FRAMES
      if type(d) == "table" and #d > 0 then
        for _, f in ipairs(d) do NoMouse(f, 0) end
      else
        NoMouse(_G.ChatFrame1, 0)
      end
      NoMouse(_G.GeneralDockManager, 0)
    end)
  end
  local qb = _G.CombatLogQuickButtonFrame_Custom          -- barre des filtres du journal de combat
  if qb and qb.SetAlpha then qb:SetAlpha(0) end
  -- case pour ecrire : invisible, elle apparait quand tu ecris (Entree) et disparait apres
  for i = 1, (_G.NUM_CHAT_WINDOWS or 10) do
    local eb = _G["ChatFrame" .. i .. "EditBox"]
    if eb and eb.SetIgnoreParentAlpha then
      eb:SetIgnoreParentAlpha(true)
      -- invisible au repos ET sans souris : sinon elle bloque la molette (zoom de la camera) et les clics
      local focused = eb.HasFocus and eb:HasFocus()
      eb:SetAlpha(focused and 1 or 0)
      if eb.EnableMouse then eb:EnableMouse(focused and true or false) end
      if not eb.chatfrHideHook and eb.HookScript then
        eb.chatfrHideHook = true
        eb:HookScript("OnEditFocusGained", function(self)
          self:SetAlpha(1)
          if self.EnableMouse then self:EnableMouse(true) end
        end)
        eb:HookScript("OnEditFocusLost", function(self)
          if ChatFRDB and ChatFRDB.hideWoWChat and ChatFRDB.mode ~= "local" then
            self:SetAlpha(0)
            if self.EnableMouse then self:EnableMouse(false) end
          end
        end)
      end
    end
  end
  -- un onglet range plus tard dans le tchat (ou le journal de combat qui se charge) : cache aussi
  if not hideHooked and hooksecurefunc then
    hideHooked = true
    if _G.FCF_DockFrame then hooksecurefunc("FCF_DockFrame", function() if ns.ApplyHideWoWChat then pcall(ns.ApplyHideWoWChat) end end) end
    if _G.FCF_Tab_OnClick then hooksecurefunc("FCF_Tab_OnClick", function() if ns.ApplyHideWoWChat then pcall(ns.ApplyHideWoWChat) end end) end
  end
end
ns.ApplyHideWoWChat = ApplyHideWoWChat

-- 2.0.6 : retour au tchat de WoW (option decochee, ou passage a "Avec WoW Traducteur") : le jeu ne remet
-- pas bien son tchat en place sans recharger l'interface, et il refuse ReloadUI() lance par un addon
-- (teste le 29/11). -> alerte avec un bouton "Recharger maintenant" : bouton securise du jeu qui tape
-- lui-meme /reload (autorise), ou le joueur tape /reload.
local reloadAlert
local function MakeReloadAlert()
  if reloadAlert or (InCombatLockdown and InCombatLockdown()) then return end
  local f = CreateFrame("Frame", "ChatFRReloadAlert", UIParent, "BackdropTemplate")
  reloadAlert = f
  f:SetSize(380, 120)
  f:SetPoint("CENTER", 0, 120)
  f:SetFrameStrata("FULLSCREEN_DIALOG")   -- 2.0.6 : au-dessus des reglages de ChatFR (avant : melangee avec)
  f:SetFrameLevel(100)
  if f.SetToplevel then f:SetToplevel(true) end
  f:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
  f:EnableMouse(true)
  f.title = f:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
  f.title:SetPoint("TOP", 0, -14)
  f.title:SetText(L("Recharger l'interface", "Reload the interface"))
  f.text = f:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
  f.text:SetPoint("TOP", f.title, "BOTTOM", 0, -8)
  f.text:SetWidth(340)
  local ok, b = pcall(CreateFrame, "Button", "ChatFRReloadButton", f, "SecureActionButtonTemplate")
  if not ok or not b then b = CreateFrame("Button", "ChatFRReloadButton", f) end
  b:SetSize(170, 24)
  b:SetPoint("BOTTOMLEFT", 20, 12)
  b.bg = b:CreateTexture(nil, "BACKGROUND")
  b.bg:SetAllPoints()
  b.fs = b:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
  b.fs:SetPoint("CENTER")
  b.fs:SetText(L("Recharger maintenant", "Reload now"))
  b:RegisterForClicks("AnyUp", "AnyDown")
  b:SetAttribute("type", "macro")
  b:SetAttribute("macrotext", "/reload")
  f.btn = b
  local later = CreateFrame("Button", nil, f)
  later:SetSize(150, 24)
  later:SetPoint("BOTTOMRIGHT", -20, 12)
  later.fs = later:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
  later.fs:SetPoint("CENTER")
  later.fs:SetText(L("Plus tard", "Later"))
  later:SetScript("OnClick", function() if not (InCombatLockdown and InCombatLockdown()) then f:Hide() end end)
  f.later = later
  f:Hide()
end
ns.MakeReloadAlert = MakeReloadAlert

local function RestoreWoWChat(toChatFR)
  if toChatFR then
    -- vers ChatFR : ca marche sans recharger
    if ns.HookReplaceChat then pcall(ns.HookReplaceChat) end
    if ns.ApplyReplaceChat then pcall(ns.ApplyReplaceChat) end
    return
  end
  Say(L("pour retrouver le tchat de WoW, tape |cffffd100/reload|r.", "to get the WoW chat back, type |cffffd100/reload|r."))
  -- en combat, la fenetre (qui contient un bouton securise) ne peut pas s'afficher : seulement le message
  if InCombatLockdown and InCombatLockdown() then return end
  MakeReloadAlert()
  local f = reloadAlert
  if not f then return end
  local th = CurTheme()
  local bg, bd, ac = th.bg, th.border, th.accent
  if (bg[1] + bg[2] + bg[3]) > 1.5 then bg = { 0.05, 0.05, 0.05 } end
  f:SetBackdropColor(bg[1], bg[2], bg[3], 0.97)
  f:SetBackdropBorderColor(bd[1], bd[2], bd[3], 1)
  f.title:SetTextColor(ac[1], ac[2], ac[3])
  f.btn.bg:SetColorTexture(ac[1], ac[2], ac[3], 1)
  if (ac[1] * 0.3 + ac[2] * 0.59 + ac[3] * 0.11) > 0.55 then f.btn.fs:SetTextColor(0.05, 0.05, 0.05) else f.btn.fs:SetTextColor(1, 1, 1) end
  if settingsPanel and settingsPanel:IsShown() then settingsPanel:Hide() end   -- l'alerte seule a l'ecran
  if ns.modeFrame and ns.modeFrame:IsShown() then ns.modeFrame:Hide() end
  f.text:SetText(L("Pour retrouver le tchat de WoW bien en place, il faut recharger l'interface.\nClique sur le bouton ou tape /reload.",
                   "To get the WoW chat back in place, the interface must be reloaded.\nClick the button or type /reload."))
  f:Show()
end
ns.RestoreWoWChat = RestoreWoWChat

local function HookReplaceChat()
  local cf = _G.ChatFrame1
  if not cf or ns.replaceHooked then return end
  ns.replaceHooked = true
  -- copie de chaque ligne de l'onglet General (deja mise en forme par le jeu)
  hooksecurefunc(cf, "AddMessage", function(_, text, r, g, b)
    if replaceOn and msgs and type(text) == "string" and not (issecretvalue and issecretvalue(text)) then
      msgs:AddMessage(text, r or 1, g or 1, b or 1)
      lastMirror = text
      recentMirror[#recentMirror + 1] = text
      if #recentMirror > 30 then table.remove(recentMirror, 1) end
      for i, p in ipairs(pendingTr) do
        if text:find(p[1], 1, true) then
          AddTrLine(p[2])
          table.remove(pendingTr, i)
          break
        end
      end
    end
  end)
  -- le jeu replace la case d'ecriture et reaffiche ses onglets : on remet en place
  local eb = _G.ChatFrame1EditBox
  if eb then eb:HookScript("OnShow", PlaceEditBox) end
  if ChatEdit_ActivateChat then hooksecurefunc("ChatEdit_ActivateChat", PlaceEditBox) end
  -- le jeu replace ses boutons de cote (changement de cote, de taille...) : on les remet a cote de ChatFR
  if FCF_UpdateButtonSide then hooksecurefunc("FCF_UpdateButtonSide", function() PlaceSideButtons() end) end
  local bf = _G.ChatFrame1ButtonFrame
  if bf and bf.HookScript then bf:HookScript("OnShow", PlaceSideButtons) end
  for _, n in ipairs(HIDE_FRAMES) do
    local f = _G[n]
    if f and f.HookScript then f:HookScript("OnShow", function(self) if replaceOn then self:Hide() end end) end
  end
  if win then
    win:HookScript("OnShow", PlaceEditBox)
    if win.HookScript then win:HookScript("OnSizeChanged", PlaceEditBox) end
    win:HookScript("OnDragStop", PlaceEditBox)
  end
end
ns.HookReplaceChat = HookReplaceChat

-- 2.0.6 : "Remplacer le tchat" : certains messages du jeu (connexion d'un membre de la guilde ou d'un ami,
-- deconnexion...) ne passent pas toujours par l'onglet General du tchat de WoW. On les recoit aussi
-- directement ; s'ils ne sont pas arrives dans ChatFR juste apres, on les ajoute nous-memes.
local SYS_KEYS = { "ERR_FRIEND_ONLINE_SS", "ERR_FRIEND_OFFLINE_S", "ERR_GUILD_JOIN_S", "ERR_GUILD_LEAVE_S",
                   "ERR_GUILD_PROMOTE_SSS", "ERR_GUILD_DEMOTE_SSS", "ERR_GUILD_REMOVE_SS" }
local sysPats
local function SysPatterns()
  if sysPats then return sysPats end
  sysPats = {}
  for _, k in ipairs(SYS_KEYS) do
    local fmt = _G[k]
    if type(fmt) == "string" and fmt ~= "" then
      -- "|Hplayer:%s|h[%s]|h vient de se connecter." -> motif Lua
      local pat = fmt:gsub("([%(%)%.%[%]%*%+%-%?%^%$])", "%%%1"):gsub("%%s", ".-"):gsub("%%d", "%%d+")
      sysPats[#sysPats + 1] = "^" .. pat .. "$"
    end
  end
  return sysPats
end
local sysFrame = CreateFrame("Frame")
sysFrame:RegisterEvent("CHAT_MSG_SYSTEM")
sysFrame:SetScript("OnEvent", function(_, _, text)
  if not replaceOn or not msgs or type(text) ~= "string" or (issecretvalue and issecretvalue(text)) then return end
  local hit = false
  for _, pat in ipairs(SysPatterns()) do if text:find(pat) then hit = true break end end
  if not hit then return end
  local function check()
    for _, l in ipairs(recentMirror) do
      if l:find(text, 1, true) then return end        -- deja recopie depuis le tchat de WoW
    end
    local info = ChatTypeInfo and ChatTypeInfo.SYSTEM
    msgs:AddMessage(text, info and info.r or 1, info and info.g or 1, info and info.b or 0)
  end
  if C_Timer and C_Timer.After then C_Timer.After(0.3, function() pcall(check) end) else pcall(check) end
end)

-- 2.0.6 : journal de combat dans l'onglet "Combat" de ChatFR : recopie ligne par ligne de ce que le jeu
-- ecrit dans son onglet "Journal de combat" (deja mis en forme et colore par le jeu).
-- ATTENTION (verifie en jeu le 29/11 sur WoW Forever, moteur recent) : NE JAMAIS s'abonner aux evenements
-- de combat (COMBAT_LOG_EVENT_UNFILTERED), ni appeler CombatLog_OnEvent : le jeu bloque alors ChatFR
-- des le chargement ("ChatFR a ete bloque a cause d'une action qui n'est utilisable que par l'IU de Blizzard").
-- Option "Journal de combat" (reglages -> Fenetre du tchat), active par defaut.

local combatHooked = {}
local function HookCombatLog()
  -- le cadre du journal de combat peut changer quand le jeu charge son journal de combat (plus tard) :
  -- on accroche chaque cadre une seule fois, et ses deux facons d'ajouter une ligne
  for _, cl in ipairs({ _G.COMBATLOG, _G.ChatFrame2 }) do
    if cl and not combatHooked[cl] then
      combatHooked[cl] = true
      local function copy(_, text, r, g, b)
        if not (msgsC and ChatFRDB and ChatFRDB.combatlog ~= false) or text == nil then return end
        pcall(msgsC.AddMessage, msgsC, text, r or 1, g or 1, b or 1)
      end
      if cl.AddMessage then hooksecurefunc(cl, "AddMessage", copy) end
      if cl.BackFillMessage then hooksecurefunc(cl, "BackFillMessage", copy) end
    end
  end
end
ns.HookCombatLog = HookCombatLog

-- NOTE 2.0.6 : "Garder le dernier canal" (ChatTypeInfo[...].sticky = 1, comme Prat) a ete RETIRE :
-- teste en jeu le 29/11, il contamine le tchat de WoW ("Echec d'une action d'interface liee a un programme
-- d'interface personnalisee" en combat). Ne pas le remettre.

local function StartAutoHide()
  local acc = 0
  local ticker = CreateFrame("Frame")
  ticker:SetScript("OnUpdate", function(_, el)
    acc = acc + (el or 0)
    if acc < 0.3 then return end
    acc = 0
    if not win then return end
    if ChatFRDB.autohide and not replaceOn and AnyPanelOpen() then
      if win:IsShown() and not ChatFRDB.hidden then
        win:Hide(); autoHidden = true
      end
    elseif autoHidden then
      autoHidden = false
      if not ChatFRDB.hidden then win:Show() end
    end
  end)
end

-- WoW garde le log en memoire et ne l'ecrit que par blocs : on force l'ecriture
-- (fermeture/reouverture du fichier) peu apres chaque message recu.
local logDirty = false
local flushing = false

-- Chaque LoggingChat(false/true) affiche un message systeme ("Le tchat est maintenant
-- enregistre..." / "n'est plus enregistre...") : on le masque pendant le flush automatique.
local function LogMsgFilter(_, _, msg)
  if flushing and type(msg) == "string" and not (issecretvalue and issecretvalue(msg)) then
    if msg == CHATLOGENABLED or msg == CHATLOGDISABLED then return true end
    if msg:find("WoWChatLog", 1, true) then return true end
  end
  return false
end
ChatFrame_AddMessageEventFilter("CHAT_MSG_SYSTEM", LogMsgFilter)

local function StartLogFlush()
  local acc = 0
  local fl = CreateFrame("Frame")
  fl:SetScript("OnUpdate", function(_, el)
    acc = acc + (el or 0)
    if acc < 1 then return end
    acc = 0
    -- desactive par defaut : ce client n'ecrit pas le log avant la fermeture du jeu
    -- (le pont image de Bridge.lua le remplace). ChatFRDB.logflush = true pour reessayer.
    if logDirty and not flushing and ChatFRDB.logflush then
      logDirty = false
      if ChatFRDB.autolog and LoggingChat and LoggingChat() then
        -- fermeture, puis reouverture quelques images plus tard : dans la meme image,
        -- WoW ne ferme pas reellement le fichier et rien n'est ecrit sur le disque.
        flushing = true
        LoggingChat(false)
        local function reopen()
          if ChatFRDB.autolog then LoggingChat(true) end
          flushing = false
        end
        if C_Timer and C_Timer.After then
          C_Timer.After(0.25, reopen)
        else
          reopen()
        end
      end
    end
  end)
end

LooksFrench = function(m)
  m = m:gsub("|H.-|h.-|h", ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", "")
  local l = " " .. m:lower() .. " "
  if l:find("[\195][\160-\191]") then return true end  -- lettres accentuees (UTF-8)
  for _, w in ipairs({ " le ", " la ", " les ", " je ", " tu ", " est ", " pas ", " pour ",
                       " une ", " des ", " vous ", " nous ", " quelqu'un ", " salut ", " merci ",
                       " et ", " de ", " du ", " un ", " ce ", " mon ", " ma ", " mes ", " ton ",
                       " sur ", " avec ", " dans ", " qui ", " que ", " oui ", " non ", " ici ",
                       " aime ", " bonjour ", " bonsoir ", " moi ", " toi ", " ils ", " elle ",
                       " ont ", " sont ", " suis ", " fait ", " faire ", " aller ", " veux ",
                       " peux ", " peut ", " cherche ", " groupe ", " donjon ",
                       " on arrive", " on y va", " on va ", " on peut ", " on fait ", " ça ", " ca va ",
                       " l'", " d'", " j'", " qu'", " c'", " n'", " s'", " m'", " t'" }) do
    if l:find(w, 1, true) then return true end
  end
  return false
end

-- 2.0.6 : fiche de l'objet / de la quete / du sort au survol d'un lien [entre crochets] dans le tchat
-- du jeu (comme dans le traducteur). Le jeu ne l'affiche normalement qu'au clic.
local TIP_LINKS = { item = true, quest = true, spell = true, enchant = true, talent = true, achievement = true }
local function HookLinkTips()
  for i = 1, (NUM_CHAT_WINDOWS or 10) do
    local cf = _G["ChatFrame" .. i]
    if cf and cf.HookScript and not cf.chatfrTips then
      cf.chatfrTips = true
      cf:HookScript("OnHyperlinkEnter", function(self, link)
        if not (ChatFRDB and ChatFRDB.enabled and ChatFRDB.linktips) or type(link) ~= "string" then return end
        local kind = link:match("^([^:]+)")
        if not TIP_LINKS[kind] or not GameTooltip then return end
        GameTooltip:SetOwner(self, "ANCHOR_CURSOR")
        if not pcall(GameTooltip.SetHyperlink, GameTooltip, link) then GameTooltip:Hide() return end
        GameTooltip:Show()
      end)
      cf:HookScript("OnHyperlinkLeave", function(self)
        if GameTooltip and GameTooltip:GetOwner() == self then GameTooltip:Hide() end
      end)
    end
  end
end

-- 2.0.6 : journal des traductions de ChatFR (commande /cfr journal, pour corriger les traductions).
-- Un addon ne peut ecrire que dans ses "SavedVariables" : le journal est dans le fichier
-- WTF\Account\<COMPTE>\SavedVariables\ChatFR.lua (variable ChatFRJournal), ecrit par le jeu
-- a la deconnexion ou au /reload. On garde les 3000 dernieres lignes.
local function Plain(t)
  if type(t) ~= "string" then return "" end
  return (t:gsub("|cn[^:]*:", ""):gsub("|c%x%x%x%x%x%x%x%x", ""):gsub("|r", ""):gsub("|H.-|h(.-)|h", "%1"):gsub("|T.-|t", ""))
end
local function JournalAdd(line)
  if not (ChatFRDB and ChatFRDB.journal) then return end
  ChatFRJournal = ChatFRJournal or {}
  ChatFRJournal[#ChatFRJournal + 1] = date("%Y-%m-%d %H:%M ") .. line
  while #ChatFRJournal > 3000 do table.remove(ChatFRJournal, 1) end
end
ns.JournalAdd = JournalAdd

local function ShortName(author)
  if type(author) ~= "string" then return "?" end
  return (author:gsub("%-.*$", ""))
end

-- 2.0.6 : fenetre ChatFR comme le tchat du jeu : [canal] cliquable (repondre dans ce canal),
-- pseudo a la couleur de sa classe et cliquable (clic = chuchoter, clic droit = menu du joueur)
local CHAN_LABEL = {
  SAY = { "Dire", "Say", "SAY" }, YELL = { "Crier", "Yell", "YELL" },
  PARTY = { "Groupe", "Party", "PARTY" }, PARTY_LEADER = { "Chef du groupe", "Party Leader", "PARTY" },
  RAID = { "Raid", "Raid", "RAID" }, RAID_LEADER = { "Chef de raid", "Raid Leader", "RAID" },
  RAID_WARNING = { "Avertissement raid", "Raid Warning", "RAID_WARNING" },
  INSTANCE_CHAT = { "Instance", "Instance", "INSTANCE_CHAT" }, INSTANCE_CHAT_LEADER = { "Instance", "Instance", "INSTANCE_CHAT" },
  GUILD = { "Guilde", "Guild", "GUILD" }, OFFICER = { "Officier", "Officer", "OFFICER" },
  WHISPER = { "Chuchotement", "Whisper", nil }, BN_WHISPER = { "Chuchotement", "Whisper", nil },
}
local function LinePrefix(event, author, chanBase, guid, chanIndex)
  local t = event:sub(10)
  local tag = ""
  if t == "CHANNEL" and type(chanIndex) == "number" and type(chanBase) == "string" and chanBase ~= "" then
    tag = "|Hchannel:channel:" .. chanIndex .. "|h[" .. chanBase .. "]|h "
  elseif CHAN_LABEL[t] then
    local lab, ct = L(CHAN_LABEL[t][1], CHAN_LABEL[t][2]), CHAN_LABEL[t][3]
    tag = ct and ("|Hchannel:" .. ct .. "|h[" .. lab .. "]|h ") or ("[" .. lab .. "] ")
  end
  local short = ShortName(author)
  local col
  if type(guid) == "string" and guid ~= "" and GetPlayerInfoByGUID
     and not (issecretvalue and issecretvalue(guid)) then
    local _, cls = GetPlayerInfoByGUID(guid)
    local c = cls and ((CUSTOM_CLASS_COLORS and CUSTOM_CLASS_COLORS[cls]) or (RAID_CLASS_COLORS and RAID_CLASS_COLORS[cls]))
    if c and c.r then col = string.format("ff%02x%02x%02x", math.floor(c.r * 255 + 0.5), math.floor(c.g * 255 + 0.5), math.floor(c.b * 255 + 0.5)) end
  end
  local shown = col and ("|c" .. col .. short .. "|r") or short
  if event ~= "CHAT_MSG_BN_WHISPER" and type(author) == "string" and author ~= "" then
    shown = "|Hplayer:" .. author .. "|h[" .. shown .. "]|h"
  end
  return tag .. shown
end

local function OnChat(event, msg, author, chanFull, chanBase, ncol, guid, chanIndex)
  if type(msg) ~= "string" then return end
  if issecretvalue and (issecretvalue(msg) or issecretvalue(author)) then return end
  -- pont image : envoie le message au traducteur (Bridge.lua)
  if ns.BridgePush then pcall(ns.BridgePush, event, msg, author, chanBase or chanFull, nil, ncol) end
  if not win or not ChatFRDB.enabled then return end
  logDirty = true
  local ok, fr, hit, total = pcall(Translate, msg)
  if not ok then fr, hit, total = msg, 0, 0 end
  local ratio = (total and total > 0) and (hit / total) or 0
  local ctype = event:sub(10)
  if ctype == "CHANNEL" and type(chanIndex) == "number" then ctype = "CHANNEL" .. chanIndex end
  local info = ChatTypeInfo and (ChatTypeInfo[ctype] or ChatTypeInfo[event:sub(10)])
  local r, g, b = 1, 1, 1
  if info then r, g, b = info.r, info.g, info.b end
  local french = LooksFrench(msg)
  local okP, prefix = pcall(LinePrefix, event, author, chanBase, guid, chanIndex)
  if not okP or not prefix then prefix = ShortName(author) end
  if ChatFRDB.journal and not french and ShortName(author) ~= UnitName("player") then
    local chan = (type(chanBase) == "string" and chanBase ~= "") and chanBase or event:sub(10)
    JournalAdd("[" .. chan .. "] " .. ShortName(author) .. " : " .. Plain(msg) .. "\n      -> "
               .. ((fr ~= msg) and Plain(fr) or "(pas d'annotation)"))
  end
  -- mots non traduits : on les compte (hors messages francais)
  if not french and #unknown > 0 then
    local miss = ChatFRDB.missing
    local n = 0
    for _ in pairs(miss) do n = n + 1 end
    for _, w in ipairs(unknown) do
      if miss[w] then miss[w] = miss[w] + 1
      elseif n < 2000 then miss[w] = 1; n = n + 1 end
    end
  end
  -- alerte : mon pseudo ou un mot surveille
  local alert = false
  if ChatFRDB.alert and ShortName(author) ~= UnitName("player") then
    local low = msg:lower()
    local me = UnitName("player")
    if me and low:find(me:lower(), 1, true) then alert = true end
    if not alert then
      for _, kw in ipairs(ChatFRDB.keywords) do
        if low:find(kw, 1, true) then alert = true; break end
      end
    end
  end
  if replaceOn then
    -- rien : la ligne du jeu a deja ete recopiee (voir HookReplaceChat)
  elseif alert then
    msgs:AddMessage("|cffffd100>> |r" .. prefix .. "|cffffd100: " .. msg .. "|r")   -- sans son (regle de l'addon)
  else
    msgs:AddMessage(prefix .. ": " .. msg, r, g, b)
  end
  if fr ~= msg and ChatFRDB.showfr and ratio >= (ChatFRDB.minconf or 0.75) and not french then
    if replaceOn then
      -- la ligne du jeu est-elle deja la ? sinon, on attend qu'elle arrive (voir HookReplaceChat)
      if lastMirror:find(msg, 1, true) then
        AddTrLine(fr)
      else
        pendingTr[#pendingTr + 1] = { msg, fr }
        while #pendingTr > 20 do table.remove(pendingTr, 1) end
      end
    else
      AddTrLine(fr)
    end
  end
end

local f = CreateFrame("Frame")
f:RegisterEvent("ADDON_LOADED")
f:RegisterEvent("PLAYER_LOGIN")
for _, ev in ipairs(EVENTS) do
  f:RegisterEvent(ev)
end
pcall(f.RegisterEvent, f, "CHAT_MSG_PING")   -- pings du groupe ("Par ici"...) ; pcall : absent sur certains clients
-- Fenetre d'annonce "nouvelle version du traducteur" (voir PLAYER_LOGIN).
local TRAD_NOTICE = "1.9.4"   -- 1.9.4 : derniere mise a jour du traducteur a faire a la main
-- Nouveautes affichees une fois dans le tchat apres une mise a jour de ChatFR (pas a la premiere installation).
local CHATFR_VERSION = "1.9"
local function GetNews() return {
  title = L("La " .. CHATFR_VERSION .. " parle anglais !", "Version " .. CHATFR_VERSION .. " speaks English!"),
  items = {
    L("|cffffd100ChatFR et WoW Traducteur parlent anglais|r : l'addon suit la langue du jeu, le traducteur demande au premier lancement.",
      "|cffffd100ChatFR and WoW Traducteur speak English|r: the addon follows your game language, the translator asks at first launch."),
    L("|cffffd100Pi\195\168ces d'or, d'argent et de cuivre|r en ic\195\180nes bien visibles dans WoW Traducteur.",
      "|cffffd100Gold, silver and copper|r shown as clear icons in WoW Traducteur."),
    L("|cffffd100Langue de r\195\169ponse|r : une liste qui s'ouvre vers le haut (EN, DE, ES, puis Autre langue).",
      "|cffffd100Reply language|r: a list that opens upwards (FR, DE, ES, then Other language)."),
    L("|cffffd100Meilleures traductions|r : lfg/lfm, wts/wtb, Deadmines, jargon russe, mots coll\195\169s aux liens.",
      "|cffffd100Better translations|r: lfg/lfm, wts/wtb, French and Russian gamer slang, words stuck to links."),
  },
  hint = L("Pense \195\160 mettre \195\160 jour WoW Traducteur aussi.   /cfr news : revoir ce message",
           "Remember to update WoW Traducteur too.   /cfr news: show this again"),
} end
local newsFrame
local function ShowNews()
  if not newsFrame then
    local NEWS = GetNews()
    local p = CreateFrame("Frame", "ChatFRNews", UIParent, "BackdropTemplate")
    newsFrame = p
    p:SetWidth(470)
    p:SetPoint("CENTER", 0, 140)
    p:SetFrameStrata("DIALOG")
    p:SetClampedToScreen(true)
    p:SetMovable(true)
    p:EnableMouse(true)
    p:RegisterForDrag("LeftButton")
    p:SetScript("OnDragStart", function(self) self:StartMoving() end)
    p:SetScript("OnDragStop", function(self) self:StopMovingOrSizing() end)
    -- cadre classique des boites de dialogue de WoW
    p:SetBackdrop({ bgFile = "Interface\\DialogFrame\\UI-DialogBox-Background",
                    edgeFile = "Interface\\DialogFrame\\UI-DialogBox-Border",
                    tile = true, tileSize = 32, edgeSize = 32,
                    insets = { left = 11, right = 12, top = 12, bottom = 11 } })
    -- en-tete avec le titre
    local hdr = p:CreateTexture(nil, "ARTWORK")
    hdr:SetTexture("Interface\\DialogFrame\\UI-DialogBox-Header")
    hdr:SetSize(340, 64)
    hdr:SetPoint("TOP", 0, 12)
    local htxt = p:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    htxt:SetPoint("TOP", hdr, "TOP", 0, -14)
    htxt:SetText("ChatFR")
    local close = CreateFrame("Button", nil, p, "UIPanelCloseButton")
    close:SetPoint("TOPRIGHT", -6, -6)
    -- icone + titre
    local icon = p:CreateTexture(nil, "ARTWORK")
    icon:SetTexture("Interface\\Icons\\INV_Misc_Note_01")
    icon:SetSize(36, 36)
    icon:SetPoint("TOPLEFT", 26, -34)
    local title = p:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    title:SetPoint("LEFT", icon, "RIGHT", 12, 0)
    title:SetText(NEWS.title)
    -- une ligne par nouveaute, avec une puce doree
    local y = -86
    for _, txt in ipairs(NEWS.items) do
      local dot = p:CreateFontString(nil, "OVERLAY", "GameFontNormal")
      dot:SetPoint("TOPLEFT", 30, y)
      dot:SetText("\226\128\162")
      local fs = p:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
      fs:SetPoint("TOPLEFT", 46, y)
      fs:SetWidth(390)
      fs:SetJustifyH("LEFT")
      fs:SetText(txt)
      y = y - math.max(16, fs:GetStringHeight()) - 10
    end
    local hint = p:CreateFontString(nil, "OVERLAY", "GameFontDisableSmall")
    hint:SetPoint("TOP", 0, y - 6)
    hint:SetText(NEWS.hint)
    local ok = CreateFrame("Button", nil, p, "UIPanelButtonTemplate")
    ok:SetSize(130, 24)
    ok:SetPoint("BOTTOM", 0, 20)
    ok:SetText("OK")
    ok:SetScript("OnClick", function() p:Hide() end)
    p:SetHeight(-y + 70)
    tinsert(UISpecialFrames, "ChatFRNews")      -- Echap ferme la fenetre
  end
  newsFrame:Show()
end
-- lien direct vers le dernier zip du traducteur (toujours le meme, sans passer par la page GitHub)
-- (noticeFrame : declaree plus haut, avec les themes)

local function ShowTradNotice()
  if not noticeFrame then
    local p = CreateFrame("Frame", "ChatFRNotice", UIParent, "BackdropTemplate")
    noticeFrame = p
    p:SetSize(460, 225)
    p:SetPoint("CENTER", 0, 120)
    p:SetFrameStrata("DIALOG")
    p:SetClampedToScreen(true)
    p:SetMovable(true)
    p:EnableMouse(true)
    p:RegisterForDrag("LeftButton")
    p:SetScript("OnDragStart", function(self) self:StartMoving() end)
    p:SetScript("OnDragStop", function(self) self:StopMovingOrSizing() end)
    p:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 2 })
    p:SetBackdropColor(0, 0, 0, 0.95)
    p:SetBackdropBorderColor(1, 0.82, 0, 1)
    pcall(ApplyTheme)

    local title = p:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    title:SetPoint("TOP", 0, -14)
    title:SetText(L("Mets WoW Traducteur \195\160 jour : ", "Update WoW Traducteur: ") .. TRAD_NOTICE)

    local body = p:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    body:SetPoint("TOP", title, "BOTTOM", 0, -12)
    body:SetWidth(430)
    body:SetJustifyH("CENTER")
    body:SetText(L("C'est la |cffffd100derni\195\168re mise \195\160 jour \195\160 faire \195\160 la main|r : ensuite, WoW Traducteur\n" ..
                   "se met \195\160 jour tout seul, en un clic (bouton \194\171 Mettre \195\160 jour \194\187).\n" ..
                   "Pas encore le traducteur ? C'est un petit programme gratuit \195\160 lancer \195\160 c\195\180t\195\169 du jeu.\n" ..
                   "T\195\169l\195\169charge le zip WoW-Traducteur avec ce lien direct :",
                   "This is the |cffffd100last update to do by hand|r: after that, WoW Traducteur\n" ..
                   "updates itself in one click (\"Update\" button).\n" ..
                   "Don't have the translator yet? It's a small free program to run next to the game.\n" ..
                   "Download the WoW-Traducteur zip with this direct link:"))

    -- Adresse dans une zone de texte : clic dedans puis Ctrl+C pour la copier.
    local eb = CreateFrame("EditBox", nil, p, "InputBoxTemplate")
    eb:SetSize(420, 24)
    eb:SetPoint("TOP", body, "BOTTOM", 0, -10)
    eb:SetAutoFocus(false)
    eb:SetText(TRAD_URL)
    eb:SetCursorPosition(0)
    eb:SetScript("OnTextChanged", function(self, user) if user then self:SetText(TRAD_URL) end end)
    eb:SetScript("OnEditFocusGained", function(self) self:HighlightText() end)
    eb:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    eb:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)

    local hint = p:CreateFontString(nil, "OVERLAY", "GameFontDisableSmall")
    hint:SetPoint("TOP", eb, "BOTTOM", 0, -4)
    hint:SetText(L("(clique sur l'adresse puis Ctrl+C pour la copier)", "(click the address then Ctrl+C to copy it)"))

    local ok = CreateFrame("Button", nil, p, "UIPanelButtonTemplate")
    ok:SetSize(120, 24)
    ok:SetPoint("BOTTOM", 0, 14)
    ok:SetText("OK")
    ok:SetScript("OnClick", function()
      ChatFRDB.tradNotice = TRAD_NOTICE          -- ne plus afficher pour cette version
      p:Hide()
    end)
  end
  noticeFrame:Show()
end

-- 2.0.7.1 : la 2.0.7 de WoW Traducteur ne demarrait pas (corrigee le 4/12). Fenetre remontree a chaque
-- connexion tant que le joueur n'a pas clique "OK" (seulement si ChatFR est utilise avec le traducteur).
local BUG_NOTICE = "207"
local bugFrame
local function ShowBugNotice()
  if not bugFrame then
    local p = CreateFrame("Frame", "ChatFRBugNotice", UIParent, "BackdropTemplate")
    bugFrame = p
    p:SetSize(480, 290)
    p:SetPoint("CENTER", 0, 120)
    p:SetFrameStrata("DIALOG")
    p:SetClampedToScreen(true)
    p:SetMovable(true)
    p:EnableMouse(true)
    p:RegisterForDrag("LeftButton")
    p:SetScript("OnDragStart", function(self) self:StartMoving() end)
    p:SetScript("OnDragStop", function(self) self:StopMovingOrSizing() end)
    p:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 2 })
    p:SetBackdropColor(0, 0, 0, 0.95)
    p:SetBackdropBorderColor(1, 0.82, 0, 1)

    local title = p:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
    title:SetPoint("TOP", 0, -14)
    title:SetText(L("WoW Traducteur 2.0.7 : bug corrig\195\169", "WoW Traducteur 2.0.7: bug fixed"))

    local body = p:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    body:SetPoint("TOP", title, "BOTTOM", 0, -12)
    body:SetWidth(450)
    body:SetJustifyH("LEFT")
    body:SetText(L("La premi\195\168re version 2.0.7 de WoW Traducteur avait un bug : |cffffd100le programme ne s'ouvrait plus|r.\n" ..
                   "C'est corrig\195\169. Si ton traducteur ne d\195\169marre plus :\n\n" ..
                   "|cffffd1001.|r Ret\195\169l\195\169charge WoW Traducteur avec ce lien (clique dessus puis Ctrl+C pour le copier).\n" ..
                   "|cffffd1002.|r Ouvre le zip et remplace ton dossier |cffffd100Traducteur|r par celui du zip.\n" ..
                   "|cffffd1003.|r Relance le traducteur.\n\n" ..
                   "Tes r\195\169glages sont conserv\195\169s. Si ton traducteur s'ouvre normalement, tu n'as rien \195\160 faire.\n" ..
                   "D\195\169sol\195\169 pour la g\195\170ne !",
                   "The first version 2.0.7 of WoW Traducteur had a bug: |cffffd100the program no longer opened|r.\n" ..
                   "It's fixed. If your translator doesn't start anymore:\n\n" ..
                   "|cffffd1001.|r Download WoW Traducteur again with this link (click it then Ctrl+C to copy it).\n" ..
                   "|cffffd1002.|r Open the zip and replace your |cffffd100Traducteur|r folder with the one in the zip.\n" ..
                   "|cffffd1003.|r Start the translator again.\n\n" ..
                   "Your settings are kept. If your translator opens normally, you have nothing to do.\n" ..
                   "Sorry for the trouble!"))

    local eb = CreateFrame("EditBox", nil, p, "InputBoxTemplate")
    eb:SetSize(440, 24)
    eb:SetPoint("TOP", body, "BOTTOM", 0, -10)
    eb:SetAutoFocus(false)
    eb:SetText(TRAD_URL)
    eb:SetCursorPosition(0)
    eb:SetScript("OnTextChanged", function(self, user) if user then self:SetText(TRAD_URL) end end)
    eb:SetScript("OnEditFocusGained", function(self) self:HighlightText() end)
    eb:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    eb:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)

    local ok = CreateFrame("Button", nil, p, "UIPanelButtonTemplate")
    ok:SetSize(120, 24)
    ok:SetPoint("BOTTOM", 0, 14)
    ok:SetText("OK")
    ok:SetScript("OnClick", function()
      ChatFRDB.bugNotice = BUG_NOTICE           -- ne plus afficher
      p:Hide()
    end)
    p:SetHeight(body:GetStringHeight() + 140)
  end
  bugFrame:Show()
end

-- 2.0.6 : premier lancement : le joueur choisit "ChatFR seul" ou "avec WoW Traducteur",
-- et les reglages sont mis comme il faut pour ce choix (modifiables ensuite dans les reglages).
local function ApplyMode(mode)
  ChatFRDB.mode = mode
  ChatFRDB.needMode = nil
  ChatFRDB.enabled = true
  ChatFRDB.linktips = true
  ChatFRDB.skipfr = true
  ChatFRDB.skipme = true
  ChatFRDB.showfr = true
  if mode == "local" then
    -- tout dans le jeu : la fenetre ChatFR affiche le tchat avec les mots traduits
    if ChatFRDB.hideWoWChat then          -- 2.0.8 : option du mode traducteur, plus utile ici
      ChatFRDB.hideWoWChat = nil            -- (repassera cochee par defaut si on rechoisit le traducteur)
      if not ChatFRDB.replacechat and ns.RestoreWoWChat then pcall(ns.RestoreWoWChat) end
    end
    ChatFRDB.hidden = false
    if win then win:Show() end
    ChatFRDB.chatnotes = false            -- deja dans la fenetre ChatFR : pas en double dans le tchat
    ChatFRDB.common = true
    ChatFRDB.autolog = false              -- le log ne sert qu'au traducteur
    if LoggingChat and LoggingChat() then LoggingChat(false) end
    ChatFRDB.bridge = false               -- pas de bande de cases a l'ecran
    if ns.BridgeSetShown then pcall(ns.BridgeSetShown, false) end
    ChatFRDB.brNpc, ChatFRDB.brSystem, ChatFRDB.brLoot = false, false, false
    ChatFRDB.brXp, ChatFRDB.brRep, ChatFRDB.brSkill = false, false, false
    ChatFRDB.tradNotice = TRAD_NOTICE     -- pas d'annonce du traducteur
    Say(L("mode |cffffd100ChatFR seul|r : la fen\195\170tre ChatFR affiche le tchat avec les mots traduits. Bouton \194\171 Traduire EN \194\187 pour r\195\169pondre en anglais.",
          "|cffffd100ChatFR only|r mode: the ChatFR window shows the chat with translated words. \"Traduire EN\" button to reply in English."))
  else
    -- le traducteur affiche les traductions : ChatFR lui envoie le tchat, sa fenetre reste cachee
    if ChatFRDB.replacechat then
      ChatFRDB.replacechat = false
      if ns.RestoreWoWChat then pcall(ns.RestoreWoWChat) end   -- 2.0.6 : plus besoin de /reload
    end
    ChatFRDB.hidden = true
    if win then win:Hide() end
    -- 2.0.8 : "Cacher le tchat de WoW" coche par defaut (le traducteur affiche le tchat a la place) ;
    -- decoche par le joueur : on respecte son choix
    if ChatFRDB.hideWoWChat == nil then ChatFRDB.hideWoWChat = true end
    if ns.ApplyHideWoWChat then pcall(ns.ApplyHideWoWChat) end
    ChatFRDB.chatnotes = false
    ChatFRDB.autolog = true
    if LoggingChat and not LoggingChat() then LoggingChat(true) end
    ChatFRDB.bridge = true
    if ns.BridgeSetShown then pcall(ns.BridgeSetShown, true) end
    -- 2.0.6 : tous les messages en plus envoyes au traducteur (PNJ, systeme, butin, XP, reputation, competences)
    ChatFRDB.brNpc, ChatFRDB.brSystem, ChatFRDB.brLoot = true, true, true
    ChatFRDB.brXp, ChatFRDB.brRep, ChatFRDB.brSkill = true, true, true
    Say(L("mode |cffffd100avec WoW Traducteur|r : lance le traducteur \195\160 c\195\180t\195\169 du jeu, il affiche les traductions.",
          "|cffffd100With WoW Traducteur|r mode: run the translator next to the game, it shows the translations."))
    ChatFRDB.tradNotice = TRAD_NOTICE     -- le lien est donne juste apres, dans la fenetre de bienvenue
  end
end
ns.ApplyMode = ApplyMode

local modeFrame
local function ShowModeChooser()
  if not modeFrame then
    -- 2.0.6 : meme style que la fenetre des reglages (couleurs du theme, cadres fins, boutons plats)
    local p = CreateFrame("Frame", "ChatFRMode", UIParent, "BackdropTemplate")
    modeFrame = p
    p:SetSize(560, 400)
    p:SetPoint("CENTER", 0, 80)
    p:SetFrameStrata("DIALOG")
    p:SetClampedToScreen(true)
    p:SetMovable(true)
    p:EnableMouse(true)
    p:RegisterForDrag("LeftButton")
    p:SetScript("OnDragStart", function(self) self:StartMoving() end)
    p:SetScript("OnDragStop", function(self) self:StopMovingOrSizing() end)
    p:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
    local sk = { fg = {}, mu = {}, ac = {}, lines = {}, cards = {}, btns = {} }

    local brand = p:CreateFontString(nil, "OVERLAY", "GameFontNormalHuge")
    brand:SetPoint("TOPLEFT", 24, -20)
    brand:SetText("ChatFR")
    sk.ac[#sk.ac + 1] = brand
    local sub = p:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    sub:SetPoint("LEFT", brand, "RIGHT", 10, -2)
    sub:SetText(L("Bienvenue", "Welcome"))
    sk.mu[#sk.mu + 1] = sub
    local q = p:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    q:SetPoint("TOPLEFT", brand, "BOTTOMLEFT", 0, -10)
    q:SetText(L("Comment veux-tu traduire le tchat ?", "How do you want to translate the chat?"))
    sk.fg[#sk.fg + 1] = q
    local line = p:CreateTexture(nil, "BORDER")
    line:SetPoint("TOPLEFT", 1, -82)
    line:SetPoint("TOPRIGHT", -1, -82)
    line:SetHeight(1)
    sk.lines[#sk.lines + 1] = line

    local CARDS = {
      { "local", L("ChatFR seul", "ChatFR only"), L("Traduction mot à mot, directement dans le jeu.", "Word-by-word translation, right in the game."),
        { L("Traduit les mots et abréviations (LFG, WTS, mats...) un par un", "Translates words and abbreviations (LFG, WTS, mats...) one by one"),
          L("Rapide, sans Internet, rien à installer, mais les phrases restent approximatives", "Fast, no Internet, nothing to install, but sentences stay rough"),
          L("Le tchat traduit s'affiche dans la fenêtre ChatFR", "The translated chat shows in the ChatFR window"),
          L("Bouton « Traduire EN » pour répondre en anglais", "\"Traduire EN\" button to reply in English") } },
      { "trad", L("Avec WoW Traducteur", "With WoW Traducteur"), L("Vraie traduction des phrases, avec un programme à côté du jeu.", "Real sentence translation, with a program next to the game."),
        { L("Traduit les phrases entières, de toutes les langues (Google Traduction)", "Translates whole sentences, from any language (Google Translate)"),
          L("Bien plus juste, mais il faut télécharger le programme et avoir Internet", "Much more accurate, but you need to download the program and have Internet"),
          L("Les traductions s'affichent dans la fenêtre du programme", "Translations show in the program's window"),
          L("Tu écris en français, il traduit ta réponse pour toi", "You write in French, it translates your reply for you") } },
    }
    -- 2.0.6 : petit bouton texte en haut a droite ("Annuler" / "Retour") : gris, couleur du theme au survol
    sk.tbtns = {}
    local function TextButton(parent, label, onClick)
      local b = CreateFrame("Button", nil, parent)
      b:SetHeight(20)
      b.fs = b:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
      b.fs:SetPoint("RIGHT")
      b.fs:SetText(label)
      b:SetWidth((b.fs:GetStringWidth() or 50) + 4)
      b:SetPoint("TOPRIGHT", -22, -22)
      b:SetScript("OnClick", onClick)
      b:SetScript("OnEnter", function() b.hover = true; if p.Retheme then p.Retheme() end end)
      b:SetScript("OnLeave", function() b.hover = false; if p.Retheme then p.Retheme() end end)
      sk.tbtns[#sk.tbtns + 1] = b
      return b
    end

    -- une carte : titre, phrase, points, bouton plat a la couleur du theme
    local function MakeCard(parent, i, title, desc, bullets, btnText, onClick)
      local card = CreateFrame("Button", nil, parent, "BackdropTemplate")
      card:SetSize(248, 252)
      card:SetPoint("TOPLEFT", 24 + (i - 1) * 264, -100)
      card:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
      sk.cards[#sk.cards + 1] = card
      local ct = card:CreateFontString(nil, "OVERLAY", "GameFontNormalLarge")
      ct:SetPoint("TOPLEFT", 16, -14)
      ct:SetText(title)
      sk.fg[#sk.fg + 1] = ct
      local cs = card:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
      cs:SetPoint("TOPLEFT", ct, "BOTTOMLEFT", 0, -5)
      cs:SetWidth(218)
      cs:SetJustifyH("LEFT")
      cs:SetText(desc)
      sk.mu[#sk.mu + 1] = cs
      local y = -62
      for _, txt in ipairs(bullets) do
        local dot = card:CreateTexture(nil, "ARTWORK")
        dot:SetSize(4, 4)
        dot:SetPoint("TOPLEFT", 18, y - 5)
        sk.lines[#sk.lines + 1] = dot
        dot.isDot = true
        local fs = card:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
        fs:SetPoint("TOPLEFT", 30, y)
        fs:SetWidth(204)
        fs:SetJustifyH("LEFT")
        fs:SetText(txt)
        sk.fg[#sk.fg + 1] = fs
        y = y - math.max(14, fs:GetStringHeight() or 14) - 8
      end
      local b = CreateFrame("Button", nil, card)
      b:SetSize(216, 26)
      b:SetPoint("BOTTOM", 0, 14)
      b.bg = b:CreateTexture(nil, "BACKGROUND")
      b.bg:SetAllPoints()
      b.fs = b:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
      b.fs:SetPoint("CENTER")
      b.fs:SetText(btnText)
      sk.btns[#sk.btns + 1] = b
      b:SetScript("OnClick", onClick)
      card:SetScript("OnClick", onClick)
      -- survol : le cadre de la carte prend la couleur du theme
      local function over(on) card.hover = on; if p.Retheme then p.Retheme() end end
      card:SetScript("OnEnter", function() over(true) end)
      card:SetScript("OnLeave", function() over(false) end)
      b:SetScript("OnEnter", function() over(true) end)
      b:SetScript("OnLeave", function() over(false) end)
      return card
    end

    local function OpenSettingsAfter()
      p:Hide()
      if settingsPanel then
        settingsPanel:ClearAllPoints()
        settingsPanel:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
        settingsPanel:Show()
      end
    end

    -- 2.0.6 : 2e etape pour "ChatFR seul" : remplacer le tchat de WoW ou non (meme style, par-dessus)
    local ask = CreateFrame("Frame", nil, p, "BackdropTemplate")
    ask:SetAllPoints()
    ask:SetFrameLevel(p:GetFrameLevel() + 20)
    ask:EnableMouse(true)
    ask:RegisterForDrag("LeftButton")
    ask:SetScript("OnDragStart", function() p:StartMoving() end)
    ask:SetScript("OnDragStop", function() p:StopMovingOrSizing() end)
    ask:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
    sk.panels = { ask }
    p.ask = ask
    local abrand = ask:CreateFontString(nil, "OVERLAY", "GameFontNormalHuge")
    abrand:SetPoint("TOPLEFT", 24, -20)
    abrand:SetText("ChatFR")
    sk.ac[#sk.ac + 1] = abrand
    local asub = ask:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    asub:SetPoint("LEFT", abrand, "RIGHT", 10, -2)
    asub:SetText(L("ChatFR seul", "ChatFR only"))
    sk.mu[#sk.mu + 1] = asub
    local aq = ask:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    aq:SetPoint("TOPLEFT", abrand, "BOTTOMLEFT", 0, -10)
    aq:SetText(L("Veux-tu que ChatFR remplace le tchat de WoW ?", "Should ChatFR replace the WoW chat?"))
    sk.fg[#sk.fg + 1] = aq
    local aline = ask:CreateTexture(nil, "BORDER")
    aline:SetPoint("TOPLEFT", 1, -82)
    aline:SetPoint("TOPRIGHT", -1, -82)
    aline:SetHeight(1)
    sk.lines[#sk.lines + 1] = aline
    local function answer(yes)
      ApplyMode("local")                  -- le choix n'est enregistre qu'ici (on peut encore faire "Retour")
      if yes then
        local was = ChatFRDB.replacechat
        ChatFRDB.replacePlaced = nil          -- 2.0.6 : se cale sur la place du tchat de WoW
        ChatFRDB.replacechat = true
        if not was and ns.RestoreWoWChat then pcall(ns.RestoreWoWChat, true) end   -- rechargement
      elseif ChatFRDB.replacechat then
        ChatFRDB.replacechat = false
        ChatFRDB.keepPlaced = nil             -- apres le rechargement : au-dessus du tchat de WoW
        if ns.RestoreWoWChat then pcall(ns.RestoreWoWChat) end
      else
        pcall(PlaceAboveWoWChat)              -- 2.0.6 : juste au-dessus du tchat de WoW
      end
      OpenSettingsAfter()
    end
    MakeCard(ask, 1, L("Oui, remplacer", "Yes, replace"), L("Un seul tchat à l'écran : celui de ChatFR.", "A single chat on screen: ChatFR's."),
      { L("ChatFR prend la place de l'onglet Général", "ChatFR takes the General tab's place"),
        L("La case pour écrire passe sous ChatFR", "The typing box moves under ChatFR"),
        L("Journal de combat dans l'onglet « Combat »", "Combat log in the \"Combat\" tab") },
      L("Remplacer", "Replace"), function() answer(true) end)
    MakeCard(ask, 2, L("Non, garder les deux", "No, keep both"), L("Le tchat de WoW reste comme avant.", "The WoW chat stays as before."),
      { L("La fenêtre ChatFR s'affiche à côté", "The ChatFR window shows next to it"),
        L("Tu la places où tu veux", "Put it wherever you like"),
        L("Modifiable dans les réglages", "Can be changed in the settings") },
      L("Garder", "Keep"), function() answer(false) end)
    local ahint = ask:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    ahint:SetPoint("BOTTOM", 0, 16)
    ahint:SetText(L("Tu pourras changer plus tard : réglages de ChatFR > Fenêtre du tchat",
                    "You can change later: ChatFR settings > Chat window"))
    sk.mu[#sk.mu + 1] = ahint
    TextButton(ask, L("< Retour", "< Back"), function() ask:Hide() end)
    ask:Hide()

    -- 2.0.6 : 2e etape pour "Avec WoW Traducteur" : rappel du programme a telecharger, lien a copier
    local dl = CreateFrame("Frame", nil, p, "BackdropTemplate")
    dl:SetAllPoints()
    dl:SetFrameLevel(p:GetFrameLevel() + 20)
    dl:EnableMouse(true)
    dl:RegisterForDrag("LeftButton")
    dl:SetScript("OnDragStart", function() p:StartMoving() end)
    dl:SetScript("OnDragStop", function() p:StopMovingOrSizing() end)
    dl:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
    sk.panels[#sk.panels + 1] = dl
    p.dl = dl
    local dbrand = dl:CreateFontString(nil, "OVERLAY", "GameFontNormalHuge")
    dbrand:SetPoint("TOPLEFT", 24, -20)
    dbrand:SetText("ChatFR")
    sk.ac[#sk.ac + 1] = dbrand
    local dsub = dl:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    dsub:SetPoint("LEFT", dbrand, "RIGHT", 10, -2)
    dsub:SetText(L("Avec WoW Traducteur", "With WoW Traducteur"))
    sk.mu[#sk.mu + 1] = dsub
    local dq = dl:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    dq:SetPoint("TOPLEFT", dbrand, "BOTTOMLEFT", 0, -10)
    dq:SetText(L("N'oublie pas de télécharger WoW Traducteur", "Don't forget to download WoW Traducteur"))
    sk.fg[#sk.fg + 1] = dq
    local dline = dl:CreateTexture(nil, "BORDER")
    dline:SetPoint("TOPLEFT", 1, -82)
    dline:SetPoint("TOPRIGHT", -1, -82)
    dline:SetHeight(1)
    sk.lines[#sk.lines + 1] = dline
    local dcard = CreateFrame("Frame", nil, dl, "BackdropTemplate")
    dcard:SetPoint("TOPLEFT", 24, -100)
    dcard:SetPoint("TOPRIGHT", -24, -100)
    dcard:SetHeight(150)
    dcard:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
    sk.cards[#sk.cards + 1] = dcard
    local y = -16
    for _, txt in ipairs({
      L("WoW Traducteur est un petit programme gratuit, à part, à lancer à côté du jeu.", "WoW Traducteur is a small free program, separate from the game, to run next to it."),
      L("Il ne s'installe pas avec l'addon : télécharge-le sur GitHub avec ce lien.", "It doesn't come with the addon: download it from GitHub with this link."),
      L("Ensuite, il se met à jour tout seul, en un clic.", "After that, it updates itself in one click.") }) do
      local dot = dcard:CreateTexture(nil, "ARTWORK")
      dot:SetSize(4, 4)
      dot:SetPoint("TOPLEFT", 18, y - 5)
      dot.isDot = true
      sk.lines[#sk.lines + 1] = dot
      local fs = dcard:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
      fs:SetPoint("TOPLEFT", 30, y)
      fs:SetPoint("RIGHT", dcard, "RIGHT", -16, 0)
      fs:SetJustifyH("LEFT")
      fs:SetText(txt)
      sk.fg[#sk.fg + 1] = fs
      y = y - 22
    end
    local eb = CreateFrame("EditBox", nil, dcard, "InputBoxTemplate")
    eb:SetHeight(24)
    eb:SetPoint("TOPLEFT", 24, y - 8)
    eb:SetPoint("TOPRIGHT", -18, y - 8)
    eb:SetAutoFocus(false)
    eb:SetFontObject(GameFontHighlightSmall)
    eb:SetText(TRAD_URL)
    eb:SetCursorPosition(0)
    eb:SetScript("OnTextChanged", function(self, user) if user then self:SetText(TRAD_URL); self:HighlightText() end end)
    eb:SetScript("OnEditFocusGained", function(self) self:HighlightText() end)
    eb:SetScript("OnMouseUp", function(self) self:SetFocus(); self:HighlightText() end)
    eb:SetScript("OnEscapePressed", function(self) self:ClearFocus() end)
    eb:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    local eh = dcard:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    eh:SetPoint("TOPLEFT", eb, "BOTTOMLEFT", -6, -6)
    eh:SetText(L("Clique sur le lien, Ctrl+C, puis colle-le dans ton navigateur (Ctrl+V).",
                 "Click the link, Ctrl+C, then paste it in your browser (Ctrl+V)."))
    sk.mu[#sk.mu + 1] = eh
    local okb = CreateFrame("Button", nil, dl)
    okb:SetSize(216, 26)
    okb:SetPoint("BOTTOM", 0, 34)
    okb.bg = okb:CreateTexture(nil, "BACKGROUND")
    okb.bg:SetAllPoints()
    okb.fs = okb:CreateFontString(nil, "OVERLAY", "GameFontHighlight")
    okb.fs:SetPoint("CENTER")
    okb.fs:SetText(L("C'est noté", "Got it"))
    sk.btns[#sk.btns + 1] = okb
    okb:SetScript("OnClick", function()
      ApplyMode("trad")                   -- le choix n'est enregistre qu'ici (on peut encore faire "Retour")
      p:Hide()
      if ns.OpenTradPage then pcall(ns.OpenTradPage) else OpenSettingsAfter() end
    end)
    local dhint = dl:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    dhint:SetPoint("BOTTOM", 0, 14)
    dhint:SetText(L("Tu retrouveras ce lien dans les réglages (WoW Traducteur) ou avec /cfr trad",
                    "You'll find this link in the settings (WoW Translator) or with /cfr trad"))
    sk.mu[#sk.mu + 1] = dhint
    TextButton(dl, L("< Retour", "< Back"), function() dl:Hide() end)
    dl:Hide()

    for i, c in ipairs(CARDS) do
      MakeCard(p, i, c[2], c[3], c[4], L("Choisir", "Choose"), function()
        if c[1] == "local" then ask:Show() else dl:Show() end
      end)
    end
    -- 2.0.6 : "Annuler" (mauvais clic) : rien ne change. Nouvelle installation : la question revient a la
    -- prochaine connexion (ou /cfr mode).
    TextButton(p, L("Annuler", "Cancel"), function()
      p:Hide()
      if ChatFRDB.needMode and not ChatFRDB.mode then
        Say(L("aucun choix fait : la question reviendra \195\160 la prochaine connexion (ou /cfr mode).",
              "no choice made: you'll be asked again next login (or /cfr mode)."))
      end
    end)
    local hint = p:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
    hint:SetPoint("BOTTOM", 0, 16)
    hint:SetText(L("Tu pourras changer plus tard : réglages de ChatFR ou /cfr mode",
                   "You can change later: ChatFR settings or /cfr mode"))
    sk.mu[#sk.mu + 1] = hint

    function p.Retheme()
      local th = CurTheme()
      local bg, ac, fg = th.bg, th.accent, th.fg
      local function mix(a, t) return a[1] * (1 - t) + fg[1] * t, a[2] * (1 - t) + fg[2] * t, a[3] * (1 - t) + fg[3] * t end
      p:SetBackdropColor(bg[1], bg[2], bg[3], 0.97)
      p:SetBackdropBorderColor(mix(bg, 0.25))
      for _, b in ipairs(sk.tbtns or {}) do
        if b.hover then b.fs:SetTextColor(ac[1], ac[2], ac[3]) else b.fs:SetTextColor(mix(bg, 0.6)) end
      end
      for _, f in ipairs(sk.panels or {}) do
        f:SetBackdropColor(bg[1], bg[2], bg[3], 1)
        f:SetBackdropBorderColor(mix(bg, 0.25))
      end
      for _, fs in ipairs(sk.fg) do fs:SetTextColor(fg[1], fg[2], fg[3]) end
      for _, fs in ipairs(sk.mu) do fs:SetTextColor(mix(bg, 0.6)) end
      for _, fs in ipairs(sk.ac) do fs:SetTextColor(ac[1], ac[2], ac[3]) end
      for _, t in ipairs(sk.lines) do
        if t.isDot then t:SetColorTexture(ac[1], ac[2], ac[3], 1)
        else local r, g, b = mix(bg, 0.14); t:SetColorTexture(r, g, b, 1) end
      end
      for _, c in ipairs(sk.cards) do
        c:SetBackdropColor(mix(bg, 0.05))
        if c.hover then c:SetBackdropBorderColor(ac[1], ac[2], ac[3], 1) else c:SetBackdropBorderColor(mix(bg, 0.22)) end
      end
      -- texte du bouton : noir sur une couleur claire, blanc sur une couleur foncee
      local dark = (ac[1] * 0.3 + ac[2] * 0.59 + ac[3] * 0.11) > 0.55
      for _, b in ipairs(sk.btns) do
        b.bg:SetColorTexture(ac[1], ac[2], ac[3], 1)
        if dark then b.fs:SetTextColor(0.05, 0.05, 0.05) else b.fs:SetTextColor(1, 1, 1) end
      end
    end
    p:SetScript("OnShow", function() pcall(p.Retheme) end)
    tinsert(UISpecialFrames, "ChatFRMode")
  end
  ns.modeFrame = modeFrame
  if modeFrame.ask then modeFrame.ask:Hide() end   -- on repart toujours de la 1re question
  if modeFrame.dl then modeFrame.dl:Hide() end
  modeFrame:Show()
  pcall(modeFrame.Retheme)
end
ns.ShowModeChooser = ShowModeChooser

-- Chuchotement Battle.net : l'auteur arrive sous forme de code protege ("|Ks18|k") que seul
-- le tchat du jeu sait afficher. On le remplace par le nom du BattleTag (ou du personnage).
local function BNetName(bnID)
  if not bnID or not C_BattleNet or not C_BattleNet.GetAccountInfoByID then return nil end
  local info = C_BattleNet.GetAccountInfoByID(bnID)
  if not info then return nil end
  if type(info.battleTag) == "string" and info.battleTag ~= "" then
    return (info.battleTag:gsub("#.*$", ""))
  end
  local g = info.gameAccountInfo
  if g and type(g.characterName) == "string" and g.characterName ~= "" then return g.characterName end
  return nil
end

-- Messages en option pour le traducteur (PNJ, systeme, butin) : deja en francais, ils vont
-- seulement au pont image, pas dans la fenetre ChatFR. Desactives par defaut (Reglages ChatFR).
local EXTRA_OPT = { npc = "brNpc", system = "brSystem", temote = "brSystem", loot = "brLoot", spent = "brLoot", faction = "brSystem" }
for ev, kind in pairs(ns.BRIDGE_KIND or {}) do
  if EXTRA_OPT[kind] then pcall(f.RegisterEvent, f, ev) end   -- pcall : evenement absent de ce client
end

-- experience, reputation et competences : chacun sa case (le traducteur recoit toujours "faction", pour la couleur)
local EVENT_OPT = { CHAT_MSG_COMBAT_XP_GAIN = "brXp", CHAT_MSG_COMBAT_FACTION_CHANGE = "brRep", CHAT_MSG_SKILL = "brSkill" }

local function PushExtra(event, kind, text, author, ncol)
  if not ChatFRDB or not ChatFRDB[EVENT_OPT[event] or EXTRA_OPT[kind]] or not ns.BridgePush then return end
  -- en donjon / combat, le jeu rend certains textes "secrets" (illisibles pour les addons)
  if issecretvalue and (issecretvalue(text) or issecretvalue(author)) then return end
  if type(text) ~= "string" or text == "" then return end
  author = type(author) == "string" and author or ""
  if event == "CHAT_MSG_MONSTER_EMOTE" or event == "CHAT_MSG_RAID_BOSS_EMOTE" then
    text = text:gsub("%%s", (author:gsub("%%", "%%%%")))      -- "%s attaque !" -> "Hogger attaque !"
    author = ""
  elseif kind ~= "npc" and kind ~= "temote" then
    author = ""                                                -- le texte est deja une phrase complete
  end
  -- temote ("Malya salue Bob.") : le nom est garde a part pour le colorer, le traducteur ne l'ajoute pas devant
  pcall(ns.BridgePush, event, text, author, nil, nil, ncol)
end

-- Hotel des ventes ("Enchere creee", "Un acheteur a ete trouve pour votre enchere de...") : le jeu ecrit
-- ces messages directement dans la fenetre de tchat, sans evenement CHAT_MSG (verifie en jeu). On les
-- reconnait grace aux textes du jeu lui-meme (dans sa langue) et seulement ceux-la.
local AH_STRINGS = { "ERR_AUCTION_STARTED", "ERR_AUCTION_REMOVED", "ERR_AUCTION_SOLD_S", "ERR_AUCTION_WON_S",
                     "ERR_AUCTION_OUTBID_S", "ERR_AUCTION_EXPIRED_S", "ERR_AUCTION_BID_PLACED" }
local ahPatterns, recentSys = nil, {}

local function FmtPattern(fmt)                 -- "Votre enchere de %s a expire." -> motif Lua
  local parts, rest = {}, fmt
  while true do
    local a, b = rest:find("%%%d*%$?s")
    if not a then break end
    parts[#parts + 1] = rest:sub(1, a - 1)
    rest = rest:sub(b + 1)
  end
  parts[#parts + 1] = rest
  for i, part in ipairs(parts) do parts[i] = part:gsub("[%(%)%.%%%+%-%*%?%[%]%^%$]", "%%%0") end
  return table.concat(parts, ".+")
end

local function OnChatAdd(_, m)
  if type(m) ~= "string" or m == "" or (issecretvalue and issecretvalue(m)) then return end
  if not ChatFRDB or not ChatFRDB.brSystem then return end
  if not ahPatterns then
    ahPatterns = {}
    for _, key in ipairs(AH_STRINGS) do
      local fmt = _G[key]
      if type(fmt) == "string" and fmt ~= "" then ahPatterns[#ahPatterns + 1] = FmtPattern(fmt) end
    end
  end
  -- heure eventuelle devant ("18:59 ", "[06:59 PM] ") retiree d'abord
  local stamp
  m, stamp = m:gsub("^|c%x%x%x%x%x%x%x%x", ""):gsub("^%[?%d%d?:%d%d[:%d]*", "")
  if stamp > 0 then
    m = m:gsub("^%s*[AaPp][Mm]([%]%s|])", "%1"):gsub("^%]", ""):gsub("^|r", ""):gsub("^%]", ""):gsub("^%s+", "")
  end
  for _, pat in ipairs(ahPatterns) do
    local a, b = m:find(pat)
    -- seulement en debut de ligne (apres l'heure eventuelle) : pas un joueur qui ecrit la meme phrase
    if a and m:sub(1, a - 1):find("^[%d%s:%[%]%.APMapm]*$") then
      local txt = m:sub(a, b)                  -- sans l'heure eventuelle devant
      local now = GetTime and GetTime() or 0
      if recentSys[txt] and now - recentSys[txt] < 3 then return end   -- deja recu par l'evenement
      recentSys[txt] = now
      PushExtra("CHAT_MSG_SYSTEM", "system", txt, "")
      return
    end
  end
end
if hooksecurefunc and DEFAULT_CHAT_FRAME then
  pcall(hooksecurefunc, DEFAULT_CHAT_FRAME, "AddMessage", function(...) pcall(OnChatAdd, ...) end)
end

-- Vente a un marchand : le jeu ecrit "Vous avez obtenu : 18 pc" directement dans le tchat, sans
-- evenement CHAT_MSG pour les addons. On le reconstruit a partir de l'argent gagne chez le marchand.
local lastMoney, atMerchant = nil, false
for _, ev in ipairs({ "PLAYER_MONEY", "MERCHANT_SHOW", "MERCHANT_CLOSED", "PLAYER_ENTERING_WORLD" }) do
  pcall(f.RegisterEvent, f, ev)
end

local function MoneyText(c)
  local g, s, cu = math.floor(c / 10000), math.floor(c / 100) % 100, c % 100
  local t = {}
  if g > 0 then t[#t + 1] = g .. " po" end
  if s > 0 then t[#t + 1] = s .. " pa" end
  if cu > 0 or #t == 0 then t[#t + 1] = cu .. " pc" end
  return table.concat(t, " ")
end

-- Totaux de la visite chez le marchand, affiches a la fermeture de sa fenetre
local visit = { gain = 0, nGain = 0, spent = 0, nSpent = 0 }

local function VisitTotals()
  -- un total seulement s'il y a eu au moins 2 operations du meme genre (sinon il repete la ligne)
  if visit.nGain >= 2 then
    PushExtra("CHAT_MSG_MONEY", "loot", L("Total des ventes : ", "Total sales: ") .. MoneyText(visit.gain), "")
  end
  if visit.nSpent >= 2 then
    PushExtra("CHATFR_SPENT", "spent", L("Total des dépenses : ", "Total spent: ") .. MoneyText(visit.spent), "")
  end
  visit.gain, visit.nGain, visit.spent, visit.nSpent = 0, 0, 0, 0   -- MERCHANT_CLOSED arrive parfois 2 fois
end

local function OnMoney(event)
  if event == "MERCHANT_SHOW" then
    atMerchant = true
    visit.gain, visit.nGain, visit.spent, visit.nSpent = 0, 0, 0, 0
  elseif event == "MERCHANT_CLOSED" then
    atMerchant = false
    VisitTotals()
  end
  local m = GetMoney and GetMoney()
  if not m then return end
  -- MerchantFrame : marchand deja ouvert au moment d'un /reload (MERCHANT_SHOW deja passe)
  local merchant = atMerchant or (MerchantFrame and MerchantFrame:IsShown())
  if event == "PLAYER_MONEY" and merchant and lastMoney and m ~= lastMoney then
    if m > lastMoney then
      PushExtra("CHAT_MSG_MONEY", "loot", L("Vous avez obtenu : ", "You received: ") .. MoneyText(m - lastMoney), "")
      visit.gain, visit.nGain = visit.gain + (m - lastMoney), visit.nGain + 1
    else                                     -- achat, rachat, reparation
      PushExtra("CHATFR_SPENT", "spent", L("Vous avez dépensé : ", "You spent: ") .. MoneyText(lastMoney - m), "")
      visit.spent, visit.nSpent = visit.spent + (lastMoney - m), visit.nSpent + 1
    end
  end
  lastMoney = m
end

-- Changement de role en groupe ("Malya Effluvia est maintenant Tank.") : le jeu l'ecrit dans le tchat
-- sans evenement CHAT_MSG ; on recoit ROLE_CHANGED_INFORM et on refait la phrase avec les textes du jeu
-- (l'icone du role ne peut pas s'afficher dans le traducteur : seulement le nom du role).
pcall(f.RegisterEvent, f, "ROLE_CHANGED_INFORM")
local function OnRoleChanged(changed, from, _, newRole)
  if type(changed) ~= "string" or changed == "" or type(newRole) ~= "string" then return end
  if issecretvalue and (issecretvalue(changed) or issecretvalue(from)) then return end
  local role = _G[newRole]
  if newRole == "NONE" or type(role) ~= "string" then return end
  local txt
  if type(from) == "string" and from ~= "" and from ~= changed and type(ROLE_CHANGED_INFORM_WITH_SOURCE) == "string" then
    txt = ROLE_CHANGED_INFORM_WITH_SOURCE:format(changed, role, from)
  elseif type(ROLE_CHANGED_INFORM) == "string" then
    txt = ROLE_CHANGED_INFORM:format(changed, role)
  end
  if txt then PushExtra("CHAT_MSG_SYSTEM", "system", txt, "") end
end

for _, ev in ipairs({ "CHAT_MSG_WHISPER_INFORM", "CHAT_MSG_BN_WHISPER_INFORM" }) do
  pcall(f.RegisterEvent, f, ev)
end

f:SetScript("OnEvent", function(_, event, name, author, a3, a4, a5, a6, a7, a8, a9, ...)
  local xkind = ns.BRIDGE_KIND and ns.BRIDGE_KIND[event]
  if event == "CHAT_MSG_WHISPER_INFORM" or event == "CHAT_MSG_BN_WHISPER_INFORM" then
    -- chuchotement envoye : seulement vers le traducteur, avec "A <destinataire>" comme auteur
    if event == "CHAT_MSG_BN_WHISPER_INFORM" then
      local okN, bn = pcall(BNetName, (select(4, ...)))
      if okN and bn then author = bn end
    end
    if issecretvalue and (issecretvalue(name) or issecretvalue(author)) then return end
    if ns.BridgePush and type(name) == "string" and name ~= "" then
      local to = type(author) == "string" and author:gsub("%-.*$", "") or ""
      pcall(ns.BridgePush, event, name, "\195\128 " .. to, nil)     -- "A " avec accent
    end
    return
  end
  if event == "ROLE_CHANGED_INFORM" then
    pcall(OnRoleChanged, name, author, a3, a4)
    return
  end
  if event == "PLAYER_MONEY" or event == "MERCHANT_SHOW" or event == "MERCHANT_CLOSED"
      or event == "PLAYER_ENTERING_WORLD" then
    pcall(OnMoney, event)
    if event ~= "PLAYER_ENTERING_WORLD" then return end
  end
  if xkind and EXTRA_OPT[xkind] then
    if xkind == "system" and type(name) == "string" and not (issecretvalue and issecretvalue(name)) then
      recentSys[name] = GetTime and GetTime() or 0           -- pour ne pas le renvoyer une 2e fois (hotel des ventes)
    end
    local ncol
    if xkind == "temote" and ns.ClassColorHex then
      local okC, c = pcall(ns.ClassColorHex, event, (select(3, ...)), a8)   -- 12e argument : guid
      if okC then ncol = c end
    end
    pcall(PushExtra, event, xkind, name, author, ncol)
  elseif event:sub(1, 9) == "CHAT_MSG_" then
    if event == "CHAT_MSG_BN_WHISPER" then
      local okN, bn = pcall(BNetName, (select(4, ...)))   -- 13e argument : bnSenderID
      if okN and bn then author = bn end
    end
    local ncol
    if ns.ClassColorHex then
      local okC, c = pcall(ns.ClassColorHex, event, (select(3, ...)), a8)   -- 12e argument : guid
      if okC then ncol = c end
    end
    if ns.PushWho then pcall(ns.PushWho, author, (select(3, ...))) end   -- classe / niveau au survol du pseudo
    -- numero du canal ("2. Commerce") : le traducteur s'en sert pour repondre dans le bon canal (clic sur le pseudo)
    local chanArg = a9
    if event == "CHAT_MSG_CHANNEL" and type(a8) == "number" and a8 > 0 and type(a9) == "string" and a9 ~= ""
        and not (issecretvalue and (issecretvalue(a8) or issecretvalue(a9))) then
      chanArg = a8 .. ". " .. a9
    end
    local ok, err = pcall(OnChat, event, name, author, a4, chanArg, ncol, (select(3, ...)), a8)
    if not ok and not ns.errShown then
      ns.errShown = true
      Say(L("erreur (message ignore) : ", "error (message skipped): ") .. tostring(err))
    end
  elseif event == "ADDON_LOADED" and name == "Blizzard_CombatLog" then
    pcall(HookCombatLog)        -- 2.0.6 : le journal de combat du jeu vient d'etre charge
  elseif event == "ADDON_LOADED" and name == ADDON_NAME then
    ns.freshInstall = (ChatFRDB == nil)
    ChatFRDB = ChatFRDB or {}
    if ns.freshInstall then ChatFRDB.needMode = true end   -- 2.0.6 : choix du mode au premier lancement
    if ChatFRDB.enabled == nil then ChatFRDB.enabled = true end
    if ChatFRDB.autolog == nil then ChatFRDB.autolog = true end
    if ChatFRDB.common == nil then ChatFRDB.common = true end
    if ChatFRDB.chatnotes == nil then ChatFRDB.chatnotes = false end
    -- 2.0.6 : memes options que le traducteur (actives par defaut)
    if ChatFRDB.skipfr == nil then ChatFRDB.skipfr = true end
    if ChatFRDB.skipme == nil then ChatFRDB.skipme = true end
    if ChatFRDB.linktips == nil then ChatFRDB.linktips = true end
    if ChatFRDB.showfr == nil then ChatFRDB.showfr = true end
    if ChatFRDB.alert == nil then ChatFRDB.alert = true end
    if ChatFRDB.autohide == nil then ChatFRDB.autohide = true end
    if ChatFRDB.combatlog == nil then ChatFRDB.combatlog = true end   -- 2.0.6 : onglet "Combat"
    if ChatFRDB.bridge == nil then ChatFRDB.bridge = true end
    -- nouvelles cases experience / reputation / competences : comme "messages systeme" avant (rien ne change)
    if ChatFRDB.brXp == nil then ChatFRDB.brXp = ChatFRDB.brSystem and true or false end
    if ChatFRDB.brRep == nil then ChatFRDB.brRep = ChatFRDB.brSystem and true or false end
    if ChatFRDB.brSkill == nil then ChatFRDB.brSkill = ChatFRDB.brSystem and true or false end
    -- 1.8 : la fenetre mot a mot est masquee par defaut (une seule fois, chacun peut la rouvrir)
    if not ChatFRDB.v18 then ChatFRDB.hidden = true; ChatFRDB.v18 = true end
    ChatFRDB.custom = ChatFRDB.custom or {}
    ChatFRDB.keywords = ChatFRDB.keywords or {}
    ChatFRDB.missing = ChatFRDB.missing or {}
    for k, v in pairs(ChatFRDB.custom) do AddWord(k, v) end
  elseif event == "PLAYER_LOGIN" then
    pcall(HookLinkTips)
    local okW, errW = pcall(CreateWindow)
    if not okW then Say(L("erreur fenetre : ", "window error: ") .. tostring(errW)) end
    pcall(ApplyTheme)
    pcall(HookReplaceChat)
    pcall(ApplyReplaceChat)
    pcall(ApplyHideWoWChat)
    if ChatFRDB.mode == "local" and not ChatFRDB.replacechat and not ChatFRDB.keepPlaced then
      pcall(PlaceAboveWoWChat)            -- 2.0.6 : "Garder les deux" : au-dessus du tchat de WoW
    end
    pcall(HookCombatLog)
    pcall(MakeReloadAlert)
    if not ChangeChatColor and ChatFRDB.colors and ChatTypeInfo then   -- 2.0.6 : couleurs des canaux
      for ct, c in pairs(ChatFRDB.colors) do
        local info = ChatTypeInfo[ct]
        if info and c[1] then info.r, info.g, info.b = c[1], c[2], c[3] end
      end
    end
    pcall(StartAutoHide)
    pcall(StartLogFlush)
    local okM, errM = pcall(CreateMinimapButton)
    if not okM then Say(L("bouton minicarte indisponible : ", "minimap button unavailable: ") .. tostring(errM)) end
    -- Premier lancement avec ChatFR (ou premiere fois avec cette option) : la fenetre de reglages
    -- s'ouvre une seule fois, au milieu de l'ecran.
    if ChatFRDB.needMode and not ChatFRDB.mode then
      -- 2.0.6 : nouvelle installation : choix "ChatFR seul / avec WoW Traducteur" (redemande tant que pas choisi)
      ChatFRDB.setupShown = true
      local function choose()
        local okM, errM = pcall(ShowModeChooser)
        if not okM then Say(L("fen\195\170tre du choix indisponible : ", "choice window unavailable: ") .. tostring(errM)) end
      end
      if C_Timer and C_Timer.After then C_Timer.After(3, choose) else choose() end
    elseif not ChatFRDB.setupShown and settingsPanel then
      ChatFRDB.setupShown = true
      local function setup()
        settingsPanel:ClearAllPoints()
        settingsPanel:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
        settingsPanel:Show()
        Say(L("voici les r\195\169glages de ChatFR (affich\195\169s une seule fois). Pour les rouvrir : la roue dent\195\169e de la fen\195\170tre ChatFR ou /cfr menu.",
              "here are ChatFR's settings (shown only once). To open them again: the gear on the ChatFR window or /cfr menu."))
      end
      if C_Timer and C_Timer.After then C_Timer.After(3, function() pcall(setup) end) else pcall(setup) end
    end
    -- Annonce d'une nouvelle version du traducteur externe : fenetre au centre de l'ecran,
    -- remontree a chaque connexion tant que le joueur n'a pas clique "OK".
    -- Changer TRAD_NOTICE (plus haut) a chaque nouvelle version du traducteur a annoncer.
    -- Apres une mise a jour (pas a la premiere installation) : fenetre des nouveautes, une fois.
    -- Elle parle aussi du traducteur, donc on ne montre pas l'annonce en plus.
    local updated = ChatFRDB.lastVer ~= CHATFR_VERSION and not ns.freshInstall
    ChatFRDB.lastVer = CHATFR_VERSION
    if updated then
      ChatFRDB.tradNotice = TRAD_NOTICE
      local function news()
        local okN, errN = pcall(ShowNews)
        if not okN then Say("news: " .. tostring(errN)) end
      end
      if C_Timer and C_Timer.After then C_Timer.After(5, news) else news() end
    end
    if ChatFRDB.tradNotice ~= TRAD_NOTICE and not (ChatFRDB.needMode and not ChatFRDB.mode) then
      local function notice()
        Say(L("|cffffd100Mets WoW Traducteur \195\160 jour en ", "|cffffd100Update WoW Traducteur to ") .. TRAD_NOTICE ..
            L("|r (derni\195\168re mise \195\160 jour \195\160 la main, ensuite elle se fait en un clic) : ", "|r (last update by hand, then it's one click): ") .. TRAD_URL)
        local okN, errN = pcall(ShowTradNotice)
        if not okN then Say(L("annonce indisponible : ", "notice unavailable: ") .. tostring(errN)) end
      end
      if C_Timer and C_Timer.After then C_Timer.After(5, notice) else notice() end
    end
    -- 2.0.7.1 : bug de demarrage de WoW Traducteur 2.0.7 (pas pour "ChatFR seul" ni une nouvelle installation)
    if ChatFRDB.bugNotice ~= BUG_NOTICE and ChatFRDB.mode ~= "local" and not ns.freshInstall
       and not (ChatFRDB.needMode and not ChatFRDB.mode) then
      local function bug()
        Say(L("|cffffd100WoW Traducteur 2.0.7|r ne s'ouvre plus ? Bug corrig\195\169, ret\195\169l\195\169charge-le : ",
              "|cffffd100WoW Traducteur 2.0.7|r doesn't open? Bug fixed, download it again: ") .. TRAD_URL)
        local okB, errB = pcall(ShowBugNotice)
        if not okB then Say("notice: " .. tostring(errB)) end
      end
      if C_Timer and C_Timer.After then C_Timer.After(7, bug) else bug() end
    end
    if ChatFRDB.autolog and LoggingChat and not LoggingChat() and not ChatFRDB.needMode then
      LoggingChat(true)
      Say(L("log du tchat active (pour le traducteur externe).", "chat log enabled (for the external translator)."))
    end
  end
end)

-- 2.0.6 : dernier canal choisi (chuchotement depuis les Contacts, clic sur un canal...), retenu a chaque
-- changement d'en-tete de la case ("Chuchoter a X :", "[2. Commerce] :"...)
local lastTarget
if ChatEdit_UpdateHeader then
  hooksecurefunc("ChatEdit_UpdateHeader", function(eb)
    if eb and eb.GetAttribute then
      local ct = eb:GetAttribute("chatType")
      if ct then lastTarget = { ct, eb:GetAttribute("channelTarget"), eb:GetAttribute("tellTarget") } end
    end
  end)
end
local function SetTarget(eb, t)
  if not (eb and eb.SetAttribute and t and t[1]) then return end
  eb:SetAttribute("chatType", t[1])
  if t[2] then eb:SetAttribute("channelTarget", t[2]) end
  if t[3] then eb:SetAttribute("tellTarget", t[3]) end
  if ChatEdit_UpdateHeader then pcall(ChatEdit_UpdateHeader, eb) end
end
-- bouton "Traduire EN" : ouvre une petite case "Français ->" DANS la fenetre ChatFR. Tu ecris en francais,
-- Entree : la case du tchat du jeu s'ouvre avec la phrase en anglais, sur le canal choisi juste avant
-- (chuchotement, Commerce, guilde...). Tu relis, Entree : c'est envoye.
local enInput, enTarget
function ns.OpenEnglishBox()
  -- a qui on repond : la case du jeu si elle est ouverte, sinon le dernier canal choisi
  local eb = ChatEdit_GetActiveWindow and ChatEdit_GetActiveWindow()
  if eb and eb.GetAttribute and eb:GetAttribute("chatType") then
    enTarget = { eb:GetAttribute("chatType"), eb:GetAttribute("channelTarget"), eb:GetAttribute("tellTarget") }
  else
    enTarget = lastTarget
  end
  if not win then return end
  if not enInput then
    -- barre bien visible en bas de la fenetre ChatFR : fond sombre, titre, case avec texte d'aide
    local bar = CreateFrame("Frame", nil, win, "BackdropTemplate")
    bar:SetPoint("BOTTOMLEFT", 4, 4)
    bar:SetPoint("BOTTOMRIGHT", -4, 4)
    bar:SetHeight(26)
    bar:SetFrameLevel(win:GetFrameLevel() + 5)
    if bar.SetBackdrop then
      bar:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
      bar:SetBackdropColor(0.05, 0.05, 0.10, 0.95)
      bar:SetBackdropBorderColor(1, 0.82, 0, 0.9)
    end
    local lab = bar:CreateFontString(nil, "OVERLAY", "GameFontNormal")
    lab:SetPoint("LEFT", 8, 0)
    lab:SetText("FR > EN :")      -- (pas de fleche : la police du jeu ne l'affiche pas)
    local box = CreateFrame("EditBox", nil, bar, "InputBoxTemplate")
    box:SetHeight(18)
    box:SetPoint("LEFT", lab, "RIGHT", 12, 0)
    box:SetPoint("RIGHT", bar, "RIGHT", -8, 0)
    box:SetAutoFocus(false)
    box:SetMaxLetters(240)
    local hint = box:CreateFontString(nil, "OVERLAY", "GameFontDisableSmall")
    hint:SetPoint("LEFT", 2, 0)
    hint:SetPoint("RIGHT", -4, 0)          -- reste dans la case (coupe avec "..." si la fenetre est etroite)
    hint:SetJustifyH("LEFT")
    if hint.SetWordWrap then hint:SetWordWrap(false) end
    hint:SetText(L("en français + Entrée  (/g /w Pseudo /2 /r)", "in French + Enter  (/g /w Name /2 /r)"))
    box:SetScript("OnTextChanged", function(self) if (self:GetText() or "") == "" then hint:Show() else hint:Hide() end end)
    local function close()
      box:SetText("")
      box:ClearFocus()
      bar:Hide()
    end
    box:SetScript("OnEnterPressed", function(self)
      local txt = self:GetText() or ""
      close()
      if txt ~= "" and ns.SayEnglish then ns.SayEnglish(txt, enTarget) end
    end)
    box:SetScript("OnEscapePressed", close)
    bar:SetScript("OnShow", function() msgs:SetPoint("BOTTOMRIGHT", -6, 32); if msgsC then msgsC:SetPoint("BOTTOMRIGHT", -6, 32) end end)
    bar:SetScript("OnHide", function() msgs:SetPoint("BOTTOMRIGHT", -6, 6); if msgsC then msgsC:SetPoint("BOTTOMRIGHT", -6, 6) end end)
    bar:Hide()                     -- cachee au depart (sinon OnShow ne se declenche pas au 1er clic)
    enInput = { bar = bar, box = box }
  end
  if eb and ChatEdit_DeactivateChat then pcall(ChatEdit_DeactivateChat, eb) end
  enInput.bar:Show()
  enInput.box:SetFocus()
end

-- 2.0.6 : "/en ta phrase en francais" -> traduction en anglais (listes de mots de ChatFR, sans Internet),
-- mise dans la case du tchat : tu relis, puis tu appuies sur Entree toi-meme (rien n'est envoye seul).
-- "/g salut", "/w Pseudo salut", "/2 salut", "/r salut"... : choisit le canal comme dans le tchat du jeu
local PREFIX = { g = "GUILD", gu = "GUILD", guild = "GUILD", guilde = "GUILD", p = "PARTY", party = "PARTY",
                 groupe = "PARTY", gr = "PARTY", grp = "PARTY", gp = "PARTY", ra = "RAID", raid = "RAID", s = "SAY", say = "SAY", dire = "SAY",
                 y = "YELL", yell = "YELL", crier = "YELL", o = "OFFICER", officier = "OFFICER",
                 i = "INSTANCE_CHAT", instance = "INSTANCE_CHAT", rw = "RAID_WARNING", e = "EMOTE", em = "EMOTE", me = "EMOTE" }
local function ParseTarget(text)
  local cmd, rest = text:match("^/(%S+)%s*(.*)$")
  if not cmd then return nil, text end
  cmd = cmd:lower()
  if PREFIX[cmd] then return { PREFIX[cmd] }, rest end
  if cmd:match("^%d$") then return { "CHANNEL", tonumber(cmd) }, rest end
  if cmd == "w" or cmd == "whisper" or cmd == "chuchoter" or cmd == "t" or cmd == "tell" then
    local who, msg = rest:match("^(%S+)%s*(.*)$")
    if who then return { "WHISPER", nil, who }, msg end
  end
  if cmd == "r" or cmd == "reply" or cmd == "repondre" then
    local who = ChatEdit_GetLastTellTarget and ChatEdit_GetLastTellTarget()
    if who and who ~= "" then return { "WHISPER", nil, who }, rest end
  end
  -- 2.0.6 : autre commande ("/gr" du jeu en francais...) : gardee telle quelle, seule la phrase est traduite
  return { "RAW", nil, nil, "/" .. text:match("^/(%S+)") .. " " }, rest
end

-- 2.0.6 : case "Traduction" : le texte anglais, a copier (Ctrl+C) si la case du tchat n'est pas sur le
-- bon canal. Apparait au-dessus de la fenetre ChatFR (ou du tchat de WoW), se ferme avec X, Echap ou
-- toute seule apres 60 secondes.
local copyBox
local function ShowCopyBox(en)
  if not copyBox then
    local f = CreateFrame("Frame", "ChatFRCopyBox", UIParent, "BackdropTemplate")
    copyBox = f
    f:SetSize(420, 60)
    f:SetFrameStrata("DIALOG")
    f:SetClampedToScreen(true)
    f:SetBackdrop({ bgFile = "Interface\\Buttons\\WHITE8x8", edgeFile = "Interface\\Buttons\\WHITE8x8", edgeSize = 1 })
    f.title = f:CreateFontString(nil, "OVERLAY", "GameFontNormalSmall")
    f.title:SetPoint("TOPLEFT", 10, -7)
    f.title:SetText(L("Traduction  (clique dedans, Ctrl+C pour copier, puis Ctrl+V pour coller)", "Translation  (click in it, Ctrl+C to copy, then Ctrl+V to paste)"))
    local x = CreateFrame("Button", nil, f, "UIPanelCloseButton")
    x:SetSize(18, 18)
    x:SetPoint("TOPRIGHT", 1, 1)
    x:SetScript("OnClick", function() f:Hide() end)
    local eb = CreateFrame("EditBox", nil, f, "InputBoxTemplate")
    eb:SetHeight(26)
    eb:SetPoint("BOTTOMLEFT", 14, 7)
    eb:SetPoint("BOTTOMRIGHT", -10, 7)
    eb:SetAutoFocus(false)
    eb:SetFontObject(ChatFontNormal)
    eb:SetScript("OnTextChanged", function(self, user) if user then self:SetText(f.en or ""); self:HighlightText() end end)
    eb:SetScript("OnEditFocusGained", function(self) self:HighlightText() end)
    eb:SetScript("OnMouseUp", function(self) self:SetFocus(); self:HighlightText() end)
    eb:SetScript("OnEscapePressed", function(self) self:ClearFocus(); f:Hide() end)
    eb:SetScript("OnEnterPressed", function(self) self:ClearFocus() end)
    f.eb = eb
    f:SetScript("OnHide", function() eb:ClearFocus() end)
  end
  local f = copyBox
  local th = CurTheme()
  local bg, bd = th.bg, th.border
  if (bg[1] + bg[2] + bg[3]) > 1.5 then bg = { 0, 0, 0 } end
  f:SetBackdropColor(bg[1], bg[2], bg[3], 0.95)
  f:SetBackdropBorderColor(bd[1], bd[2], bd[3], 1)
  f.title:SetTextColor(th.accent[1], th.accent[2], th.accent[3])
  f:ClearAllPoints()
  if win and win:IsShown() then
    f:SetPoint("BOTTOMLEFT", win, "TOPLEFT", 0, 4)
    f:SetPoint("BOTTOMRIGHT", win, "TOPRIGHT", 0, 4)
  elseif _G.ChatFrame1 then
    f:SetPoint("BOTTOMLEFT", _G.ChatFrame1, "TOPLEFT", 0, 28)
    f:SetWidth(math.max(300, _G.ChatFrame1:GetWidth() or 420))
  else
    f:SetPoint("CENTER", 0, -120)
  end
  f.en = en
  f.eb:SetText(en)
  f.eb:SetCursorPosition(0)
  f:Show()
  f.stamp = (f.stamp or 0) + 1
  local stamp = f.stamp
  if C_Timer and C_Timer.After then
    C_Timer.After(60, function() if f.stamp == stamp and not f.eb:HasFocus() then f:Hide() end end)
  end
end

local function SayEnglish(text, target)
  text = (text or ""):gsub("^%s+", ""):gsub("%s+$", "")
  local pt, rest = ParseTarget(text)
  if pt then target, text = pt, rest end
  if text == "" then
    Say(L("écris ta phrase après la commande, ex. : /en je cherche un groupe pour Mortemines",
          "type your sentence after the command, e.g. /en je cherche un groupe"))
    return
  end
  local ok, en = pcall(ns.FrToEn or function(t) return t end, text)
  if not ok or not en or en == "" then Say(L("traduction impossible.", "translation failed.")) return end
  if #en > 255 then en = en:sub(1, 255) end
  Say("EN : " .. en)
  pcall(ShowCopyBox, en)
  JournalAdd("/en " .. Plain(text) .. "\n      -> " .. Plain(en))
  -- garde le canal ou tu ecrivais (Commerce, guilde, chuchotement...) : sans ca, la case se rouvrait
  -- sur le canal par defaut (souvent "Dire")
  local eb = (ChatEdit_GetActiveWindow and ChatEdit_GetActiveWindow()) or (ChatEdit_GetLastActiveWindow and ChatEdit_GetLastActiveWindow())
             or _G.ChatFrame1EditBox
  local t = target or lastTarget
  if not target and eb and eb.GetAttribute and eb:GetAttribute("chatType") then
    t = { eb:GetAttribute("chatType"), eb:GetAttribute("channelTarget"), eb:GetAttribute("tellTarget") }
  end
  -- le jeu ferme la case juste apres la commande : on la rouvre un instant apres, sur le meme canal
  -- le canal est donne au jeu comme si tu le tapais ("/g ", "/w Pseudo ", "/2 "...) : c'est le jeu
  -- lui-meme qui bascule la case sur le bon canal (changer le canal "a la main" etait annule par le jeu)
  local SHORT = { GUILD = "/g ", PARTY = "/p ", RAID = "/ra ", SAY = "/s ", YELL = "/y ", OFFICER = "/o ",
                  INSTANCE_CHAT = "/i ", RAID_WARNING = "/rw ", EMOTE = "/e " }
  local pre = ""
  if t and t[1] == "RAW" then
    pre = t[4] or ""
  elseif t and t[1] == "WHISPER" and t[3] and t[3] ~= "" then
    pre = "/w " .. t[3] .. " "
  elseif t and t[1] == "CHANNEL" and tonumber(t[2]) then
    pre = "/" .. tonumber(t[2]) .. " "
  elseif t and SHORT[t[1]] then
    pre = SHORT[t[1]]
  end
  local function reopen()
    -- ChatFrame_OpenChat(texte) : le jeu ecrit lui-meme le texte dans la case a l'image suivante
    -- 2.0.6 : on donne d'abord SEULEMENT le canal ("/w Pseudo ") : si la phrase etait collee derriere, le jeu
    -- prenait parfois le 1er mot pour la suite du pseudo ("Krypexx98 hi"). La phrase est ajoutee juste apres.
    if not ChatFrame_OpenChat then return end
    if pre == "" then ChatFrame_OpenChat(en) return end
    ChatFrame_OpenChat(pre)
    local function put()
      local eb2 = ChatEdit_GetActiveWindow and ChatEdit_GetActiveWindow()
      if eb2 and eb2.Insert then
        local cur = eb2:GetText() or ""
        if cur:sub(1, 1) == "/" and cur:find(pre:gsub("%s+$", ""), 1, true) == 1 then
          eb2:SetText(cur .. en)            -- le jeu n'a pas encore lu le canal : on complete la ligne
        else
          eb2:Insert(en)
        end
      end
    end
    if C_Timer and C_Timer.After then C_Timer.After(0.1, put) else put() end
  end
  if C_Timer and C_Timer.After then C_Timer.After(0, reopen) else reopen() end
end
ns.SayEnglish = SayEnglish
SLASH_CHATFREN1 = "/en"
SlashCmdList["CHATFREN"] = function(msg) SayEnglish(msg) end

SLASH_CHATFR1 = "/cfr"
SlashCmdList["CHATFR"] = function(msg)
  local raw = msg or ""
  local arg = raw:lower():match("^%s*%S+%s+(%S+)")
  local rest = raw:match("^%s*%S+%s*(.-)%s*$") or ""
  msg = raw:lower():match("^%s*(%S*)")
  if msg == "en" then
    return SayEnglish(rest)
  end
  if msg == "journal" then
    -- journal des traductions (pour les corriger) : /cfr journal (marche / arret), /cfr journal vider
    if arg == "?" or arg == "etat" or arg == "état" or arg == "status" then
      -- voir l'etat sans l'arreter
      Say(L("journal des traductions : ", "translation log: ")
          .. (ChatFRDB.journal and L("ACTIVÉ", "ON") or L("arrêté", "off"))
          .. " (" .. #(ChatFRJournal or {}) .. L(" lignes)", " lines)"))
      return
    end
    if arg == "vider" or arg == "clear" then
      ChatFRJournal = {}
      Say(L("journal vidé.", "log cleared."))
      return
    end
    ChatFRDB.journal = not ChatFRDB.journal
    if ChatFRDB.journal then
      Say(L("journal des traductions activé (" .. #(ChatFRJournal or {}) .. " lignes). Il est écrit à la déconnexion ou au /reload dans :",
            "translation log enabled. It is written on logout or /reload to:"))
      Say("World of Warcraft\\_forever_\\WTF\\Account\\<" .. L("COMPTE", "ACCOUNT") .. ">\\SavedVariables\\ChatFR.lua")
    else
      Say(L("journal des traductions arrêté.", "translation log stopped."))
    end
    return
  end
  if msg == "add" then
    local k, v = rest:match("^(.-)%s*=%s*(.+)$")
    if k and AddWord(k, v) then
      ChatFRDB.custom[k:lower()] = v
      Say(L("ajouté : ", "added: ") .. k:lower() .. " = " .. v)
    else
      Say(L("usage : /cfr add whers=où est", "usage: /cfr add whers=where is"))
    end
  elseif msg == "del" then
    local k = rest:lower()
    if ChatFRDB.custom[k] then
      ChatFRDB.custom[k] = nil
      DICT[k] = nil
      Say(L("supprimé : ", "removed: ") .. k .. L(" (tapez /reload pour restaurer le mot d'origine)", " (type /reload to restore the original word)"))
    else
      Say(L("mot perso introuvable : ", "custom word not found: ") .. k)
    end
  elseif msg == "list" then
    local n = 0
    for k, v in pairs(ChatFRDB.custom) do Say(k .. " = " .. v); n = n + 1 end
    if n == 0 then Say(L("aucun mot perso. Ex : /cfr add whers=où est", "no custom words. Ex: /cfr add whers=where is")) end
  elseif msg == "alert" or msg == "alerte" then
    local sub = arg
    local kw = rest:match("^%S+%s+(.+)$")
    if sub == "add" and kw then
      kw = kw:lower()
      table.insert(ChatFRDB.keywords, kw)
      Say(L("mot surveillé : ", "watched word: ") .. kw)
    elseif sub == "del" and kw then
      kw = kw:lower()
      for i = #ChatFRDB.keywords, 1, -1 do
        if ChatFRDB.keywords[i] == kw then table.remove(ChatFRDB.keywords, i) end
      end
      Say(L("mot retiré : ", "word removed: ") .. kw)
    elseif sub == "list" then
      Say(L("pseudo + : ", "name + : ") .. (#ChatFRDB.keywords > 0 and table.concat(ChatFRDB.keywords, ", ") or L("(aucun mot)", "(no words)")))
    else
      ChatFRDB.alert = not ChatFRDB.alert
      Say(L("alertes ", "alerts ") .. (ChatFRDB.alert and L("activées", "enabled") or L("désactivées", "disabled")) ..
        ". /cfr alert add LFM | del LFM | list")
    end
  elseif msg == "manquants" or msg == "missing" then
    if arg == "clear" then
      ChatFRDB.missing = {}
      Say(L("liste des mots manquants vidée.", "missing words list cleared."))
    else
      local list = {}
      for w, c in pairs(ChatFRDB.missing) do list[#list + 1] = { w, c } end
      table.sort(list, function(a, b) if a[2] ~= b[2] then return a[2] > b[2] end return a[1] < b[1] end)
      if #list == 0 then
        Say(L("aucun mot manquant pour l'instant.", "no missing words yet."))
      else
        Say(L("mots les plus fréquents sans traduction (ajoutez avec /cfr add mot=traduction) :", "most frequent words without translation (add with /cfr add word=translation):"))
        local line = {}
        for i = 1, math.min(30, #list) do line[#line + 1] = list[i][1] .. " (" .. list[i][2] .. ")" end
        Say(table.concat(line, ", "))
      end
    end
  elseif msg == "on" then
    ChatFRDB.enabled = true
    Say(L("annotations activees.", "annotations enabled."))
  elseif msg == "off" then
    ChatFRDB.enabled = false
    Say(L("annotations desactivees.", "annotations disabled."))
  elseif msg == "log" then
    local state = not LoggingChat()
    LoggingChat(state)
    ChatFRDB.autolog = state
    Say(L("log du tchat ", "chat log ") .. (state and L("active.", "enabled.") or L("desactive.", "disabled.")))
  elseif msg == "mots" then
    ChatFRDB.common = not ChatFRDB.common
    Say(L("petits mots courants ", "common small words ") .. (ChatFRDB.common and L("annotes.", "annotated.") or L("ignores.", "ignored.")))
  elseif msg == "chat" then
    ChatFRDB.chatnotes = not ChatFRDB.chatnotes
    Say(L("annotations dans le tchat principal ", "annotations in the main chat ") .. (ChatFRDB.chatnotes and L("activees.", "enabled.") or L("desactivees.", "disabled.")))
  elseif msg == "alpha" then
    local a = tonumber(arg)
    if a and a >= 0 and a <= 1 then
      ChatFRDB.alpha = a
      ApplyTheme()
      Say(L("opacite du fond : ", "background opacity: ") .. a)
    else
      Say(L("/cfr alpha 0 a 1 (0 = fond transparent, 1 = fond opaque)", "/cfr alpha 0 to 1 (0 = transparent background, 1 = opaque)"))
    end
  elseif msg == "mode" then
    local okM, errM = pcall(ShowModeChooser)
    if not okM then Say(L("fen\195\170tre du choix indisponible : ", "choice window unavailable: ") .. tostring(errM)) end
  elseif msg == "trad" or msg == "traducteur" or msg == "lien" then
    Say(L("WoW Traducteur se t\195\169l\195\169charge ici : ", "Download WoW Traducteur here: ") .. TRAD_URL)
    if ns.OpenTradPage and ChatFRDB.mode ~= "local" then pcall(ns.OpenTradPage) end
  elseif msg == "menu" or msg == "reglages" then
    if settingsPanel:IsShown() then settingsPanel:Hide() else settingsPanel:Show() end
  elseif msg == "auto" then
    ChatFRDB.autohide = not ChatFRDB.autohide
    Say(L("masquage automatique quand une fenêtre est ouverte : ", "auto-hide when a window is open: ") .. (ChatFRDB.autohide and L("activé.", "enabled.") or L("désactivé.", "disabled.")))
  elseif (msg == "pont" or msg == "bridge") and arg then
    -- "/cfr pont coin" : la bande passe au coin suivant ; "/cfr pont hg|hd|bg|bd" : coin precis
    local NAMES = { TOPLEFT = L("en haut a gauche", "top left"), TOPRIGHT = L("en haut a droite", "top right"),
                    BOTTOMLEFT = L("en bas a gauche", "bottom left"), BOTTOMRIGHT = L("en bas a droite", "bottom right") }
    local ORDER = { TOPLEFT = "TOPRIGHT", TOPRIGHT = "BOTTOMRIGHT", BOTTOMRIGHT = "BOTTOMLEFT", BOTTOMLEFT = "TOPLEFT" }
    local PICK = { hg = "TOPLEFT", hd = "TOPRIGHT", bg = "BOTTOMLEFT", bd = "BOTTOMRIGHT",
                   tl = "TOPLEFT", tr = "TOPRIGHT", bl = "BOTTOMLEFT", br = "BOTTOMRIGHT" }
    local cur = ChatFRDB.bridgecorner or "BOTTOMLEFT"
    if arg == "coin" or arg == "corner" then
      ChatFRDB.bridgecorner = ORDER[cur] or "BOTTOMLEFT"
    elseif PICK[arg] then
      ChatFRDB.bridgecorner = PICK[arg]
    else
      Say(L("/cfr pont coin (coin suivant) ou /cfr pont hg / hd / bg / bd", "/cfr bridge corner (next corner) or /cfr bridge tl / tr / bl / br"))
      return
    end
    if ns.BridgeLayout then ns.BridgeLayout() end
    Say(L("bande de cases deplacee ", "strip of squares moved to the ") .. NAMES[ChatFRDB.bridgecorner] ..
      L(" (le traducteur la retrouve tout seul ; ne la cache pas avec sa fenetre).", " (the translator finds it on its own; don't cover it with its window)."))
  elseif msg == "pont" or msg == "bridge" then
    ChatFRDB.bridge = not ChatFRDB.bridge
    if ns.BridgeSetShown then ns.BridgeSetShown(ChatFRDB.bridge) end
    Say(L("pont image (bande de couleur, lue par le traducteur) : ", "image bridge (colored strip, read by the translator): ") ..
      (ChatFRDB.bridge and L("active.", "enabled.") or L("desactive.", "disabled.")))
  elseif msg == "minimap" then
    ChatFRDB.mmhide = not ChatFRDB.mmhide
    if mmBtn then if ChatFRDB.mmhide then mmBtn:Hide() else mmBtn:Show() end end
    Say(L("bouton de la minicarte ", "minimap button ") .. (ChatFRDB.mmhide and L("masqué.", "hidden.") or L("affiché.", "shown.")))
  elseif msg == "show" then
    ChatFRDB.hidden = false
    win:Show()
  elseif msg == "hide" then
    ChatFRDB.hidden = true
    win:Hide()
  elseif msg == "reset" then
    ChatFRDB.pos = nil
    win:ClearAllPoints()
    win:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 20, -120)
    win:SetSize(420, 240)
    ChatFRDB.hidden = false
    win:Show()
  elseif msg == "clear" then
    if curTab == "combat" and msgsC then msgsC:Clear() else msgs:Clear() end
  elseif msg == "news" then
    ShowNews()
  elseif msg == "lang" then
    local v = (arg == "en" or arg == "fr") and arg or nil
    ChatFRDB.lang = v
    Say((v == "en" and "English" or v == "fr" and "fran\195\167ais" or "langue du jeu / game language") ..
      " : /reload")
  else
    Say("/en <phrase> : " .. L("traduit ta phrase en anglais (à relire, puis Entrée)", "translates your French sentence into English") )
    Say("/cfr on | off | menu | trad | chat | mots | alpha | log | show | hide | reset | clear | add | del | list | alert | manquants | minimap | auto | pont | news | lang   (annotations: " ..
      (ChatFRDB.enabled and "ON" or "OFF") .. ", log: " ..
      (LoggingChat() and "ON" or "OFF") .. ")")
  end
end

-- Boite aux lettres : total de l'argent recupere (ventes de l'hotel des ventes...), affiche a la fermeture,
-- dans le tchat et dans le traducteur. Gain net : l'argent a l'ouverture compare a celui a la fermeture.
do
  local mf, start = CreateFrame("Frame"), nil
  local function Coins(v)
    local g, s, c = math.floor(v / 10000), math.floor(v % 10000 / 100), v % 100
    local t = {}
    if g > 0 then t[#t + 1] = g .. L(" po", "g") end
    if s > 0 then t[#t + 1] = s .. L(" pa", "s") end
    if c > 0 or #t == 0 then t[#t + 1] = c .. L(" pc", "c") end
    return table.concat(t, " ")
  end
  -- Ouverture / fermeture vues de plusieurs facons (le jeu actuel n'envoie pas toujours MAIL_CLOSED) :
  -- evenements MAIL_*, PLAYER_INTERACTION_MANAGER_* (courrier = 17) et la fenetre MailFrame elle-meme.
  -- Avant : une fermeture ratee gardait l'argent d'une ancienne ouverture, et plus rien ne s'affichait.
  local open = false
  local function Open()
    if open or not GetMoney then return end
    open, start = true, GetMoney()
  end
  local function Close()
    if not open then return end
    open = false
    local s0 = start
    start = nil
    -- petit delai : l'argent du dernier courrier peut arriver juste apres la fermeture
    local function Show()
      local diff = GetMoney() - s0
      if diff > 0 then
        local msg = L("Courrier : vous avez r\195\169cup\195\169r\195\169 ", "Mail: you collected ") .. Coins(diff) ..
          L(" au total.", " in total.")
        if DEFAULT_CHAT_FRAME then DEFAULT_CHAT_FRAME:AddMessage(msg, 1, 0.82, 0) end
        if ns.BridgePush then pcall(ns.BridgePush, "CHAT_MSG_SYSTEM", msg, "", "") end
      end
    end
    if C_Timer and C_Timer.After then C_Timer.After(1, function() pcall(Show) end) else pcall(Show) end
  end
  local MAIL_TYPE = (Enum and Enum.PlayerInteractionType and Enum.PlayerInteractionType.MailInfo) or 17
  for _, ev in ipairs({ "MAIL_SHOW", "MAIL_CLOSED", "PLAYER_INTERACTION_MANAGER_FRAME_SHOW",
                        "PLAYER_INTERACTION_MANAGER_FRAME_HIDE" }) do
    pcall(mf.RegisterEvent, mf, ev)          -- evenement absent de ce client : ignore
  end
  mf:SetScript("OnEvent", function(_, event, kind)
    if event == "MAIL_SHOW" then Open()
    elseif event == "MAIL_CLOSED" then Close()
    elseif kind == MAIL_TYPE then
      if event == "PLAYER_INTERACTION_MANAGER_FRAME_SHOW" then Open() else Close() end
    end
  end)
  if MailFrame and MailFrame.HookScript then
    MailFrame:HookScript("OnShow", Open)
    MailFrame:HookScript("OnHide", Close)
  end
  -- filet de securite : on regarde aussi toutes les 0,5 s si la fenetre du courrier est ouverte
  -- (si le jeu n'envoie aucun des signaux ci-dessus)
  local wait = 0
  mf:SetScript("OnUpdate", function(_, el)
    wait = wait + (el or 0)
    if wait < 0.5 then return end
    wait = 0
    local shown = MailFrame and MailFrame.IsShown and MailFrame:IsShown()
    if shown and not open then Open() elseif not shown and open then Close() end
  end)
end
