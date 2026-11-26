# RuneScape Leaderboard

Run `python src/rs_leaderboard/main.py` from the repository root to generate the leaderboard.

Daily changes are measured from the first successful reading for each player and stat on each Copenhagen calendar day. An asterisk marks a baseline established after the first run; hover over a change to see its baseline time. Missing readings are not saved as baselines, and group changes are shown only when every member has a comparable reading.

Locally, the snapshot is stored in `src/rs_leaderboard/daily_snapshot.json`. Set `LEADERBOARD_SNAPSHOT_PATH` to use a different file. GitHub Actions stores the snapshot on the `leaderboard-state` branch and needs permission to push to that branch.
