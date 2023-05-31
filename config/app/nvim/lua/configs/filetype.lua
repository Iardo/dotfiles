local M = {}

M.set_options = function()
    vim.filetype.add {
        extension = {
            bas = 'vb',
            gitignore = 'gitignore',
            hlsl = 'hlsl',
            kql = 'kusto',
            mount = 'systemd',
            pgsql = 'sql',
            promql = 'promql',
            service = 'systemd',
            socket = 'systemd',
            timer = 'systemd',
        },
    }

    vim.treesitter.language.register('json', 'jsonl')
end

return M
