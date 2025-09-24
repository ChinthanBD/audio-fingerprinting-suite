import argparse
import json
import sys
from pathlib import Path
from dejavu import Dejavu
from dejavu.logic.recognizer.file_recognizer import FileRecognizer

def format_recognition_result(result):
    """Format recognition result for better readability."""
    if not result or 'results' not in result or not result['results']:
        return "No match found"
    
    match = result['results'][0]  # Best match
    song_name = match.get('song_name', b'Unknown').decode('utf-8') if isinstance(match.get('song_name'), bytes) else str(match.get('song_name', 'Unknown'))
    input_confidence = match.get('input_confidence', 0)
    offset_seconds = match.get('offset_seconds', 0)
    
    return f"Match: '{song_name}' at {offset_seconds:.2f}s (confidence: {input_confidence:.2f})"

def main():
    parser = argparse.ArgumentParser(
        description="Audio Recognition Tool - Identify audio snippets against fingerprinted database",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python recognize.py snippet.wav
  python recognize.py snippet1.wav snippet2.wav snippet3.wav
  python recognize.py /path/to/audio/*.wav --config custom.cnf
  python recognize.py audio_clip.mp3 --verbose
        """
    )
    
    parser.add_argument(
        'input_files', 
        nargs='+',
        help='Path(s) to audio snippet files to recognize'
    )
    
    parser.add_argument(
        '--config', '-c',
        default='dejavu.cnf',
        help='Path to Dejavu configuration file (default: dejavu.cnf)'
    )
    
    parser.add_argument(
        '--verbose', '-v',
        action='store_true',
        help='Show detailed recognition results'
    )
    
    parser.add_argument(
        '--json', '-j',
        action='store_true',
        help='Output results in JSON format'
    )
    
    args = parser.parse_args()
    
    # Validate config file
    if not Path(args.config).exists():
        print(f"Error: Configuration file does not exist: {args.config}", file=sys.stderr)
        return 1
    
    # Validate input files
    missing_files = [f for f in args.input_files if not Path(f).exists()]
    if missing_files:
        print(f"Error: Input file(s) do not exist: {', '.join(missing_files)}", file=sys.stderr)
        return 1
    
    try:
        # Load configuration
        with open(args.config) as f:
            cfg = json.load(f)
        
        # Initialize Dejavu
        if args.verbose:
            print("Initializing Dejavu...")
        djv = Dejavu(cfg)
        
        if args.verbose:
            print(f"Processing {len(args.input_files)} file(s)...\n")
        
        results = {}
        
        # Process each input file
        for file_path in args.input_files:
            if args.verbose:
                print(f"Recognizing: {file_path}")
            
            try:
                result = djv.recognize(FileRecognizer, file_path)
                results[file_path] = result
                
                if args.json:
                    continue  # Save JSON output for the end
                elif args.verbose:
                    print(f"Raw result: {result}")
                    print(f"Formatted: {format_recognition_result(result)}\n")
                else:
                    print(f"{Path(file_path).name} -> {format_recognition_result(result)}")
                    
            except Exception as e:
                error_msg = f"Error processing {file_path}: {e}"
                if args.json:
                    results[file_path] = {"error": str(e)}
                else:
                    print(error_msg)
        
        # Output JSON results if requested
        if args.json:
            print(json.dumps(results, indent=2, default=str))
            
    except json.JSONDecodeError as e:
        print(f"Error: Invalid JSON in config file {args.config}: {e}", file=sys.stderr)
        return 1
    except Exception as e:
        print(f"Unexpected error: {e}", file=sys.stderr)
        return 1
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
