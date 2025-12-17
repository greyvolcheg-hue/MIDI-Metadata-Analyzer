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
            'pitch_range': extract_pitch_range(midi),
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
    """Extract tempo information."""
    tempos = midi.flatten().getElementsByClass(tempo.MetronomeMark)
    if tempos:
        return round(tempos[0].number, 2)
    return None


def extract_time_signature(midi):
    """Extract time signature."""
    time_sigs = midi.flatten().getElementsByClass(meter.TimeSignature)
    if time_sigs:
        ts = time_sigs[0]
        return f"{ts.numerator}/{ts.denominator}"
    return "4/4"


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


def extract_pitch_range(midi):
    """Extract the pitch range of the MIDI file."""
    pitches = []
    for element in midi.flatten().notesAndRests:
        if isinstance(element, note.Note):
            pitches.append(element.pitch.midi)
        elif isinstance(element, chord.Chord):
            pitches.extend([p.midi for p in element.pitches])

    if pitches:
        return {
            'lowest': min(pitches),
            'highest': max(pitches),
            'range': max(pitches) - min(pitches)
        }
    return {'lowest': None, 'highest': None, 'range': None}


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
    """Analyze melodic content."""
    notes_found = []
    intervals = []

    for element in midi.flatten().notes:
        if isinstance(element, note.Note):
            notes_found.append(element.pitch.midi)

    # Calculate intervals
    for i in range(1, len(notes_found)):
        intervals.append(abs(notes_found[i] - notes_found[i-1]))

    if intervals:
        return {
            'total_notes': len(notes_found),
            'unique_notes': len(set(notes_found)),
            'avg_interval': round(sum(intervals) / len(intervals), 2),
            'max_interval': max(intervals)
        }

    return {
        'total_notes': len(notes_found),
        'unique_notes': len(set(notes_found)),
        'avg_interval': 0,
        'max_interval': 0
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
            chords_list = []
            for c in prog['chords']:
                chords_list.append(f"{c['name']} ({c['duration']})")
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

    prompt = """Please generate metadata for a MIDI music file based on the following analysis:

## MIDI Analysis Data

### Basic Information
- Duration: {duration} quarter notes
- Tempo: {tempo} BPM
- Time Signature: {time_signature}
- Key: {key}

### Instruments
{instruments}

### Pitch Information
- Lowest Note: MIDI {pitch_low}
- Highest Note: MIDI {pitch_high}
- Range: {pitch_range} semitones

### Harmonic Analysis
- Total Chords: {total_chords}
- Unique Chords: {unique_chords}
- Most Common Chords: {common_chords}{chord_progression}

### Melodic Analysis
- Total Notes: {total_notes}
- Unique Notes: {unique_notes}
- Average Interval: {avg_interval} semitones
- Maximum Interval: {max_interval} semitones{notes_by_measure}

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
        tempo=analysis_data.get('tempo', 'Unknown'),
        time_signature=analysis_data.get('time_signature', 'Unknown'),
        key=analysis_data.get('key', 'Unknown'),
        instruments=', '.join(analysis_data.get('instruments', [])),
        pitch_low=analysis_data.get('pitch_range', {}).get('lowest', 'Unknown'),
        pitch_high=analysis_data.get('pitch_range', {}).get('highest', 'Unknown'),
        pitch_range=analysis_data.get('pitch_range', {}).get('range', 'Unknown'),
        total_chords=harmony.get('total_chords', 0),
        unique_chords=harmony.get('unique_chords', 0),
        common_chords=', '.join([c['chord'] for c in harmony.get('common_chords', [])[:10]]),
        chord_progression=chord_prog_text,
        total_notes=analysis_data.get('melody', {}).get('total_notes', 0),
        unique_notes=analysis_data.get('melody', {}).get('unique_notes', 0),
        avg_interval=analysis_data.get('melody', {}).get('avg_interval', 0),
        max_interval=analysis_data.get('melody', {}).get('max_interval', 0),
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
