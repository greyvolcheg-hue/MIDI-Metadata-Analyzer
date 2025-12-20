#!/usr/bin/env python3
"""
MIDI Metadata Analyzer
Analyzes MIDI files and generates AI-ready prompts for creating music metadata.
"""

import sys
import json
import random
from music21 import converter, analysis, chord, stream, note, tempo, meter, key
from collections import Counter


def analyze_midi(file_path):
    """Analyze a MIDI file and extract comprehensive metadata."""
    try:
        # Load the MIDI file
        midi = converter.parse(file_path)

        # Extract basic information
        analysis_data = {
            'file_path': file_path,
            'duration': round(midi.duration.quarterLength, 2),
            'tempo': extract_tempo(midi),
            'time_signature': extract_time_signature(midi),
            'key': extract_key(midi),
            'instruments': extract_instruments(midi),
            'note_density': calculate_note_density(midi),
            'harmony': analyze_harmony(midi),
            'melody': analyze_melody(midi),
            'rhythm': analyze_rhythm(midi),
            'notes_by_measure': get_notes_by_measure(midi)
        }

        return analysis_data

    except Exception as e:
        return {'error': str(e)}


def extract_tempo(midi):
    """Extract ALL unique tempo markings."""
    tempos = midi.flatten().getElementsByClass(tempo.MetronomeMark)
    if tempos:
        unique_tempos = []
        seen = set()
        for t in tempos:
            tempo_value = round(t.number, 2)
            if tempo_value not in seen:
                unique_tempos.append(tempo_value)
                seen.add(tempo_value)
        return unique_tempos if unique_tempos else None
    return None


def extract_time_signature(midi):
    """Extract ALL unique time signatures."""
    time_sigs = midi.flatten().getElementsByClass(meter.TimeSignature)
    if time_sigs:
        unique_sigs = []
        seen = set()
        for ts in time_sigs:
            sig_str = f"{ts.numerator}/{ts.denominator}"
            if sig_str not in seen:
                unique_sigs.append(sig_str)
                seen.add(sig_str)
        return unique_sigs if unique_sigs else ["4/4"]
    return ["4/4"]


def extract_key(midi):
    """Extract key signature."""
    try:
        analyzed_key = midi.analyze('key')
        return str(analyzed_key)
    except:
        return "Unknown"


def extract_instruments(midi):
    """Extract instrument information."""
    instruments = []
    for part in midi.parts:
        if part.partName:
            instruments.append(part.partName)
        elif hasattr(part, 'getInstrument') and part.getInstrument():
            instruments.append(part.getInstrument().instrumentName)

    return instruments if instruments else ["Piano"]




def calculate_note_density(midi):
    """Calculate notes per measure."""
    total_notes = len(midi.flatten().notes)
    duration = midi.duration.quarterLength
    if duration > 0:
        return round(total_notes / (duration / 4), 2)
    return 0


