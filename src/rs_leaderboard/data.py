import asyncio
import json
from dataclasses import dataclass

import httpx


@dataclass
class Player:
    name: str
    group: str


@dataclass
class SkillStat:
    name: str
    level: int
    xp: int


@dataclass
class html_input:
    player: Player
    quest_points: int
    skills_stats: list[SkillStat]


async def get_stats(player_name: str, client: httpx.AsyncClient) -> tuple[list[SkillStat], list[str]]:
    error_messages = []
    url = f"https://secure.runescape.com/m=hiscore/index_lite.json?player={player_name}"
    try:
        response = await client.get(url)
        response.raise_for_status()
    except httpx.HTTPError as e:
        error_messages.append(f"HTTP error occurred for player {player_name}: {e!s}")
        skills_stats = []
        return skills_stats, error_messages

    response_json = response.json()
    skills_stats = response_json.get("skills", [])
    skills_stats = [
        SkillStat(
            name=skill.get("name"),
            level=skill.get("level"),
            xp=skill.get("xp")
        ) for skill in skills_stats
    ]

    return skills_stats, error_messages


async def get_questpoints(player_name: str, client: httpx.AsyncClient) -> tuple[int, list[str]]:
    error_messages = []
    url = f"https://secure.runescape.com/m=adventurers-log/api/v1/playerQuests/{player_name}"
    try:
        response = await client.get(url)
        response.raise_for_status()
    except httpx.HTTPError as e:
        error_messages.append(f"HTTP error occurred for player {player_name}: {e!s}")
        quest_points = -1
        return quest_points, error_messages

    response_json = response.json()
    quest_points = response_json.get("qp", 0)

    return quest_points, error_messages


async def get_player_data(player: Player, client: httpx.AsyncClient) -> tuple[html_input, list[str]]:
    (skills_stats, skill_errors), (quest_points, quest_errors) = await asyncio.gather(
        get_stats(player.name, client),
        get_questpoints(player.name, client),
    )
    return html_input(player, quest_points, skills_stats), skill_errors + quest_errors


def get_player_names():
    with open("src/rs_leaderboard/players.json", "r") as f:
        data = json.load(f)
    return [Player(**player) for player in data]


async def fetch_players(players: list[Player]) -> list[tuple[html_input, list[str]]]:
    async with httpx.AsyncClient() as client:
        return await asyncio.gather(
            *(get_player_data(player, client) for player in players)
        )