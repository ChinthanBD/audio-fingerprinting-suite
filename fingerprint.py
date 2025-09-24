import argparse
import json
import os
import shlex
import subprocess
import sys
import tempfile
from pathlib import Path
from dejavu import Dejavu

def _run(cmd: str):
    """Execute a shell command and raise an error if it fails."""
    p = subprocess.run(shlex.split(cmd), stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    if p.returncode != 0:
        raise RuntimeError(f"Command failed: {cmd}\nSTDOUT:\n{p.stdout.decode()}\n\nSTDERR:\n{p.stderr.decode()}")

def normalize_to_wav_mono_44k1(src: str) -> str:
    """
    Convert any audio/video file to 44.1kHz mono WAV format.
    Supports MP3, MP4, WAV, M4A, FLAC, and many other formats via FFmpeg.
    """
    p = Path(src)
    if not p.exists():
        raise FileNotFoundError(f"Input file not found: {src}")
    
    print(f"Converting {src} to 44.1kHz mono WAV...")
    fd, tmp = tempfile.mkstemp(suffix=".wav", prefix="djv_norm_")
    os.close(fd)
    
    # Extract audio from video/audio file and convert to mono 44.1kHz WAV
    _run(f'ffmpeg -y -i "{p}" -ac 1 -ar 44100 -vn -f wav "{tmp}"')
    print(f"Conversion complete: {tmp}")
    return tmp

def get_song_name_from_path(file_path: str, custom_name: str = None) -> str:
    """Generate a song name from file path or use custom name."""
    if custom_name:
        return custom_name
    return Path(file_path).stem

def main():
    parser = argparse.ArgumentParser(
        description="Audio Fingerprinting Tool - Generate fingerprints from audio/video files",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python fingerprint.py song.mp3
  python fingerprint.py /path/to/video.mp4 --name "My Song"
  python fingerprint.py audio.wav --config custom.cnf
  python fingerprint.py video.mp4 --limit 60

Supported formats:
  Audio: MP3, WAV, FLAC, M4A, AAC, OGG, etc.
  Video: MP4, AVI, MOV, MKV, WMV, etc. (audio will be extracted)
        """
    )
    
    parser.add_argument(
        'input_file', 
        help='Path to audio or video file to fingerprint'
    )
    
    parser.add_argument(
        '--name', '-n',
        help='Custom name for the song (default: use filename without extension)'
    )
    
    parser.add_argument(
        '--config', '-c',
        default='dejavu.cnf',
        help='Path to Dejavu configuration file (default: dejavu.cnf)'
    )
    
    parser.add_argument(
        '--limit', '-l',
        type=int,
        help='Limit fingerprinting to first N seconds of audio (default: process entire file)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Enable verbose output'
    )
    
    args = parser.parse_args()
    
    # Validate input file
    if not Path(args.input_file).exists():
        print(f"Error: Input file does not exist: {args.input_file}", file=sys.stderr)
        return 1
    
    # Validate config file
    if not Path(args.config).exists():
        print(f"Error: Configuration file does not exist: {args.config}", file=sys.stderr)
        return 1
    
    try:
        # Load configuration
        with open(args.config) as f:
            cfg = json.load(f)
        
        # Update config with limit if provided
        if args.limit:
            cfg['fingerprint_limit'] = args.limit
            if args.verbose:
                print(f"Limiting fingerprinting to first {args.limit} seconds")
        
        # Initialize Dejavu
        if args.verbose:
            print("Initializing Dejavu...")
        djv = Dejavu(cfg)
        
        # Get song name
        song_name = get_song_name_from_path(args.input_file, args.name)
        if args.verbose:
            print(f"Song name: {song_name}")
        
        # Normalize audio file
        tmp = normalize_to_wav_mono_44k1(args.input_file)
        
        try:
            # Fingerprint the file
            print(f"Fingerprinting '{song_name}'...")
            djv.fingerprint_file(tmp, song_name=song_name)
            print(f"Fingerprinting completed successfully for '{song_name}'!")
            
        finally:
            # Clean up temporary file
            try:
                os.remove(tmp)
                if args.verbose:
                    print(f"Cleaned up temporary file: {tmp}")
            except OSError:
                pass
                
    except FileNotFoundError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in config file {args.config}: {e}", file=sys.stderr)
        return 1
    except RuntimeError as e:
        print(f"Error: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
