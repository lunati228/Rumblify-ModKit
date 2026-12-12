-- Rumblify ModKit: REFramework Lua file-bridge client (MIT).
-- Drop this file into <game>\reframework\autorun\<YourMod>\rumblify_bridge.lua
-- and load it with: local rumblify = require("<YourMod>.rumblify_bridge")

local io = io
local math = math
local os = os
local pcall = pcall
local string = string
local tonumber = tonumber
local tostring = tostring
local type = type

local M = {}

M.PROTOCOL = "rumblify.modapi"
M.SCHEMA_VERSION = 1
M.DEFAULT_PATH = "Rumblify/bridge.jsonl"
M.DEFAULT_MAX_BYTES = 262144
M.MAX_LINE_BYTES = 4096
M.MAX_SEQ = 4294967296

-- Pass M.SIDE_OFF as `left` or `right` in send_effect() to turn that trigger off explicitly.
M.SIDE_OFF = {}

local ESCAPE_MAP = {
    ["\\"] = "\\\\",
    ["\""] = "\\\"",
    ["\b"] = "\\b",
    ["\f"] = "\\f",
    ["\n"] = "\\n",
    ["\r"] = "\\r",
    ["\t"] = "\\t",
}

local function escape_char(c)
    return ESCAPE_MAP[c] or string.format("\\u%04x", string.byte(c))
end

function M.escape_string(value)
    return (tostring(value or ""):gsub("[%z\1-\31\\\"]", escape_char))
end

local function format_int(value)
    return string.format("%d", math.floor(tonumber(value) or 0))
end

local function header(pkt, game, seq)
    return '{"protocol":"' .. M.PROTOCOL
        .. '","rumblify":' .. format_int(M.SCHEMA_VERSION)
        .. ',"pkt":"' .. M.escape_string(pkt)
        .. '","game":"' .. M.escape_string(game)
        .. '","seq":' .. format_int(seq)
end

-- A side of send_effect: left out (nil), turned off (M.SIDE_OFF) or a pick table with a preset.
local function valid_side(side)
    return side == nil or side == M.SIDE_OFF or (type(side) == "table" and side.preset ~= nil)
end

local function encode_pick(pick)
    if pick == M.SIDE_OFF then return "null" end
    local out = '{"preset":"' .. M.escape_string(pick.preset) .. '"'
    if pick.strength ~= nil then out = out .. ',"strength":' .. format_int(pick.strength) end
    if pick.start ~= nil then out = out .. ',"start":' .. format_int(pick.start) end
    if pick["end"] ~= nil then out = out .. ',"end":' .. format_int(pick["end"]) end
    return out .. "}"
end

function M.encode_hello(game, seq, mod_name, version)
    return header("hello", game, seq)
        .. ',"mod":"' .. M.escape_string(mod_name)
        .. '","version":"' .. M.escape_string(version) .. '"}'
end

function M.encode_state(game, seq, opts)
    local out = header("state", game, seq)
    if opts.weapon_id ~= nil and opts.weapon_id ~= "" then
        out = out .. ',"weapon_id":"' .. M.escape_string(opts.weapon_id) .. '"'
    end
    if opts.weapon_type ~= nil and opts.weapon_type ~= "" then
        out = out .. ',"weapon_type":"' .. M.escape_string(opts.weapon_type) .. '"'
    end
    if opts.ammo ~= nil then
        out = out .. ',"ammo":' .. format_int(opts.ammo)
    end
    if opts.ammo_max ~= nil then
        out = out .. ',"ammo_max":' .. format_int(opts.ammo_max)
    end
    if type(opts.is_aiming) == "boolean" then
        out = out .. ',"is_aiming":' .. (opts.is_aiming and "true" or "false")
    end
    return out .. "}"
end

function M.encode_event(game, seq, event_name, opts)
    local out = header("event", game, seq)
        .. ',"event":"' .. M.escape_string(event_name) .. '"'
    if opts then
        if opts.weapon_id ~= nil and opts.weapon_id ~= "" then
            out = out .. ',"weapon_id":"' .. M.escape_string(opts.weapon_id) .. '"'
        end
        if opts.weapon_type ~= nil and opts.weapon_type ~= "" then
            out = out .. ',"weapon_type":"' .. M.escape_string(opts.weapon_type) .. '"'
        end
        if opts.ammo ~= nil then
            out = out .. ',"ammo":' .. format_int(opts.ammo)
        end
    end
    return out .. "}"
end

function M.encode_effect(game, seq, opts)
    local out = header("effect", game, seq)
    if opts.recipe ~= nil then
        out = out .. ',"recipe":"' .. M.escape_string(opts.recipe) .. '"'
    else
        if opts.left ~= nil then out = out .. ',"left":' .. encode_pick(opts.left) end
        if opts.right ~= nil then out = out .. ',"right":' .. encode_pick(opts.right) end
    end
    if opts.duration_ms ~= nil then
        out = out .. ',"duration_ms":' .. format_int(opts.duration_ms)
    end
    return out .. "}"