def analyze_harmony(midi):
    """Analyze harmonic content with detailed chord progressions."""
    chords_found = []
    chord_progression = []

    # Try to analyze using chordify (creates chords from all parts)
    try:
        chordified = midi.chordify()

        # Get measures
        measures = chordified.getElementsByClass('Measure')

        for measure_num, measure in enumerate(measures, 1):
            measure_chords = []

            for element in measure.flatten():
                if isinstance(element, chord.Chord):
                    # Get chord name
                    try:
                        chord_name = element.pitchedCommonName
                        # Also try to get Roman numeral analysis if key is known
                        chord_symbol = element.commonName if hasattr(element, 'commonName') else chord_name

                        measure_chords.append({
                            'name': chord_name,
                            'offset': round(element.offset, 2),
                            'duration': round(element.duration.quarterLength, 2)
                        })
                        chords_found.append(chord_name)
                    except:
                        pass

            if measure_chords:
                chord_progression.append({
                    'measure': measure_num,
                    'chords': measure_chords
                })

    except Exception as e:
        # Fallback: just extract existing chords
        for element in midi.flatten():
            if isinstance(element, chord.Chord):
                chords_found.append(element.pitchedCommonName)

    # Sample chord progressions from different parts of the song
    sampled_progression = []
    total_measures = len(chord_progression)

    if total_measures > 0:
        # Get samples from beginning, middle, end, and random positions
        sample_ranges = []

        # Beginning: first 16 measures
        sample_ranges.append((0, min(16, total_measures)))

        if total_measures > 32:
            # Middle: 16 measures from the middle
            middle_start = (total_measures // 2) - 8
            sample_ranges.append((middle_start, middle_start + 16))

            # End: last 16 measures
            end_start = max(0, total_measures - 16)
            sample_ranges.append((end_start, total_measures))

            # Two random 8-measure sections
            if total_measures > 64:
                available_ranges = []
                for i in range(16, total_measures - 24, 8):
                    # Avoid overlap with beginning, middle, end
                    if i < middle_start - 8 or i > middle_start + 24:
                        if i < end_start - 8:
                            available_ranges.append(i)

                if len(available_ranges) >= 2:
                    random_samples = random.sample(available_ranges, min(2, len(available_ranges)))
                    for start in random_samples:
                        sample_ranges.append((start, start + 8))

        # Collect measures from all sample ranges
        seen_measures = set()
        for start, end in sample_ranges:
            for prog in chord_progression[start:end]:
                measure_num = prog['measure']
                if measure_num not in seen_measures:
                    sampled_progression.append(prog)
                    seen_measures.add(measure_num)

        # Sort by measure number
        sampled_progression.sort(key=lambda x: x['measure'])

    # Get most common chords
    result = {
        'total_chords': len(chords_found),
        'unique_chords': len(set(chords_found)),
        'common_chords': [],
        'chord_progression': sampled_progression,
        'total_measures': total_measures
    }

    if chords_found:
        chord_counter = Counter(chords_found)
        most_common = chord_counter.most_common(10)
        result['common_chords'] = [{'chord': c[0], 'count': c[1]} for c in most_common]

    return result


def analyze_melody(midi):
    """Analyze melodic intervals - what intervals dominate the track."""
    notes_found = []
    intervals = []

    for element in midi.flatten().notes:
        if isinstance(element, note.Note):
            notes_found.append(element.pitch.midi)

    # Calculate intervals (signed, to show direction)
    for i in range(1, len(notes_found)):
        interval = notes_found[i] - notes_found[i-1]
        intervals.append(interval)

    if intervals:
        # Count interval occurrences
        interval_counter = Counter(intervals)

        # Classify intervals
        stepwise = sum(count for interval, count in interval_counter.items() if abs(interval) <= 2)
        small_leaps = sum(count for interval, count in interval_counter.items() if 3 <= abs(interval) <= 4)
        large_leaps = sum(count for interval, count in interval_counter.items() if abs(interval) >= 5)

        total_intervals = len(intervals)

        # Get dominant intervals
        most_common = interval_counter.most_common(10)
        dominant_intervals = [
            {
                'interval': interval,
                'semitones': abs(interval),
                'direction': 'up' if interval > 0 else 'down' if interval < 0 else 'same',
                'count': count,
                'percentage': round((count / total_intervals) * 100, 2)
            }
            for interval, count in most_common
        ]

        return {
            'total_intervals': total_intervals,
            'stepwise_motion': {
                'count': stepwise,
                'percentage': round((stepwise / total_intervals) * 100, 2)
            },
            'small_leaps': {
                'count': small_leaps,
                'percentage': round((small_leaps / total_intervals) * 100, 2)
            },
            'large_leaps': {
                'count': large_leaps,
                'percentage': round((large_leaps / total_intervals) * 100, 2)
            },
            'dominant_intervals': dominant_intervals,
            'avg_interval_size': round(sum(abs(i) for i in intervals) / len(intervals), 2),
            'max_leap': max(abs(i) for i in intervals)
        }

    return {
        'total_intervals': 0,
        'stepwise_motion': {'count': 0, 'percentage': 0},
        'small_leaps': {'count': 0, 'percentage': 0},
        'large_leaps': {'count': 0, 'percentage': 0},
        'dominant_intervals': [],
        'avg_interval_size': 0,
        'max_leap': 0
    }


def analyze_rhythm(midi):
    """Analyze rhythmic patterns."""
    note_durations = []

    for element in midi.flatten().notesAndRests:
        note_durations.append(element.duration.quarterLength)

    if note_durations:
        duration_counter = Counter(note_durations)
        common_durations = duration_counter.most_common(5)

        return {
            'common_durations': [
                {'duration': d[0], 'count': d[1]}
                for d in common_durations
            ]
        }

    return {'common_durations': []}


def get_notes_by_measure(midi):
    """Get notes for each measure, sampled from different parts of the song."""
    all_measures_data = []

    try:
        # First, collect all measures
        for part_num, part in enumerate(midi.parts):
            measures = part.getElementsByClass('Measure')

            for measure_num, measure in enumerate(measures, 1):
                notes_in_measure = []

                for element in measure.flatten().notesAndRests:
                    if isinstance(element, note.Note):
                        notes_in_measure.append({
                            'pitch': element.pitch.nameWithOctave,
                            'midi': element.pitch.midi,
                            'duration': round(element.duration.quarterLength, 2),
                            'offset': round(element.offset, 2)
                        })
                    elif isinstance(element, chord.Chord):
                        notes_in_measure.append({
                            'pitch': '/'.join([p.nameWithOctave for p in element.pitches]),
                            'midi': [p.midi for p in element.pitches],
                            'duration': round(element.duration.quarterLength, 2),
                            'offset': round(element.offset, 2),
                            'is_chord': True
                        })

                if notes_in_measure:
                    all_measures_data.append({
                        'part': part_num + 1,
                        'measure': measure_num,
                        'notes': notes_in_measure
                    })

        # Now sample from different sections
        if all_measures_data:
            # Get total unique measures
            unique_measures = set(m['measure'] for m in all_measures_data)
            total_measures = max(unique_measures) if unique_measures else 0

            sampled_data = []
            sample_ranges = []

            # Beginning: first 16 measures
            sample_ranges.append((1, min(17, total_measures + 1)))

            if total_measures > 32:
                # Middle: 16 measures from the middle
                middle_start = (total_measures // 2) - 7
                sample_ranges.append((middle_start, middle_start + 16))

                # End: last 16 measures
                end_start = max(1, total_measures - 15)
                sample_ranges.append((end_start, total_measures + 1))

                # Two random 8-measure sections
                if total_measures > 64:
                    available_ranges = []
                    for i in range(17, total_measures - 23, 8):
                        # Avoid overlap with beginning, middle, end
                        if i < middle_start - 8 or i > middle_start + 24:
                            if i < end_start - 8:
                                available_ranges.append(i)

                    if len(available_ranges) >= 2:
                        random_samples = random.sample(available_ranges, min(2, len(available_ranges)))
                        for start in random_samples:
                            sample_ranges.append((start, start + 8))

            # Collect measures from sample ranges
            for start, end in sample_ranges:
                for m in all_measures_data:
                    if start <= m['measure'] < end:
                        sampled_data.append(m)

            return sampled_data

    except Exception as e:
        pass

    return all_measures_data


def simplify_chord_name(chord_name):
    """Convert verbose chord names to standard notation."""
    # mapping for common chord types
    replacements = {
        ' major triad': '',
        ' minor triad': 'm',
        ' diminished triad': 'dim',
        ' augmented triad': 'aug',
        ' dominant seventh chord': '7',
        ' major seventh chord': 'maj7',
        ' minor seventh chord': 'm7',
        ' half-diminished seventh chord': 'm7b5',
        ' diminished seventh chord': 'dim7',
        ' minor-major seventh chord': 'mM7',
        ' augmented major seventh chord': 'augM7',
        ' seventh chord': '7',
        ' triad': '',
        '-': '',  # Remove hyphens like in "D-minor"
    }

    simplified = chord_name
    for old, new in replacements.items():
        simplified = simplified.replace(old, new)

    return simplified.strip()


def collapse_consecutive_chords(chords_list):
    """Collapse consecutive identical chords into one entry with combined duration."""
    if not chords_list:
        return []

    collapsed = []
    current_chord = None
    current_duration = 0

    for chord in chords_list:
        chord_name = chord['name']
        duration = chord['duration']

        if current_chord == chord_name:
            # Same chord, add to duration
            current_duration += duration
        else:
            # Different chord, save previous if exists
            if current_chord is not None:
                collapsed.append({
                    'name': current_chord,
                    'duration': round(current_duration, 2)
                })
            # Start new chord
            current_chord = chord_name
            current_duration = duration

    # Don't forget the last chord
    if current_chord is not None:
        collapsed.append({
            'name': current_chord,
            'duration': round(current_duration, 2)
        })

    return collapsed


def generate_ai_prompt(analysis_data):
    """Generate an AI-ready prompt for metadata creation."""

    if 'error' in analysis_data:
        return f"Error analyzing MIDI file: {analysis_data['error']}"

    # Format chord progression
    chord_prog_text = ""
    harmony = analysis_data.get('harmony', {})
    chord_progression = harmony.get('chord_progression', [])
    total_measures = harmony.get('total_measures', 0)

    if chord_progression:
        chord_prog_text = f"\n### Chord Progression (sampled from {total_measures} total measures):\n"
        chord_prog_text += "Showing: Beginning, Middle, End, and Random sections\n\n"

        for prog in chord_progression:
            measure_num = prog['measure']

            # Collapse consecutive identical chords
            collapsed_chords = collapse_consecutive_chords(prog['chords'])

            # Format with simplified names
            chords_list = []
            for c in collapsed_chords:
                simplified_name = simplify_chord_name(c['name'])
                chords_list.append(f"{simplified_name} ({c['duration']})")

            chord_prog_text += f"Measure {measure_num}: {' -> '.join(chords_list)}\n"

    # Format notes by measure (sampled sections)
    notes_text = ""
    notes_by_measure = analysis_data.get('notes_by_measure', [])
    if notes_by_measure:
        # Get unique measures to understand the range
        unique_measures = sorted(set(m['measure'] for m in notes_by_measure))
        notes_text = "\n### Notes by Measure (sampled from beginning, middle, end, and random sections):\n"

        displayed = {}
        for measure_data in notes_by_measure:
            key = (measure_data['part'], measure_data['measure'])
            if key not in displayed:
                displayed[key] = True
                notes_list = []
                for n in measure_data['notes'][:15]:  # Show more notes per measure
                    if n.get('is_chord'):
                        notes_list.append(f"[{n['pitch']}]")
                    else:
                        notes_list.append(n['pitch'])
                notes_text += f"Part {measure_data['part']}, Measure {measure_data['measure']}: {', '.join(notes_list)}\n"

    # Format tempo
    tempo_info = analysis_data.get('tempo')
    if tempo_info and isinstance(tempo_info, list):
        tempo_str = ', '.join([f"{t} BPM" for t in tempo_info])
    elif tempo_info:
        tempo_str = f"{tempo_info} BPM"
    else:
        tempo_str = "Unknown"

    # Format time signature
    time_sig_info = analysis_data.get('time_signature', ['4/4'])
    if isinstance(time_sig_info, list):
        time_sig_str = ', '.join(time_sig_info)
    else:
        time_sig_str = time_sig_info

    # Format melodic intervals
    melody = analysis_data.get('melody', {})
    dominant_intervals = melody.get('dominant_intervals', [])
    intervals_text = ""
    if dominant_intervals:
        intervals_text = "\n### Dominant Melodic Intervals:\n"
        for interval_data in dominant_intervals[:5]:
            intervals_text += f"  - {interval_data['direction'].capitalize()} {interval_data['semitones']} semitones: {interval_data['count']} times ({interval_data['percentage']}%)\n"

    stepwise = melody.get('stepwise_motion', {})
    small_leaps = melody.get('small_leaps', {})
    large_leaps = melody.get('large_leaps', {})

    prompt = """Please generate metadata for a MIDI music file based on the following analysis:

## MIDI Analysis Data

### Basic Information
- Duration: {duration} quarter notes
- Tempo: {tempo}
- Time Signature: {time_signature}
- Key: {key}

### Instruments
{instruments}

### Harmonic Analysis
- Total Chords: {total_chords}
- Unique Chords: {unique_chords}
- Most Common Chords: {common_chords}{chord_progression}

### Melodic Interval Analysis
- Total Intervals: {total_intervals}
- Stepwise Motion (±1-2 semitones): {stepwise_count} ({stepwise_pct}%)
- Small Leaps (3-4 semitones): {small_leaps_count} ({small_leaps_pct}%)
- Large Leaps (5+ semitones): {large_leaps_count} ({large_leaps_pct}%)
- Average Interval Size: {avg_interval_size} semitones
- Maximum Leap: {max_leap} semitones{intervals_detail}{notes_by_measure}

### Rhythmic Analysis
- Note Density: {note_density} notes per measure
- Common Note Durations: {common_durations}

## Task

Based on this analysis, please provide:

1. **Name**: A creative and fitting name for this musical piece (1-5 words)
2. **Description**: A 2-3 sentence description of the music's character, mood, and style
3. **Tags**: Exactly 50 relevant tags covering genre, mood, instruments, style, tempo, key, harmony, rhythm, energy level, use cases, and any other relevant descriptors

Please format your response as:

**Name:** [Your suggested name]

**Description:** [Your description]

**Tags:** [tag1, tag2, tag3, tag4, tag5, ... tag50]
""".format(
        duration=analysis_data.get('duration', 'Unknown'),
        tempo=tempo_str,
        time_signature=time_sig_str,
        key=analysis_data.get('key', 'Unknown'),
        instruments=', '.join(analysis_data.get('instruments', [])),
        total_chords=harmony.get('total_chords', 0),
        unique_chords=harmony.get('unique_chords', 0),
        common_chords=', '.join([c['chord'] for c in harmony.get('common_chords', [])[:10]]),
        chord_progression=chord_prog_text,
        total_intervals=melody.get('total_intervals', 0),
        stepwise_count=stepwise.get('count', 0),
        stepwise_pct=stepwise.get('percentage', 0),
        small_leaps_count=small_leaps.get('count', 0),
        small_leaps_pct=small_leaps.get('percentage', 0),
        large_leaps_count=large_leaps.get('count', 0),
        large_leaps_pct=large_leaps.get('percentage', 0),
        avg_interval_size=melody.get('avg_interval_size', 0),
        max_leap=melody.get('max_leap', 0),
        intervals_detail=intervals_text,
        notes_by_measure=notes_text,
        note_density=analysis_data.get('note_density', 0),
        common_durations=', '.join([f"{d['duration']} ({d['count']}x)" for d in analysis_data.get('rhythm', {}).get('common_durations', [])[:3]])
    )

    return prompt


def main():
    """Main entry point for command line usage."""
    if len(sys.argv) < 2:
        print("Usage: python analyzer.py <path-to-midi-file>")
        sys.exit(1)

    file_path = sys.argv[1]

    print("Analyzing MIDI file...")
    analysis_data = analyze_midi(file_path)

    if 'error' in analysis_data:
        print(f"Error: {analysis_data['error']}")
        sys.exit(1)

    print("\n" + "="*80)
    print("ANALYSIS COMPLETE")
    print("="*80 + "\n")

    prompt = generate_ai_prompt(analysis_data)
    print(prompt)

    # Also save to file
    with open('analysis_output.json', 'w') as f:
        json.dump(analysis_data, f, indent=2)

    print("\n" + "="*80)
    print("Raw analysis data saved to: analysis_output.json")
    print("="*80)


if __name__ == '__main__':
    main()
