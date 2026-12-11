-- Rain Root: pure game model. No GUI, no Defold APIs - the GUI and
-- the autoplay bot both drive through this module.
--
-- A food stall at a rainy Nepal border crossing. Hungry travelers
-- order root vegetables. The tubers are buried in the field behind
-- the stall and you CANNOT see them: probe a plot and the digger's
-- dial reads COLD / WARM / HOT by Chebyshev distance to the nearest
-- still-buried tuber, then dig to unearth it. Monsoon rain fades
-- probe marks after a few seconds. The digger wears out (100, -5
-- per dig) and must be repaired (2.5s channel) when it breaks.
-- Tap a customer to serve them if the basket holds their order.
-- Score: +100 per tuber served, +25 clean dig (dug on the first
-- probe of that plot), +50 per fully-served customer. Win: serve
-- all customers. Lose: 3 customers walk away hungry.
local levels = require("main.levels")

local M = {}
M.NPLOTS = levels.NPLOTS

local function clamp(v, lo, hi)
  if v < lo then return lo end
  if v > hi then return hi end
  return v
end

-- Distance from a plot to the nearest still-buried, undug tuber.
local function nearest_tuber_dist(s, plot)
  local best = nil
  for _, b in ipairs(s.buried) do
    if not b.dug then
      local d = levels.cheb(plot, b.plot)
      if best == nil or d < best then best = d end
    end
  end
  return best
end

local function reading_for(d)
  if d == nil then return "COLD" end
  if d <= 1 then return "HOT" end
  if d == 2 then return "WARM" end
  return "COLD"
end

