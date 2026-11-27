# MIDI BPM Converter

MIDI BPM Converter changes a MIDI file's tempo to the BPM you want to work in
while rescaling its event positions to preserve the original playback timing.
It is intended for people using free MIDI editors who receive a file with an
inaccurate tempo marker and want to edit it against the appropriate tempo grid
without changing how fast the song plays.

## Requirements

- Python 3
- [Mido](https://mido.readthedocs.io/)

Install Mido with:

```shell
python -m pip install mido
```

## Usage

```shell
python midi_bpm_converter.py input.mid --new 75
```

Put the MIDI file in the `inputs` folder and pass its filename (not a path).
The script writes the converted file to the `outputs` folder. For example,
`inputs/input.mid` becomes `outputs/input_75bpm.mid`. If `--new` is omitted,
the target tempo defaults to 75 BPM.

If the MIDI file has no tempo marker, the script assumes the original tempo is
120 BPM. If its marker is missing or incorrect, specify the tempo you want the
script to treat as the original:

```shell
python midi_bpm_converter.py input.mid --old 120 --new 75
```

## How it works

The script detects the original tempo from the first tempo marker (or uses
120 BPM if none is present), scales event positions by `new BPM / original
BPM`, and sets tempo markers to the target BPM. This keeps the elapsed timing
of the MIDI approximately the same while placing notes on the new tempo grid.
The output is reloaded and its duration and note-on count are compared with
the input.

## Limitations

- The conversion assumes one constant tempo. Files with multiple tempo
  changes are not preserved as tempo maps; all tempo markers are changed to
  the target BPM.
- MIDI event positions use integer ticks, so rescaling can introduce small
  rounding differences.
- The duration and note-count report is a useful check, but it does not verify
  every event's timing individually.
