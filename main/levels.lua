-- Rain Root: level definitions. You run a food stall at a rainy
-- Nepal border crossing. Hungry travelers order root vegetables
-- (potato, yam, taro, ginger). The tubers are buried in the field
-- behind the stall and you CANNOT see them: probe plots with a hand
-- digger whose dial reads COLD / WARM / HOT by Chebyshev distance to
-- the nearest buried tuber, then dig to unearth. Monsoon rain fades
-- probe marks after a few seconds. The digger wears out and must be
-- repaired mid-rush. Serve every customer before 3 walk away hungry.
--
-- All layouts are deterministic per level (seeded LCG), so every
-- replay and every sweep run sees the same field.
local M = {}

M.W, M.H = 1136, 640
-- Field grid: 6 cols x 4 rows = 24 plots, left of the stall.
M.COLS, M.ROWS = 6, 4
M.NPLOTS = 24
M.FIELD = { x0 = 40, y0 = 70, x1 = 820, y1 = 560 }
M.PLOT_W, M.PLOT_H = 118, 110

function M.plot_xy(i)
  local col = (i - 1) % M.COLS
  local row = math.floor((i - 1) / M.COLS)
  local cw = (M.FIELD.x1 - M.FIELD.x0) / M.COLS
  local ch = (M.FIELD.y1 - M.FIELD.y0) / M.ROWS
  return M.FIELD.x0 + cw * (col + 0.5), M.FIELD.y0 + ch * (row + 0.5)
end

function M.plot_rc(i)
  return (i - 1) % M.COLS, math.floor((i - 1) / M.COLS)
end

-- Chebyshev distance between two plots (grid steps, king moves).
function M.cheb(a, b)
  local ax, ay = M.plot_rc(a)
  local bx, by = M.plot_rc(b)
  return math.max(math.abs(ax - bx), math.abs(ay - by))
end

M.TUBERS = { "potato", "yam", "taro", "ginger" }
M.TUBER_LABEL = { potato = "Potato", yam = "Yam",
  taro = "Taro", ginger = "Ginger" }

-- Which tubers are in play at each level (progressive unlock).
local function tuber_pool(n)
  if n <= 2 then return { "potato" }
  elseif n <= 4 then return { "potato", "yam" }
  elseif n <= 7 then return { "potato", "yam", "taro" }
  else return { "potato", "yam", "taro", "ginger" } end
end

M.LEVEL_NAMES = {
  "Kakarbhitta Gate", "Birgunj Crossing", "Bhairahawa Gate",
  "Nepalgunj Post", "Mahendranagar Gate", "Dhangadhi Crossing",
  "Janakpur Gate", "Biratnagar Post", "Ilam Gate",
  "Pokhara Pass", "Mustang Trail", "Everest Gate",
}

-- Missions rotate: beat a score target, lose no customers, make
-- enough clean digs (dug on the first probe of that plot).
-- Score targets and star thresholds are calibrated from the autoplay
-- sweep (see README); placeholders here are replaced after the first
-- sweep run.
M.MISSIONS = {
  { type = "score", target = 700, text = "Score 700 or more" },
  { type = "nolost", target = 0, text = "Lose no customers" },
  { type = "cleandig", target = 3, text = "Make 3 clean digs" },
  { type = "score", target = 800, text = "Score 800 or more" },
  { type = "nolost", target = 0, text = "Lose no customers" },
  { type = "cleandig", target = 4, text = "Make 4 clean digs" },
  { type = "score", target = 900, text = "Score 900 or more" },
  { type = "nolost", target = 0, text = "Lose no customers" },
  { type = "cleandig", target = 4, text = "Make 4 clean digs" },
  { type = "score", target = 950, text = "Score 950 or more" },
  { type = "nolost", target = 0, text = "Lose no customers" },
  { type = "cleandig", target = 5, text = "Make 5 clean digs" },
}

