#!/usr/bin/env python3
"""
Simple Audio Fingerprinting Test Suite
Downloads HLS streams, fingerprints them, extracts segments, and tests recognition.
"""

import argparse
import csv
import json
import os
import random
import shlex
import subprocess
import sys
import time
from datetime import datetime
from pathlib import Path

# Test streams
HLS_STREAMS = {
    'mux_x36xhzz': 'https://test-streams.mux.dev/x36xhzz/x36xhzz.m3u8',
    'tears_of_steel': 'https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8',
    'apple_bipbop': 'https://devstreaming-cdn.apple.com/videos/streaming/examples/img_bipbop_adv_example_fmp4/master.m3u8'
}

def run_cmd(cmd):
    """Run shell command and return success status."""
    try:
        result = subprocess.run(shlex.split(cmd), capture_output=True, text=True, timeout=600)
        return result.returncode == 0, result.stdout, result.stderr
    except subprocess.TimeoutExpired:
        return False, "", "Command timed out"
    except Exception as e:
        return False, "", str(e)

def download_hls(url, duration, output_file):
    """Download HLS stream using ffmpeg."""
    print(f"Downloading {duration}s from {url}...")
    
    cmd = f'ffmpeg -y -i "{url}" -t {duration} -c copy "{output_file}"'
    success, stdout, stderr = run_cmd(cmd)
    
    if success and Path(output_file).exists():
        print(f"✓ Downloaded: {output_file}")
        return True
    else:
        print(f"✗ Download failed: {stderr}")
        return False

def fingerprint_file(file_path, name):
    """Fingerprint an audio/video file."""
    print(f"Fingerprinting: {name}")
    
    cmd = f'python fingerprint.py "{file_path}" --name "{name}"'
    success, stdout, stderr = run_cmd(cmd)
    
    if success:
        print(f"Fingerprinted: {name}")
        return True
    else:
        print(f"Fingerprinting failed: {stderr}")
        return False

def extract_segment(input_file, start_time, duration, output_file):
    """Extract a segment from audio/video file."""
    cmd = f'ffmpeg -y -i "{input_file}" -ss {start_time} -t {duration} -vn -f wav "{output_file}"'
    success, stdout, stderr = run_cmd(cmd)
    return success

def get_duration(file_path):
    """Get duration of media file."""
    cmd = f'ffprobe -v quiet -show_entries format=duration -of csv=p=0 "{file_path}"'
    success, stdout, stderr = run_cmd(cmd)
    
    if success:
        try:
            return float(stdout.strip())
        except:
            return 0
    return 0

def recognize_segment(segment_file):
    """Recognize audio segment and return full results."""
    cmd = f'python recognize.py "{segment_file}" --json'
    success, stdout, stderr = run_cmd(cmd)
    
    if success:
        try:
            result = json.loads(stdout)
            segment_result = result.get(segment_file, {})
            
            if 'results' in segment_result and segment_result['results']:
                match = segment_result['results'][0]
                return {
                    'status': 'MATCH',
                    'confidence': match.get('input_confidence', 0),
                    'matched_name': match.get('song_name', b'Unknown').decode('utf-8') if isinstance(match.get('song_name'), bytes) else str(match.get('song_name', 'Unknown')),
                    'offset': match.get('offset_seconds', 0),
                    'full_result': segment_result  # Include full Dejavu result
                }
            else:
                return {
                    'status': 'NO_MATCH', 
                    'confidence': 0, 
                    'matched_name': '', 
                    'offset': 0,
                    'full_result': segment_result
                }
                
        except json.JSONDecodeError:
            return {
                'status': 'ERROR', 
                'confidence': 0, 
                'matched_name': '', 
                'offset': 0,
                'full_result': {'error': 'JSON decode error', 'raw_output': stdout}
            }
    else:
        return {
            'status': 'ERROR', 
            'confidence': 0, 
            'matched_name': '', 
            'offset': 0,
            'full_result': {'error': stderr, 'raw_output': stdout}
        }

