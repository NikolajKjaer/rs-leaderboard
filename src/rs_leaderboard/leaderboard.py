from datetime import datetime
from html import escape
from pathlib import Path
from string import Template

if __package__:
    from .data import Player, SkillStat, html_input
    from .snapshot import PlayerGains, QuestGain, SkillGain
else:
    from data import Player, SkillStat, html_input
    from snapshot import PlayerGains, QuestGain, SkillGain


def aggregate_groups(player_data_list: list[html_input], skill_names: list[str]) -> list[html_input]:
    groups = list(dict.fromkeys(data.player.group for data in player_data_list))
    group_data = []
    for group in groups:
        members = [data for data in player_data_list if data.player.group == group]
        member_skills = [{skill.name: skill for skill in data.skills_stats} for data in members]
        group_skills = []
        for skill_name in skill_names:
            skills = [skills_by_name.get(skill_name) for skills_by_name in member_skills]
            if all(skill is not None and skill.level >= 0 and skill.xp >= 0 for skill in skills):
                group_skills.append(SkillStat(
                    skill_name,
                    sum(skill.level for skill in skills if skill is not None),
                    sum(skill.xp for skill in skills if skill is not None),
                ))
        quest_points = (
            sum(data.quest_points for data in members)
            if all(data.quest_points >= 0 for data in members) else -1
        )
        group_data.append(html_input(Player(group, ""), quest_points, group_skills))
    return group_data


def format_value(value: int, divisor: int) -> str:
    if value % divisor == 0:
        return f"{value // divisor:,}"
    return f"{value / divisor:,.2f}".rstrip("0").rstrip(".")


def aggregate_group_gains(
    players: list[html_input], groups: list[html_input], gains: dict[str, PlayerGains],
) -> dict[str, PlayerGains]:
    group_gains = {}
    for group in groups:
        members = [gains[data.player.name] for data in players if data.player.group == group.player.name]
        quest_gains = [member.quest_points for member in members]
        quest = None
        if all(gain is not None for gain in quest_gains):
            valid_quests = [gain for gain in quest_gains if gain is not None]
            quest = QuestGain(
                sum(gain.value for gain in valid_quests),
                ", ".join(sorted({gain.baseline_at for gain in valid_quests})),
                any(gain.late for gain in valid_quests),
            )
        skills = {}
        for skill in group.skills_stats:
            member_gains = [member.skills.get(skill.name) for member in members]
            if all(gain is not None for gain in member_gains):
                valid_gains = [gain for gain in member_gains if gain is not None]
                skills[skill.name] = SkillGain(
                    sum(gain.level for gain in valid_gains),
                    sum(gain.xp for gain in valid_gains),
                    ", ".join(sorted({gain.baseline_at for gain in valid_gains})),
                    any(gain.late for gain in valid_gains),
                )
        group_gains[group.player.name] = PlayerGains(quest, skills)
    return group_gains


def render_gain(value: int, divisor: int, baseline_at: str, late: bool) -> str:
    sign = "+" if value >= 0 else "-"
    marker = "*" if late else ""
    return (
        f'<span class="gain" title="Baseline: {escape(baseline_at, quote=True)}">'
        f'{sign}{format_value(abs(value), divisor)}{marker}</span>'
    )


def render_skill_cell(
    skill: SkillStat | None, divisor: int, highest_xp: float | None, gain: SkillGain | None,
) -> str:
    if skill is None or skill.xp < 0 or skill.level < 0:
        return '<td class="missing">&mdash;</td>'
    winner = ' class="winner"' if skill.xp / divisor == highest_xp else ""
    level_gain = render_gain(gain.level, divisor, gain.baseline_at, gain.late) if gain else ""
    xp_gain = render_gain(gain.xp, divisor, gain.baseline_at, gain.late) if gain else ""
    return (
        f'<td{winner}><span class="level">{format_value(skill.level, divisor)}{level_gain}</span>'
        f'<span class="xp">{format_value(skill.xp, divisor)} XP{xp_gain}</span></td>'
    )


