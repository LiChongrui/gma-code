"""Run the executable examples of the documentation site as tests.

Every ``python`` block of the site is executed in a fresh namespace; when the block
is immediately followed by a ``text`` block, its stdout must equal that block. The
examples were written to be runnable and are the widest surface the project has, so
they catch interface drift that unit tests miss.

The site lives in its own repository. The document root comes from ``GMA_DOCS`` and
defaults to a sibling checkout next to this one; without it the whole module skips
instead of failing.
"""

import gma  # noqa: F401  must precede matplotlib so the drawing layer binds first

import contextlib
import io
import os
import re
import sys
import traceback

import matplotlib

matplotlib.use('Agg')

import pytest

_HERE = os.path.dirname(os.path.abspath(__file__))
_SIBLING = os.path.join(os.path.dirname(_HERE), os.pardir, 'gma', 'docs', 'UserGuide')

_BLOCK = re.compile(r'```([A-Za-z0-9]*)\n(.*?)\n```', re.S)


def docs_root():
    """Return the site document root, or None when no checkout is available."""
    root = os.environ.get('GMA_DOCS') or os.path.normpath(_SIBLING)
    return root if os.path.isdir(root) else None


def iter_pages(root):
    """Yield (relative name, absolute path) of every markdown page, sorted."""
    for dirpath, dirnames, filenames in os.walk(root):
        dirnames.sort()
        for name in sorted(filenames):
            if not name.endswith('.md'):
                continue
            path = os.path.join(dirpath, name)
            yield os.path.relpath(path, root).replace(os.sep, '/'), path


def collect_cases():
    """Return one pytest parameter per python block of the site."""
    root = docs_root()
    if root is None:
        return []

    cases = []
    for rel, path in iter_pages(root):
        text = io.open(path, encoding='utf-8').read()
        tokens = _BLOCK.findall(text)
        seq = 0
        for i, (lang, code) in enumerate(tokens):
            if lang != 'python':
                continue
            seq += 1
            expect = None
            if i + 1 < len(tokens) and tokens[i + 1][0] == 'text':
                expect = tokens[i + 1][1]
            where = '%s#%d' % (rel, seq)
            cases.append(pytest.param(code, expect, where, id=where))
    return cases


def close_figures():
    """Close figures opened by the previous example, if any were."""
    pyplot = sys.modules.get('matplotlib.pyplot')
    if pyplot is not None:
        pyplot.close('all')


@pytest.mark.skipif(
    docs_root() is None, reason='documentation checkout not found; set GMA_DOCS'
)
@pytest.mark.parametrize('code, expect, where', collect_cases())
def test_example(code, expect, where, tmp_path, monkeypatch):
    # Examples write rasters and vectors by bare file name; keep them out of the repo.
    monkeypatch.chdir(tmp_path)

    pyplot = sys.modules.get('matplotlib.pyplot')
    if pyplot is not None:
        pyplot.close('all')

    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            exec(compile(code, '<%s>' % where, 'exec'), {'__name__': '__main__'})
    except Exception:
        pytest.fail('%s raised:\n%s' % (where, traceback.format_exc(limit=3)))
    finally:
        close_figures()

    if expect is None:
        return

    got = buf.getvalue().strip()
    assert got == expect.strip(), '%s printed a different result' % where