def test_stream(stream_name, stream_url, fingerprint_duration, segment_durations, num_segments, output_dir):
    """Test a single stream with various segment durations."""
    print(f"\n{'='*50}")
    print(f"Testing: {stream_name}")
    print(f"{'='*50}")
    
    # Create output directory
    stream_dir = Path(output_dir) / stream_name
    stream_dir.mkdir(parents=True, exist_ok=True)
    
    # Download stream
    video_file = stream_dir / f"{stream_name}_{fingerprint_duration}s.mp4"
    if not download_hls(stream_url, fingerprint_duration, str(video_file)):
        return []
    
    # Fingerprint the downloaded file
    if not fingerprint_file(str(video_file), f"{stream_name}_{fingerprint_duration}s"):
        return []
    
    # Get video duration
    total_duration = get_duration(str(video_file))
    if total_duration == 0:
        print("✗ Could not determine video duration")
        return []
    
    results = []
    
    # Test each segment duration
    for seg_dur in segment_durations:
        print(f"\nTesting {seg_dur}s segments...")
        
        # Create random segments
        for i in range(num_segments):
            # Generate random start time
            max_start = total_duration - seg_dur
            if max_start <= 0:
                continue
                
            start_time = random.uniform(0, max_start)
            
            # Create segment file
            segment_file = stream_dir / f"{stream_name}_{seg_dur}s_seg{i+1}_{start_time:.1f}s.wav"
            
            print(f"  Extracting segment {i+1}/{num_segments}: {start_time:.1f}s-{start_time+seg_dur:.1f}s")
            
            if extract_segment(str(video_file), start_time, seg_dur, str(segment_file)):
                # Test recognition
                recognition_result = recognize_segment(str(segment_file))
                
                result = {
                    'stream_name': stream_name,
                    'stream_url': stream_url,
                    'source_video_path': str(video_file),
                    'source_video_duration': total_duration,
                    'fingerprint_duration': fingerprint_duration,
                    'segment_duration': seg_dur,
                    'segment_number': i + 1,
                    'segment_file': segment_file.name,
                    'segment_path': str(segment_file),
                    'segment_start_time': round(start_time, 2),
                    'segment_end_time': round(start_time + seg_dur, 2),
                    'recognition_status': recognition_result['status'],
                    'confidence_percentage': round(recognition_result['confidence'], 4),
                    'matched_source_name': recognition_result['matched_name'],
                    'offset_seconds': round(recognition_result['offset'], 2),
                    'dejavu_full_result': recognition_result['full_result'],
                    'timestamp': datetime.now().isoformat()
                }
                
                results.append(result)
                
                status_emoji = "✓" if recognition_result['status'] == 'MATCH' else "✗"
                print(f"    {status_emoji} Recognition: {recognition_result['status']} (confidence: {recognition_result['confidence']:.2f}%)")
            else:
                print(f"    ✗ Failed to extract segment")
    
    return results

