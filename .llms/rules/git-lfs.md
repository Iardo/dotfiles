# Git LFS

- The repo does not use Git LFS while `static/` stays under 300 MB.
- Check its size with `du -sh static` before adding large files there.
- When `static/` goes over 300 MB, tell the user so they can decide on moving to Git LFS.
