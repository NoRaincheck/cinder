"""Explore the boolean assignments and guarded choices used by Cinder's Twee files."""
from __future__ import annotations

import json
import re
from collections import defaultdict, deque
from dataclasses import dataclass
from pathlib import Path


@dataclass(frozen=True)
class Choice:
    label: str
    target: str
    guard: str | None


@dataclass
class Passage:
    assignments: dict[str, bool]
    choices: list[Choice]


@dataclass
class Story:
    start: str
    passages: dict[str, Passage]


def read_story(path: Path) -> Story:
    sections = re.split(r"^:: (.+?)\s*$", path.read_text(), flags=re.M)
    bodies = dict(zip(sections[1::2], sections[2::2], strict=True))
    start = json.loads(bodies.pop("StoryData"))["start"]
    bodies.pop("StoryTitle")
    passages = {}
    for name, body in bodies.items():
        parts = re.split(r"^--[ \t]*$", body.strip(), maxsplit=1, flags=re.M)
        header, content = parts if len(parts) == 2 else ("", parts[0])
        assignments = {}
        for line in header.splitlines():
            variable, value = re.fullmatch(r"(\w+): (true|false)", line).groups()
            assignments[variable] = value == "true"

        guard = None
        choices = []
        for line in content.splitlines():
            if line == "[continue]":
                guard = None
            elif line.startswith("[") and not line.startswith("[["):
                match = re.fullmatch(r"\[if (\w+)\]", line)
                if not match:
                    raise ValueError(f"{path} / {name}: unsupported modifier {line!r}")
                guard = match.group(1)
            for link in re.findall(r"\[\[([^\]]+)\]\]", line):
                label, _, target = link.partition("|")
                choices.append(Choice(label.strip(), target or label, guard))
        passages[name] = Passage(assignments, choices)
    return Story(start, passages)


def explore(story: Story):
    """Return all reachable states and their outgoing labelled transitions."""
    def enter(name, flags):
        updated = set(flags)
        for flag, value in story.passages[name].assignments.items():
            if value:
                updated.add(flag)
            else:
                updated.discard(flag)
        return name, frozenset(updated)

    pending = deque([enter(story.start, ())])
    graph = {}
    while pending:
        state = pending.popleft()
        if state in graph:
            continue
        name, flags = state
        edges = []
        for choice in story.passages[name].choices:
            if choice.guard is None or choice.guard in flags:
                target = enter(choice.target, flags)
                edges.append((choice, target))
                if target not in graph:
                    pending.append(target)
        graph[state] = edges
    return graph


def ending_distances(graph, ending=None):
    """Compute shortest distance to an ending for every state that can finish."""
    predecessors = defaultdict(list)
    distances = {}
    for state, edges in graph.items():
        if state[0] == ending or (ending is None and state[0].startswith("End-")):
            distances[state] = 0
        for _, successor in edges:
            predecessors[successor].append(state)
    pending = deque(distances)
    while pending:
        successor = pending.popleft()
        for state in predecessors[successor]:
            if state not in distances:
                distances[state] = distances[successor] + 1
                pending.append(state)
    return distances


if __name__ == "__main__":
    for path in sorted(Path("src").glob("*/*.twee")):
        story = read_story(path)
        graph = explore(story)
        distances = ending_distances(graph)
        print(f"{path.stem}: {len(graph)} states, {len(graph) - len(distances)} unable to finish")
