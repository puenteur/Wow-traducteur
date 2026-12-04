-- Faux environnement WoW pour tester ChatFR hors du jeu.
-- Tout ce qui n'existe pas renvoie un "bouchon" qui accepte tout ; les cadres gardent leurs scripts,
-- evenements, textes et attributs pour pouvoir declencher les evenements et cliquer partout.
local ERR = {}
local MISSING = {}
local FRAMES = {}
local EVENTFRAMES = {}
local RELOADS = 0

local stubmt = {}
local function Stub(name) return setmetatable({ __name = name }, stubmt) end
local NUMS = { GetWidth = 120, GetHeight = 40, GetStringWidth = 40, GetStringHeight = 14, GetScale = 1,
  GetEffectiveScale = 1, GetLeft = 10, GetTop = 500, GetRight = 300, GetBottom = 100, GetNumMessages = 0,
  GetFrameLevel = 5, GetAlpha = 1, GetNumLines = 1, GetCursorPosition = 0, GetMaxLines = 300, GetID = 1,
  GetScrollOffset = 0, GetNumRegions = 0 }
stubmt.__index = function(t, k)
  if NUMS[k] then return function() return NUMS[k] end end
  if type(k) == "string" and (k:find("^Is") or k:find("^Has")) then return function() return false end end
  if k == "GetText" then return function() return "" end end
  if k == "GetFont" then return function() return "Fonts\\FRIZQT__.TTF", 14, "" end end
  if k == "GetPoint" then return function() return "CENTER", nil, "CENTER", 0, 0 end end
  if k == "GetColorRGB" then return function() return 1, 0.5, 0 end end
  local s = Stub(k); rawset(t, k, s); return s
end
stubmt.__call = function(self, ...) return Stub("ret") end
stubmt.__concat = function(a, b) return tostring(type(a) == "table" and "stub" or a) .. tostring(type(b) == "table" and "stub" or b) end
stubmt.__add = function() return 0 end
stubmt.__sub = function() return 0 end
stubmt.__mul = function() return 0 end
stubmt.__div = function() return 1 end
stubmt.__unm = function() return 0 end
stubmt.__len = function() return 0 end
stubmt.__tostring = function(s) return "stub:" .. tostring(rawget(s, "__name")) end

-- ---------- cadres ----------
local framemt = {}
framemt.__index = function(f, k)
  local m = rawget(framemt, k)
  if m then return m end
  return stubmt.__index(f, k)
end
function framemt.SetScript(f, n, fn) f._scripts[n] = fn end
function framemt.GetScript(f, n) return f._scripts[n] end
function framemt.HookScript(f, n, fn)
  local old = f._scripts[n]
  f._scripts[n] = function(...) if old then old(...) end fn(...) end
