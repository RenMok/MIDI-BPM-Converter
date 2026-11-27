import argparse
import math
from pathlib import Path
import mido


PROJECT_DIR = Path(__file__).resolve().parent
INPUT_DIR = PROJECT_DIR / "inputs"
OUTPUT_DIR = PROJECT_DIR / "outputs"


def detect_bpm(mid):
    for track in mid.tracks:
        for msg in track:
            if msg.type == "set_tempo":
                return mido.tempo2bpm(msg.tempo)
    return 120.0


def count_notes(mid):
    return sum(1 for track in mid.tracks for msg in track if msg.type == "note_on" and msg.velocity > 0)


parser = argparse.ArgumentParser(
    prog="MIDI BPM Converter",
    description="Rescale MIDI note ticks to match a new BPM without changing playback speed.")
parser.add_argument("input_file", help="Filename of a MIDI file in the inputs folder")
parser.add_argument("--new", type=float, default=75.0, help="Target BPM (default: 75)")
parser.add_argument("--old", type=float, default=None, help="Optional: override detected original BPM")
args = parser.parse_args()

if Path(args.input_file).name != args.input_file:
    parser.error("input_file must be a filename in the inputs folder, not a path")
if not math.isfinite(args.new) or args.new <= 0:
    parser.error("--new must be a finite number greater than 0")
if args.old is not None and (not math.isfinite(args.old) or args.old <= 0):
    parser.error("--old must be a finite number greater than 0")

input_path = INPUT_DIR / args.input_file
mid = mido.MidiFile(input_path)
orig_duration = mid.length
orig_notes = count_notes(mid)
old_bpm = args.old if args.old is not None else detect_bpm(mid)
scale = args.new / old_bpm
has_tempo = False

for track in mid.tracks:
    abs_time = 0
    new_abs_times = []

    for msg in track:
        abs_time += msg.time
        new_abs_times.append(round(abs_time * scale))

    prev_time = 0
    for i, msg in enumerate(track):
        msg.time = new_abs_times[i] - prev_time
        prev_time = new_abs_times[i]

        if msg.type == "set_tempo":
            msg.tempo = mido.bpm2tempo(args.new)
            has_tempo = True

if not has_tempo and len(mid.tracks) > 0:
    mid.tracks[0].insert(0, mido.MetaMessage("set_tempo", tempo=mido.bpm2tempo(args.new), time=0))

input_name = Path(args.input_file)
output_file = OUTPUT_DIR / f"{input_name.stem}_{args.new:g}bpm{input_name.suffix}"
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
mid.save(output_file)

# Reload and verify the saved file
verified = mido.MidiFile(output_file)
new_bpm = detect_bpm(verified)
new_duration = verified.length
new_notes = count_notes(verified)
diff = abs(orig_duration - new_duration)

print(f"\n--- Verification Report ---")
print(f"Saved file: {output_file}")
print(f"BPM:        {old_bpm:.2f} -> {new_bpm:.2f}")
print(f"Notes:      {orig_notes} -> {new_notes} ({'MATCH' if orig_notes == new_notes else 'MISMATCH!'})")
print(f"Duration:   {orig_duration:.2f}s -> {new_duration:.2f}s (diff: {diff:.4f}s)")
print(
    f"Status:     {'SUCCESS - Timing & notes verified!' if diff < 0.05 and orig_notes == new_notes else 'WARNING - Check output!'}\n")
