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
- `scorer_view/`: after the replay of a goal, the shot is shown again through the scorer's eyes, with only the goalkeeper, the ball and the goal. The ball goes in where it really crossed the line and the goalkeeper wears the right colours; the flight itself is simplified, and rain and snow are not shown. Any button skips it. Set `scorer_view` to `false` in `gameplay.json` to leave it out. `build.sh` rebuilds `scorer_view.json` with asar after a change to the code. Club version only.

Tested in Snes9x: every club at home and away (names, badges and kits), all menu pages and game modes, and complete matches with extra time and shoot-outs. Skin and hair were not changed, and the texts of the "Escenario" mode still name older players.

No ready-made patch is included, because it would contain game graphics.

## Testing status

The mod's changes were tested in Snes9x on the Futebol Brasileiro 96 hack: the DOX opening, the crowd flag (all eight stadiums, and every mix of snow, clear and rain with day, dusk and night), the ad boards (long matches in all eight stadiums, the coin toss and the shoot-out), start-up, menus, names, kits, shirt numbers and a full match with 9-minute halves. The clean-ROM patch has **not** been run on a clean USA ROM yet.

`issd.py` in the repo root is a cross-platform extract/build/patch tool for the disassembly itself. Run it without arguments for usage.
