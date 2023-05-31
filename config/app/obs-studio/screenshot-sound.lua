-- Rings a bell when OBS saves a screenshot, it gives no other sign over a full screen game.
local obs = obslua

-- The last output channel, nothing else of OBS uses it.
local CHANNEL = 63
local SOUND = script_path() .. 'bell-1.mp3'

local source = nil

function script_description()
  return 'Rings a bell when a screenshot is saved.'
end

-- A source plays as soon as it is made, so it is made on the first screenshot and restarted on the next ones.
local function ring()
  if source then
    obs.obs_source_media_restart(source)
    return
  end
  local settings = obs.obs_data_create()
  obs.obs_data_set_string(settings, 'local_file', SOUND)
  obs.obs_data_set_bool(settings, 'restart_on_activate', false)
  source = obs.obs_source_create_private('ffmpeg_source', 'screenshot-sound', settings)
  obs.obs_data_release(settings)
  -- Heard here only, never recorded nor streamed.
  obs.obs_source_set_monitoring_type(source, obs.OBS_MONITORING_TYPE_MONITOR_ONLY)
  obs.obs_set_output_source(CHANNEL, source)
end

local function release()
  if not source then
    return
  end
  obs.obs_set_output_source(CHANNEL, nil)
  obs.obs_source_release(source)
  source = nil
end

local function on_event(event)
  if event == obs.OBS_FRONTEND_EVENT_SCREENSHOT_TAKEN then
    ring()
    obs.script_log(obs.LOG_INFO, 'screenshot saved')
  elseif event == obs.OBS_FRONTEND_EVENT_SCENE_COLLECTION_CLEANUP then
    release()
  end
end

function script_load()
  obs.obs_frontend_add_event_callback(on_event)
end

function script_unload()
  release()
end
