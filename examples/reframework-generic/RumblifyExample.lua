-- Rumblify ModKit, MIT. Put this file and rumblify_bridge.lua in
-- reframework/autorun/MyMod/ and load them from your mod's entry script:
--   local feedback = require("MyMod.RumblifyExample")
-- Connect your local player callbacks to the functions below.
--   feedback.on_equip("handgun")   -- see RECIPES.md for the 14 class names
--   feedback.on_rain(0.35)
--   feedback.on_step("left")
-- Pick the game you are actually running before loading the module.
-- Use one writer per game. Calling start opens a fresh bridge file.

local bridge = require("MyMod.rumblify_bridge")
local client = bridge.new({
    game = "re9", -- re2, re3, re4, re7, re8 or re9
    mod_name = "Weather and equipment",
    version = "1.0",
})
local hooks = {}
local held, rain = nil, 0
local last_update = os.clock()
client:start()

function hooks.on_unequip()
    held = nil
    return client:send_castoff()
end

-- Map the current item to a public class. Pass nil for any count the game doesn't expose.
-- Call again after reloading or changing equipment. Clear an unrecognized item.
function hooks.on_equip(weapon_type, ammo, ammo_max)
    if not weapon_type then return hooks.on_unequip() end
    held = { weapon_type = weapon_type, ammo = ammo, ammo_max = ammo_max }
    return client:send_state(held)
end

function hooks.on_fire(ammo_left)
    if not held then return false end
    held.ammo = ammo_left
    return client:send_event("fire", { weapon_type = held.weapon_type, ammo = ammo_left })
end

function hooks.on_step(side)
    return client:play("footstep", { side = side or "both" })
end

function hooks.on_rain(amount)
    rain = amount
    if rain == 0 then return client:stop("rain") end
    return client:set("rain", rain)
end

re.on_frame(function()
    local now = os.clock()
    if now - last_update < 1 then return end
    last_update = now
    if held then client:send_state(held) end
    if rain > 0 then client:set("rain", rain) end
end)

re.on_script_reset(function()
    client:send_off()
    client:stop("rain")
end)

return hooks
