#!/usr/bin/env python3
"""
BreezySLAM Performance Benchmark
Tests BreezySLAM library performance under Jetson constraints.
"""

import subprocess
import psutil
import os
import sys
import time
import json
import numpy as np
from datetime import datetime
from pathlib import Path
import threading

class BreezySLAMBenchmark:
    """
    Performance tester for BreezySLAM installation.
    """
    
    def __init__(self):
        self.breezyslam_dir = Path("/app/slam/BreezySLAM")
        self.pyroboviz_dir = Path("/app/slam/PyRoboViz")
        
        self.metrics = {
            'run_id': datetime.now().strftime('%Y%m%d_%H%M%S'),
            'library': 'BreezySLAM',
            'runs': [],
            'system_info': self.get_system_info(),
            'installation': {}
        }
        
        self.monitoring = False
        self.monitor_data = []
        
        print("=" * 60)
        print("BREEZYSLAM PERFORMANCE BENCHMARK")
        print("=" * 60)
        print(f"BreezySLAM dir: {self.breezyslam_dir}")
        print(f"PyRoboViz dir:  {self.pyroboviz_dir}")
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
    
    def check_installation(self):
        """Check if repos are cloned"""
        print("Checking installation...")
        
        breezy_ok = self.breezyslam_dir.exists()
        pyroboviz_ok = self.pyroboviz_dir.exists()
        
        self.metrics['installation'] = {
            'breezyslam_present': breezy_ok,
            'pyroboviz_present': pyroboviz_ok
        }
        
        if breezy_ok:
            print(f"✓ BreezySLAM found at {self.breezyslam_dir}")
        else:
            print(f"✗ BreezySLAM not found at {self.breezyslam_dir}")
        
        if pyroboviz_ok:
            print(f"✓ PyRoboViz found at {self.pyroboviz_dir}")
        else:
            print(f"✗ PyRoboViz not found at {self.pyroboviz_dir}")
        
        print()
        return breezy_ok and pyroboviz_ok
    
    def install_libraries(self):
        """Install BreezySLAM and PyRoboViz"""
        print("=" * 60)
        print("INSTALLING LIBRARIES")
        print("=" * 60)
        print()
        
        # Install BreezySLAM
        print("Installing BreezySLAM...")
        try:
            result = subprocess.run(
                ["python3", "setup.py", "install"],
                cwd=str(self.breezyslam_dir / "examples"),
                capture_output=True,
                text=True,
                timeout=120
            )
            if result.returncode == 0:
                print("✓ BreezySLAM installed successfully")
                self.metrics['installation']['breezyslam_installed'] = True
            else:
                print(f"✗ BreezySLAM installation had warnings")
                print(result.stderr[:500])
                self.metrics['installation']['breezyslam_installed'] = False
        except Exception as e:
            print(f"✗ BreezySLAM installation failed: {e}")
            self.metrics['installation']['breezyslam_installed'] = False
        
        print()
        
        # Install PyRoboViz
        print("Installing PyRoboViz...")
        try:
            result = subprocess.run(
                ["python3", "setup.py", "install"],
                cwd=str(self.pyroboviz_dir),
                capture_output=True,
                text=True,
                timeout=120
            )
            if result.returncode == 0:
                print("✓ PyRoboViz installed successfully")
                self.metrics['installation']['pyroboviz_installed'] = True
            else:
                print(f"✗ PyRoboViz installation had warnings")
                print(result.stderr[:500])
                self.metrics['installation']['pyroboviz_installed'] = False
        except Exception as e:
            print(f"✗ PyRoboViz installation failed: {e}")
            self.metrics['installation']['pyroboviz_installed'] = False
        
        print()
    
    def find_example_script(self):
        """Find a suitable example script to benchmark"""
        examples_dir = self.breezyslam_dir / "examples"
        
        # Look for Python example scripts
        python_examples = list(examples_dir.glob("*.py"))
        
        if not python_examples:
            print("No Python example scripts found")
            return None
        
        # Prefer scripts with "log" or "test" in the name
        for script in python_examples:
            if 'log' in script.name.lower() or 'test' in script.name.lower():
                return script
        
        # Otherwise return the first one
        return python_examples[0]
    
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
    
    def run_single_test(self, run_number, example_script):
        """
        Run BreezySLAM example once and collect metrics.
        """
        print(f"{'='*60}")
        print(f"RUN #{run_number}")
        print(f"{'='*60}")
        
        # Reset monitoring data
        self.monitor_data = []
        
        if not example_script or not example_script.exists():
            print(f"✗ Example script not found")
            return None
        
        print(f"Script: {example_script.name}")
        print(f"Starting at: {datetime.now().strftime('%H:%M:%S')}")
        print()
        
        # Start resource monitoring
        self.monitoring = True
        monitor_thread = threading.Thread(target=self.monitor_resources, daemon=True)
        monitor_thread.start()
        
        # Record start state
        start_time = time.time()
        start_vm = psutil.virtual_memory()
        start_memory_mb = start_vm.used / (1024 * 1024)
        
        # Run example
        try:
            result = subprocess.run(
                ["python3", str(example_script)],
                cwd=str(example_script.parent),
                capture_output=True,
                text=True,
                timeout=300  # 5 minute timeout
            )
            
            success = (result.returncode == 0)
            stdout = result.stdout
            stderr = result.stderr
            
        except subprocess.TimeoutExpired:
            print("✗ Run timed out after 5 minutes")
            success = False
            stdout = ""
            stderr = "Timeout after 300 seconds"
        except Exception as e:
            print(f"✗ Run failed: {e}")
            success = False
            stdout = ""
            stderr = str(e)
        
        # Stop monitoring
        self.monitoring = False
        time.sleep(0.6)
        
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
            'script': str(example_script.name),
            'success': success,
            'elapsed_seconds': elapsed,
            'cpu_usage_percent': cpu_stats,
            'memory_usage_mb': memory_stats,
            'memory_delta_mb': end_memory_mb - start_memory_mb,
            'return_code': result.returncode if 'result' in locals() else -1
        }
        
        # Print summary
        print()
        print(f"Status: {'✓ SUCCESS' if success else '✗ FAILED'}")
        print(f"Elapsed time: {elapsed:.2f} seconds")
        print()
        print(f"CPU Usage:")
        print(f"  Average: {cpu_stats['mean']:.1f}%")
        print(f"  Peak:    {cpu_stats['max']:.1f}%")
        print()
        print(f"Memory Usage:")
        print(f"  Average: {memory_stats['mean']:.1f} MB")
        print(f"  Peak:    {memory_stats['max']:.1f} MB")
        print()
        
        if not success and stderr:
            print("Error output (first 500 chars):")
            print(stderr[:500])
            print()
        
        return run_metrics
    
    def run_multiple_tests(self, num_runs=5, delay=2):
        """
        Run multiple benchmark tests.
        """
        # Check repos
        if not self.check_installation():
            print("Please clone BreezySLAM and PyRoboViz first")
            return None
        
        # Install libraries
        self.install_libraries()
        
        # Find example script
        example_script = self.find_example_script()
        if not example_script:
            print("No example script found to benchmark")
            return None
        
        print(f"Using example: {example_script.name}")
        print(f"Running {num_runs} benchmark tests...")
        print()
        
        # Run tests
        for i in range(1, num_runs + 1):
            run_metrics = self.run_single_test(i, example_script)
            
            if run_metrics:
                self.metrics['runs'].append(run_metrics)
            
            if i < num_runs:
                print(f"Waiting {delay}s before next run...")
                print()
                time.sleep(delay)
        
        # Generate report
        self.generate_aggregate_report()
        
        # Save log
        log_file = self.save_log()
        
        return log_file
    
    def generate_aggregate_report(self):
        """Generate statistical analysis"""
        print()
        print("=" * 60)
        print("AGGREGATE PERFORMANCE REPORT")
        print("=" * 60)
        print()
        
        if not self.metrics['runs']:
            print("No runs to analyze")
            return
        
        successful_runs = [r for r in self.metrics['runs'] if r['success']]
        
        print(f"Total runs: {len(self.metrics['runs'])}")
        print(f"Successful: {len(successful_runs)}")
        print(f"Failed:     {len(self.metrics['runs']) - len(successful_runs)}")
        print()
        
        if not successful_runs:
            return
        
        # Time stats
        times = [r['elapsed_seconds'] for r in successful_runs]
        print("Execution Time (seconds):")
        print(f"  Mean:   {np.mean(times):.2f}")
        print(f"  Median: {np.median(times):.2f}")
        print(f"  Min:    {np.min(times):.2f}")
        print(f"  Max:    {np.max(times):.2f}")
        print(f"  Std:    {np.std(times):.2f}")
        print()
        
        # CPU stats
        cpu_means = [r['cpu_usage_percent']['mean'] for r in successful_runs]
        cpu_peaks = [r['cpu_usage_percent']['max'] for r in successful_runs]
        print("CPU Usage (%):")
        print(f"  Avg (mean): {np.mean(cpu_means):.1f}")
        print(f"  Avg (peak): {np.mean(cpu_peaks):.1f}")
        print(f"  Max peak:   {np.max(cpu_peaks):.1f}")
        print()
        
        # Memory stats
        mem_means = [r['memory_usage_mb']['mean'] for r in successful_runs]
        mem_peaks = [r['memory_usage_mb']['max'] for r in successful_runs]
        print("Memory Usage (MB):")
        print(f"  Avg (mean): {np.mean(mem_means):.1f}")
        print(f"  Avg (peak): {np.mean(mem_peaks):.1f}")
        print(f"  Max peak:   {np.max(mem_peaks):.1f}")
        print()
    
    def save_log(self, log_dir='/app/logs'):
        """Save benchmark log"""
        Path(log_dir).mkdir(parents=True, exist_ok=True)
        
        log_file = f"{log_dir}/breezyslam_benchmark_{self.metrics['run_id']}.json"
        
        with open(log_file, 'w') as f:
            json.dump(self.metrics, f, indent=2)
        
        print(f"Log saved: {log_file}")
        print()
        
        return log_file


def main():
    """Run BreezySLAM benchmark"""
    import argparse
    
    parser = argparse.ArgumentParser(description='BreezySLAM Performance Benchmark')
    parser.add_argument('--runs', type=int, default=5, help='Number of runs (default: 5)')
    parser.add_argument('--delay', type=int, default=2, help='Delay between runs (default: 2s)')
    
    args = parser.parse_args()
    
    # Run benchmark
    benchmark = BreezySLAMBenchmark()
    log_file = benchmark.run_multiple_tests(num_runs=args.runs, delay=args.delay)
    
    print("=" * 60)
    print("BENCHMARK COMPLETE")
    if log_file:
        print(f"Results: {log_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()
