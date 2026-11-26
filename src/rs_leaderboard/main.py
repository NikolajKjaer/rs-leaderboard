import asyncio
import os
from datetime import datetime
from pathlib import Path
from zoneinfo import ZoneInfo

if __package__:
    from .data import fetch_players, get_player_names
    from .leaderboard import generate_html
    from .snapshot import calculate_gains, load_snapshot, save_snapshot
else:
    from data import fetch_players, get_player_names
    from leaderboard import generate_html
    from snapshot import calculate_gains, load_snapshot, save_snapshot


def main() -> None:
    now = datetime.now(ZoneInfo("Europe/Copenhagen"))
    players = get_player_names()
    results = asyncio.run(fetch_players(players))

    player_data_list = [player_data for player_data, _ in results]
    error_messages = [error for _, errors in results for error in errors]

    snapshot_path = Path(os.environ.get(
        "LEADERBOARD_SNAPSHOT_PATH", "src/rs_leaderboard/daily_snapshot.json",
    ))
    snapshot = load_snapshot(snapshot_path, now)
    gains = calculate_gains(player_data_list, snapshot, now)
    html_page = generate_html(player_data_list, now, gains)
    save_snapshot(snapshot_path, snapshot)
    with open("src/rs_leaderboard/leaderboard.html", "w") as f:
        f.write(html_page)

    with open("src/rs_leaderboard/errors.log", "w") as f:
        f.writelines(error + "\n" for error in error_messages)


if __name__ == "__main__":
    main()