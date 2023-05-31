-- Plugin Manager
-------------------
-- See `:help lazy.nvim.txt`
-- See https://github.com/folke/lazy.nvim

local M = {}

M.set_options = function()
    local lazypath = vim.fn.stdpath 'data' .. '/lazy/lazy.nvim'
    if not (vim.uv or vim.loop).fs_stat(lazypath) then
    local lazyrepo = 'https://github.com/folke/lazy.nvim.git'
    local out = vim.fn.system { 'git', 'clone', '--filter=blob:none', '--branch=stable', lazyrepo, lazypath }
    if vim.v.shell_error ~= 0 then
        error('Error cloning lazy.nvim:\n' .. out)
    end
    -- The version of the lock file, else the first start installs the latest one and rewrites the file.
    local lockfile = vim.fn.stdpath 'config' .. '/lazy-lock.json'
    local commit = vim.json.decode(table.concat(vim.fn.readfile(lockfile), '\n'))['lazy.nvim'].commit
    out = vim.fn.system { 'git', '-C', lazypath, 'checkout', commit }
    if vim.v.shell_error ~= 0 then
        error('Error checking out lazy.nvim:\n' .. out)
    end
    end ---@diagnostic disable-next-line: undefined-field
    vim.opt.rtp:prepend(lazypath)
end

return M
