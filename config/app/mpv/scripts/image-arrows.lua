local mp = require 'mp'

local SEEK_SECONDS = 15
local VOLUME_STEP = 5
local ZOOM_STEP = 0.1
local PAN_STEP = 0.05
local SHIFT_SEEK_SECONDS = 5

local function is_image()
  local image = mp.get_property_native('current-tracks/video/image')
  local album_art = mp.get_property_native('current-tracks/video/albumart')
  return image == true and album_art ~= true
end

local function step(playlist_command, direction)
  return function()
    if is_image() then
      mp.command(playlist_command)
    else
      mp.commandv('seek', direction * SEEK_SECONDS, 'exact')
    end
  end
end

mp.add_key_binding(nil, 'next', step('playlist-next', 1), { repeatable = true })
mp.add_key_binding(nil, 'prev', step('playlist-prev', -1), { repeatable = true })

local function zoom(direction)
  return function()
    if is_image() then
      mp.commandv('add', 'video-zoom', direction * ZOOM_STEP)
    else
      mp.commandv('add', 'volume', direction * VOLUME_STEP)
    end
  end
end

mp.add_key_binding(nil, 'up', zoom(1), { repeatable = true })
mp.add_key_binding(nil, 'down', zoom(-1), { repeatable = true })

local function pan(property, direction, seek_seconds)
  return function()
    if is_image() then
      mp.commandv('add', property, direction * PAN_STEP)
    elseif seek_seconds then
      mp.commandv('seek', direction * seek_seconds, 'exact')
    end
  end
end

mp.add_key_binding(nil, 'pan-right', pan('video-pan-x', 1, SHIFT_SEEK_SECONDS), { repeatable = true })
mp.add_key_binding(nil, 'pan-left', pan('video-pan-x', -1, SHIFT_SEEK_SECONDS), { repeatable = true })
mp.add_key_binding(nil, 'pan-up', pan('video-pan-y', -1), { repeatable = true })
mp.add_key_binding(nil, 'pan-down', pan('video-pan-y', 1), { repeatable = true })

mp.register_event('start-file', function()
  mp.set_property_number('video-zoom', 0)
  mp.set_property_number('video-pan-x', 0)
  mp.set_property_number('video-pan-y', 0)
end)
