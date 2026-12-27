# Strawberry-Okabe

An **unofficial**, unsigned portable build (64-bit Windows) of
[Strawberry Music Player](https://github.com/strawberrymusicplayer/strawberry) by Jonas Kvinge and contributors.
It is not made, checked or endorsed by them. Please do not report problems with this build to them.

Strawberry's author offers ready-made Windows and macOS builds to sponsors. **If you like Strawberry, sponsor it and use the
official build:** <https://github.com/sponsors/jonaski> or <https://www.patreon.com/jonaskvinge>.

This repo holds only the recipe: patches, tests and workflows. Strawberry is licensed under the GNU GPL v3 (`LICENSE`).

## What it is built from

- Strawberry 1.2.31, commit
  [`19d8c0b8`](https://github.com/strawberrymusicplayer/strawberry/tree/19d8c0b8ce5bae37e73c41b3552d3502217b3175).
- Its libraries (Qt, GStreamer, FFmpeg and others), built from source with
  [strawberry-msvc-build-tools](https://github.com/strawberrymusicplayer/strawberry-msvc-build-tools) at commit
  [`0d64561f`](https://github.com/strawberrymusicplayer/strawberry-msvc-build-tools/tree/0d64561fa47eda5f9c8929ef4ea17c505bf3a066).
  `StrawberryPackageVersions.txt` and `git-commits.txt` in the zip list the exact versions.
- Boost 1.92.0 (headers only), which Strawberry 1.2.31 needs and the build tools no longer include.

## What differs from upstream

- **No update check.** qtsparkle is not compiled in. Look at upstream's releases yourself.
- **Portable.** Settings, database, covers and cache are in the `data` folder next to the exe. Keep the program somewhere you can
  write, not in Program Files. To update, copy `data` into the new folder.
- **Told apart from the official one.** The exe is `strawberry-okabe.exe`, the title and the About box say "Okabe build", and the
  program icon and tray icon are teal instead of red. It can run beside an official Strawberry.
- Nothing else in the program is changed; `okabe/patch.py` and `okabe/recolour.py` show every edit.

## Good to know

- Passwords for Subsonic and similar services go to the Windows Credential Manager, not the `data` folder. OAuth logins are kept as
  plain text in `data\strawberry.ini`: do not share that folder.
- The build has no API keys. Last.fm, Spotify, Tidal and some lyrics and cover services need your own.
- Logging in to Tidal through the browser needs a registry entry that only the official installer makes.
- While a song plays, Strawberry looks for lyrics and missing covers online by default. Both can be turned off in its settings.
- In the very first session, songs opened from Explorer or the command line are not added to the playlist. Close Strawberry once and
  it works. This is an upstream bug in 1.2.31, already fixed there for a later version.
- Audio CDs, MTP devices and iPods are not supported, as in upstream's Windows builds.

## Building

`okabe-deps` builds the libraries, and the result is kept as a release of this repo. `okabe-build` checks that bundle's SHA-256,
applies the changes, builds Strawberry, runs its own tests, starts the program on a clean Windows runner and packs the zip.
`okabe-test` repeats only the start test on an earlier package.
All of them start only by hand.
