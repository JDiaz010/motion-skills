# The Unknown Archive: Index Vault banners

- `UnknownArchive_vault_YouTube_2560x1440.png`: the title and VELA's face sit inside YouTube's 1546×423 area that every device shows.
- `UnknownArchive_vault_TikTok_1080x1920.png`: vertical version for TikTok.

Rebuild: `VAULT_DENSE=1 python source/archive_banners.py vela_v2.blend plates vault <yt|tt> 1.0 24`, then `python source/compose_title_only.py plates out`.
The profile picture and logo are in `../unknown-archives-pfp/`.
