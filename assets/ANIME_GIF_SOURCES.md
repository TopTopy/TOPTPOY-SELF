# MeowAce anime GIF assets

GIFs are fetched lazily from Tenor the first time their section is opened and kept in `data/anime_gifs/`. Telethon's file cache in the existing Telegram session is used to reuse the uploaded media reference, rather than uploading the same file on every panel opening.

| Key | Panel section | Source | Approx. source size |
|---|---|---|---:|
| welcome | Main menu | https://tenor.com/view/anime-girl-hello-gif-22450368 | 519 KB |
| clock | Name Clock | https://tenor.com/view/anime-clock-background-gif-24182054 | 323 KB |
| automation | Auto features / management | https://tenor.com/view/anime-keyboard-typing-gif-11820532 | 374 KB |
| meow | Meow / AutoCatch | https://tenor.com/view/anime-cat-girl-meow-gif-11967670 | 502 KB |
| fish | AutoFish | https://tenor.com/view/tsuritama-anime-fishing-ball-gif-27424018 | 1,097 KB |
| fridge | AutoFridge | https://tenor.com/view/shokugeki-no-soma-tadokoro-megumi-gif-6189766 | 1,647 KB |

The listed sizes are Tenor's page metadata and can vary if Tenor changes the served file. Downloads are lazy: opening one section downloads only that section's GIF. GIFs are not bundled in the ZIP to avoid forcing every user to download all media at installation.

After the first download/upload, repeated panel openings reuse the local file and Telethon's cached Telegram media reference; sending/receiving the media still uses some Telegram traffic, but the client does not repeatedly download the GIF from Tenor or upload it again. The first-time download and upload are not zero-traffic.

Sources are third-party Tenor uploads. Respect their terms and the rights of their respective uploaders.
