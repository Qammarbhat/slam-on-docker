#!/usr/bin/env python3
"""
Graph-SLAM Benchmark Test
Assumes Graph-SLAM repo is already cloned and ready to run.
Focuses purely on performance benchmarking.
"""

import subprocess
import psutil
import os
import time
import json
import numpy as np
from datetime import datetime
from pathlib import Path
import threading

class SLAMPerformanceTester:
    """
    Performance tester for existing Graph-SLAM installation.
    """
    
    def __init__(self, slam_script_path, data_file_path=None):
        self.slam_script = Path(slam_script_path)
        self.data_file = Path(data_file_path) if data_file_path else None
        self.work_dir = self.slam_script.parent
        
        self.metrics = {
            'run_id': datetime.now().strftime('%Y%m%d_%H%M%S'),
            'script': str(self.slam_script),
            'data_file': str(self.data_file) if self.data_file else None,
            'runs': [],
            'system_info': self.get_system_info()
        }
        
        self.monitoring = False
        self.monitor_data = []
        
        print("=" * 60)
        print("GRAPH-SLAM PERFORMANCE BENCHMARK")
        print("=" * 60)
        print(f"Script: {self.slam_script.name}")
        print(f"Working dir: {self.work_dir}")
        if self.data_file:
            print(f"Data file: {self.data_file.name}")
        print(f"System: {self.metrics['system_info']['cpu_count']} cores, "
              f"{self.metrics['system_info']['memory_total_gb']:.1f}GB RAM")
        print()
    
    def get_system_info(self):
        """Capture system configuration"""
        vm = psutil.virtual_memory()
        return {
            'cpu_count': psutil.cpu_count(),
            'memory_total_gb': vm.total / (1024**3),
            'memory_available_gb': vm.available / (1024**3),
            'platform': os.uname().machine
        }
    
    def monitor_resources(self, interval=0.5):
        """Background thread to monitor CPU and memory"""
        while self.monitoring:
            try:
                cpu_percent = psutil.cpu_percent(interval=0.1, percpu=False)
                vm = psutil.virtual_memory()
                
                self.monitor_data.append({
                    'timestamp': time.time(),
                    'cpu_percent': cpu_percent,
                    'memory_used_mb': vm.used / (1024 * 1024),
                    'memory_percent': vm.percent
                })
            except:
                pass
            
            time.sleep(interval)
    
    def run_single_test(self, run_number):
        """
        Run SLAM once and collect performance metrics.
        """
        print(f"{'='*60}")
        print(f"RUN #{run_number}")
        print(f"{'='*60}")
        
        # Reset monitoring data
        self.monitor_data = []
        
        # Verify script exists
        if not self.slam_script.exists():
            print(f"✗ Script not found: {self.slam_script}")
            return None
        
        # Verify data file if specified
        if self.data_file and not self.data_file.exists():
            print(f"✗ Data file not found: {self.data_file}")
            return None
        
        # Start resource monitoring
        self.monitoring = True
        monitor_thread = threading.Thread(target=self.monitor_resources, daemon=True)
        monitor_thread.start()
        
        # Build command
        cmd = ["python3", str(self.slam_script)]
        if self.data_file:
            cmd.append(str(self.data_file))
        
        print(f"Command: {' '.join(cmd)}")
        print(f"Starting at: {datetime.now().strftime('%H:%M:%S')}")
        print()
        
        # Record start state
        start_time = time.time()
        start_vm = psutil.virtual_memory()
        start_memory_mb = start_vm.used / (1024 * 1024)
        
        # Run SLAM
        try:
            result = subprocess.run(
                cmd,
                cwd=str(self.work_dir),
                capture_output=True,
                text=True,
                timeout=600  # 10 minute timeout
            )
            
            success = (result.returncode == 0)
            stdout = result.stdout
            stderr = result.stderr
            
        except subprocess.TimeoutExpired:
            print("✗ Run timed out after 10 minutes")
            success = False
            stdout = ""
            stderr = "Timeout after 600 seconds"
        except Exception as e:
            print(f"✗ Run failed with exception: {e}")
            success = False
            stdout = ""
            stderr = str(e)
        
        # Stop monitoring
        self.monitoring = False
        time.sleep(0.6)  # Let monitor thread finish
        
        # Record end state
        end_time = time.time()
        end_vm = psutil.virtual_memory()
        end_memory_mb = end_vm.used / (1024 * 1024)
        elapsed = end_time - start_time
        
        # Analyze monitoring data
        if self.monitor_data and len(self.monitor_data) > 0:
            cpu_values = [d['cpu_percent'] for d in self.monitor_data]
            memory_values = [d['memory_used_mb'] for d in self.monitor_data]
            
            cpu_stats = {
                'mean': float(np.mean(cpu_values)),
                'max': float(np.max(cpu_values)),
                'min': float(np.min(cpu_values)),
                'std': float(np.std(cpu_values))
            }
            
            memory_stats = {
                'mean': float(np.mean(memory_values)),
                'max': float(np.max(memory_values)),
                'min': float(np.min(memory_values)),
                'std': float(np.std(memory_values))
            }
        else:
            cpu_stats = {'mean': 0, 'max': 0, 'min': 0, 'std': 0}
            memory_stats = {'mean': 0, 'max': 0, 'min': 0, 'std': 0}
        
        # Compile metrics
        run_metrics = {
            'run_number': run_number,
            'timestamp': datetime.now().isoformat(),
            'success': success,
            'elapsed_seconds': elapsed,
            'cpu_usage_percent': cpu_stats,
            'memory_usage_mb': memory_stats,
            'memory_delta_mb': end_memory_mb - start_memory_mb,
            'return_code': result.returncode if 'result' in locals() else -1,
            'stdout_lines': len(stdout.split('\n')) if stdout else 0,
            'stderr_present': bool(stderr)
        }
        
        # Print summary
        print()
        print(f"Status: {'✓ SUCCESS' if success else '✗ FAILED'}")
        print(f"Return code: {run_metrics['return_code']}")
        print(f"Elapsed time: {elapsed:.2f} seconds")
        print()
        print(f"CPU Usage:")
        print(f"  Average: {cpu_stats['mean']:.1f}%")
        print(f"  Peak:    {cpu_stats['max']:.1f}%")
        print(f"  Std Dev: {cpu_stats['std']:.1f}%")
        print()
        print(f"Memory Usage:")
        print(f"  Average: {memory_stats['mean']:.1f} MB")
        print(f"  Peak:    {memory_stats['max']:.1f} MB")
        print(f"  Delta:   {run_metrics['memory_delta_mb']:.1f} MB")
        print()
        
        if not success:
            print("STDERR Output:")
            print(stderr[:1000] if stderr else "None")
            print()
        
        if stdout and len(stdout) < 500:
            print("STDOUT Output:")
            print(stdout)
            print()
        
        return run_metrics
    
    def run_multiple_tests(self, num_runs=5, delay_between_runs=2):
        """
        Run multiple benchmark tests and aggregate results.
        """
        print(f"Starting {num_runs} benchmark runs...")
        print(f"Delay between runs: {delay_between_runs} seconds")
        print()
        
        for i in range(1, num_runs + 1):
            run_metrics = self.run_single_test(i)
            
            if run_metrics:
                self.metrics['runs'].append(run_metrics)
            
            # Brief pause between runs (except after last run)
            if i < num_runs:
                print(f"Waiting {delay_between_runs}s before next run...")
                print()
                time.sleep(delay_between_runs)
        
        # Generate aggregate report
        self.generate_aggregate_report()
        
        # Save detailed log
        log_file = self.save_log()
        
        return log_file
    
    def generate_aggregate_report(self):
        """
        Generate statistical analysis across all runs.
        """
        print()
        print("=" * 60)
        print("AGGREGATE PERFORMANCE REPORT")
        print("=" * 60)
        print()
        
        if not self.metrics['runs']:
            print("No runs to analyze")
            return
        
        successful_runs = [r for r in self.metrics['runs'] if r['success']]
        failed_runs = [r for r in self.metrics['runs'] if not r['success']]
        
        print(f"Total runs: {len(self.metrics['runs'])}")
        print(f"Successful: {len(successful_runs)}")
        print(f"Failed:     {len(failed_runs)}")
        print()
        
        if not successful_runs:
            print("No successful runs to analyze")
            return
        
        # Time statistics
        times = [r['elapsed_seconds'] for r in successful_runs]
        print("Execution Time (seconds):")
        print(f"  Mean:      {np.mean(times):.2f}")
        print(f"  Median:    {np.median(times):.2f}")
        print(f"  Min:       {np.min(times):.2f}")
        print(f"  Max:       {np.max(times):.2f}")
        print(f"  Std Dev:   {np.std(times):.2f}")
        print(f"  CV:        {(np.std(times)/np.mean(times)*100):.1f}%")
        print()
        
        # CPU statistics
        cpu_means = [r['cpu_usage_percent']['mean'] for r in successful_runs]
        cpu_peaks = [r['cpu_usage_percent']['max'] for r in successful_runs]
        print("CPU Usage (%):")
        print(f"  Avg (mean):       {np.mean(cpu_means):.1f}")
        print(f"  Avg (peak):       {np.mean(cpu_peaks):.1f}")
        print(f"  Peak across all:  {np.max(cpu_peaks):.1f}")
        print(f"  Variability (CV): {(np.std(cpu_means)/np.mean(cpu_means)*100):.1f}%")
        print()
        
        # Memory statistics
        mem_means = [r['memory_usage_mb']['mean'] for r in successful_runs]
        mem_peaks = [r['memory_usage_mb']['max'] for r in successful_runs]
        mem_deltas = [r['memory_delta_mb'] for r in successful_runs]
        print("Memory Usage (MB):")
        print(f"  Avg (mean):       {np.mean(mem_means):.1f}")
        print(f"  Avg (peak):       {np.mean(mem_peaks):.1f}")
        print(f"  Peak across all:  {np.max(mem_peaks):.1f}")
        print(f"  Avg delta:        {np.mean(mem_deltas):.1f}")
        print(f"  Variability (CV): {(np.std(mem_means)/np.mean(mem_means)*100):.1f}%")
        print()
        
        # Performance consistency
        time_cv = (np.std(times) / np.mean(times)) * 100
        if time_cv < 5:
            consistency = "Excellent"
        elif time_cv < 10:
            consistency = "Good"
        elif time_cv < 20:
            consistency = "Moderate"
        else:
            consistency = "Poor"
        
        print(f"Performance Consistency: {consistency} (CV: {time_cv:.1f}%)")
        print()
    
    def save_log(self, log_dir='/app/logs'):
        """
        Save detailed benchmark log to JSON.
        """
        Path(log_dir).mkdir(parents=True, exist_ok=True)
        
        log_file = f"{log_dir}/slam_benchmark_{self.metrics['run_id']}.json"
        
        with open(log_file, 'w') as f:
            json.dump(self.metrics, f, indent=2)
        
        print(f"Detailed log saved: {log_file}")
        print()
        
        return log_file


