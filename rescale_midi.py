import argparse
import os
import mido


def detect_bpm(mid):
    for track in mid.tracks:
        for msg in track:
            if msg.type == "set_tempo":
                return mido.tempo2bpm(msg.tempo)
    return 120.0


def count_notes(mid):
    return sum(1 for track in mid.tracks for msg in track if msg.type == "note_on" and msg.velocity > 0)


parser = argparse.ArgumentParser(
    description="Rescale MIDI note ticks to match a new BPM without changing playback speed.")
parser.add_argument("input_file", help="Path or filename of the input MIDI file")
parser.add_argument("--new", type=float, default=75.0, help="Target BPM (default: 75)")
parser.add_argument("--old", type=float, default=None, help="Optional: override detected original BPM")
args = parser.parse_args()

mid = mido.MidiFile(args.input_file)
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

base, ext = os.path.splitext(args.input_file)
output_file = f"{base}_{int(args.new)}bpm{ext}"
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