def render_skill_row(
    skill_name: str,
    skills: list[SkillStat | None],
    divisors: list[int] | None = None,
    gains: list[SkillGain | None] | None = None,
) -> str:
    is_group_table = divisors is not None
    divisors = divisors if divisors is not None else [1] * len(skills)
    highest_xp = [
        max(
            (skill.xp / divisors[index] for index, skill in enumerate(skills)
             if index % (2 if is_group_table else 1) == column_type
             and skill is not None and skill.xp >= 0 and skill.level >= 0),
            default=None,
        )
        for column_type in range(2 if is_group_table else 1)
    ]
    column_count = 2 if is_group_table else 1
    cells = [
        render_skill_cell(
            skill, divisor, highest_xp[index % column_count],
            gains[index] if gains is not None else None,
        )
        for index, (skill, divisor) in enumerate(zip(skills, divisors))
    ]
    return f'<tr><th scope="row">{escape(skill_name)}</th>{"".join(cells)}</tr>'


def render_quest_cells(
    columns: list[html_input], divisors: list[int], is_group_table: bool,
    gains: dict[str, PlayerGains] | None,
) -> str:
    column_count = 2 if is_group_table else 1
    highest_quest_points = [
        max(
            (data.quest_points / divisors[index] for index, data in enumerate(columns)
             if index % column_count == column_type and data.quest_points >= 0),
            default=None,
        )
        for column_type in range(column_count)
    ]
    cells = []
    for index, (data, divisor) in enumerate(zip(columns, divisors)):
        if data.quest_points < 0:
            cells.append('<td class="missing">&mdash;</td>')
            continue
        winner = " winner" if data.quest_points / divisor == highest_quest_points[index % column_count] else ""
        gain = gains[data.player.name].quest_points if gains is not None else None
        quest_gain = render_gain(gain.value, divisor, gain.baseline_at, gain.late) if gain else ""
        cells.append(f'<td class="quest-value{winner}">{format_value(data.quest_points, divisor)}{quest_gain}</td>')
    return "".join(cells)


def render_table(
    data_list: list[html_input], skill_names: list[str], group_sizes: list[int] | None = None,
    gains: dict[str, PlayerGains] | None = None,
) -> str:
    if group_sizes is not None:
        columns = [data for data in data_list for _ in range(2)]
        divisors = [divisor for size in group_sizes for divisor in (1, size)]
    else:
        columns = data_list
        divisors = [1] * len(data_list)
    skills_by_player = [
        {skill.name: skill for skill in data.skills_stats}
        for data in columns
    ]
    headers = "".join(
        f'<th scope="col"><span class="player-name">{escape(data.player.name)}</span>'
        f'<span class="player-group">{escape(data.player.group) if group_sizes is None else ("Total" if index % 2 == 0 else "Mean")}</span></th>'
        for index, data in enumerate(columns)
    )
    quest_cells = render_quest_cells(columns, divisors, group_sizes is not None, gains)
    rows = "".join(
        render_skill_row(
            skill_name, [player_skills.get(skill_name) for player_skills in skills_by_player],
            divisors if group_sizes is not None else None,
            [gains[data.player.name].skills.get(skill_name) for data in columns]
            if gains is not None else None,
        )
        for skill_name in skill_names
    )
    return (
        '<div class="table-wrap"><table>'
        f'<thead><tr><th scope="col">Skill</th>{headers}</tr></thead>'
        f'<tbody><tr><th scope="row">Quest Points</th>{quest_cells}</tr>{rows}</tbody>'
        '</table></div>'
    )


def generate_html(
    player_data_list: list[html_input], now: datetime, gains: dict[str, PlayerGains] | None = None,
):
    skill_names = list(dict.fromkeys(
        skill.name for player_data in player_data_list for skill in player_data.skills_stats
    ))
    group_data = aggregate_groups(player_data_list, skill_names)
    group_sizes = [
        sum(data.player.group == group.player.name for data in player_data_list)
        for group in group_data
    ]

    template = Template(Path(__file__).with_name("leaderboard_template.html").read_text(encoding="utf-8"))
    return template.substitute(
        updated=escape(now.strftime("%d %b %Y, %H:%M")),
        players_table=render_table(player_data_list, skill_names, gains=gains),
        groups_table=render_table(
            group_data, skill_names, group_sizes,
            aggregate_group_gains(player_data_list, group_data, gains) if gains is not None else None,
        ),
    )