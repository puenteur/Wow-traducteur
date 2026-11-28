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
for line in ((ns.RAW or "") .. "\n" .. (ns.RAW2 or "") .. "\n" .. (ns.RAW3 or "") .. "\n" .. (ns.RAW4 or "")):gmatch("[^\r\n]+") do
  if line:sub(1, 2) ~= "--" then
    local k, v = line:match("^(.-)=(.+)$")
    if k and v then
      k = k:lower()
      local words = select(2, k:gsub("%S+", ""))
      if words <= 1 and FRENCH[k] and k ~= v:lower() then FRSUB[k] = v end
      local skip = (words <= 1 and (FRENCH[k] or (#k < 2 and not COMMON[k]))) or k == v:lower()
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
    local cands = {}
    if l:sub(-3) == "ies" then cands[#cands + 1] = l:sub(1, -4) .. "y" end
    if l:sub(-2) == "es" then cands[#cands + 1] = l:sub(1, -3) end
    if l:sub(-1) == "s" then cands[#cands + 1] = l:sub(1, -2) end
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

-- Annote un morceau de texte (sans liens) : plus longue expression d'abord
local function AnnotateChunk(chunk, sub)
  local toks = {}
  for st, w, en in chunk:gmatch("()([%w']+)()") do
    local prev = toks[#toks]
    local sep = prev and chunk:sub(prev.e, st - 1) or ""
    toks[#toks + 1] = { s = st, e = en, l = w:lower(),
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
          if not chunk:sub(toks[k - 1].e, toks[k].s - 1):match("^%s+$") then
            ok = false
            break
          end
          parts[#parts + 1] = toks[k].l
        end
        if ok then key = table.concat(parts, " ") end
      end
      local t, kk
      if n == 1 and sub and (key == "a" or key == "an") then
        t, kk = "un", key
      elseif n == 1 then
        t, kk = Lookup1(key)
        if not t and sub and FRSUB[key] then t, kk = FRSUB[key], key end
      else
        t, kk = DICT[key], key
      end
      if t and not (n == 1 and (COMMON[kk] or COMMON[key]) and not (sub or ChatFRDB.common)) then
        hitN, hitT = n, t
        break
      end
    end
    -- nom propre (majuscule en milieu de phrase) : on ne traduit que les vrais noms FR
    if hitN == 1 and sub and toks[i].cap and not hitT:find("^%u") then hitN = nil end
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
        if not tk.cap and #tk.l >= 2 and not tk.l:find("^%d+$") then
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
  return table.concat(out)
end

-- Annote le texte en laissant intacts les liens (objets, joueurs, etc.)
local function Annotate(text, sub)
  local out, pos = {}, 1
  while true do
    local s, e = text:find("|H.-|h.-|h", pos)
    local s2, e2 = text:find("|c%x%x%x%x%x%x%x%x", pos)
    local s3, e3 = text:find("|r", pos, true)
    if s2 and (not s or s2 < s) then s, e = s2, e2 end
    if s3 and (not s or s3 < s) then s, e = s3, e3 end
    local chunk = s and text:sub(pos, s - 1) or text:sub(pos)
    out[#out + 1] = AnnotateChunk(chunk, sub)
    if not s then break end
    out[#out + 1] = text:sub(s, e)
    pos = e + 1
  end
  return table.concat(out)
end
ns.Annotate = Annotate

-- Version "traduite" : remplace les mots/expressions connus par leur equivalent FR
local function Translate(text)
  stats.hit, stats.total = 0, 0
  unknown = {}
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

local function Filter(self, event, msg, ...)
  if not ChatFRDB or not ChatFRDB.enabled or not ChatFRDB.chatnotes then return false end
  if type(msg) ~= "string" then return false end
  -- Retail 12.x : certaines valeurs peuvent etre "secretes" (non lisibles)
  if issecretvalue and issecretvalue(msg) then return false end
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
local win, msgs

local function SavePos()
  local p, _, rp, x, y = win:GetPoint()
  ChatFRDB.pos = { p, rp, x, y, win:GetWidth(), win:GetHeight() }
end

local settingsPanel

local function ApplyFont()
  if not msgs or not ChatFontNormal or not ChatFontNormal.GetFont then return end
  local path, size, flags = ChatFontNormal:GetFont()
  local sz = (ChatFRDB and ChatFRDB.fontsize) or size or 14
  if path then msgs:SetFont(path, sz, flags) end
end

local function ResetPos()
  ChatFRDB.pos = nil
  win:ClearAllPoints()
  win:SetPoint("TOPLEFT", UIParent, "TOPLEFT", 20, -120)
  win:SetSize(420, 240)
end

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
  cb:SetChecked(get())
  cb:SetScript("OnClick", function(self) set(self:GetChecked() and true or false) end)
  return cb
end

local function MakeSlider(parent, y, label, fmt, minv, maxv, step, get, set)
  local fs = parent:CreateFontString(nil, "OVERLAY", "GameFontHighlightSmall")
  fs:SetPoint("TOPLEFT", 12, y)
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
  b:SetSize(200, 22)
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

  settingsPanel = CreateFrame("Frame", "ChatFRSettings", UIParent, "BackdropTemplate")
  settingsPanel:SetSize(230, 528)
  settingsPanel:SetPoint("CENTER", UIParent, "CENTER", 0, 0)
  settingsPanel:SetFrameStrata("DIALOG")
  settingsPanel:SetClampedToScreen(true)
  settingsPanel:SetMovable(true)
  settingsPanel:EnableMouse(true)
  settingsPanel:RegisterForDrag("LeftButton")
  settingsPanel:SetScript("OnDragStart", function(self) self:StartMoving() end)
  settingsPanel:SetScript("OnDragStop", function(self) self:StopMovingOrSizing() end)
  settingsPanel:SetBackdrop({
    bgFile = "Interface\\Buttons\\WHITE8x8",
    edgeFile = "Interface\\Buttons\\WHITE8x8",
    edgeSize = 1,
  })
  settingsPanel:SetBackdropColor(0, 0, 0, 0.95)
  settingsPanel:SetBackdropBorderColor(0.2, 0.6, 0.9, 0.9)
  settingsPanel:Hide()

  local t = settingsPanel:CreateFontString(nil, "OVERLAY", "GameFontNormal")
  t:SetPoint("TOPLEFT", 12, -10)
  t:SetText(L("Réglages ChatFR", "ChatFR settings"))
  local sclose = CreateFrame("Button", nil, settingsPanel, "UIPanelCloseButton")
  sclose:SetSize(22, 22)
  sclose:SetPoint("TOPRIGHT", 2, 2)
  sclose:SetScript("OnClick", function() settingsPanel:Hide() end)

  -- En anglais, on n'affiche pas les reglages de la fenetre mot a mot (dictionnaire anglais -> francais) :
  -- ils ne servent a rien a un joueur anglophone.
  local en = IsEN()
  local y = -30
  local function Next() local v = y; y = y - 26; return v end
  MakeCheck(settingsPanel, Next(), L("Addon actif", "Addon enabled"),
    function() return ChatFRDB.enabled end,
    function(v) ChatFRDB.enabled = v end)
  -- (la fenetre mot a mot n'est plus proposee : ses reglages sont retires du panneau)
  if not en then
    MakeCheck(settingsPanel, Next(), L("Annotations dans le tchat", "Annotations in the chat"),
      function() return ChatFRDB.chatnotes end,
      function(v) ChatFRDB.chatnotes = v end)
  end
  MakeCheck(settingsPanel, Next(), L("Enregistrer le tchat (log)", "Save the chat (log)"),
    function() return LoggingChat and LoggingChat() end,
    function(v)
      ChatFRDB.autolog = v
      if LoggingChat then LoggingChat(v) end
    end)

  -- envoyes en plus au traducteur externe (affiches sans traduction)
  MakeCheck(settingsPanel, Next(), L("Traducteur : PNJ", "Translator: NPCs"),
    function() return ChatFRDB.brNpc end,
    function(v) ChatFRDB.brNpc = v end)
  MakeCheck(settingsPanel, Next(), L("Traducteur : messages système", "Translator: system messages"),
    function() return ChatFRDB.brSystem end,
    function(v) ChatFRDB.brSystem = v end)
  MakeCheck(settingsPanel, Next(), L("Traducteur : butin et argent", "Translator: loot and money"),
    function() return ChatFRDB.brLoot end,
    function(v) ChatFRDB.brLoot = v end)
  -- une case par type (avant : tout etait dans "messages systeme")
  MakeCheck(settingsPanel, Next(), L("Traducteur : expérience", "Translator: experience"),
    function() return ChatFRDB.brXp end,
    function(v) ChatFRDB.brXp = v end)
  MakeCheck(settingsPanel, Next(), L("Traducteur : réputation", "Translator: reputation"),
    function() return ChatFRDB.brRep end,
    function(v) ChatFRDB.brRep = v end)
  MakeCheck(settingsPanel, Next(), L("Traducteur : compétences", "Translator: skills"),
    function() return ChatFRDB.brSkill end,
    function(v) ChatFRDB.brSkill = v end)
  MakeCheck(settingsPanel, Next(), L("Bande de cases (lue par le traducteur)", "Strip of squares (read by the translator)"),
    function() return ChatFRDB.bridge end,
    function(v)
      ChatFRDB.bridge = v
      if ns.BridgeSetShown then ns.BridgeSetShown(v) end
    end)
  MakeCheck(settingsPanel, Next(), L("Bouton de la minicarte", "Minimap button"),
    function() return not ChatFRDB.mmhide end,
    function(v)
      ChatFRDB.mmhide = not v
      local b = _G.ChatFRMinimapButton
      if b then if v then b:Show() else b:Hide() end end
    end)
  -- coin de la bande (meme reglage que /cfr pont coin)
  local CORNER_NAME = { TOPLEFT = L("haut gauche", "top left"), TOPRIGHT = L("haut droite", "top right"),
                        BOTTOMRIGHT = L("bas droite", "bottom right"), BOTTOMLEFT = L("bas gauche", "bottom left") }
  local CORNER_NEXT = { TOPLEFT = "TOPRIGHT", TOPRIGHT = "BOTTOMRIGHT", BOTTOMRIGHT = "BOTTOMLEFT", BOTTOMLEFT = "TOPLEFT" }
  local function cornerLabel()
    return L("Coin de la bande : ", "Strip corner: ") .. (CORNER_NAME[ChatFRDB.bridgecorner or "TOPLEFT"] or CORNER_NAME.TOPLEFT)
  end
  local cornerBtn
  cornerBtn = MakeButton(settingsPanel, y - 2, cornerLabel(), function()
    ChatFRDB.bridgecorner = CORNER_NEXT[ChatFRDB.bridgecorner or "TOPLEFT"] or "TOPLEFT"
    if ns.BridgeLayout then ns.BridgeLayout() end
    cornerBtn:SetText(cornerLabel())
  end)
  y = y - 32

  settingsPanel:SetHeight(-y + 12)

  gear:SetScript("OnClick", function()
    if settingsPanel:IsShown() then settingsPanel:Hide() else settingsPanel:Show() end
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
  if win.SetResizeBounds then win:SetResizeBounds(220, 100, 900, 700) end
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

  -- Zone de messages
  msgs = CreateFrame("ScrollingMessageFrame", nil, win)
  msgs:SetPoint("TOPLEFT", 6, -22)
  msgs:SetPoint("BOTTOMRIGHT", -6, 6)
  msgs:SetFontObject(ChatFontNormal)
  msgs:SetJustifyH("LEFT")
  msgs:SetFading(false)
  msgs:SetMaxLines(300)
  ApplyFont()
  msgs:EnableMouseWheel(true)
  msgs:SetScript("OnMouseWheel", function(self, delta)
    if delta > 0 then self:ScrollUp() else self:ScrollDown() end
  end)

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
    win:SetSize(p[5], p[6])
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
  local icon = mmBtn:CreateTexture(nil, "ARTWORK")
  icon:SetSize(20, 20)
  icon:SetPoint("CENTER", 0, 1)
  icon:SetTexture("Interface\\Icons\\INV_Misc_Note_01")
  local border = mmBtn:CreateTexture(nil, "OVERLAY")
  border:SetSize(53, 53)
  border:SetPoint("TOPLEFT")
  border:SetTexture("Interface\\Minimap\\MiniMap-TrackingBorder")
  mmBtn:RegisterForClicks("LeftButtonUp", "RightButtonUp")
  mmBtn:RegisterForDrag("LeftButton")
  mmBtn:SetScript("OnClick", function(_, button)
    -- Clic = reglages (la fenetre mot a mot se rouvre depuis les reglages ou /cfr show)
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

local function StartAutoHide()
  local acc = 0
  local ticker = CreateFrame("Frame")
  ticker:SetScript("OnUpdate", function(_, el)
    acc = acc + (el or 0)
    if acc < 0.3 then return end
    acc = 0
    if not win then return end
    if ChatFRDB.autohide and AnyPanelOpen() then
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

local function LooksFrench(m)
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
                       " l'", " d'", " j'", " qu'", " c'", " n'", " s'", " m'", " t'" }) do
    if l:find(w, 1, true) then return true end
  end
  return false
end

local function ShortName(author)
  if type(author) ~= "string" then return "?" end
  return (author:gsub("%-.*$", ""))
end

local function OnChat(event, msg, author, chanFull, chanBase, ncol)
  if type(msg) ~= "string" then return end
  if issecretvalue and (issecretvalue(msg) or issecretvalue(author)) then return end
  -- pont image : envoie le message au traducteur (Bridge.lua)
  if ns.BridgePush then pcall(ns.BridgePush, event, msg, author, chanBase or chanFull, nil, ncol) end
  if not win or not ChatFRDB.enabled then return end
  logDirty = true
  local ok, fr, hit, total = pcall(Translate, msg)
  if not ok then fr, hit, total = msg, 0, 0 end
  local ratio = (total and total > 0) and (hit / total) or 0
  local info = ChatTypeInfo and ChatTypeInfo[event:sub(10)]
  local r, g, b = 1, 1, 1
  if info then r, g, b = info.r, info.g, info.b end
  local french = LooksFrench(msg)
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
  if alert then
    msgs:AddMessage("|cffffd100>> " .. ShortName(author) .. ": " .. msg .. "|r")
    pcall(function()
      if SOUNDKIT and SOUNDKIT.TELL_MESSAGE then PlaySound(SOUNDKIT.TELL_MESSAGE) else PlaySound(3081) end
    end)
  else
    msgs:AddMessage(ShortName(author) .. ": " .. msg, r, g, b)
  end
  if fr ~= msg and ChatFRDB.showfr and ratio >= (ChatFRDB.minconf or 0.75) and not french then
    msgs:AddMessage("   |cff7fd4ff-> " .. fr .. "|r")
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
local TRAD_URL = "github.com/puenteur/Wow-traducteur/releases/latest/download/WoW-Traducteur.zip"
local noticeFrame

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
    local ok, err = pcall(OnChat, event, name, author, a4, chanArg, ncol)
    if not ok and not ns.errShown then
      ns.errShown = true
      Say(L("erreur (message ignore) : ", "error (message skipped): ") .. tostring(err))
    end
  elseif event == "ADDON_LOADED" and name == ADDON_NAME then
    ns.freshInstall = (ChatFRDB == nil)
    ChatFRDB = ChatFRDB or {}
    if ChatFRDB.enabled == nil then ChatFRDB.enabled = true end
    if ChatFRDB.autolog == nil then ChatFRDB.autolog = true end
    if ChatFRDB.common == nil then ChatFRDB.common = true end
    if ChatFRDB.chatnotes == nil then ChatFRDB.chatnotes = false end
    if ChatFRDB.showfr == nil then ChatFRDB.showfr = true end
    if ChatFRDB.alert == nil then ChatFRDB.alert = true end
    if ChatFRDB.autohide == nil then ChatFRDB.autohide = true end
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
    local okW, errW = pcall(CreateWindow)
    if not okW then Say(L("erreur fenetre : ", "window error: ") .. tostring(errW)) end
    pcall(StartAutoHide)
    pcall(StartLogFlush)
    local okM, errM = pcall(CreateMinimapButton)
    if not okM then Say(L("bouton minicarte indisponible : ", "minimap button unavailable: ") .. tostring(errM)) end
    -- Premier lancement avec ChatFR (ou premiere fois avec cette option) : la fenetre de reglages
    -- s'ouvre une seule fois, au milieu de l'ecran.
    if not ChatFRDB.setupShown and settingsPanel then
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
    if ChatFRDB.tradNotice ~= TRAD_NOTICE then
      local function notice()
        Say(L("|cffffd100Mets WoW Traducteur \195\160 jour en ", "|cffffd100Update WoW Traducteur to ") .. TRAD_NOTICE ..
            L("|r (derni\195\168re mise \195\160 jour \195\160 la main, ensuite elle se fait en un clic) : ", "|r (last update by hand, then it's one click): ") .. TRAD_URL)
        local okN, errN = pcall(ShowTradNotice)
        if not okN then Say(L("annonce indisponible : ", "notice unavailable: ") .. tostring(errN)) end
      end
      if C_Timer and C_Timer.After then C_Timer.After(5, notice) else notice() end
    end
    if ChatFRDB.autolog and LoggingChat and not LoggingChat() then
      LoggingChat(true)
      Say(L("log du tchat active (pour le traducteur externe).", "chat log enabled (for the external translator)."))
    end
  end
end)

SLASH_CHATFR1 = "/cfr"
SlashCmdList["CHATFR"] = function(msg)
  local raw = msg or ""
  local arg = raw:lower():match("^%s*%S+%s+(%S+)")
  local rest = raw:match("^%s*%S+%s*(.-)%s*$") or ""
  msg = raw:lower():match("^%s*(%S*)")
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
    if a and a >= 0.2 and a <= 1 then
      ChatFRDB.alpha = a
      win:SetBackdropColor(0, 0, 0, a)
      Say(L("opacite du fond : ", "background opacity: ") .. a)
    else
      Say(L("/cfr alpha 0.2 a 1 (1 = fond opaque)", "/cfr alpha 0.2 to 1 (1 = opaque background)"))
    end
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
    local cur = ChatFRDB.bridgecorner or "TOPLEFT"
    if arg == "coin" or arg == "corner" then
      ChatFRDB.bridgecorner = ORDER[cur] or "TOPLEFT"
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
    msgs:Clear()
  elseif msg == "news" then
    ShowNews()
  elseif msg == "lang" then
    local v = (arg == "en" or arg == "fr") and arg or nil
    ChatFRDB.lang = v
    Say((v == "en" and "English" or v == "fr" and "fran\195\167ais" or "langue du jeu / game language") ..
      " : /reload")
  else
    Say("/cfr on | off | menu | chat | mots | alpha | log | show | hide | reset | clear | add | del | list | alert | manquants | minimap | auto | pont | news | lang   (annotations: " ..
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
