"""Tests of the marker shapes exported as ``carto.inres.MarkerPath``.

The shapes used to be plain methods returning a ``matplotlib.path.Path``. They are
now marker classes, so the assertions cover both sides: the path is still there,
and the object is a marker matplotlib can draw with its own name attached.
"""

import re

import inspect

import numpy as np
import pytest
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.markers import MarkerStyle
from matplotlib.path import Path

import gma
from gma.carto import inres
from gma._algos.carto.utils import PlotMarkerStyle, to_marker_obj

MEMBERS = ("Flower", "Gear", "Heart", "Infinity", "Pin", "Spiral", "Star")


def member_classes():
    return [getattr(inres.MarkerPath, name) for name in MEMBERS]


def render(marker, sizes=100.0):
    """Draw one marker on an Agg canvas and return the canvas."""
    figure = Figure(figsize=(1.2, 1.2), dpi=60)
    canvas = FigureCanvasAgg(figure)
    axes = figure.add_subplot()
    axes.scatter([0.0], [0.0], marker=marker, s=sizes)
    canvas.draw()
    return canvas


@pytest.mark.parametrize("name", MEMBERS)
def test_shape_is_a_valid_path(name):
    marker = getattr(inres.MarkerPath, name)()
    vertices = np.asarray(marker.vertices)
    codes = np.asarray(marker.codes)

    assert vertices.ndim == 2 and vertices.shape[1] == 2
    assert np.isfinite(vertices).all()
    assert len(codes) == len(vertices)
    assert codes[0] == Path.MOVETO
    assert isinstance(marker.get_path(), Path)


@pytest.mark.parametrize("name", MEMBERS)
def test_shape_fills_the_unit_extent(name):
    marker = getattr(inres.MarkerPath, name)()

    assert np.abs(marker.vertices).max() == pytest.approx(1.0)


@pytest.mark.parametrize("name", MEMBERS)
def test_size_scales_the_vertices(name):
    cls = getattr(inres.MarkerPath, name)
    unit = cls().vertices
    double = cls(size=2).vertices

    assert np.abs(double).max() == pytest.approx(2.0)
    assert np.allclose(double, unit * 2)


@pytest.mark.parametrize("name", MEMBERS)
def test_rotate_turns_the_shape(name):
    cls = getattr(inres.MarkerPath, name)
    upright = np.asarray(cls().vertices)
    turned = np.asarray(cls(rotate=-90).vertices)

    # -90 degrees takes (x, y) to (y, -x)
    expected = np.column_stack([upright[:, 1], -upright[:, 0]])
    assert np.allclose(turned, expected, atol=1e-9)


@pytest.mark.parametrize("name", MEMBERS)
def test_marker_carries_its_name(name):
    marker = getattr(inres.MarkerPath, name)()

    assert str(marker) == name
    assert repr(marker) == name
    assert isinstance(marker, MarkerStyle)
    assert isinstance(marker, PlotMarkerStyle)


@pytest.mark.parametrize("name", MEMBERS)
def test_marker_draws_on_a_canvas(name):
    canvas = render(getattr(inres.MarkerPath, name)())

    assert canvas.get_width_height()[0] > 0
    assert len(canvas.figure.axes[0].collections) == 1


def test_markers_of_the_same_parameters_are_equal():
    same = {inres.MarkerPath.Star(), inres.MarkerPath.Star()}
    other = {inres.MarkerPath.Star(points=6)}
    sizes = {inres.MarkerPath.Star(size=2)}

    assert len(same) == 1
    assert len(same | other) == 2
    assert len(same | sizes) == 2
    assert inres.MarkerPath.Star() != inres.MarkerPath.Heart()


def test_marker_as_python_object_is_a_path():
    # The old spelling stays valid: the result still exposes vertices and codes.
    assert inres.MarkerPath.Heart(size=2).vertices.shape == (100, 2)


def test_pointmarkers_accepts_a_marker_instance():
    from gma._algos.carto.styles import GeometryStyles

    style = GeometryStyles(
        pointmarkers=[inres.MarkerPath.Heart(), inres.MarkerPath.Star()],
        pointsizes=[40, 60],
    )
    collections = style.build_points()

    assert list(style.info["pointmarkers"].astype(str)) == ["Heart", "Star"]
    assert len(collections) == 2
    for collection in collections.values():
        assert isinstance(collection.get_paths()[0], Path)


def test_pointmarkers_merges_identical_markers():
    from gma._algos.carto.styles import GeometryStyles

    style = GeometryStyles(
        pointmarkers=[inres.MarkerPath.Pin(), inres.MarkerPath.Pin()],
        pointsizes=[40, 40],
    )

    assert style.info["pointmarkers"].nunique() == 1


def test_to_marker_obj_keeps_a_marker_instance():
    marker = inres.MarkerPath.Gear()

    assert to_marker_obj(marker) is marker


