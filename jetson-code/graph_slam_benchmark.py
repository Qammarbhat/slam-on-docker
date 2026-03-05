#!/usr/bin/env python3
"""
Graph-SLAM Performance Benchmark Wrapper
Clones and runs Graph-SLAM repo with detailed performance monitoring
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

class GraphSLAMBenchmark:
    """
    Wrapper to run Graph-SLAM with performance profiling.
    """
    
    def __init__(self, repo_url="https://github.com/HobbySingh/Graph-SLAM.git"):
        self.repo_url = repo_url
        self.repo_dir = Path("/app/slam/Graph-SLAM")
        self.metrics = {
            'run_id': datetime.now().strftime('%Y%m%d_%H%M%S'),
            'runs': [],
            'system_info': self.get_system_info()
        }
        self.monitoring = False
        self.monitor_data = []
        
    def get_system_info(self):
        """Capture system configuration"""
        return {
            'cpu_count': psutil.cpu_count(),
            'memory_total_gb': psutil.virtual_memory().total / (1024**3),
            'platform': os.uname().machine
        }
    
    def clone_repository(self):
        """Clone the Graph-SLAM repository"""
        print("=" * 60)
        print("CLONING GRAPH-SLAM REPOSITORY")
        print("=" * 60)
        print(f"Repository: {self.repo_url}")
        print(f"Target: {self.repo_dir}")
        print()
        
        if self.repo_dir.exists():
            print("Repository already exists. Pulling latest changes...")
            try:
                subprocess.run(
                    ["git", "-C", str(self.repo_dir), "pull"],
                    check=True,
                    capture_output=True
                )
                print("✓ Repository updated")
            except subprocess.CalledProcessError as e:
                print(f"Warning: Could not pull updates: {e}")
        else:
            print("Cloning repository...")
            try:
                subprocess.run(
                    ["git", "clone", self.repo_url, str(self.repo_dir)],
                    check=True,
                    capture_output=True
                )
                print("✓ Repository cloned successfully")
            except subprocess.CalledProcessError as e:
                print(f"✗ Failed to clone repository: {e}")
                return False
        
        print()
        return True
    
    def install_dependencies(self):
        """Install required dependencies for Graph-SLAM"""
        print("=" * 60)
        print("INSTALLING DEPENDENCIES")
        print("=" * 60)
        print()
        
        # Check if requirements.txt exists
        requirements_file = self.repo_dir / "2d_lidar_slam" / "requirements.txt"
        
        if requirements_file.exists():
            print(f"Installing from {requirements_file}...")
            try:
                subprocess.run(
                    ["pip3", "install", "-r", str(requirements_file)],
                    check=True
                )
                print("✓ Dependencies installed")
            except subprocess.CalledProcessError as e:
                print(f"Warning: Some dependencies failed: {e}")
        else:
            print("No requirements.txt found. Installing common dependencies...")
            # Install common Graph-SLAM dependencies
            packages = ["numpy", "scipy", "matplotlib"]
            try:
                subprocess.run(
                    ["pip3", "install"] + packages,
                    check=True
                )
                print("✓ Common dependencies installed")
            except subprocess.CalledProcessError as e:
                print(f"Warning: Some dependencies failed: {e}")
        
        print()
    
    def monitor_resources(self, interval=0.5):
        """Background thread to monitor CPU and memory"""
        process = psutil.Process(os.getpid())
        
        while self.monitoring:
            self.monitor_data.append({
                'timestamp': time.time(),
                'cpu_percent': process.cpu_percent(interval=0),
                'memory_mb': process.memory_info().rss / (1024 * 1024),
                'memory_percent': process.memory_percent()
            })
            time.sleep(interval)
    
    def run_graph_slam(self, run_number, dataset_path=None):
        """
        Run Graph-SLAM once and collect metrics.
        """
        print("=" * 60)
        print(f"RUN #{run_number}")
        print("=" * 60)
        print()
        
        # Reset monitoring data
        self.monitor_data = []
        
        # Find the main script - look for main_clf.py in src directory
        main_script = self.repo_dir / "2d_lidar_slam" / "src" / "main_clf.py"
        
        if not main_script.exists():
            print(f"✗ Could not find main script at {main_script}")
            # Try alternative locations
            alt_paths = [
                self.repo_dir / "2d_lidar_slam" / "main_clf.py",
                self.repo_dir / "2d_lidar_slam" / "src" / "main_g2o.py",
                self.repo_dir / "2d_lidar_slam" / "main_g2o.py"
            ]
            for alt in alt_paths:
                if alt.exists():
                    main_script = alt
                    print(f"Found alternative: {main_script}")
                    break
            else:
                print("No valid script found")
                return None
        
        # Check for data file
        data_file = self.repo_dir / "2d_lidar_slam" / "data" / "intel.clf"
        if not data_file.exists():
            print(f"Warning: Data file not found at {data_file}")
            print("Attempting to run anyway...")
        
        print(f"Running: {main_script.name}")
        if data_file.exists():
            print(f"Data: {data_file.name}")
        print()
        
        # Start resource monitoring
        self.monitoring = True
        monitor_thread = threading.Thread(target=self.monitor_resources, daemon=True)
        monitor_thread.start()
        
        # Record start metrics
        start_time = time.time()
        start_memory = psutil.virtual_memory().used / (1024 * 1024)
        
        # Run the SLAM script with data file argument
        try:
            cmd = ["python3", str(main_script)]
            if data_file.exists():
                cmd.append(str(data_file))
            
            result = subprocess.run(
                cmd,
                cwd=str(main_script.parent),  # Run from src directory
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
            stderr = "Timeout"
        except Exception as e:
            print(f"✗ Run failed: {e}")
            success = False
            stdout = ""
            stderr = str(e)
        
        # Stop monitoring
        self.monitoring = False
        time.sleep(0.6)  # Let monitor thread finish
        
        # Record end metrics
        end_time = time.time()
        end_memory = psutil.virtual_memory().used / (1024 * 1024)
        elapsed = end_time - start_time
        
        # Analyze monitoring data
        if self.monitor_data:
            cpu_values = [d['cpu_percent'] for d in self.monitor_data]
            memory_values = [d['memory_mb'] for d in self.monitor_data]
            
            cpu_stats = {
                'mean': np.mean(cpu_values),
                'max': np.max(cpu_values),
                'min': np.min(cpu_values),
                'std': np.std(cpu_values)
            }
            
            memory_stats = {
                'mean': np.mean(memory_values),
                'max': np.max(memory_values),
                'min': np.min(memory_values),
                'std': np.std(memory_values)
            }
        else:
            cpu_stats = {'mean': 0, 'max': 0, 'min': 0, 'std': 0}
            memory_stats = {'mean': 0, 'max': 0, 'min': 0, 'std': 0}
        
        # Compile run metrics
        run_metrics = {
            'run_number': run_number,
            'timestamp': datetime.now().isoformat(),
            'success': success,
            'elapsed_seconds': elapsed,
            'cpu_usage': cpu_stats,
            'memory_usage_mb': memory_stats,
            'memory_delta_mb': end_memory - start_memory,
            'stdout_lines': len(stdout.split('\n')) if stdout else 0,
            'stderr_present': bool(stderr)
        }
        
        # Print summary
        print(f"Status: {'✓ SUCCESS' if success else '✗ FAILED'}")
        print(f"Time: {elapsed:.2f} seconds")
        print(f"CPU (avg): {cpu_stats['mean']:.1f}%")
        print(f"CPU (max): {cpu_stats['max']:.1f}%")
        print(f"Memory (avg): {memory_stats['mean']:.1f} MB")
        print(f"Memory (peak): {memory_stats['max']:.1f} MB")
        print()
        
        if not success and stderr:
            print("Error output:")
            print(stderr[:500])  # First 500 chars
            print()
        
        return run_metrics
    
    def run_multiple_benchmarks(self, num_runs=5):
        """Run Graph-SLAM multiple times and aggregate results"""
        print("=" * 60)
        print("GRAPH-SLAM PERFORMANCE BENCHMARK")
        print("=" * 60)
        print(f"Device: Jetson Orin Nano Super (Simulation)")
        print(f"Constraints: {self.metrics['system_info']['memory_total_gb']:.1f}GB RAM, {self.metrics['system_info']['cpu_count']} CPU cores")
        print(f"Number of runs: {num_runs}")
        print()
        
        # Clone repo
        if not self.clone_repository():
            return None
        
        # Install dependencies
        self.install_dependencies()
        
        # Run benchmarks
        print("=" * 60)
        print("STARTING BENCHMARK RUNS")
        print("=" * 60)
        print()
        
        for i in range(1, num_runs + 1):
            run_metrics = self.run_graph_slam(i)
            if run_metrics:
                self.metrics['runs'].append(run_metrics)
            
            # Brief pause between runs
            if i < num_runs:
                time.sleep(2)
        
        # Generate report
        self.generate_report()
        
        # Save log
        log_file = self.save_log()
        
        return log_file
    
    def generate_report(self):
        """Generate aggregate performance report"""
        print()
        print("=" * 60)
        print("AGGREGATE PERFORMANCE REPORT")
        print("=" * 60)
        print()
        
        if not self.metrics['runs']:
            print("No successful runs to report")
            return
        
        successful_runs = [r for r in self.metrics['runs'] if r['success']]
        
        if not successful_runs:
            print(f"All {len(self.metrics['runs'])} runs failed")
            return
        
        print(f"Successful runs: {len(successful_runs)}/{len(self.metrics['runs'])}")
        print()
        
        # Time statistics
        times = [r['elapsed_seconds'] for r in successful_runs]
        print("Execution Time (seconds):")
        print(f"  Mean:   {np.mean(times):.2f}")
        print(f"  Median: {np.median(times):.2f}")
        print(f"  Min:    {np.min(times):.2f}")
        print(f"  Max:    {np.max(times):.2f}")
        print(f"  Std:    {np.std(times):.2f}")
        print()
        
        # CPU statistics
        cpu_means = [r['cpu_usage']['mean'] for r in successful_runs]
        cpu_maxes = [r['cpu_usage']['max'] for r in successful_runs]
        print("CPU Usage (%):")
        print(f"  Average (mean):  {np.mean(cpu_means):.1f}")
        print(f"  Average (peak):  {np.mean(cpu_maxes):.1f}")
        print(f"  Peak across all: {np.max(cpu_maxes):.1f}")
        print()
        
        # Memory statistics
        mem_means = [r['memory_usage_mb']['mean'] for r in successful_runs]
        mem_maxes = [r['memory_usage_mb']['max'] for r in successful_runs]
        print("Memory Usage (MB):")
        print(f"  Average (mean):  {np.mean(mem_means):.1f}")
        print(f"  Average (peak):  {np.mean(mem_maxes):.1f}")
        print(f"  Peak across all: {np.max(mem_maxes):.1f}")
        print()
        
        # Variability analysis
        time_cv = (np.std(times) / np.mean(times)) * 100
        print(f"Performance Consistency:")
        print(f"  Time variability (CV): {time_cv:.1f}%")
        print()
    
    def save_log(self, log_dir='/app/logs'):
        """Save detailed benchmark log"""
        Path(log_dir).mkdir(parents=True, exist_ok=True)
        
        log_file = f"{log_dir}/graph_slam_benchmark_{self.metrics['run_id']}.json"
        
        with open(log_file, 'w') as f:
            json.dump(self.metrics, f, indent=2)
        
        print(f"Detailed log saved: {log_file}")
        return log_file


def main():
    """Run Graph-SLAM benchmark"""
    import argparse
    
    parser = argparse.ArgumentParser(description='Graph-SLAM Performance Benchmark')
    parser.add_argument('--runs', type=int, default=5, help='Number of benchmark runs (default: 5)')
    parser.add_argument('--repo', type=str, default='https://github.com/HobbySingh/Graph-SLAM.git', 
                       help='Repository URL')
    
    args = parser.parse_args()
    
    # Run benchmark
    benchmark = GraphSLAMBenchmark(repo_url=args.repo)
    log_file = benchmark.run_multiple_benchmarks(num_runs=args.runs)
    
    print()
    print("=" * 60)
    print(f"BENCHMARK COMPLETE!")
    print(f"Log file: {log_file}")
    print("=" * 60)


if __name__ == "__main__":
    main()