end
function framemt.RegisterEvent(f, ev)
  if ev == "COMBAT_LOG_EVENT_UNFILTERED" then ERR[#ERR + 1] = "INTERDIT: RegisterEvent(COMBAT_LOG_EVENT_UNFILTERED)" end
  f._events[ev] = true; EVENTFRAMES[f] = true
end
function framemt.UnregisterEvent(f, ev) f._events[ev] = nil end
function framemt.UnregisterAllEvents(f) f._events = {} end
function framemt.IsEventRegistered(f, ev) return f._events[ev] == true end
function framemt.Show(f) if f._shown then return end; f._shown = true; local s = f._scripts.OnShow; if s then s(f) end end
function framemt.Hide(f) local was = f._shown; f._shown = false; local s = f._scripts.OnHide; if was and s then s(f) end end
function framemt.SetShown(f, v) if v then f:Show() else f:Hide() end end
function framemt.IsShown(f) return f._shown end
function framemt.IsVisible(f) return f._shown end
function framemt.SetText(f, t) f._text = t end
function framemt.GetText(f) return f._text or "" end
function framemt.SetAttribute(f, k, v) f._attr[k] = v end
function framemt.GetAttribute(f, k) return f._attr[k] end
function framemt.AddMessage(f, t, ...) f._lines[#f._lines + 1] = t end
function framemt.Clear(f) f._lines = {} end
function framemt.GetName(f) return f._name end
function framemt.GetParent(f) return f._parent end
function framemt.SetParent(f, p) f._parent = p end
function framemt.GetObjectType(f) return f._type end
function framemt.CreateFontString(f, name, ...) return NewFrame("FontString", name, f) end
function framemt.CreateTexture(f, name, ...) return NewFrame("Texture", name, f) end
function framemt.CreateMaskTexture(f, name, ...) return NewFrame("MaskTexture", name, f) end
function framemt.CreateAnimationGroup(f, ...) return NewFrame("AnimationGroup", nil, f) end
function framemt.CreateAnimation(f, ...) return NewFrame("Animation", nil, f) end
function framemt.GetChildren(f) return end
function framemt.GetRegions(f) return end
function framemt.HasFocus(f) return false end
function framemt.GetNumPoints(f) return 1 end
function framemt.Insert(f, t) f._text = (f._text or "") .. t end

function NewFrame(ftype, name, parent, template)
  local f = setmetatable({ _type = ftype, _name = name, _parent = parent, _scripts = {}, _events = {},
    _attr = {}, _lines = {}, _shown = (ftype ~= "Frame" and ftype ~= "Button"), _template = template }, framemt)
  FRAMES[#FRAMES + 1] = f
  if name then rawset(_G, name, f) end
  return f
end
CreateFrame = function(t, name, parent, template) local f = NewFrame(t, name, parent, template); f._shown = true; return f end

-- ---------- API du jeu ----------
UIParent = NewFrame("Frame", "UIParent")
for i = 1, 4 do
  local cf = NewFrame("ScrollingMessageFrame", "ChatFrame" .. i, UIParent)
  NewFrame("Button", "ChatFrame" .. i .. "Tab", UIParent)
  NewFrame("EditBox", "ChatFrame" .. i .. "EditBox", cf)
  NewFrame("Frame", "ChatFrame" .. i .. "ButtonFrame", cf)
end
DEFAULT_CHAT_FRAME = ChatFrame1; SELECTED_CHAT_FRAME = ChatFrame1
NewFrame("Frame", "GeneralDockManager", UIParent)
NewFrame("Frame", "Minimap", UIParent)
NewFrame("Frame", "GameTooltip", UIParent)
NewFrame("Frame", "ColorPickerFrame", UIParent)
NewFrame("FontString", "ChatFontNormal")
NewFrame("FontString", "GameFontNormal")
UISpecialFrames = {}
CHAT_FRAMES = { "ChatFrame1", "ChatFrame2", "ChatFrame3", "ChatFrame4" }
NUM_CHAT_WINDOWS = 4
ChatTypeInfo = setmetatable({}, { __index = function(t, k) local v = { r = 1, g = 1, b = 1, sticky = 0, colorNameByClass = true }; rawset(t, k, v); return v end })
SlashCmdList = {}
hooksecurefunc = function(a, b, c)
  if type(a) == "table" then
    local old = a[b]
    a[b] = function(...) local r = { old(...) }; c(...); return unpack(r) end
  else
    local old = _G[a] or function() end
    _G[a] = function(...) local r = { old(...) }; b(...); return unpack(r) end
  end
end
GetLocale = function() return "frFR" end
GetTime = function() return 1000 end
time = os.time; date = os.date
GetBuildInfo = function() return "1.16.0", "70399", "Nov 2026", 16001 end
UnitName = function() return "Malya", nil end
UnitClass = function() return "Mage", "MAGE" end
UnitFactionGroup = function() return "Alliance" end
GetRealmName = function() return "Forever" end
InCombatLockdown = function() return false end
IsInGroup = function() return false end
IsInRaid = function() return false end
GetChannelName = function(i) if i == 1 then return 1, "Général - Hurlevent" elseif i == 2 then return 2, "Commerce - Français 41" end return 0, nil end
ReloadUI = function() RELOADS = RELOADS + 1; ERR[#ERR + 1] = "INTERDIT: ReloadUI() appele par l'addon" end
ChatEdit_GetActiveWindow = function() return ChatFrame1EditBox end
ChatEdit_GetLastTellTarget = function() return "Krypexx98" end
ChatFrame_OpenChat = function(t) ChatFrame1EditBox._text = t end
ChatFrame_AddMessageEventFilter = function() end
ChatFrame_RemoveMessageEventFilter = function() end
TIMERS = {}
C_Timer = { After = function(sec, fn) TIMERS[#TIMERS + 1] = fn end,
            NewTicker = function(sec, fn) TIMERS[#TIMERS + 1] = fn; return Stub("ticker") end,
            NewTimer = function(sec, fn) TIMERS[#TIMERS + 1] = fn; return Stub("t") end }
function SIM_timers()
  local q = TIMERS; TIMERS = {}
  for _, fn in ipairs(q) do
    local ok, e = pcall(fn)
    if not ok then ERR[#ERR + 1] = "timer: " .. tostring(e) end
  end
  return #q
end
C_QuestLog = { GetTitleForQuestID = function(id) return "Sortez-moi de là !" end }
issecretvalue = nil
BreakUpLargeNumbers = function(n) return tostring(n) end
strsplit = function(sep, s) local out = {}; for p in (s .. sep):gmatch("(.-)" .. sep:gsub("%p", "%%%0")) do out[#out + 1] = p end; return unpack(out) end
strtrim = function(s) return (s:gsub("^%s+", ""):gsub("%s+$", "")) end
wipe = function(t) for k in pairs(t) do t[k] = nil end return t end
tinsert = table.insert; tremove = table.remove
bit = { band = function(a, b) local r, m = 0, 1; while a > 0 and b > 0 do if a % 2 == 1 and b % 2 == 1 then r = r + m end; a = math.floor(a / 2); b = math.floor(b / 2); m = m * 2 end; return r end,
        bor = function(a, b) return a + b end, lshift = function(a, n) return a * 2 ^ n end,
        rshift = function(a, n) return math.floor(a / 2 ^ n) end, bxor = function(a, b) return a end }
ERR_FRIEND_ONLINE_SS = "|Hplayer:%s|h[%s]|h vient de se connecter."
ERR_FRIEND_OFFLINE_S = "%s se déconnecte."

-- tout autre global inconnu : bouchon, mais on le note
setmetatable(_G, { __index = function(t, k)
  MISSING[k] = (MISSING[k] or 0) + 1
  return Stub(k)
end })

-- ---------- outils ----------
function SIM_fire(ev, ...)
  for f in pairs(EVENTFRAMES) do
    if f._events[ev] and f._scripts.OnEvent then
      local ok, e = pcall(f._scripts.OnEvent, f, ev, ...)
      if not ok then ERR[#ERR + 1] = "event " .. ev .. ": " .. tostring(e) end
    end
  end
end
function SIM_slash(cmd, msg)
  local ok, e = pcall(SlashCmdList[cmd], msg)
  if not ok then ERR[#ERR + 1] = "slash " .. cmd .. " '" .. msg .. "': " .. tostring(e) end
end
function SIM_clickall(rounds)
  local n = 0
  for r = 1, rounds do
    local list = {}
    for i, f in ipairs(FRAMES) do list[i] = f end
    for _, f in ipairs(list) do
      for _, s in ipairs({ "OnClick", "OnEnter", "OnLeave", "OnMouseUp", "OnMouseDown", "OnShow", "OnTextChanged", "OnEnterPressed", "OnEscapePressed", "OnEditFocusGained", "OnValueChanged", "OnMouseWheel", "OnUpdate", "OnSizeChanged", "OnDragStart", "OnDragStop", "OnHyperlinkClick", "OnHyperlinkEnter", "OnHyperlinkLeave" }) do
        local fn = f._scripts[s]
        if fn then
          n = n + 1
          local arg = (s == "OnMouseWheel") and 1 or (s == "OnUpdate" and 0.5) or (s == "OnTextChanged" and true)
            or ((s == "OnHyperlinkClick" or s == "OnHyperlinkEnter") and "item:2589") or "LeftButton"
          local ok, e = pcall(fn, f, arg, "[Etoffe de lin]", "LeftButton")
          if not ok then ERR[#ERR + 1] = s .. " sur " .. tostring(f._name or f._type) .. ": " .. tostring(e) end
        end
      end
    end
  end
  return n
end
function SIM_report()
  return ERR, MISSING, #FRAMES, RELOADS
end
