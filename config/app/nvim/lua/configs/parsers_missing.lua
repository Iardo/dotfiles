-- Run with `nvim -l`, lists the parsers not compiled yet and exits with 1 when there is one.
local folder = vim.fs.dirname(debug.getinfo(1, 'S').source:sub(2))
local site = vim.fn.stdpath 'data' .. '/site/parser/'
local missing = vim.tbl_filter(function(name)
  return not vim.uv.fs_stat(site .. name .. '.so')
end, dofile(folder .. '/parsers.lua'))
if #missing > 0 then
  io.stdout:write('missing parsers: ' .. table.concat(missing, ' ') .. '\n')
  os.exit(1)
end
