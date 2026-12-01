# eedesignsymbols

Generate KiCad 10 schematic symbols from template drawings. The tool makes one
symbol for each pin ordering of a part family.

**Status: early.** The tool reads and writes KiCad files through
`eedesigncore` 0.46.3. No package index carries `eedesigncore` yet. Install it from
its source first, then install this package.

## What it does

A diode, a transistor, or an op-amp is drawn once, as a template. What differs
between real parts is which package pin carries which terminal. The tool copies
the template and gives each pin its number for one ordering. The drawing, the
pin positions, the pin names, and the electrical types do not change.

For example, the N-channel MOSFET template gives six symbols, one for each
order of gate, source, and drain:

```
_Q_NMOS_SYMGEN_TEMPLATE  ->  Q_NMOS_GSD_SYMGEN   (pin 1 = G, 2 = S, 3 = D)
_Q_NPN_SYMGEN_TEMPLATE   ->  Q_NPN_BCE_SYMGEN    (pin 1 = B, 2 = C, 3 = E)
```

The op-amp generators read a configuration file. Each row names the pins to keep,
their numbers, and their electrical types, and the tool removes the other pins. The
dual op-amp generator uses the single op-amp drawing twice, as unit A and unit B,
and puts the supply pins in a third unit, PWR.

## Part families

| Command module | Terminals | Templates | Symbols |
|---|---|---|---|
| `mosfet` | G, S, D | N-channel, P-channel | 13 |
| `bjt` | B, C, E | NPN, PNP | 12 |
| `igbt` | G, C, E | N-channel | 6 |
| `jfet` | G, S, D | N-channel, P-channel | 12 |
| `diode` | A, K | six diode drawings | 12 |
| `diode` | A1, A2 | two bidirectional drawings | 4 |
| `led` | A, K and A, K, MP | LED, LED with mounting pad | 7 |
| `opamp.single` | per configuration row | single op-amp | 15 |
| `opamp.dual` | per configuration row | dual op-amp | 8 |

The 13 MOSFET symbols are the six pin orders of each template and one N-channel
form whose drain is on pins 1, 2, 5 and 6. Each diode drawing gives an anode-first
and a cathode-first symbol. The LED symbols are the plain LED, five color LEDs
(amber, blue, green, red, yellow) and the LED with mounting pad. `diode --leds`
writes the five color LEDs.

## The templates

The package ships 22 template drawings in `src/eedesignsymbols/templates/`. Each
file holds one symbol and is named for it, for example
`_Q_NMOS_SYMGEN_TEMPLATE.kicad_sym`. A template carries its terminal names as
its pin numbers, so it is not a usable part. Four templates have no generator
yet: the two GaN drawings, the Kelvin-source MOSFET, and the LED with a thermal
pad.

## Run a generator

```
python -m eedesignsymbols.generators.mosfet --dir <output folder>
```

Each output is one file, `<symbol name>.kicad_sym`, with the KiCad fields only:
`Reference`, `Value`, `Footprint`, `Datasheet`, `Description`, and the keywords of its
template. A rerun leaves a file alone when its content would not change.

- `--dir` names the output folder.
- `--templates` reads the template files from another folder.
- `--dry-run` reports what a run would write and writes nothing.
- `--no-preview` skips the HTML preview of the written symbols.
- `--part CODE` writes only the symbols for one pinout code, for example
  `--part 6P_PINOUT01`. Repeat it to select more than one.

## Tests

```
python -m pytest
```

Some tests read reference symbol files that this copy does not carry. Those
tests skip.

## Check the output

`scripts/check_output.py` builds every symbol and compares each file with
`tests/expected_output.sha256` (`sha256sum` format; the `generator_version` value is left
out of the hash). It takes a few seconds. Run it before a release and after a move of the
`eedesigncore` pin:

1. Change the pin in `pyproject.toml` and install.
2. Run `python scripts/check_output.py` and the tests.
3. All files identical: release. A file changed: find out why. If the change is intended,
   run `python scripts/check_output.py --update` and state the change in `CHANGELOG.md`.

## License

GNU General Public License, version 3 or later. See `LICENSE`.

Ten template drawings are adapted from symbols in the KiCad symbol library and are
licensed under CC BY-SA 4.0. `src/eedesignsymbols/templates/NOTICE` names them and gives
the attribution.

## Support

This code is provided as-is. SeeScan, Inc. makes no commitment to support it,
maintain it, or answer issues and pull requests.
