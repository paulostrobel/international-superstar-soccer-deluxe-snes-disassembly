#!/usr/bin/env python3
"""
fetch_brasileirao_players.py

Fetches the player roster for each team in the 2026 Brasileirão Série A
using the football-data.org free API.

Usage:
    python fetch_brasileirao_players.py [--api-key KEY] [--season 2026] [--dry-run]

Requirements:
    pip install requests

API key:
    Register for free at https://www.football-data.org/client/register
    Then either:
      - Set env var: export FOOTBALL_DATA_API_KEY=your_key
      - Or pass:     --api-key your_key
"""

import argparse
import json
import os
import sys
import time
import unicodedata

try:
    import requests
except ImportError:
    print("ERROR: 'requests' library not found. Install it with: pip install requests")
    sys.exit(1)


API_BASE = "https://api.football-data.org/v4"
COMPETITION_CODE = "BSA"  # Brasileirão Série A
POSITION_ORDER = {"Goalkeeper": 0, "Defence": 1, "Midfield": 2, "Offence": 3}


def normalize_name(name: str) -> str:
    """Remove accents and normalize unicode characters to ASCII."""
    return "".join(
        c for c in unicodedata.normalize("NFD", name)
        if unicodedata.category(c) != "Mn"
    )


def to_rom_name(full_name: str) -> str:
    """
    Convert a full player name to the 8-char ROM format used by the SNES game.
    Uses the last name, normalized to ASCII, uppercased, truncated/padded to 8 chars.
    """
    normalized = normalize_name(full_name)
    parts = normalized.split()
    # Prefer last name; if single word use it as-is
    last_name = parts[-1] if parts else normalized
    truncated = last_name[:8].upper()
    return truncated.ljust(8)


def fetch_teams(session: requests.Session, season: int) -> list[dict]:
    """Fetch all teams in the Brasileirão for the given season."""
    url = f"{API_BASE}/competitions/{COMPETITION_CODE}/teams"
    params = {"season": season}
    resp = session.get(url, params=params, timeout=15)

    if resp.status_code == 403:
        print("ERROR: Invalid or missing API key. Check your FOOTBALL_DATA_API_KEY.")
        sys.exit(1)
    if resp.status_code == 404:
        print(f"ERROR: Competition '{COMPETITION_CODE}' not found for season {season}.")
        print("The 2026 season data may not be available yet — try season 2025.")
        sys.exit(1)
    if not resp.ok:
        print(f"ERROR: API returned HTTP {resp.status_code}: {resp.text[:200]}")
        sys.exit(1)

    data = resp.json()
    teams = data.get("teams", [])
    print(f"Found {len(teams)} teams for {COMPETITION_CODE} season {season}.")
    return teams


def build_player_record(player: dict) -> dict:
    """Extract relevant fields from a player entry."""
    return {
        "name": player.get("name", ""),
        "position": player.get("position", "Unknown"),
        "nationality": player.get("nationality", ""),
        "dateOfBirth": player.get("dateOfBirth", ""),
        "shirtNumber": player.get("shirtNumber"),
    }


def sort_players(players: list[dict]) -> list[dict]:
    """Sort players by position: GK → DEF → MID → FWD."""
    return sorted(players, key=lambda p: POSITION_ORDER.get(p["position"], 99))


def format_rom_block(team_name: str, players: list[dict]) -> str:
    """Format up to 20 players in 8-char ROM name format for a team."""
    lines = [f"=== {team_name.upper()} ==="]
    for player in players[:20]:
        lines.append(to_rom_name(player["name"]))
    # Pad to 20 entries if fewer players are available
    while len(lines) - 1 < 20:
        lines.append("        ")  # 8 spaces = empty slot
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(
        description="Fetch 2026 Brasileirão Série A player lists."
    )
    parser.add_argument("--api-key", help="football-data.org API key")
    parser.add_argument("--season", type=int, default=2026, help="Season year (default: 2026)")
    parser.add_argument("--output-dir", default=".", help="Directory for output files")
    parser.add_argument(
        "--dry-run", action="store_true",
        help="Fetch and print data without writing files"
    )
    args = parser.parse_args()

    api_key = args.api_key or os.environ.get("FOOTBALL_DATA_API_KEY", "")
    if not api_key:
        print("ERROR: No API key provided.")
        print("  Set env var: export FOOTBALL_DATA_API_KEY=your_key")
        print("  Or pass:     --api-key your_key")
        print("  Register at: https://www.football-data.org/client/register")
        sys.exit(1)

    session = requests.Session()
    session.headers.update({"X-Auth-Token": api_key})

    print(f"Fetching {COMPETITION_CODE} season {args.season} teams...")
    teams = fetch_teams(session, args.season)

    all_data: dict[str, dict] = {}
    rom_blocks: list[str] = []

    for i, team in enumerate(teams):
        team_name = team.get("name", f"Team_{i}")
        team_id = team.get("id")
        squad = team.get("squad", [])

        # If the teams endpoint didn't include squad, fetch it individually
        if not squad:
            print(f"  [{i+1}/{len(teams)}] Fetching squad for {team_name}...")
            time.sleep(7)  # respect 10 req/min free tier limit
            squad_url = f"{API_BASE}/teams/{team_id}"
            resp = session.get(squad_url, timeout=15)
            if resp.ok:
                squad = resp.json().get("squad", [])
            else:
                print(f"    WARNING: Could not fetch squad for {team_name} (HTTP {resp.status_code})")
        else:
            print(f"  [{i+1}/{len(teams)}] {team_name}: {len(squad)} players in squad")

        players = sort_players([build_player_record(p) for p in squad])

        all_data[team_name] = {
            "id": team_id,
            "shortName": team.get("shortName", ""),
            "tla": team.get("tla", ""),
            "crest": team.get("crest", ""),
            "venue": team.get("venue", ""),
            "players": players,
        }

        rom_blocks.append(format_rom_block(team_name, players))

    # --- Output ---
    json_path = os.path.join(args.output_dir, "brasileirao_2026_players.json")
    txt_path = os.path.join(args.output_dir, "brasileirao_2026_rom_names.txt")

    json_output = json.dumps(all_data, indent=2, ensure_ascii=False)
    txt_output = "\n\n".join(rom_blocks)

    if args.dry_run:
        print("\n--- DRY RUN: JSON output (first 500 chars) ---")
        print(json_output[:500])
        print("\n--- DRY RUN: ROM names output (first 500 chars) ---")
        print(txt_output[:500])
        print("\nDry run complete. No files written.")
    else:
        os.makedirs(args.output_dir, exist_ok=True)
        with open(json_path, "w", encoding="utf-8") as f:
            f.write(json_output)
        print(f"\nWrote full player data to: {json_path}")

        with open(txt_path, "w", encoding="utf-8") as f:
            f.write(txt_output)
        print(f"Wrote ROM-formatted names to: {txt_path}")

    print(f"\nDone. {len(all_data)} teams processed.")


if __name__ == "__main__":
    main()