function M.new(def)
  local plots = {}
  for i = 1, levels.NPLOTS do
    plots[i] = { buried = nil, dug = false, mark = nil, probes = 0 }
  end
  local buried = {}
  for i, b in ipairs(def.buried) do
    buried[i] = { plot = b.plot, type = b.type, dug = false }
    plots[b.plot].buried = b.type
  end
  local spawn = {}
  for i, o in ipairs(def.orders) do
    local order = {}
    for _, t in ipairs(o) do order[#order + 1] = t end
    spawn[i] = { order = order, id = i }
  end
  local s = {
    def = def,
    endless = def.endless or false,
    level = def.number or 1,
    plots = plots,
    buried = buried,
    spawn_queue = spawn,
    customers = {},
    next_slot = 1,
    basket = {},
    durability = 100,
    repairing = false,
    repair_t = 0,
    broken = false,
    score = 0,
    clean_digs = 0,
    dug_count = 0,
    served = 0,
    lost = 0,
    time = 0,
    over = false,
    won = false,
    reason = nil,
    mission_ok = false,
    stars = 0,
    win_bonus = 0,
    time_bonus = 0,
    last_probe = "-",
    last_plot = 0,
    events = {},
    bot_idx = 1,
    bot_phase = "sweep",
    bot_dig_list = {},
    bot_dig_i = 1,
  }
  for _ = 1, 3 do M.spawn_next(s) end
  return s
end

-- Move the next waiting customer into a free slot (max 3 visible).
function M.spawn_next(s)
  if #s.spawn_queue == 0 then return false end
  if #s.customers >= 3 then return false end
  local c = table.remove(s.spawn_queue, 1)
  c.patience = s.def.patience
  c.max_patience = s.def.patience
  c.slot = #s.customers + 1
  s.customers[#s.customers + 1] = c
  s.events[#s.events + 1] = "arrive"
  return true
end

local function mission_met(s)
  local m = s.def.mission
  if not m then return true end
  if m.type == "score" then return s.score >= (m.target or 0) end
  if m.type == "nolost" then return s.lost == 0 end
  if m.type == "cleandig" then return s.clean_digs >= (m.target or 0) end
  return true
end

function M.stars_for(s)
  local th = s.def.stars or { 0, 0, 0 }
  if (th[3] or 0) > 0 and s.score >= th[3] then return 3 end
  if (th[2] or 0) > 0 and s.score >= th[2] then return 2 end
  return 1
end

function M.finish(s, won, reason)
  if s.over then return end
  s.over = true
  s.won = won
  s.reason = reason
  if won then
    s.win_bonus = 100
    s.time_bonus = math.max(0, 300 - math.floor(s.time * 3))
    s.score = s.score + s.win_bonus + s.time_bonus
    s.mission_ok = mission_met(s)
    s.stars = M.stars_for(s)
  end
end

function M.basket_has(s, order)
  local have = {}
  for _, t in ipairs(s.basket) do have[t] = (have[t] or 0) + 1 end
  for _, t in ipairs(order) do
    if (have[t] or 0) <= 0 then return false end
    have[t] = have[t] - 1
  end
  return true
end

-- Probe a plot: returns "COLD"/"WARM"/"HOT" or nil if not allowed.
function M.probe(s, idx)
  if s.over or s.repairing then return nil end
  local p = s.plots[idx]
  if not p or p.dug then return nil end
  local d = nearest_tuber_dist(s, idx)
  local kind = reading_for(d)
  p.mark = { kind = kind, t = s.def.fade }
  p.probes = p.probes + 1
  s.last_probe = kind
  s.last_plot = idx
  s.events[#s.events + 1] = "probe"
  return kind
end

-- Dig a plot: returns "hit", "miss", "broken", or nil if not allowed.
function M.dig(s, idx)
  if s.over or s.repairing then return nil end
  local p = s.plots[idx]
  if not p or p.dug then return nil end
  if s.durability <= 0 then
    s.broken = true
    s.events[#s.events + 1] = "broken"
    return "broken"
  end
  s.durability = s.durability - 5
  s.last_plot = idx
  p.dug = true
  p.mark = nil
  s.dug_count = s.dug_count + 1
  local result = "miss"
  if p.buried then
    result = "hit"
    s.basket[#s.basket + 1] = p.buried
    if p.probes == 1 then
      s.clean_digs = s.clean_digs + 1
      s.score = s.score + 25
    end
    for _, b in ipairs(s.buried) do
      if b.plot == idx then b.dug = true break end
    end
    s.events[#s.events + 1] = "dig_hit"
  else
    s.events[#s.events + 1] = "dig_miss"
  end
  if s.durability <= 0 then
    s.durability = 0
    s.broken = true
    s.events[#s.events + 1] = "break"
  end
  return result
end

-- Start the 2.5s repair channel. Returns true if it started.
function M.start_repair(s)
  if s.over or s.repairing then return false end
  if s.durability >= 100 then return false end
  s.repairing = true
  s.repair_t = 2.5
  s.events[#s.events + 1] = "repair_start"
  return true
end

-- Serve the customer at customers[i] (1-based). Returns true if served.
function M.serve(s, i)
  if s.over or s.repairing then return false end
  local c = s.customers[i]
  if not c then return false end
  if not M.basket_has(s, c.order) then
    s.events[#s.events + 1] = "serve_fail"
    return false
  end
  local have = {}
  for _, t in ipairs(s.basket) do have[t] = (have[t] or 0) + 1 end
  for _, t in ipairs(c.order) do have[t] = have[t] - 1 end
  local nb = {}
  for t, n in pairs(have) do
    for _ = 1, n do nb[#nb + 1] = t end
  end
  s.basket = nb
  s.last_serve = 100 * #c.order + 50
  s.score = s.score + s.last_serve
  s.served = s.served + 1
  table.remove(s.customers, i)
  for j, cc in ipairs(s.customers) do cc.slot = j end
  s.events[#s.events + 1] = "serve"
  M.spawn_next(s)
  if #s.spawn_queue == 0 and #s.customers == 0 then
    M.finish(s, true, nil)
  end
  return true
end

function M.update(s, dt)
  if s.over then return end
  s.time = s.time + dt
  -- Repair channel.
  if s.repairing then
    s.repair_t = s.repair_t - dt
    if s.repair_t <= 0 then
      s.repairing = false
      s.durability = 100
      s.broken = false
      s.events[#s.events + 1] = "repair_done"
    end
  end
  -- Probe marks fade in the rain.
  for _, p in ipairs(s.plots) do
    if p.mark then
      p.mark.t = p.mark.t - dt
      if p.mark.t <= 0 then p.mark = nil end
    end
  end
  -- Customer patience.
  local i = 1
  while i <= #s.customers do
    local c = s.customers[i]
    c.patience = c.patience - dt
    if c.patience <= 0 then
      s.lost = s.lost + 1
      s.events[#s.events + 1] = "lost"
      table.remove(s.customers, i)
      for j, cc in ipairs(s.customers) do cc.slot = j end
      M.spawn_next(s)
      if s.lost >= 3 then
        M.finish(s, false, "Three hungry travelers walked away.")
        return
      end
    else
      i = i + 1
    end
  end
  -- No customers left and none waiting: if any walked away, the
  -- level is lost (otherwise serve() already finished it as a win).
  if #s.spawn_queue == 0 and #s.customers == 0 and s.lost > 0 then
    M.finish(s, false, "The last traveler walked away hungry.")
  end
end

-- Autoplay bot (verification aid): systematic sweep. Probe plots row
-- by row; when a plot reads HOT, dig it and its immediate neighbours
-- until the tuber is found; serve any customer whose order is fully
-- in the basket; repair when durability runs low. Called once per
-- fixed substep with dt = 1/30; at most one action per call.
function M.bot_act(s, dt)
  if s.over then return end
  if s.repairing then return end
  -- Repair before the digger breaks mid-sweep.
  if s.durability < 12 then
    M.start_repair(s)
    return
  end
  -- Serve anyone we can feed.
  for i = 1, #s.customers do
    if M.basket_has(s, s.customers[i].order) then
      M.serve(s, i)
      return
    end
  end
  -- Finish a hot dig list first. Probe a plot before digging it
  -- when it has never been probed: a dig on the first probe counts
  -- as a clean dig (the clean-digs missions), so the bot plays like
  -- a careful human instead of digging blind.
  if s.bot_phase == "dig" then
    while s.bot_dig_i <= #s.bot_dig_list do
      local idx = s.bot_dig_list[s.bot_dig_i]
      local p = s.plots[idx]
      if p.dug then
        s.bot_dig_i = s.bot_dig_i + 1
      elseif p.probes == 0 then
        M.probe(s, idx)
        return
      else
        s.bot_dig_i = s.bot_dig_i + 1
        M.dig(s, idx)
        return
      end
    end
    s.bot_phase = "sweep"
  end
  -- Sweep: probe the next undug plot without a live mark.
  local start = s.bot_idx
  for _ = 1, levels.NPLOTS do
    local idx = s.bot_idx
    s.bot_idx = s.bot_idx + 1
    if s.bot_idx > levels.NPLOTS then s.bot_idx = 1 end
    local p = s.plots[idx]
    if not p.dug and not p.mark then
      local kind = M.probe(s, idx)
      if kind == "HOT" then
        -- The tuber is within Chebyshev 1 of this plot: dig the
        -- 3x3 around it (undug plots only).
        local cx, cy = levels.plot_rc(idx)
        local list = { idx }
        for dx = -1, 1 do
          for dy = -1, 1 do
            if not (dx == 0 and dy == 0) then
              local nx, ny = cx + dx, cy + dy
              if nx >= 0 and nx < levels.COLS and ny >= 0
                  and ny < levels.ROWS then
                local nidx = ny * levels.COLS + nx + 1
                if not s.plots[nidx].dug then
                  list[#list + 1] = nidx
                end
              end
            end
          end
        end
        s.bot_dig_list = list
        s.bot_dig_i = 2 -- the hot plot itself is dug first below
        M.dig(s, idx)
        s.bot_phase = "dig"
      end
      return
    end
  end
  -- Every plot is dug or marked: wait for marks to fade, then sweep
  -- again from the top (bot_idx already wrapped).
  s.bot_idx = start
end

return M
