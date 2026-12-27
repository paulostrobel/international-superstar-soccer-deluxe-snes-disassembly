# ISS Deluxe 2026 mod (v0.6)

Updated squads, gameplay changes and new kits for International Superstar Soccer Deluxe (USA).

- **Squads:** 36 national teams, 720 players (`squads.csv`).
- **Gameplay:** +1 speed for outfield players, a 9-minute half option, and computer teams that play one level above the chosen one (`gameplay.json`).
- **Kits:** home, away and goalkeeper colours for Brazil, Argentina, England, France, Germany and Spain (`kits.json`).
- **DOX opening:** a big "DOX" flashing black and white for five seconds at power-on, before the first logo. Any button skips it. Set `dox_intro` to `false` in `gameplay.json` to leave it out; the code is in `dox/`.
- **DOX crowd flag:** a big black "DOX" flag in the crowd of the scene before every match, in all eight stadiums. Set `crowd_flag` to `false` in `gameplay.json` to leave it out; the code is in `flag/`.
- **DOX ad boards:** every advertising board is black with "DOX" in white: around the pitch in all eight stadiums, in the coin-toss scene and in the penalty shoot-out. Set `ad_boards` to `false` in `gameplay.json` to leave them out; the code is in `boards/`.

![Kits](kits-preview.png)

## Use a patch

| Patch | Apply it to |
|---|---|
| `patches/iss-deluxe-2026-v0.5.ips` | Clean USA ROM, 2 MB, no header, MD5 `345ddedcd63412b9373dabb67c11fc05` |
| `patches/futebol-brasileiro-96-test.ips` | The "Futebol Brasileiro 96" hack with its 512-byte header (test build) |

The patches are not interchangeable. No ROM is included; use a dump of your own game.

The ready-made patches are v0.5, without the ad boards. The boards are made by repainting the stadium graphics in your ROM, so a v0.6 patch would contain game graphics; build it yourself instead.

## Build it yourself

The ad boards need Python with `numpy` and `Pillow`. Edit the data files, then run:

    python3 mod/issd_mod.py <clean USA ROM>            # writes mod/issd_mod.ips
    python3 mod/issd_mod.py <clean USA ROM> -o out.sfc # also writes a patched ROM

Building from the clean ROM also gives a correct header checksum. The ready-made v0.5 patch leaves the checksum wrong, which emulators may warn about.

## Club version: Série A and Série B 2026 (v0.9)

`build_clubs.py` puts all 40 clubs of the 2026 Campeonato Brasileiro Série A and Série B into the "Futebol Brasileiro 96" hack, together with the half length, difficulty and DOX changes above. The two spare menu slots become "best of Série A" and "best of Série B".

    python3 mod/build_clubs.py <Futebol Brasileiro 96 ROM> -o out.sfc

