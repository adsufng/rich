from io import StringIO

import pytest

from rich.console import Console
from rich.markdown import Markdown


def render_lines(source: str, *, hyperlinks: bool = True, width: int = 80) -> list[str]:
    output = StringIO()
    console = Console(file=output, width=width, color_system=None, legacy_windows=False)
    console.print(Markdown(source, hyperlinks=hyperlinks))
    return [line.rstrip() for line in output.getvalue().splitlines()]


@pytest.mark.parametrize("hyperlinks", [True, False])
@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("![image](image.png)", ["🌆 image"]),
        ("before ![image](image.png) after", ["before 🌆 image  after"]),
        (
            "first ![one](one.png) middle ![two](two.png) last",
            ["first 🌆 one  middle 🌆 two  last"],
        ),
        ("![one](one.png)![two](two.png)", ["🌆 one 🌆 two"]),
        (
            "first\n\nbefore ![image](image.png) after\n\nlast",
            ["first", "", "before 🌆 image  after", "", "last"],
        ),
        (
            "before\n\n![image](image.png)\n\nafter",
            ["before", "", "🌆 image", "", "after"],
        ),
        ("before ![](dir/image.png) after", ["before 🌆 image.png  after"]),
        ("- before ![image](image.png) after", ["", " • before 🌆 image  after"]),
        ("1. before ![image](image.png) after", ["", " 1 before 🌆 image  after"]),
        ("> before ![image](image.png) after", ["", "▌ before 🌆 image  after"]),
        ("### before ![image](image.png) after", ["before 🌆 image  after"]),
        (
            "before ![image](image.png)  \nafter",
            ["before 🌆 image", "after"],
        ),
    ],
)
def test_image_placeholders_keep_source_position(source, expected, hyperlinks):
    """Image placeholders are inline content, including inside block elements (#4276)."""
    assert render_lines(source, hyperlinks=hyperlinks) == expected


@pytest.mark.parametrize("hyperlinks", [True, False])
def test_image_placeholders_in_table(hyperlinks):
    lines = render_lines(
        "| before ![header](header.png) after |\n"
        "| --- |\n"
        "| before ![image](image.png) after |",
        hyperlinks=hyperlinks,
    )
    assert len(lines) == 6
    assert lines[:2] == ["", ""]
    assert lines[2].strip() == "before 🌆 header  after"
    assert lines[4].strip() == "before 🌆 image  after"


def test_inline_image_wraps_with_surrounding_text():
    assert render_lines("alpha ![image](image.png) omega", width=16) == [
        "alpha 🌆 image",
        "omega",
    ]


@pytest.mark.parametrize(
    ("source", "title", "destination"),
    [
        ("before ![image](image.png) after", "image", "image.png"),
        ("before ![](dir/image.png) after", "image.png", "dir/image.png"),
        (
            "before [![image](image.png)](https://example.com) after",
            "image",
            "https://example.com",
        ),
    ],
)
def test_inline_image_hyperlink(source, title, destination):
    console = Console(width=80, legacy_windows=False)
    segments = list(console.render(Markdown(source)))
    assert "".join(segment.text for segment in segments).rstrip() == (
        f"before 🌆 {title}  after"
    )
    image_segment = next(segment for segment in segments if segment.text == title)
    assert image_segment.style is not None
    assert image_segment.style.link == destination
    after_segment = next(segment for segment in segments if "after" in segment.text)
    assert after_segment.style is None or after_segment.style.link is None


@pytest.mark.parametrize(
    ("source", "expected"),
    [
        ("before ![image](image.png) after", "before 🌆 image  after"),
        (
            "before [![image](image.png)](https://example.com) after",
            "before 🌆 image  (https://example.com) after",
        ),
    ],
)
def test_inline_image_without_hyperlinks(source, expected):
    assert render_lines(source, hyperlinks=False) == [expected]
    segments = list(Console(width=80).render(Markdown(source, hyperlinks=False)))
    assert all(
        segment.style is None or segment.style.link is None for segment in segments
    )


def test_inline_image_keeps_surrounding_style():
    console = Console(width=80)
    segments = list(
        console.render(Markdown("**before ![image](image.png) after** plain"))
    )
    assert "".join(segment.text for segment in segments).rstrip() == (
        "before 🌆 image  after plain"
    )
    for word in ("before", "image", "after"):
        segment = next(segment for segment in segments if word in segment.text)
        assert segment.style is not None
        assert segment.style.bold
    plain_segment = next(segment for segment in segments if "plain" in segment.text)
    assert plain_segment.style is None or not plain_segment.style.bold
