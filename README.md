# MIDI Metadata Analyzer

Analyzes MIDI files and generates AI-ready prompts for creating music metadata (name, description, tags).

## Requirements

- **Node.js** (for Electron app)
- **Python 3.x**
- **music21** library

## Installation

1. Install Python dependencies:
   ```bash
   pip install music21
   ```

2. Install Node dependencies:
   ```bash
   npm install
   ```

## Usage

### GUI Application

Double-click `start.bat` (Windows) or run:
```bash
npm start
```

1. Click "Select MIDI File"
2. Choose your MIDI file
3. Wait for analysis
4. Copy the generated AI prompt
5. Paste into your AI to generate metadata

### Command Line

```bash
python analyzer.py path/to/your-file.mid
```

## Files

- `analyzer.py` - Core MIDI analysis engine
- `main.js` - Electron main process
- `index.html` - GUI interface
- `package.json` - Dependencies
- `start.bat` - Windows launcher

## Output

The app generates a complete AI prompt containing:
- Instructions for metadata generation
- MIDI analysis data (key, tempo, instruments, harmony, melody, etc.)
- Ready to paste into Claude, ChatGPT, or other AI

## License

MIT