M.STARS = {
  { 550, 750, 880 }, { 600, 800, 950 }, { 650, 850, 1000 },
  { 700, 900, 1050 }, { 750, 950, 1100 }, { 800, 1000, 1150 },
  { 850, 1050, 1200 }, { 900, 1100, 1250 }, { 950, 1150, 1300 },
  { 1000, 1200, 1350 }, { 1050, 1250, 1400 }, { 1100, 1300, 1450 },
}

local function lcg(seed)
  local s = seed % 4294967296
  return function()
    s = (s * 1664525 + 1013904223) % 4294967296
    return s / 4294967296
  end
end

local function shuffled(rnd, list)
  local t = {}
  for i, v in ipairs(list) do t[i] = v end
  for i = #t, 2, -1 do
    local j = math.floor(rnd() * i) + 1
    t[i], t[j] = t[j], t[i]
  end
  return t
end

local function build_level(n, endless_wave)
  local wave = endless_wave or 0
  local seed = endless_wave and ((100 + endless_wave) * 2654435761)
    or (n * 2654435761)
  local rnd = lcg(seed)
  local pool = tuber_pool(endless_wave and math.min(12, 2 + wave) or n)
  -- Customers: 4 on L1, +1 every 2 levels, capped at 9.
  local n_cust = endless_wave and (4 + math.min(4, wave))
    or math.min(9, 4 + math.floor((n - 1) / 2))
  -- Each customer orders 1 tuber; from L4, every third customer
  -- orders 2. Orders are drawn from the buried pool, so every order
  -- is fillable.
  local orders = {}
  local buried_types = {}
  for c = 1, n_cust do
    local order = {}
    local k = (n >= 4 or endless_wave) and (c % 3 == 0) and 2 or 1
    for _ = 1, k do
      local t = pool[math.floor(rnd() * #pool) + 1]
      order[#order + 1] = t
      buried_types[#buried_types + 1] = t
    end
    orders[c] = order
  end
  -- 2-3 extra buried tubers as decoys: probing is never wasted.
  local n_decoy = 2 + math.floor(rnd() * 2)
  for _ = 1, n_decoy do
    buried_types[#buried_types + 1] =
      pool[math.floor(rnd() * #pool) + 1]
  end
  -- Scatter the buried tubers over distinct plots.
  local plot_ids = shuffled(rnd, { 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12,
    13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24 })
  local buried = {}
  for i, t in ipairs(buried_types) do
    buried[#buried + 1] = { plot = plot_ids[i], type = t }
  end
  -- Patience: 35s on L1 down to ~22s late. Endless: 30s shrinking.
  local patience = endless_wave and math.max(22, 30 - wave)
    or math.max(22, 35 - (n - 1) * 1.2)
  -- Probe marks fade in the rain: 6s early, faster in heavy rain.
  local fade = endless_wave and math.max(4.0, 5.5 - wave * 0.15)
    or math.max(4.0, 6.0 - (n - 1) * 0.18)
  local rain = endless_wave and math.min(3, 1 + math.floor(wave / 3))
    or math.min(3, 1 + math.floor((n - 1) / 4))
  local mission
  if endless_wave then
    local mt = endless_wave % 3
    if mt == 1 then
      mission = { type = "score", target = 700 + wave * 20,
        text = "Score " .. (700 + wave * 20) .. " or more" }
    elseif mt == 2 then
      mission = { type = "nolost", target = 0,
        text = "Lose no customers" }
    else
      mission = { type = "cleandig", target = 3,
        text = "Make 3 clean digs" }
    end
  else
    mission = M.MISSIONS[n]
  end
  return {
    number = n,
    name = endless_wave and M.LEVEL_NAMES[((endless_wave - 1) % 12) + 1]
      or M.LEVEL_NAMES[n],
    orders = orders,
    buried = buried,
    n_tubers = #buried_types,
    patience = patience,
    fade = fade,
    rain = rain,
    mission = mission,
    stars = M.STARS[math.min(n, 12)],
    endless = endless_wave ~= nil,
  }
end

function M.level_def(n)
  return build_level(n, nil)
end

M.LEVELS = {}
for i = 1, 12 do M.LEVELS[i] = M.level_def(i) end

function M.endless_def(wave)
  return build_level(wave, wave)
end

return M
