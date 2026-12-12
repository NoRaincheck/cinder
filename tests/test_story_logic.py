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
