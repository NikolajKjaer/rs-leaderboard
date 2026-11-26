import json
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

if __package__:
    from .data import html_input
else:
    from data import html_input


@dataclass
class QuestBaseline:
    value: int
    recorded_at: str


@dataclass
class SkillBaseline:
    level: int
    xp: int
    recorded_at: str


@dataclass
class PlayerBaseline:
    quest_points: QuestBaseline | None = None
    skills: dict[str, SkillBaseline] = field(default_factory=dict)


@dataclass
class Snapshot:
    date: str
    started_at: str
    players: dict[str, PlayerBaseline] = field(default_factory=dict)


@dataclass
class QuestGain:
    value: int
    baseline_at: str
    late: bool


@dataclass
class SkillGain:
    level: int
    xp: int
    baseline_at: str
    late: bool


@dataclass
class PlayerGains:
    quest_points: QuestGain | None
    skills: dict[str, SkillGain]


def load_snapshot(path: Path, now: datetime) -> Snapshot:
    if path.exists():
        with path.open(encoding="utf-8") as file:
            data = json.load(file)
        if data["date"] == now.date().isoformat():
            players = {
                name: PlayerBaseline(
                    quest_points=QuestBaseline(**values["quest_points"])
                    if values["quest_points"] is not None else None,
                    skills={name: SkillBaseline(**skill) for name, skill in values["skills"].items()},
                )
                for name, values in data["players"].items()
            }
            return Snapshot(data["date"], data["started_at"], players)
    return Snapshot(now.date().isoformat(), now.isoformat(timespec="seconds"))


def calculate_gains(
    players: list[html_input], snapshot: Snapshot, now: datetime,
) -> dict[str, PlayerGains]:
    gains = {}
    recorded_at = now.isoformat(timespec="seconds")
    for data in players:
        baseline = snapshot.players.setdefault(data.player.name, PlayerBaseline())
        quest_gain = None
        if data.quest_points >= 0:
            if baseline.quest_points is None:
                baseline.quest_points = QuestBaseline(data.quest_points, recorded_at)
            quest_gain = QuestGain(
                data.quest_points - baseline.quest_points.value, baseline.quest_points.recorded_at,
                baseline.quest_points.recorded_at != snapshot.started_at,
            )

        skill_gains = {}
        for skill in data.skills_stats:
            if skill.level < 0 or skill.xp < 0:
                continue
            skill_baseline = baseline.skills.setdefault(
                skill.name, SkillBaseline(skill.level, skill.xp, recorded_at),
            )
            skill_gains[skill.name] = SkillGain(
                skill.level - skill_baseline.level,
                skill.xp - skill_baseline.xp,
                skill_baseline.recorded_at,
                skill_baseline.recorded_at != snapshot.started_at,
            )
        gains[data.player.name] = PlayerGains(quest_gain, skill_gains)
    return gains


def save_snapshot(path: Path, snapshot: Snapshot) -> None:
    path.write_text(json.dumps(asdict(snapshot), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")