- `clubs.csv`: 800 players with ratings. Squads and market values come from [linha-de-fundo-brasileirao](https://github.com/pentecdw/linha-de-fundo-brasileirao) (Transfermarkt squads of 8 December 2026), updated in v0.8 with the transfers that Brazilian news sites had reported as done or agreed by 26 December 2026. Since v0.9 the ratings combine market value with the 2026 season: games, average score, goals, shots, assists, tackles and fouls won in Série A from [caRtola](https://github.com/henriquepgomide/caRtola), first-half SofaScore figures (dribbles, passes, duels) from [scrapping-brasileirao-sofascore](https://github.com/wiUl/scrapping-brasileirao-sofascore), and heights from [football-datasets](https://github.com/salimt/football-datasets). For Série B only goals, assists and clean sheets of the leading players were available, so most of its ratings follow market value. Speed is partly an estimate from age and position. The game leaves shirt numbers above 20 blank, so every squad is numbered 1 to 20 and most numbers are not the real ones.
- `club_formations.json`: starting formation of each club.
- `clubs_look.py`: menu name, badge and kit colours of each club, and the colour groups that decide when the visiting side wears its away kit.
- `clubs.py` and `clubart.py`: write all of this into the ROM.

Tested in Snes9x: every club at home and away (names, badges and kits), all menu pages and game modes, and complete matches with extra time and shoot-outs. The texts of the "Escenario" mode still name older players.

No ready-made patch is included, because it would contain game graphics.

## Player looks and club crowds

Players have their own skin tone and hairstyle (`looks.py`). `clubs.csv` holds both: `skin` is 1 light, 2 medium, 3 dark or 0 not known (drawn as medium), and `hair` is one of the game's special styles (1 to 13) or 0. They were chosen by eye from public photos, which are not part of this project; 76 of the 800 players had no reliable photo. The game allows two complexions per club and three special hairstyles per side, so each club gets the two tones that suit its squad best. Set `player_looks` to `false` in `gameplay.json` to leave this out.

The supporters before the match wear and wave the home club's colours (`fans.py`). Set `club_crowds` to `false` to leave this out.

### Team picture in the opening (v0.12)

After the DOX screen, Marta stands with Formiga, Cristiane, Kerolin and Lorena in the stadium of the game's own opening for about four seconds. Any button skips it. Set `team_picture` to `false` in `gameplay.json` to leave it out.

- `opening/players.py`, `figures.py` and `make_team.py`: draw the players and turn them into SNES tiles. The drawings are original; Kerolin's number 21 is a placeholder. The stadium is taken from your ROM when you build.
- `opening/team_screen.asm` and `build.sh`: the code that shows the picture (needs asar only to rebuild it). `team.py` puts everything into the ROM.
- The 2 MB game has no room left, so this makes the ROM 4 MB. The original half of the game still runs as before.

### A photo of your own in the opening (v0.15)

    python3 mod/build_clubs.py <Futebol Brasileiro 96 ROM> -o out.sfc --photo photo.jpg

The photo shakes on a black screen for about four seconds, between the DOX screen and the team picture. Any button skips it. Without `--photo` the build is the same as before.

- `opening/photo.py`: crops the photo to 168 x 216 pixels, reduces it to at most 255 colours and puts it into the ROM.
- `opening/photo_screen.asm` and `build_photo.sh`: the code that shows it (needs asar only to rebuild it). The movement is smooth and the brightness steady, so nothing flashes.
- Photos do not belong in this repository, and neither does a ROM or patch built with one.

### Women's teams (v0.11)

The same build adds the 18 clubs of the 2026 Campeonato Brasileiro Feminino Série A1 on three more menu pages, after the men's clubs. Set `womens_teams` to `false` in `gameplay.json` to leave them out.

- `women.csv` and `women_formations.json`: 360 players with ratings, and the formations. `women/mkwomen.py` makes them from two public sources: squads of 18 October 2026 from [match-simulator](https://github.com/Jefferson227/match-simulator), and minutes and goals of the 2026 season from [brasileirao-feminino](https://github.com/1921riuler/brasileirao-feminino). Ratings are relative to the women's league. Shirt numbers, hair and skin are placeholders, some positions are estimates, and the transfers of December 2026 are not included.
- `women_look.py`: menu order, plus badges and kits for Ferroviária and Mixto. The other clubs use the badge and kits of their men's team.
- `women.py`: moves the game's team tables to free space and extends them from 43 to 61 entries. `women/women.asm` holds the added code; `women/build.sh` rebuilds `women.json` from it with asar.

Women's teams can be picked in every mode. The team photo is the same drawing as for the men's teams.

- **Cup:** pick a women's team and the cup becomes an 18-team league of 17 rounds (each half of the season), instead of 36 teams and 35 rounds. The special match for the winner of both halves is against São Paulo, or against Corinthians if you play as São Paulo.
- **Championship:** six groups of three, then the game's own knock-out of 16 (the top two of each group and the four best third places).
- The men's championship and cup keep their 36 clubs and their format. The team menu passes over page 7 there, because those clubs do not take part.
- Results between computer teams use the clubs' ratings in `women.csv`.

Older faults are fixed as well: the badges of the last ten men's slots (and of América-MG's women) were wrong in the group tables, a password from a knock-out stage lost the women's teams, and close-ups of women's teams had wrong skin and hair colours.

Tested in Snes9x: all 18 teams in a match (names, numbers and kits), the men's clubs again, the edit screens, both short competitions, matches played to the shoot-out, a whole half season of the cup, the way through both halves to the special match, championships from the group stage to the final, and passwords of the league, the tournament, the championship and the cup.

## Testing status

The mod's changes were tested in Snes9x on the Futebol Brasileiro 96 hack: the DOX opening, the crowd flag (all eight stadiums, and every mix of snow, clear and rain with day, dusk and night), the ad boards (long matches in all eight stadiums, the coin toss and the shoot-out), start-up, menus, names, kits, shirt numbers and a full match with 9-minute halves. The clean-ROM patch has **not** been run on a clean USA ROM yet.

`issd.py` in the repo root is a cross-platform extract/build/patch tool for the disassembly itself. Run it without arguments for usage.
