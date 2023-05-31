-- Projects
-------------------
-- Hand-managed list shown on the start screen

-- The installer writes where the repo is
local function dotfiles_repo()
    local file = io.open(vim.fn.expand('~/.config/dotfiles/config.ini'))
    if not file then return '~/works/iardo/software/gitrepo/dotfiles' end
    local path = file:read('*a'):match('\nrepo = ([^\r\n]+)')
    file:close()
    return path or '~/works/iardo/software/gitrepo/dotfiles'
end

return {
    { name = 'dotfiles', path = dotfiles_repo() },
    { name = 'uaihu-colorscheme', path = '~/works/iardo/software/gitrepo/uaihu-colorscheme' },
}
