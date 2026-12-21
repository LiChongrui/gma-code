# -*- coding: utf-8 -*-
'''Scan the public surface for interface hygiene issues.

Reports four groups, all of which back `api-hygiene.md`:

- runtime aliases: two public names of one module bound to the same object
- source aliases: module-level ``A = B`` assignments
- deprecations: lines that mention a deprecation
- known typos: files that still spell the names listed in ``KNOWN_TYPOS``

Usage::

    python _dev/gdal-reference/api_hygiene.py                # summary only
    python _dev/gdal-reference/api_hygiene.py --json out.json
'''

import ast
import importlib
import inspect
import io
import json
import os
import pkgutil
import re
import sys

import gma

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SRC = os.path.join(REPO, 'gma 3.0.x', 'gma')

SKIP_DIRS = ('__pycache__', '_lib', '_gdal')
SKIP_PARTS = ('_algos', '_lib', '_ffi', '_gdal')

KNOWN_TYPOS = ('targe_bounds', 'frame_in_targe', 'world_in_targe',
               'voronoj_diagram')

# Misspelled but kept on purpose: the table holds parameter dicts while `Ellipsoid` is an
# instance class, and the one-letter difference of `Ellipsoids` would invite confusion.
ACCEPTED = ('Ellips',)


def source_files():
    '''Yield (relative name, absolute path) of every package source, sorted.'''
    for dirpath, dirnames, filenames in os.walk(SRC):
        dirnames[:] = [d for d in dirnames if d not in SKIP_DIRS]
        for name in sorted(filenames):
            if not name.endswith('.py'):
                continue
            path = os.path.join(dirpath, name)
            yield os.path.relpath(path, SRC).replace(os.sep, '/'), path


def public_modules():
    '''Names of importable public modules, at most three levels deep.'''
    names = []
    for info in pkgutil.walk_packages(gma.__path__, 'gma.'):
        parts = info.name.split('.')
        if any(p in SKIP_PARTS or p.startswith('_') for p in parts[1:]):
            continue
        if len(parts) > 3:
            continue
        names.append(info.name)
    return names


def runtime_aliases():
    '''Public names of one module that resolve to the same class or function.'''
    found = []
    for name in public_modules():
        try:
            module = importlib.import_module(name)
        except Exception as err:
            found.append({'module': name, 'error': repr(err)[:120]})
            continue

        groups = {}
        for attr in dir(module):
            if attr.startswith('_'):
                continue
            try:
                obj = getattr(module, attr)
            except Exception:
                continue
            if not (inspect.isclass(obj) or inspect.isroutine(obj)):
                continue
            groups.setdefault(id(obj), []).append(attr)

        for names in groups.values():
            if len(names) > 1:
                found.append({'module': name, 'names': sorted(names)})
    return found


def source_aliases():
    '''Module-level assignments whose value is a bare name or an attribute.'''
    found = []
    for rel, path in source_files():
        try:
            tree = ast.parse(io.open(path, encoding='utf-8').read())
        except SyntaxError:
            continue
        for node in tree.body:
            if not isinstance(node, ast.Assign) or len(node.targets) != 1:
                continue
            target = node.targets[0]
            if not isinstance(target, ast.Name):
                continue
            value = node.value
            if isinstance(value, ast.Name):
                origin = value.id
            elif isinstance(value, ast.Attribute):
                origin = value.attr
            else:
                continue
            if target.id.startswith('_') or origin.startswith('_'):
                continue
            if target.id == origin:
                continue
            found.append({'file': rel, 'alias': target.id, 'target': origin})
    return found


def deprecations():
    '''Lines that mention a deprecation, with the file and the line number.'''
    found = []
    for rel, path in source_files():
        text = io.open(path, encoding='utf-8').read()
        if 'deprecat' not in text.lower():
            continue
        for number, line in enumerate(text.splitlines(), 1):
            if 'deprecat' in line.lower():
                found.append({'file': rel, 'line': number, 'text': line.strip()[:120]})
    return found


def known_typos(names):
    '''Files that still contain one of the given names as a whole word.'''
    found = {}
    for name in names:
        found[name] = []
    for rel, path in source_files():
        text = io.open(path, encoding='utf-8').read()
        for name in names:
            if re.search(r'\b%s\b' % re.escape(name), text):
                found[name].append(rel)
    return {k: sorted(set(v)) for k, v in found.items()}


def main(argv):
    report = {
        'runtime_aliases': runtime_aliases(),
        'source_aliases': source_aliases(),
        'deprecations': deprecations(),
        'known_typos': known_typos(KNOWN_TYPOS),
        'accepted_typos': known_typos(ACCEPTED),
    }

    alias_groups = [x for x in report['runtime_aliases'] if 'names' in x]
    print('runtime alias groups : %d' % len(alias_groups))
    print('source alias assigns : %d' % len(report['source_aliases']))
    print('deprecation lines    : %d' % len(report['deprecations']))
    for name, files in report['known_typos'].items():
        print('  %-18s %d files' % (name, len(files)))
    for name, files in report['accepted_typos'].items():
        print('  accepted %-9s %d files' % (name, len(files)))

    if '--json' in argv:
        out = argv[argv.index('--json') + 1]
        with io.open(out, 'w', encoding='utf-8') as fh:
            json.dump(report, fh, ensure_ascii=False, indent=1)
        print('written ->', out)

    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
