-- Run with `nvim -l`, lists the Mason tools not installed yet and exits with 1 when there is one.
local folder = vim.fs.dirname(debug.getinfo(1, 'S').source:sub(2))
local packages = vim.fn.stdpath 'data' .. '/mason/packages/'
local missing = vim.tbl_filter(function(name)
  return not vim.uv.fs_stat(packages .. name .. '/mason-receipt.json')
end, dofile(folder .. '/tools.lua'))
if #missing > 0 then
  io.stdout:write('missing tools: ' .. table.concat(missing, ' ') .. '\n')
  os.exit(1)
end