def test_to_marker_obj_resolves_a_registered_name():
    marker = to_marker_obj("MarkerHeart")

    assert isinstance(marker, to_marker_obj(inres.MarkerPath.Heart()).__class__)
    assert str(marker) == "Heart"


def test_to_marker_obj_falls_through_to_matplotlib():
    assert str(to_marker_obj("o")) == "o"
    assert str(to_marker_obj(PlotMarkerStyle("o"))) == "o"


def test_marker_registry_lists_the_built_in_shapes():
    expected = {cls.__name__ for cls in member_classes()}

    assert expected <= set(inres.MARKERS)
    for cls in member_classes():
        assert inres.MARKERS[cls.__name__] is cls


def test_register_marker_takes_a_new_shape():
    class MarkerTriangle(gma._algos.carto.resources.MarkerPathBase):
        """A triangle, the smallest shape a registration test can use."""

        def _build_(self):
            vertices = np.array([[0.0, 1.0], [-1.0, -1.0], [1.0, -1.0],
                                 [0.0, 1.0]])
            codes = [Path.MOVETO, Path.LINETO, Path.LINETO, Path.LINETO]
            return Path(vertices, codes)

    assert inres.register_marker(MarkerTriangle) == ("MarkerTriangle",)
    assert inres.MARKERS["MarkerTriangle"] is MarkerTriangle
    assert str(to_marker_obj("MarkerTriangle")) == "Triangle"

    inres.MARKERS.pop("MarkerTriangle")


def test_register_marker_refuses_a_taken_name():
    class MarkerHeart(gma._algos.carto.resources.MarkerPathBase):
        """A shape that steals the name of a built-in member."""

        def _build_(self):
            return Path(np.zeros((2, 2)), [Path.MOVETO, Path.LINETO])

    with pytest.raises(gma._algos.core.error.ParameterError):
        inres.register_marker(MarkerHeart)

    assert inres.register_marker(MarkerHeart, overwrite=True) == ("MarkerHeart",)
    inres.MARKERS["MarkerHeart"] = inres.MarkerPath.Heart


def test_register_marker_refuses_a_class_without_a_path():
    class MarkerFlat:
        """A class that is not a marker at all."""

    with pytest.raises(gma._algos.core.error.ParameterError):
        inres.register_marker(MarkerFlat)

    with pytest.raises(gma._algos.core.error.ParameterError):
        inres.register_marker(np.zeros((3, 2)))


def test_bad_parameters_are_refused():
    with pytest.raises(gma._algos.core.error.ParameterError):
        inres.MarkerPath.Flower(petals=2)
    with pytest.raises(gma._algos.core.error.ParameterError):
        inres.MarkerPath.Spiral(turns=0)
    with pytest.raises(gma._algos.core.error.ParameterError):
        inres.MarkerPath.Pin(head=1.2)
    with pytest.raises(gma._algos.core.error.ParameterError):
        inres.MarkerPath.Star(points=2)


def split_sections(doc):
    """Split a docstring into (title, dash, body) triples."""
    lines = inspect.cleandoc(doc).splitlines()
    starts = [index for index, line in enumerate(lines[:-1])
              if line.strip() and lines[index + 1].strip()
              and set(lines[index + 1].strip()) == {"-"}]

    sections = []
    for position, start in enumerate(starts):
        end = starts[position + 1] if position + 1 < len(starts) else len(lines)
        sections.append((lines[start].strip(), lines[start + 1].strip(),
                         lines[start + 2:end]))

    return sections


@pytest.mark.parametrize("name", MEMBERS)
def test_member_docstring_follows_the_house_style(name):
    cls = getattr(inres.MarkerPath, name)
    summary = inspect.cleandoc(cls.__doc__).splitlines()

    assert len(summary) == 1
    assert summary[0].endswith(".")

    doc = cls.__init__.__doc__
    sections = {title: (dash, body) for title, dash, body in split_sections(doc)}

    assert "Optional" in sections
    dash, body = sections["Optional"]
    assert len(dash) == len("Optional")

    entries = [line for line in body if line and not line.startswith(" ")]
    declared = set()
    for entry in entries:
        if entry.startswith("**"):
            assert entry == "**kwargs"
            continue
        match = re.match(r"^(\w+) = [\w.'\[\], ]+\. Default .+\.$", entry)
        assert match is not None, entry
        declared.add(match.group(1))

    signature = set(cls.__init__.__code__.co_varnames)
    expected = signature - {"self", "kwargs"}
    assert declared == expected


def test_catalog_docstring_lists_members_on_their_own_heading():
    doc = inspect.cleandoc(inres.MarkerPath.__doc__)

    assert "Members\n--------" in doc
    assert "Members --------" not in doc
    for name in MEMBERS:
        assert f"{name}: " in doc
