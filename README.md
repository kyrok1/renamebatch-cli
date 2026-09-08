# renamebatch-cli

Preview numbered batch renames before touching the filesystem, then apply them with a SQLite audit trail.

## Quick start

Given a directory of photos:

```sh
python renamebatch.py photos/ --prefix trip- --start 1
```

The preview lists each planned move:

```text
photos/beach.jpg -> photos/trip-001.jpg
photos/harbor.jpg -> photos/trip-002.jpg
2 rename(s) planned; pass --apply to execute.
```

Apply the same plan and record it:

```sh
python renamebatch.py photos/ --prefix trip- --start 1 --apply --db .renamebatch.sqlite3
```

## How it works

`build_plan` sorts visible files by name and assigns consecutive numbers. The number width is at least three digits and expands when the final number needs more room. Extensions are preserved. Hidden files are skipped unless `--include-hidden` is present.

The planner rejects a target that already exists outside the set of files being renamed. Execution uses temporary names, so swaps and cycles do not overwrite source files.

## Options

| Flag | Effect |
| --- | --- |
| `--prefix` | Text placed before the number. Required. |
| `--start` | First number in the sequence. Defaults to 1. |
| `--apply` | Perform the renames. Without it the command is a dry run. |
| `--json` | Print the plan as JSON instead of text. |
| `--db` | SQLite journal path for applied batches. |
| `--include-hidden` | Include dotfiles in the plan. |

## Journal format

The journal stores one row per applied batch and one row per operation. It is intentionally small: directory, prefix, start number, timestamp, applied flag, source, and target. Dry-run previews are not written.

```sh
python -c 'from store import list_batches; print(list_batches(".renamebatch.sqlite3"))'
```

## Project layout

```text
renamebatch.py      CLI, planner, and execution
store.py            SQLite journal helpers
tests/              unittest coverage for planning and persistence
pyproject.toml      project metadata
```

## Development and tests

```sh
python -m unittest discover -s tests -v
python -m py_compile renamebatch.py store.py
```

The test suite uses temporary directories and temporary SQLite files. It covers numbering width, extension handling, hidden files, target collisions, two-phase execution, and journal queries.

## Limitations

Renames stay inside one directory and do not recurse. The planner compares names only, not file contents. There is no rollback command; the journal is an audit record, not a transaction log.