def generate_report(all_results, output_dir):
    """Generate comprehensive CSV and JSON test reports."""
    if not all_results:
        print("No results to report")
        return
    
    # Ensure output directory exists
    output_path = Path(output_dir)
    output_path.mkdir(parents=True, exist_ok=True)
    
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    
    # Save detailed CSV report
    csv_file = output_path / f"test_results_{timestamp}.csv"
    json_file = output_path / f"test_results_{timestamp}.json"
    
    # Prepare CSV data with flattened JSON
    csv_data = []
    for result in all_results:
        csv_row = result.copy()
        # Convert the full Dejavu result to JSON string for CSV
        csv_row['dejavu_full_result_json'] = json.dumps(csv_row['dejavu_full_result'])
        del csv_row['dejavu_full_result']  # Remove the dict version for CSV
        csv_data.append(csv_row)
    
    # Write CSV file
    with open(csv_file, 'w', newline='', encoding='utf-8') as f:
        if csv_data:
            fieldnames = csv_data[0].keys()
            writer = csv.DictWriter(f, fieldnames=fieldnames)
            writer.writeheader()
            writer.writerows(csv_data)
    
    # Prepare comprehensive JSON report
    json_report = {
        'metadata': {
            'generated_at': datetime.now().isoformat(),
            'total_tests': len(all_results),
            'streams_tested': list(set(r['stream_name'] for r in all_results)),
            'segment_durations': list(set(r['segment_duration'] for r in all_results)),
            'fingerprint_duration': all_results[0]['fingerprint_duration'] if all_results else 0
        },
        'summary': {
            'total_tests': len(all_results),
            'successful_matches': sum(1 for r in all_results if r['recognition_status'] == 'MATCH'),
            'failed_tests': sum(1 for r in all_results if r['recognition_status'] != 'MATCH'),
            'success_rate_percentage': (sum(1 for r in all_results if r['recognition_status'] == 'MATCH') / len(all_results) * 100) if all_results else 0,
            'average_confidence': sum(r['confidence_percentage'] for r in all_results if r['recognition_status'] == 'MATCH') / max(1, sum(1 for r in all_results if r['recognition_status'] == 'MATCH'))
        },
        'detailed_results': all_results,
        'statistics_by_stream': {},
        'statistics_by_segment_duration': {}
    }
    
    # Calculate statistics by stream
    for stream in set(r['stream_name'] for r in all_results):
        stream_results = [r for r in all_results if r['stream_name'] == stream]
        stream_matches = sum(1 for r in stream_results if r['recognition_status'] == 'MATCH')
        json_report['statistics_by_stream'][stream] = {
            'total_tests': len(stream_results),
            'matches': stream_matches,
            'success_rate': stream_matches / len(stream_results) * 100,
            'average_confidence': sum(r['confidence_percentage'] for r in stream_results if r['recognition_status'] == 'MATCH') / max(1, stream_matches)
        }
    
    # Calculate statistics by segment duration
    for duration in set(r['segment_duration'] for r in all_results):
        duration_results = [r for r in all_results if r['segment_duration'] == duration]
        duration_matches = sum(1 for r in duration_results if r['recognition_status'] == 'MATCH')
        json_report['statistics_by_segment_duration'][f"{duration}s"] = {
            'total_tests': len(duration_results),
            'matches': duration_matches,
            'success_rate': duration_matches / len(duration_results) * 100,
            'average_confidence': sum(r['confidence_percentage'] for r in duration_results if r['recognition_status'] == 'MATCH') / max(1, duration_matches)
        }
    
    # Write JSON file
    with open(json_file, 'w', encoding='utf-8') as f:
        json.dump(json_report, f, indent=2, default=str)
    
    # Generate summary
    total_tests = len(all_results)
    matches = sum(1 for r in all_results if r['recognition_status'] == 'MATCH')
    success_rate = matches / total_tests * 100 if total_tests > 0 else 0
    avg_confidence = sum(r['confidence_percentage'] for r in all_results if r['recognition_status'] == 'MATCH') / matches if matches > 0 else 0
    
    print(f"\n{'='*50}")
    print("TEST SUMMARY")
    print(f"{'='*50}")
    print(f"Total Tests: {total_tests}")
    print(f"Successful Matches: {matches}")
    print(f"Success Rate: {success_rate:.1f}%")
    print(f"Average Confidence: {avg_confidence:.2f}%")
    print(f"CSV Report: {csv_file}")
    print(f"JSON Report: {json_file}")

