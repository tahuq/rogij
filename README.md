# rogij

A tiny Python checker: interp watch for INI and config files, readable in one sitting.

Interp watch checks for INI and config files (python, single file, no dependencies)


## Documentation

- [Usage guide](./USAGE.md): commands, flags and exit codes
- [Design notes](./DESIGN.md): scope and the decisions behind the output format
- [FAQ](./FAQ.md): common questions about interp watch
- [Changelog](./CHANGELOG.md): what changed in each release
- [Examples](./EXAMPLES.md): sample inputs and the reports they produce
- [Releases](https://github.com/tahuq/rogij/releases) and [wiki](https://github.com/tahuq/rogij/wiki)

## The problem

Line continuation with leading whitespace is a Python configparser feature. That alone justifies a check. Add the fact that section names may or may not be case-sensitive.

## Quick start

```sh
python3 src/main.py sample.ini
```

From code:

```python
from main import run

code = run(["--json", "sample.ini"])
raise SystemExit(code)
```

Returns 0 if nothing was found, 1 if any check failed, 2 if the input could not be read.

## Checks

- Inline comments after a value are part of the value for some parsers.
- Repeated keys either override, append or raise, depending on the library.
- Keys outside any section are accepted by some parsers and rejected by others.

## Setup

```sh
pip install git+https://github.com/tahuq/rogij
```

Zero dependencies; requires Python 3.10 or newer.

## Command-line options

| Option | Effect |
|---|---|
| `--stop` | halt after the first failing check |
| `--json` | emit a JSON array of findings |
| `--no-output` | only the exit status matters |
| `--first N` | check only the first N settings |

## Not supported

No automatic repair of broken settings; they are listed instead.

## Reporting issues

Pull requests should add a test that fails before the fix.

## Reference

Line continuation with leading whitespace is a Python configparser feature. Section names may or may not be case-sensitive. Inline comments after a value are part of the value for some parsers. Repeated keys either override, append or raise, depending on the library. Keys outside any section are accepted by some parsers and rejected by others. There is no INI standard; every parser picks its own comment and escape rules.

## Example run

```
[FIXABLE] rogij setting=1 line continuation with leading whitespace is a Python config
[FIXABLE] rogij setting=2 section names may or may not be case-sensitive
[OK] rogij setting=3 inline comments after a value are part of the value for some
[OK] rogij setting=4 repeated keys either override, append or raise, depending on
[FIXABLE] rogij setting=5 keys outside any section are accepted by some parsers and re
[OK] rogij setting=6 there is no INI standard; every parser picks its own comment
[OK] rogij setting=7 line continuation with leading whitespace is a Python config
[OK] rogij setting=8 section names may or may not be case-sensitive
```

## How it is tested

Tests run every check against small inputs and compare the result with a golden file. Regressions get a new golden file.

## Principles

Unclear input is flagged rather than interpreted. Everything is a command-line option. Results on stdout, errors on stderr.

## Releases

- 0.1.0 published as a GitHub release.
