import asyncio
from datetime import datetime
from zoneinfo import ZoneInfo

if __package__:
    from .data import fetch_players, get_player_names
    from .leaderboard import generate_html
else:
    from data import fetch_players, get_player_names
    from leaderboard import generate_html


def main() -> None:
    now = datetime.now(ZoneInfo("Europe/Copenhagen"))
    players = get_player_names()
    results = asyncio.run(fetch_players(players))

    player_data_list = [player_data for player_data, _ in results]
    error_messages = [error for _, errors in results for error in errors]

    html_page = generate_html(player_data_list, now)
    with open("src/rs_leaderboard/leaderboard.html", "w") as f:
        f.write(html_page)

    with open("src/rs_leaderboard/errors.log", "w") as f:
        f.writelines(error + "\n" for error in error_messages)


if __name__ == "__main__":
    main()