def main():
    parser = argparse.ArgumentParser(
        description="Simple Audio Fingerprinting Test Suite",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Test built-in stream with default settings
  python test.py mux_x36xhzz
  
  # Test custom HLS stream
  python test.py --stream-urls "https://demo.unified-streaming.com/k8s/features/stable/video/tears-of-steel/tears-of-steel.ism/.m3u8"
  
  # Test multiple custom streams with names
  python test.py --stream-urls "https://stream1.m3u8" "https://stream2.m3u8" --stream-names "MyStream1" "MyStream2"
  
  # Test multiple custom streams (auto-named)
  python test.py --stream-urls "https://stream1.m3u8" "https://stream2.m3u8" "https://stream3.m3u8"
  
  # Test with custom parameters
  python test.py tears_of_steel --fingerprint-duration 120 --segment-durations 10 20 30 --num-segments 5
  
  # Test all built-in streams
  python test.py --all-streams
  
  # List built-in streams
  python test.py --list-streams
        """
    )
    
    parser.add_argument(
        'stream_name',
        nargs='?',
        help='Stream to test (use --list-streams to see options)'
    )
    
    parser.add_argument(
        '--stream-urls',
        nargs='+',
        help='One or more HLS stream URLs to test (e.g., --stream-urls "url1" "url2")'
    )
    
    parser.add_argument(
        '--stream-names',
        nargs='+',
        help='Custom names for the stream URLs (optional, must match number of URLs)'
    )
    
    parser.add_argument(
        '--list-streams',
        action='store_true',
        help='List built-in available streams'
    )
    
    parser.add_argument(
        '--all-streams',
        action='store_true',
        help='Test all built-in streams'
    )
    
    parser.add_argument(
        '--fingerprint-duration',
        type=int,
        default=60,
        help='Duration to fingerprint in seconds (default: 60)'
    )
    
    parser.add_argument(
        '--segment-durations',
        nargs='+',
        type=int,
        default=[10, 20, 30],
        help='Segment durations to test in seconds (default: 10 20 30)'
    )
    
    parser.add_argument(
        '--num-segments',
        type=int,
        default=3,
        help='Number of random segments per duration (default: 3)'
    )
    
    parser.add_argument(
        '--output-dir',
        default='test_results',
        help='Output directory (default: test_results)'
    )
    
    parser.add_argument(
        '--seed',
        type=int,
        help='Random seed for reproducible results'
    )
    
    args = parser.parse_args()
    
    # Set random seed if provided
    if args.seed:
        random.seed(args.seed)
        print(f"Using random seed: {args.seed}")
    
    # List built-in streams
    if args.list_streams:
        print("Built-in available streams:")
        for name, url in HLS_STREAMS.items():
            print(f"  {name}: {url}")
        return 0
    
    # Determine which streams to test
    streams_to_test = []
    
    if args.stream_urls:
        # User provided custom HLS URLs
        print(f"Testing {len(args.stream_urls)} custom HLS stream(s)")
        
        # Validate stream names if provided
        if args.stream_names:
            if len(args.stream_names) != len(args.stream_urls):
                print(f"Error: Number of stream names ({len(args.stream_names)}) must match number of URLs ({len(args.stream_urls)})")
                return 1
            stream_names = args.stream_names
        else:
            # Generate automatic names
            stream_names = [f"custom_stream_{i+1}" for i in range(len(args.stream_urls))]
        
        streams_to_test = list(zip(stream_names, args.stream_urls))
        
        # Display what will be tested
        print("Streams to test:")
        for name, url in streams_to_test:
            print(f"  {name}: {url}")
        
    elif args.all_streams:
        streams_to_test = list(HLS_STREAMS.items())
        print(f"Testing all {len(streams_to_test)} built-in streams")
        
    elif args.stream_name:
        if args.stream_name not in HLS_STREAMS:
            print(f"Error: Unknown built-in stream '{args.stream_name}'")
            print(f"Available built-in streams: {list(HLS_STREAMS.keys())}")
            print(f"Or use --stream-urls to test custom HLS streams")
            return 1
        streams_to_test = [(args.stream_name, HLS_STREAMS[args.stream_name])]
        print(f"Testing built-in stream: {args.stream_name}")
        
    else:
        print("Error: You must specify streams to test")
        print("Options:")
        print("  - Use a built-in stream name: python test.py mux_x36xhzz")  
        print("  - Use --stream-urls for custom streams: python test.py --stream-urls 'https://your-stream.m3u8'")
        print("  - Use --all-streams for all built-in streams")
        print("  - Use --list-streams to see built-in options")
        return 1
    
    # Run tests
    all_results = []
    start_time = time.time()
    
    for stream_name, stream_url in streams_to_test:
        try:
            results = test_stream(
                stream_name,
                stream_url, 
                args.fingerprint_duration,
                args.segment_durations,
                args.num_segments,
                args.output_dir
            )
            all_results.extend(results)
            
        except Exception as e:
            print(f"Error testing {stream_name}: {e}")
    
    # Generate final report
    if all_results:
        generate_report(all_results, args.output_dir)
    
    duration = time.time() - start_time
    print(f"\nTest completed in {duration/60:.1f} minutes")
    
    return 0

if __name__ == "__main__":
    sys.exit(main())
