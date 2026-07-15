# performance_monitor.py
import psutil
import threading
import time
import os
from collections import deque

class PerformanceMonitor:
    def __init__(self):
        """Initialize performance monitor"""
        self.monitoring_active = False
        self.monitor_thread = None
        
        # Performance data storage
        self.cpu_usage = []
        self.memory_usage = []
        self.process_memory = []
        self.mqtt_process_cpu = []
        
        # Time-series data
        self.time_stamps = deque(maxlen=300)
        self.cpu_data = deque(maxlen=300)
        self.memory_data = deque(maxlen=300)
        self.process_cpu_data = deque(maxlen=300)
        self.process_memory_data = deque(maxlen=300)
        self.throughput_data = deque(maxlen=300)
        
        # Network monitoring
        self.network_io_start = None
        self.network_io_end = None
        
        # Process reference
        self.current_process = None
        
    def get_network_interface_stats(self):
        """Get network interface statistics"""
        try:
            net_io = psutil.net_io_counters()
            return {
                'bytes_sent': net_io.bytes_sent,
                'bytes_recv': net_io.bytes_recv,
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv
            }
        except:
            return None
            
    def start_monitoring(self):
        """Start performance monitoring"""
        if self.monitoring_active:
            return
            
        self.monitoring_active = True
        self.current_process = psutil.Process(os.getpid())
        self.network_io_start = self.get_network_interface_stats()
        
        self.monitor_thread = threading.Thread(target=self._monitor_loop)
        self.monitor_thread.daemon = True
        self.monitor_thread.start()
        
        print("Performance monitoring started")
        
    def _monitor_loop(self):
        """Main monitoring loop"""
        last_received_count = 0
        last_time = time.time()
        
        while self.monitoring_active:
            try:
                current_time = time.time()
                
                # System-wide metrics
                cpu_percent = psutil.cpu_percent(interval=0.1)
                memory_percent = psutil.virtual_memory().percent
                
                # Process-specific metrics
                if self.current_process:
                    process_mem = self.current_process.memory_info().rss / 1024 / 1024  # MB
                    process_cpu = self.current_process.cpu_percent()
                else:
                    process_mem = 0
                    process_cpu = 0
                
                # Store time-series data every second
                time_diff = current_time - last_time
                if time_diff >= 1.0:
                    self.time_stamps.append(current_time)
                    self.cpu_data.append(cpu_percent)
                    self.memory_data.append(memory_percent)
                    self.process_cpu_data.append(process_cpu)
                    self.process_memory_data.append(process_mem)
                    
                    last_time = current_time
                
                # Store for summary statistics
                self.cpu_usage.append(cpu_percent)
                self.memory_usage.append(memory_percent)
                self.process_memory.append(process_mem)
                self.mqtt_process_cpu.append(process_cpu)
                
                time.sleep(0.5)  # Monitor every 0.5 seconds
                
            except Exception as e:
                print(f"Error in monitoring loop: {e}")
                break
                
    def stop_monitoring(self):
        """Stop performance monitoring"""
        if not self.monitoring_active:
            return
            
        self.monitoring_active = False
        self.network_io_end = self.get_network_interface_stats()
        
        if self.monitor_thread and self.monitor_thread.is_alive():
            self.monitor_thread.join(timeout=5)
            
        print("Performance monitoring stopped")
        
    def get_current_metrics(self):
        """Get current performance metrics"""
        if not self.monitoring_active or not self.current_process:
            return None
            
        try:
            return {
                'cpu_percent': psutil.cpu_percent(),
                'memory_percent': psutil.virtual_memory().percent,
                'process_cpu': self.current_process.cpu_percent(),
                'process_memory': self.current_process.memory_info().rss / 1024 / 1024
            }
        except:
            return None
            
    def get_time_series_data(self):
        """Get time-series data for plotting"""
        return {
            'timestamps': list(self.time_stamps),
            'cpu_data': list(self.cpu_data),
            'memory_data': list(self.memory_data),
            'process_cpu_data': list(self.process_cpu_data),
            'process_memory_data': list(self.process_memory_data),
            'throughput_data': list(self.throughput_data)
        }
        
    def get_summary_data(self):
        """Get summary performance data"""
        summary = {}
        
        if self.cpu_usage:
            summary['cpu'] = {
                'average': sum(self.cpu_usage) / len(self.cpu_usage),
                'maximum': max(self.cpu_usage),
                'minimum': min(self.cpu_usage)
            }
            
        if self.memory_usage:
            summary['memory'] = {
                'average': sum(self.memory_usage) / len(self.memory_usage),
                'maximum': max(self.memory_usage),
                'minimum': min(self.memory_usage)
            }
            
        if self.process_memory:
            summary['process_memory'] = {
                'average': sum(self.process_memory) / len(self.process_memory),
                'maximum': max(self.process_memory),
                'minimum': min(self.process_memory)
            }
            
        if self.mqtt_process_cpu:
            summary['mqtt_cpu'] = {
                'average': sum(self.mqtt_process_cpu) / len(self.mqtt_process_cpu),
                'maximum': max(self.mqtt_process_cpu)
            }
            
        # Network data
        if self.network_io_start and self.network_io_end:
            summary['network'] = {
                'bytes_sent': self.network_io_end['bytes_sent'] - self.network_io_start['bytes_sent'],
                'bytes_recv': self.network_io_end['bytes_recv'] - self.network_io_start['bytes_recv'],
                'packets_sent': self.network_io_end['packets_sent'] - self.network_io_start['packets_sent'],
                'packets_recv': self.network_io_end['packets_recv'] - self.network_io_start['packets_recv']
            }
            
        summary['sample_count'] = len(self.cpu_usage)
        summary['time_series_points'] = len(self.time_stamps)
        
        return summary
        
    def add_throughput_data(self, throughput_value):
        """Add throughput data point"""
        self.throughput_data.append(throughput_value)
        
    def cleanup(self):
        """Cleanup resources"""
        self.stop_monitoring()
        self.current_process = None
