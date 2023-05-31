-- Treesitter
-------------------
--

return {
  'nvim-treesitter/nvim-treesitter',
  branch = 'main',
  lazy = false,
  build = ':TSUpdate',
  config = function()
    -- tree-sitter looks for the Visual Studio compiler on Windows, the catalog installs gcc.
    if vim.fn.has 'win32' == 1 and not vim.env.CC then
      vim.env.CC = 'gcc'
    end

    require('nvim-treesitter').install(require 'configs.parsers')

    vim.api.nvim_create_autocmd('FileType', {
      group = vim.api.nvim_create_augroup('treesitter-start', { clear = true }),
      callback = function(event)
        if pcall(vim.treesitter.start, event.buf) then
          vim.bo[event.buf].indentexpr = "v:lua.require'nvim-treesitter'.indentexpr()"
        end
      end,
    })
  end,
}
