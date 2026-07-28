'''Preview and apply numbered batch renames with an optional SQLite journal.'''

from __future__ import annotations

import argparse
import json
import sys
import uuid
from dataclasses import dataclass
from pathlib import Path
from typing import Iterable

from store import record_batch


@dataclass(frozen=True)
class Rename:
    '''A single source-to-target move.'''

    source: Path
    target: Path


def build_plan(
    directory: str | Path,
    prefix: str,
    start: int = 1,
    include_hidden: bool = False,
) -> list[Rename]:
    '''Return a deterministic rename plan for files directly inside directory.'''
    root = Path(directory)
    if start < 1:
        raise ValueError('start must be at least 1')
    if not root.is_dir():
        raise ValueError(f'directory does not exist: {root}')
    if any(sep in prefix for sep in ('/', chr(92))):
        raise ValueError('prefix must not contain path separators')

    files = sorted(
        (
            path
            for path in root.iterdir()
            if path.is_file() and (include_hidden or not path.name.startswith('.'))
        ),
        key=lambda path: path.name,
    )
    if not files:
        return []

    width = max(3, len(str(start + len(files) - 1)))
    plan: list[Rename] = []
    for offset, source in enumerate(files):
        number = start + offset
        target = source.with_name(f'{prefix}{number:0{width}d}{source.suffix}')
        plan.append(Rename(source=source, target=target))

    sources = {item.source for item in plan}
    for item in plan:
        if item.target.exists() and item.target not in sources:
            raise ValueError(f'target already exists: {item.target}')
    return plan


def render_plan(plan: Iterable[Rename], as_json: bool = False) -> str:
    '''Render a plan as human-readable lines or JSON.'''
    items = list(plan)
    if as_json:
        payload = [
            {'source': str(item.source), 'target': str(item.target)} for item in items
        ]
        return json.dumps(payload, indent=2)
    if not items:
        return 'No files matched.'
    lines = [f'{item.source} -> {item.target}' for item in items]
    lines.append(f'{len(items)} rename(s) planned; pass --apply to execute.')
    return chr(10).join(lines)


def apply_plan(plan: Iterable[Rename]) -> int:
    '''Apply a plan through temporary names so swaps and cycles are safe.'''
    items = [item for item in plan if item.source != item.target]
    staged: list[tuple[Path, Path]] = []
    for item in items:
        temp = item.source.with_name(
            f'.{item.source.name}.renamebatch-{uuid.uuid4().hex}'
        )
        item.source.rename(temp)
        staged.append((temp, item.target))
    for temp, target in staged:
        temp.rename(target)
    return len(items)


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        prog='renamebatch',
        description='Preview and apply numbered batch renames.',
    )
    parser.add_argument('directory', help='directory containing files to rename')
    parser.add_argument('--prefix', required=True, help='text placed before the number')
    parser.add_argument('--start', type=int, default=1, help='first number to use')
    parser.add_argument('--apply', action='store_true', help='perform the renames')
    parser.add_argument('--json', action='store_true', help='print the plan as JSON')
    parser.add_argument('--db', type=Path, help='SQLite journal path for applied batches')
    parser.add_argument(
        '--include-hidden',
        action='store_true',
        help='include dotfiles in the plan',
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    try:
        plan = build_plan(args.directory, args.prefix, args.start, args.include_hidden)
    except (OSError, ValueError) as exc:
        print(f'renamebatch: {exc}', file=sys.stderr)
        return 1

    print(render_plan(plan, as_json=args.json))
    if not args.apply or not plan:
        return 0

    applied = apply_plan(plan)
    if args.db is not None:
        record_batch(args.db, args.directory, args.prefix, args.start, plan, True)
    if not args.json:
        print(f'Applied {applied} rename(s).')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
