# VELA at The Archive: channel banners

Three options, each in two sizes:

| Option | YouTube (2560×1440) | TikTok (1080×1920) |
|---|---|---|
| A · The Stacks | `VELA_Archive_stacks_YouTube_2560x1440.png` | `VELA_Archive_stacks_TikTok_1080x1920.png` |
| B · The Reading Room | `VELA_Archive_reading_YouTube_2560x1440.png` | `VELA_Archive_reading_TikTok_1080x1920.png` |
| C · The Index Vault | `VELA_Archive_vault_YouTube_2560x1440.png` | `VELA_Archive_vault_TikTok_1080x1920.png` |

- YouTube: VELA's face and the title sit inside the 1546×423 area that every device shows. TVs show the full image.
- TikTok: the title and VELA stay clear of the TikTok buttons and caption area.

## Rebuild
`source/archive_banners.py` renders the 3D background, using VELA's rig (`characters/vela/vela_v2.blend` and its scripts, on the VELA character branch). `source/compose_banners.py` adds the title, using the Cinzel, Montserrat and Garamond fonts from the ARCHIVE episodes.

```bash
python archive_banners.py vela_v2.blend plates <stacks|reading|vault> <yt|tt> 1.0 24
python compose_banners.py plates out
```
