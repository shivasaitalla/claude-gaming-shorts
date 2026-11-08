# Hashtags (researched 2026-11-08; refresh monthly)
**Rules:**
- Instagram: max 5 per post, and they help search, not reach.
- YouTube: shows 3 above the title, and ignores all of them if there are more than 60.
- Use 3–5 **specific** tags: game + character/boss + format + platform. Generic #gaming/#shorts/#viral are everywhere and average.

**Data-ranked: YouTube** (median views ÷ subs among confirmed viral Shorts, n ≥ 8):
#horrorgames 272× · #gamingfacts 206× · #indiegames 145× · #riotgames 119× · #leonskennedy 117× · #residentevil 115× · #adawong 110× · #residentevilrequiem 108× · #tobyfox 104× · #grandtheftauto 101× · #residentevil4 81× · #modernwarfare4 79× · #indiegame 77× · #pcgaming 77×

**Data-ranked: Instagram** (median likes ÷ followers, n ≥ 4):
#rdr2 34.6× · #gta5 22.7× · #gtaonline 20.8× · #ghostoftsushima 14.2× · #freefire 11.4× · #robloxfyp 11.2× · #arthurmorgan 10.2× · #gamingedit 8.9× · #robloxedits 8.9× · #robloxgames 7.0× · #lossantos 6.5× · #ghostofyotei 6.3× · #gamer 6.3× · #gamingreels 6.2×

**Densest tags for recent viral Shorts** (YouTube hashtag pages, Nov 2026):
- #gta6: 34 of the top 36 have over 1M views, median 7.4M.
- 5/5 signal: #callofduty, #roblox, #minecraft.
- 4/5 signal: #warzone, #fortnite, #pokemon, #residentevil, #deltarune, #poppyplaytime, #leagueoflegends, #nintendo, #ps5, #playstation.
- Weak on YouTube: #photomode, #virtualphotography (Instagram stills), esports event tags.

**Games driving attention, May–Nov 2026:**
- **GTA VI:** launches Nov 19, 2026 (pre-orders Jun 25, final trailer Oct 15).
- CoD MW4 (Oct 23)
- Marvel's Wolverine (Sep 15)
- Phantom Blade Zero (Oct 29)
- Forza Horizon 6 (May 19)
- Subnautica 2 early access
- Meccha Chameleon
- 007 First Light
- Poppy Playtime Ch.5
- Deltarune Ch.5
- RE Requiem
- Zelda OoT (Switch 2, Nov 5)

**Refresh:** the discovery tools are in `GamingChannel/tools/`:
1. `yt_discover.py` uses the API key in `config/yt_api_key`, about 7K quota units, and caches responses.
2. `ig_discover.py` must be **run by the user** with `!` (it uses their Firefox Instagram session); hashtag "top" tab via `gdl_tag_tab.py`.
3. Then run `select_top.py` and `aggregate_top100.py`.

They write `hashtags_yt.csv` / `hashtags_ig.csv`.
