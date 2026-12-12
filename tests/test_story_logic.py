from pathlib import Path

import pytest

from tools.story_logic import ending_distances, explore, read_story


@pytest.mark.parametrize("path", sorted(Path("src").glob("*/*.twee")), ids=lambda path: path.stem)
def test_every_reachable_state_can_finish_and_every_ending_is_reachable(path):
    story = read_story(path)
    graph = explore(story)
    distances = ending_distances(graph)
    stranded = {name for name, flags in graph.keys() - distances.keys()}
    assert not stranded, sorted(stranded)
    assert {name for name, _ in graph} == story.passages.keys()
    for state, edges in graph.items():
        if distances[state] == 0:
            assert not edges, state
        else:
            assert any(distances[target] < distances[state] for _, target in edges), state


def test_indigo_escape_requires_a_rope_and_an_open_window():
    graph = explore(read_story(Path("src/indigo/indigo.twee")))
    endings = [flags for name, flags in graph if name == "End-Indigo-Escape"]
    assert endings
    for flags in endings:
        assert {"seen_indigo_hair_strong", "seen_indigo_braid", "seen_indigo_window_aged"} <= flags


def test_exorcism_leaves_a_visible_safe_choice():
    graph = explore(read_story(Path("src/alabaster/alabaster.twee")))
    freed = [edges for (name, _), edges in graph.items() if name == "Alabaster-Freed"]
    assert freed
    for edges in freed:
        assert any(choice.label == "Lead her to safety" for choice, _ in edges)


def test_indigo_detours_preserve_the_escape_route():
    graph = explore(read_story(Path("src/indigo/indigo.twee")))
    escape = ending_distances(graph, ending="End-Indigo-Escape")
    spoiled = {state for state in graph if state[0] == "End-Indigo-Spoiled"}
    assert spoiled
    assert graph.keys() - escape.keys() == spoiled


def test_story_logic_rejects_unknown_modifiers(tmp_path):
    path = tmp_path / "story.twee"
    path.write_text(
        ':: StoryTitle\nTest\n:: StoryData\n{"start": "Start"}\n'
        ':: Start\n--\n[unless ready]\n[[Finish|End-Test]]\n'
        ':: End-Test\nDone.\n'
    )
    with pytest.raises(ValueError, match=r"Start: unsupported modifier"):
        read_story(path)


def test_bronze_can_finish_after_meeting_the_beast_without_backtracking():
    graph = explore(read_story(Path("src/bronze/bronze.twee")))
    distances = ending_distances(graph)
    encounters = [distance for (name, _), distance in distances.items() if name == "Bronze-Beast"]
    assert encounters
    assert set(encounters) == {3}
