# Training plan

A separate offline web app that shares this site's hosting. It doesn't use any of the map's files.

- `index.html`: the whole app (figures, moves, program, screens). Edit it directly.
- `sw.js`: offline cache, network first, saved copy after 2.5 s. Change the `training-...` name whenever a cached file changes.
- The log is saved only on the phone, in `localStorage.zplan1`. Keep its shape and the move ids, or convert old logs.

This repo is public, so keep names, ages, body weights and health details out of it.
