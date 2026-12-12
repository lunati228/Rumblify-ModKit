-- Run from the ModKit folder with Lua 5.3+ or pass the absolute client path as arg[1].
local writes = {}
local env = setmetatable({ io = {open = function()
    return {write = function(_, value) writes[#writes+1] = value return true end, close = function() end}
end} }, {__index = _G})
local bridge = assert(loadfile(arg[1] or "clients/lua-reframework/rumblify_bridge.lua", "t", env))()
local c = bridge.new({game = "re2", mod_name = 'Rain "test"'})
assert(c:start())
assert(c:set("rain", 0.35))
assert(c:play("footstep", {side = "right", intensity = 0.6}))
assert(c:send_off())
assert(c:stop("rain"))
assert(writes[2]:find('"action":"set","cue":"rain","intensity":0.35', 1, true))
assert(writes[3]:find('"side":"right"', 1, true))
assert(writes[4]:find('"pkt":"off"', 1, true))
assert(writes[5]:find('"action":"stop","cue":"rain"}', 1, true))
assert(not c:play("rain"))
assert(not c:play("footstep", {side = "wrong"}))
assert(not c:play("footstep", {intensity = 0/0}))
assert(not c:set("rain", 2))
assert(not c:set("rain", false))
assert(not c:stop("footstep"))
assert(#writes == 5)
assert(c:play("footstep"))
assert(c:set("rain", 0))
local normal = writes
writes = {}
local rotating = bridge.new({game = "re2", mod_name = "Rain", max_bytes = 1})
assert(rotating:start())
assert(rotating:send_state({weapon_type = "handgun"}))
assert(writes[2]:find('"pkt":"hello"', 1, true))
assert(writes[2]:find('"pkt":"state"', 1, true))
for i = 1, 16 do
    assert(rotating:set("rain", 0.35))
    local payload = writes[#writes]
    assert(not payload:find('"pkt":"hello"', 1, true), "rain rotation renewed a trigger")
    assert(payload:find('"pkt":"haptic"', 1, true))
end
assert(rotating:play("footstep"))
assert(rotating:stop("rain"))
for i = 3, #writes do
    assert(select(2, writes[i]:gsub("\n", "")) == 1)
end
assert(rotating:send_castoff())
assert(writes[#writes]:find('"pkt":"hello"', 1, true))
assert(writes[#writes]:find('"event":"castoff"', 1, true))

-- The next line would cross the cap even though the previous line fit.
local crossing = bridge.new({game = "re2", mod_name = "Rain", max_bytes = 200})
assert(crossing:start() and crossing._bytes_written < 200)
assert(crossing:set("rain", 0.2))
assert(not writes[#writes]:find('"pkt":"hello"', 1, true))
assert(writes[#writes]:find('"pkt":"haptic"', 1, true))
return normal