def main():
    """
    Run Graph-SLAM benchmark with command line arguments.
    """
    import argparse
    
    parser = argparse.ArgumentParser(
        description='Benchmark existing Graph-SLAM installation',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Run with default intel.clf dataset, 5 runs
  python3 benchmark_test.py

  # Run 3 times with custom data file
  python3 benchmark_test.py --runs 3 --data /path/to/data.clf
  
  # Custom script location
  python3 benchmark_test.py --script /app/slam/Graph-SLAM/2d_lidar_slam/src/main_clf.py
        """
    )
    
    parser.add_argument(
        '--script',
        type=str,
        default='/app/slam/Graph-SLAM/2d_lidar_slam/src/main_clf.py',
        help='Path to SLAM script (default: main_clf.py in repo)'
    )
    
    parser.add_argument(
        '--data',
        type=str,
        default='/app/slam/Graph-SLAM/2d_lidar_slam/data/intel.clf',
        help='Path to data file (default: intel.clf in repo)'
    )
    
    parser.add_argument(
        '--runs',
        type=int,
        default=5,
        help='Number of benchmark runs (default: 5)'
    )
    
    parser.add_argument(
        '--delay',
        type=int,
        default=2,
        help='Delay between runs in seconds (default: 2)'
    )
    
    args = parser.parse_args()
    
    # Verify files exist
    if not Path(args.script).exists():
        print(f"ERROR: Script not found: {args.script}")
        print("Make sure Graph-SLAM repo is cloned to /app/slam/Graph-SLAM")
        return 1
    
    if not Path(args.data).exists():
        print(f"WARNING: Data file not found: {args.data}")
        print("Will attempt to run without data file argument")
        args.data = None
    
    # Run benchmark
    tester = SLAMPerformanceTester(args.script, args.data)
    log_file = tester.run_multiple_tests(num_runs=args.runs, delay_between_runs=args.delay)
    
    print("=" * 60)
    print("BENCHMARK COMPLETE")
    print(f"Results saved to: {log_file}")
    print("=" * 60)
    
    return 0


if __name__ == "__main__":
    exit(main())
