# Audio Fingerprinting Suite

A comprehensive audio fingerprinting and recognition system using Dejavu algorithm with HLS stream testing capabilities.

## 🚀 Features

- **Audio Fingerprinting**: Create audio fingerprints from various audio/video formats
- **Recognition Engine**: Identify audio segments with confidence scoring
- **HLS Stream Testing**: Download and test HLS video streams
- **Batch Processing**: Test multiple streams with configurable parameters
- **Comprehensive Reports**: Generate CSV and JSON reports with detailed results
- **Flexible Input**: Support for built-in streams and custom HLS URLs

## 📋 Requirements

- Python 3.11+
- UV package manager
- FFmpeg (for audio/video processing)
- PostgreSQL (for fingerprint database)
- PortAudio (for audio processing)

## 🛠️ Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd audio-fp-uv
   ```

2. **Install system dependencies** (macOS)
   ```bash
   brew install ffmpeg portaudio postgresql
   ```

3. **Install Python dependencies**
   ```bash
   uv sync
   ```

4. **Setup PostgreSQL database**
   ```bash
   # Create database and user (adjust as needed)
   createdb dejavu_db
   createuser -s dejavu_user
   ```

5. **Configure database connection**
   Edit `dejavu.cnf` with your database credentials:
   ```json
   {
       "database_type": "postgres",
       "database": {
           "host": "localhost",
           "user": "dejavu_user",
           "password": "your_password",
           "database": "dejavu_db"
       }
   }
   ```

## 🎵 Core Components

### 1. Fingerprinting (`fingerprint.py`)

Create audio fingerprints from files:

```bash
# Basic fingerprinting
uv run python fingerprint.py audio.mp3

# With custom name
uv run python fingerprint.py video.mp4 --name "My Song"

# Limit duration (first 60 seconds)
uv run python fingerprint.py long_audio.wav --limit 60
```

### 2. Recognition (`recognize.py`)

Identify audio segments:

```bash
# Single file recognition
uv run python recognize.py segment.wav

# Multiple files with JSON output
uv run python recognize.py *.wav --json

# Verbose recognition details
uv run python recognize.py audio_clip.wav --verbose
```

### 3. Testing Suite (`test.py`)

Comprehensive testing with HLS streams:

```bash
# Test built-in stream
uv run python test.py mux_x36xhzz

# Test custom HLS stream
uv run python test.py --stream-urls "https://your-stream.m3u8"

# Test multiple custom streams with names
uv run python test.py --stream-urls "https://stream1.m3u8" "https://stream2.m3u8" \
                      --stream-names "Stream1" "Stream2"

# Advanced testing with custom parameters
uv run python test.py --stream-urls "https://your-stream.m3u8" \
                      --fingerprint-duration 120 \
                      --segment-durations 5 10 15 30 \
                      --num-segments 5
```

## 📊 Testing Parameters

| Parameter | Description | Default | Example |
|-----------|-------------|---------|---------|
| `--fingerprint-duration` | Source video duration (seconds) | 60 | `--fingerprint-duration 300` |
| `--segment-durations` | Test segment lengths (seconds) | `[10, 20, 30]` | `--segment-durations 5 15 30` |
| `--num-segments` | Segments per duration | 3 | `--num-segments 5` |
| `--stream-urls` | Custom HLS stream URLs | None | `--stream-urls "https://..."` |
| `--stream-names` | Names for custom streams | Auto-generated | `--stream-names "MyStream"` |
| `--seed` | Random seed for reproducibility | None | `--seed 42` |

## 📈 Output Reports

The testing suite generates comprehensive reports:

### CSV Report (`test_results_TIMESTAMP.csv`)
- Source video information (path, duration, URL)
- Segment details (start/end times, paths)
- Recognition results (status, confidence, matches)
- Complete Dejavu output (as JSON string)

### JSON Report (`test_results_TIMESTAMP.json`)
- Test metadata and configuration
- Summary statistics (success rates, averages)
- Detailed results with full Dejavu output
- Statistics by stream and segment duration

## 🎯 Usage Examples

### Quick Start
```bash
# Test all built-in streams
uv run python test.py --all-streams

# Test your own HLS stream
uv run python test.py --stream-urls "https://your-content.m3u8"
```

### Production Testing
```bash
# Comprehensive test with multiple streams
uv run python test.py --stream-urls \
    "https://stream1.m3u8" \
    "https://stream2.m3u8" \
    "https://stream3.m3u8" \
    --stream-names "Content1" "Content2" "Content3" \
    --fingerprint-duration 180 \
    --segment-durations 10 15 20 30 \
    --num-segments 10 \
    --seed 42

# Results will be in test_results/ directory
```

### Batch Fingerprinting
```bash
# Fingerprint multiple files
for file in *.mp3; do
    uv run python fingerprint.py "$file" --name "${file%.mp3}"
done
```

## 📁 Project Structure

```
audio-fp-uv/
├── fingerprint.py      # Core fingerprinting script
├── recognize.py        # Audio recognition script
├── test.py            # Comprehensive testing suite
├── dejavu.cnf         # Database configuration
├── pyproject.toml     # Project dependencies
├── uv.lock           # Dependency lock file
├── vendor/           # Dejavu library (vendored)
├── audio_ffmpeg/     # Sample audio files (optional)
└── README.md         # This file
```

## 🔧 Configuration

### Database Configuration (`dejavu.cnf`)
```json
{
    "database_type": "postgres",
    "database": {
        "host": "localhost",
        "user": "dejavu_user",
        "password": "your_password",
        "database": "dejavu_db"
    },
    "fingerprint_limit": null
}
```

### Built-in Test Streams
- `mux_x36xhzz`: Mux.dev test stream
- `tears_of_steel`: Unified Streaming demo
- `apple_bipbop`: Apple HLS example

View all: `uv run python test.py --list-streams`

## 🚨 Troubleshooting

### Common Issues

1. **Database Connection Failed**
   ```bash
   # Check PostgreSQL service
   brew services start postgresql
   
   # Verify database exists
   psql -l | grep dejavu_db
   ```

2. **FFmpeg Not Found**
   ```bash
   # Install FFmpeg
   brew install ffmpeg
   
   # Verify installation
   ffmpeg -version
   ```

3. **PortAudio Build Error**
   ```bash
   # Install PortAudio
   brew install portaudio
   
   # Clean and reinstall
   uv sync --reinstall
   ```

### Performance Tips

- Use shorter fingerprint durations for faster testing
- Start with fewer segments (`--num-segments 2`) for quick validation
- Use `--seed` parameter for reproducible results
- Monitor database size with large-scale testing

## 📜 License

This project uses the Dejavu audio fingerprinting algorithm. Please ensure compliance with its licensing terms.

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add some amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📞 Support

For issues and questions:
1. Check the troubleshooting section above
2. Review the test output and error messages
3. Ensure all dependencies are properly installed
4. Verify database configuration and connectivity

---

**Ready to start audio fingerprinting!** 🎵