end

function M.encode_off(game, seq)
    return header("off", game, seq) .. "}"
end

local function next_seq(self)
    local current = self._seq
    self._seq = (current + 1) % M.MAX_SEQ
    return current
end

local function write_file(self, mode, payload)
    local ok = pcall(function()
        local f = io.open(self.path, mode)
        if not f then error("open failed") end
        local wrote, err = f:write(payload)
        f:close()
        if not wrote then error(err or "write failed") end
    end)
    return ok
end

local function rotate_and_send(self, build_line, haptic)
    -- A hello refreshes an active trigger. Haptic packets identify themselves.
    local payload = ""
    if not haptic then
        local hello_line = M.encode_hello(self.game, next_seq(self), self.mod_name, self.version)
        if #hello_line > M.MAX_LINE_BYTES then return false end
        payload = hello_line .. "\n"
    end
    if build_line then
        local msg_line = build_line(next_seq(self))
        if not msg_line or #msg_line == 0 or #msg_line > M.MAX_LINE_BYTES then return false end
        payload = payload .. msg_line .. "\n"
    end

    if write_file(self, "wb", payload) then
        self._started = true
        self._bytes_written = #payload
        return true
    end
    return false
end

local function send_encoded(self, build_line, haptic)
    if not self._started or self._bytes_written >= self.max_bytes then
        return rotate_and_send(self, build_line, haptic)
    end

    local candidate = build_line(self._seq)
    if not candidate or #candidate == 0 or #candidate > M.MAX_LINE_BYTES then return false end

    if self._bytes_written + #candidate + 1 > self.max_bytes then
        return rotate_and_send(self, build_line, haptic)
    end

    next_seq(self)
    local payload = candidate .. "\n"
    if write_file(self, "ab", payload) then
        self._bytes_written = self._bytes_written + #payload
        return true
    end
    return false
end

local function send_haptic(self, action, cue, intensity, side)
    local name = self.mod_name
    if type(name) ~= "string" or not name:find("%S") or #name > 64 then return false end
    local fields = ',"mod":"' .. M.escape_string(name) .. '","action":"' .. action .. '","cue":"' .. cue .. '"'
    if action ~= "stop" then
        if type(intensity) ~= "number" or not (intensity >= 0 and intensity <= 1) then return false end
        fields = fields .. ',"intensity":' .. string.format("%.9g", intensity):gsub(",", ".")
    end
    if side then fields = fields .. ',"side":"' .. side .. '"' end
    return send_encoded(self, function(seq)
        return header("haptic", self.game, seq) .. fields .. "}"
    end, true)
end

function M.new(config)
    local client = {
        game = config.game,
        mod_name = config.mod_name,
        version = config.version or "1.0.0",
        path = config.path or M.DEFAULT_PATH,
        max_bytes = config.max_bytes or M.DEFAULT_MAX_BYTES,
        _seq = 0,
        _started = false,
        _bytes_written = 0,
    }

    function client:start()
        return rotate_and_send(self, nil)
    end

    -- A call without its options table, or with a side that is neither a pick nor M.SIDE_OFF, returns false and sends
    -- nothing, like the UDP clients.
    function client:send_state(opts)
        if type(opts) ~= "table" then return false end
        return send_encoded(self, function(seq) return M.encode_state(self.game, seq, opts) end)
    end

    function client:send_event(event_name, opts)
        if opts ~= nil and type(opts) ~= "table" then return false end
        return send_encoded(self, function(seq) return M.encode_event(self.game, seq, event_name, opts) end)
    end

    function client:send_effect(opts)
        if type(opts) ~= "table" or not valid_side(opts.left) or not valid_side(opts.right) then return false end
        return send_encoded(self, function(seq) return M.encode_effect(self.game, seq, opts) end)
    end

    function client:play(cue, opts)
        if cue ~= "footstep" or (opts ~= nil and type(opts) ~= "table") then return false end
        opts = opts or {}
        local side = opts.side
        if side == nil then side = "both" end
        if side ~= "left" and side ~= "right" and side ~= "both" then return false end
        local strength = opts.intensity
        if strength == nil then strength = 1 end
        return send_haptic(self, "play", cue, strength, side)
    end

    function client:set(cue, intensity)
        return cue == "rain" and send_haptic(self, "set", cue, intensity)
    end

    function client:stop(cue)
        return cue == "rain" and send_haptic(self, "stop", cue)
    end

    function client:send_castoff()
        return self:send_event("castoff")
    end

    function client:send_off()
        return send_encoded(self, function(seq) return M.encode_off(self.game, seq) end)
    end

    return client
end

return M
