# real_time_plotter.py - Enhanced with Improved CSV Structure and Real-time Packet Loss
import matplotlib.pyplot as plt
import matplotlib.animation as animation
from collections import deque
import time
import threading
import csv
import os
from datetime import datetime

class RealTimePlotter:
    def __init__(self, csv_filename=None, output_folder=None):
        """Initialize real-time plotter with enhanced CSV logging and output folder"""
        # Data storage
        self.latency_data = deque(maxlen=1000)
        self.packet_loss_data = deque(maxlen=300)
        self.time_stamps = deque(maxlen=300)
        self.cpu_data = deque(maxlen=300)
        self.memory_data = deque(maxlen=300)
        self.process_cpu_data = deque(maxlen=300)
        self.process_memory_data = deque(maxlen=300)
        self.throughput_data = deque(maxlen=300)
        
        # Enhanced tracking data
        self.messages_sent_total = 0
        self.messages_received_total = 0
        self.messages_lost_total = 0
        self.cumulative_bytes_sent = 0
        self.cumulative_bytes_received = 0
        self.network_bytes_sent_total = 0
        self.network_bytes_received_total = 0
        self.success_rate_percent = 100.0
        
        # Packet loss rate tracking
        self.last_packet_loss_time = time.time()
        self.last_lost_count = 0
        self.packet_loss_rate_per_sec = deque(maxlen=300)
        
        # Output folder setup
        self.output_folder = output_folder or f"mqtt_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        if not os.path.exists(self.output_folder):
            os.makedirs(self.output_folder)
            print(f"Created output folder: {self.output_folder}")
        
        # Plotting setup - Now with 6 subplots for packet loss
        self.fig = None
        self.axes = None
        self.plotting_active = False
        self.plot_thread = None
        self.start_time = None
        
        # Counters for throughput calculation
        self.last_message_count = 0
        self.last_time = time.time()
        
        # CSV logging setup with enhanced structure
        self.csv_logging = False
        self.csv_filename = csv_filename or os.path.join(self.output_folder, f"mqtt_performance_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
        self.csv_file = None
        self.csv_writer = None
        self.csv_lock = threading.Lock()
        
        # Initialize CSV file
        self._init_csv_file()
        
    def _init_csv_file(self):
        """Initialize CSV file with enhanced headers"""
        try:
            self.csv_file = open(self.csv_filename, 'w', newline='', encoding='utf-8')
            self.csv_writer = csv.writer(self.csv_file)
            
            # Write enhanced headers
            headers = [
                'timestamp',
                'relative_time_sec',
                'cpu_percent',
                'memory_percent', 
                'process_cpu_percent',
                'process_memory_mb',
                'throughput_msg_per_sec',
                'packet_loss_percent',
                'packet_loss_rate_per_sec',  # New field
                'messages_sent_total',       # New field
                'messages_received_total',   # New field
                'messages_lost_total',       # New field
                'cumulative_bytes_sent',     # New field
                'cumulative_bytes_received', # New field
                'network_bytes_sent_total',  # New field
                'network_bytes_received_total', # New field
                'success_rate_percent',      # New field
                'avg_latency_ms',
                'max_latency_ms',
                'min_latency_ms'
            ]
            self.csv_writer.writerow(headers)
            self.csv_file.flush()
            
            print(f"Enhanced CSV logging initialized: {self.csv_filename}")
            
        except Exception as e:
            print(f"Error initializing CSV file: {e}")
            self.csv_file = None
            self.csv_writer = None
    
    def start_csv_logging(self):
        """Start CSV data logging"""
        self.csv_logging = True
        print("Enhanced CSV logging started")
        
    def stop_csv_logging(self):
        """Stop CSV data logging"""
        self.csv_logging = False
        if self.csv_file:
            self.csv_file.flush()
        print("CSV logging stopped")
    
    def update_cumulative_data(self, sent_total, received_total, bytes_sent_total, 
                              bytes_received_total, network_sent=0, network_received=0):
        """Update cumulative tracking data"""
        self.messages_sent_total = sent_total
        self.messages_received_total = received_total
        self.messages_lost_total = sent_total - received_total
        self.cumulative_bytes_sent = bytes_sent_total
        self.cumulative_bytes_received = bytes_received_total
        self.network_bytes_sent_total = network_sent
        self.network_bytes_received_total = network_received
        
        # Calculate success rate
        if sent_total > 0:
            self.success_rate_percent = (received_total / sent_total) * 100
        else:
            self.success_rate_percent = 100.0
    
    def calculate_packet_loss_rate_per_sec(self):
        """Calculate packet loss rate per second"""
        current_time = time.time()
        time_diff = current_time - self.last_packet_loss_time
        
        if time_diff >= 1.0:  # Calculate every second
            lost_diff = self.messages_lost_total - self.last_lost_count
            loss_rate_per_sec = lost_diff / time_diff if time_diff > 0 else 0
            
            self.packet_loss_rate_per_sec.append(loss_rate_per_sec)
            
            self.last_packet_loss_time = current_time
            self.last_lost_count = self.messages_lost_total
            
            return loss_rate_per_sec
        return 0
        
    def _write_to_csv(self, data_dict):
        """Write enhanced data to CSV file thread-safely"""
        if not self.csv_logging or not self.csv_writer:
            return
            
        try:
            with self.csv_lock:
                # Calculate latency statistics from recent data
                recent_latencies = list(self.latency_data)[-100:]  # Last 100 messages
                if recent_latencies:
                    latency_ms = [l * 1000 for l in recent_latencies]
                    avg_latency = sum(latency_ms) / len(latency_ms)
                    max_latency = max(latency_ms)
                    min_latency = min(latency_ms)
                else:
                    avg_latency = max_latency = min_latency = 0
                
                # Calculate current packet loss rate per second
                current_loss_rate_sec = self.calculate_packet_loss_rate_per_sec()
                
                # Prepare enhanced row data
                row = [
                    datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
                    data_dict.get('relative_time', 0),
                    data_dict.get('cpu_percent', 0),
                    data_dict.get('memory_percent', 0),
                    data_dict.get('process_cpu', 0),
                    data_dict.get('process_memory', 0),
                    data_dict.get('throughput', 0),
                    data_dict.get('packet_loss', 0),
                    current_loss_rate_sec,  # New field
                    self.messages_sent_total,       # New field
                    self.messages_received_total,   # New field
                    self.messages_lost_total,       # New field
                    self.cumulative_bytes_sent,     # New field
                    self.cumulative_bytes_received, # New field
                    self.network_bytes_sent_total,  # New field
                    self.network_bytes_received_total, # New field
                    self.success_rate_percent,      # New field
                    avg_latency,
                    max_latency,
                    min_latency
                ]
                
                self.csv_writer.writerow(row)
                self.csv_file.flush()  # Force write immediately
                
        except Exception as e:
            print(f"Error writing to CSV: {e}")
        
    def setup_plots(self):
        """Setup matplotlib plots with enhanced packet loss visualization"""
        try:
            # Set matplotlib backend to Agg for thread safety if needed
            import matplotlib
            if threading.current_thread() != threading.main_thread():
                matplotlib.use('Agg')
            
            # Now using 2x3 grid for 6 plots including enhanced packet loss
            self.fig, self.axes = plt.subplots(2, 3, figsize=(20, 14))
            self.fig.suptitle('MQTT Performance Monitoring - Real Time (Enhanced with Packet Loss Rate)', fontsize=16)
            
            # Only use interactive mode if in main thread
            if threading.current_thread() == threading.main_thread():
                plt.ion()  # Interactive mode
            
            # Flatten axes for easier access
            self.ax1, self.ax2, self.ax3, self.ax4, self.ax5, self.ax6 = self.axes.flatten()
            
            self.start_time = time.time()
            
        except Exception as e:
            print(f"Warning: Could not setup interactive plots: {e}")
            print("Plots will be saved to file only.")
        
    def start_plotting(self):
        """Start real-time plotting with enhanced packet loss"""
        if self.plotting_active:
            return
            
        self.plotting_active = True
        self.setup_plots()
        
        # Start CSV logging automatically
        self.start_csv_logging()
        
        # Start plotting thread
        self.plot_thread = threading.Thread(target=self._plot_loop)
        self.plot_thread.daemon = True
        self.plot_thread.start()
        
        print("Enhanced real-time plotting started")
        
    def _plot_loop(self):
        """Main plotting loop"""
        while self.plotting_active:
            try:
                self.update_plots()
                # Save individual plots every 5 seconds
                if int(time.time()) % 5 == 0:
                    self._save_individual_plots()
                time.sleep(2)  # Update every 2 seconds
            except Exception as e:
                print(f"Error in plotting loop: {e}")
                break
                
    def update_plots(self):
        """Update all real-time plots including enhanced packet loss"""
        if not self.plotting_active or not self.fig:
            return
            
        try:
            current_time = time.time()
            
            # Clear all axes
            for ax in [self.ax1, self.ax2, self.ax3, self.ax4, self.ax5, self.ax6]:
                ax.clear()
            
            if len(self.time_stamps) > 1:
                # Calculate relative times
                relative_times = [(t - self.start_time) for t in self.time_stamps]
                
                # Plot 1: CPU Usage
                if len(self.cpu_data) > 0:
                    self.ax1.plot(relative_times[-len(self.cpu_data):], 
                                self.cpu_data, 'b-', label='System CPU', linewidth=2)
                if len(self.process_cpu_data) > 0:
                    self.ax1.plot(relative_times[-len(self.process_cpu_data):], 
                                self.process_cpu_data, 'r-', label='MQTT Process CPU', linewidth=2)
                    
                self.ax1.set_title('CPU Usage Over Time')
                self.ax1.set_ylabel('CPU Usage (%)')
                self.ax1.set_xlabel('Time (seconds)')
                self.ax1.legend()
                self.ax1.grid(True, alpha=0.3)
                
                # Plot 2: Memory Usage
                if len(self.memory_data) > 0:
                    self.ax2.plot(relative_times[-len(self.memory_data):], 
                                self.memory_data, 'g-', label='System Memory', linewidth=2)
                    
                # Add process memory on secondary y-axis
                if len(self.process_memory_data) > 0:
                    ax2_twin = self.ax2.twinx()
                    ax2_twin.plot(relative_times[-len(self.process_memory_data):], 
                                self.process_memory_data, 'orange', 
                                label='Process Memory (MB)', linewidth=2)
                    ax2_twin.set_ylabel('Process Memory (MB)', color='orange')
                    
                self.ax2.set_title('Memory Usage Over Time')
                self.ax2.set_ylabel('System Memory (%)')
                self.ax2.set_xlabel('Time (seconds)')
                self.ax2.legend()
                self.ax2.grid(True, alpha=0.3)
                
                # Plot 3: Throughput
                if len(self.throughput_data) > 0:
                    throughput_data_len = len(self.throughput_data)
                    if len(self.time_stamps) >= throughput_data_len:
                        throughput_times = list(self.time_stamps)[-throughput_data_len:]
                        relative_throughput_times = [(t - self.start_time) for t in throughput_times]
                        
                        if len(relative_throughput_times) == len(self.throughput_data):
                            self.ax3.plot(relative_throughput_times, list(self.throughput_data), 
                                        'cyan', linewidth=2, marker='o', markersize=3)
                                        
                            # Add average line
                            if self.throughput_data:
                                avg_throughput = sum(self.throughput_data) / len(self.throughput_data)
                                self.ax3.axhline(y=avg_throughput, color='red', linestyle='--',
                                               label=f'Avg: {avg_throughput:.1f} msg/s')
                        
                self.ax3.set_title('MQTT Throughput')
                self.ax3.set_ylabel('Messages/sec')
                self.ax3.set_xlabel('Time (seconds)')
                self.ax3.legend()
                self.ax3.grid(True, alpha=0.3)
                
                # Plot 4: Enhanced Packet Loss Rate (IMPROVED)
                if len(self.packet_loss_rate_per_sec) > 0:
                    # Plot packet loss rate per second
                    loss_rate_times = list(self.time_stamps)[-len(self.packet_loss_rate_per_sec):]
                    relative_loss_rate_times = [(t - self.start_time) for t in loss_rate_times]
                    
                    if len(relative_loss_rate_times) == len(self.packet_loss_rate_per_sec):
                        self.ax4.plot(relative_loss_rate_times, list(self.packet_loss_rate_per_sec), 
                                    'red', linewidth=2, marker='x', markersize=4, 
                                    label='Loss Rate/sec')
                        
                        # Add total packet loss percentage as secondary line
                        if len(self.packet_loss_data) > 0:
                            loss_data_subset = list(self.packet_loss_data)[-len(self.packet_loss_rate_per_sec):]
                            ax4_twin = self.ax4.twinx()
                            ax4_twin.plot(relative_loss_rate_times, loss_data_subset, 
                                        'orange', linewidth=1, alpha=0.7, linestyle='--',
                                        label='Total Loss %')
                            ax4_twin.set_ylabel('Total Loss (%)', color='orange')
                            ax4_twin.legend(loc='upper right')
                        
                        # Add warning thresholds for rate
                        max_rate = max(self.packet_loss_rate_per_sec) if self.packet_loss_rate_per_sec else 1
                        if max_rate > 0:
                            self.ax4.axhline(y=1.0, color='yellow', linestyle='--', alpha=0.7,
                                           label='Warning (1/sec)')
                            self.ax4.axhline(y=5.0, color='red', linestyle='--', alpha=0.7,
                                           label='Critical (5/sec)')
                        
                self.ax4.set_title('Packet Loss Rate (Enhanced)')
                self.ax4.set_ylabel('Messages Lost/sec')
                self.ax4.set_xlabel('Time (seconds)')
                self.ax4.legend(loc='upper left')
                self.ax4.grid(True, alpha=0.3)
            
            # Plot 5: Latency Distribution
            if len(self.latency_data) > 0:
                latency_ms = [l * 1000 for l in self.latency_data]
                
                # Show recent latency trend
                recent_count = min(1000, len(latency_ms))
                recent_latencies = latency_ms[-recent_count:]
                
                self.ax5.plot(range(len(recent_latencies)), recent_latencies, 
                            'purple', alpha=0.7, linewidth=1)
                            
                # Add statistics
                if latency_ms:
                    avg_latency = sum(latency_ms) / len(latency_ms)
                    self.ax5.axhline(y=avg_latency, color='red', linestyle='--', 
                                   label=f'Avg: {avg_latency:.2f}ms')
                    
                self.ax5.set_title('Recent MQTT Message Latency')
                self.ax5.set_ylabel('Latency (ms)')
                self.ax5.set_xlabel(f'Recent Messages (last {recent_count})')
                self.ax5.legend()
                self.ax5.grid(True, alpha=0.3)
            
            # Plot 6: Enhanced Performance Summary with Success Rate
            if len(self.time_stamps) > 1:
                min_length = min(len(self.cpu_data), len(self.packet_loss_data), len(self.throughput_data))
                
                if min_length > 0 and len(self.time_stamps) >= min_length:
                    combined_times = list(self.time_stamps)[-min_length:]
                    relative_combined_times = [(t - self.start_time) for t in combined_times]
                    
                    # Normalize CPU (0-100 -> 0-1)
                    norm_cpu = [c/100 for c in list(self.cpu_data)[-min_length:]]
                    
                    # Normalize packet loss (0-max -> 0-1)
                    norm_loss_data = list(self.packet_loss_data)[-min_length:]
                    max_loss = max(norm_loss_data) if norm_loss_data else 1
                    norm_loss = [l/max(max_loss, 1) for l in norm_loss_data]
                    
                    # Normalize throughput (0-max -> 0-1)
                    norm_throughput_data = list(self.throughput_data)[-min_length:]
                    max_throughput = max(norm_throughput_data) if norm_throughput_data else 1
                    norm_throughput = [t/max_throughput for t in norm_throughput_data]
                    
                    # Add success rate line
                    success_rates = [self.success_rate_percent/100] * min_length
                    
                    if len(relative_combined_times) == len(norm_cpu) == len(norm_loss) == len(norm_throughput) == min_length:
                        self.ax6.plot(relative_combined_times, norm_cpu, 'blue', 
                                    label='CPU Usage (norm)', linewidth=2, alpha=0.7)
                        self.ax6.plot(relative_combined_times, norm_loss, 'red', 
                                    label='Packet Loss (norm)', linewidth=2, alpha=0.7)
                        self.ax6.plot(relative_combined_times, norm_throughput, 'green', 
                                    label='Throughput (norm)', linewidth=2, alpha=0.7)
                        self.ax6.plot(relative_combined_times, success_rates, 'purple',
                                    label=f'Success Rate ({self.success_rate_percent:.1f}%)', 
                                    linewidth=2, alpha=0.8)
                    
                self.ax6.set_title('Performance Summary (Enhanced)')
                self.ax6.set_ylabel('Normalized Values (0-1)')
                self.ax6.set_xlabel('Time (seconds)')
                self.ax6.legend()
                self.ax6.grid(True, alpha=0.3)
                self.ax6.set_ylim(0, 1.1)
            
            plt.tight_layout()
            
            # Only draw and pause if in interactive mode and main thread
            try:
                if (threading.current_thread() == threading.main_thread() and 
                    plt.get_backend() != 'Agg'):
                    plt.draw()
                    plt.pause(0.01)
                else:
                    self.fig.canvas.draw_idle()
            except Exception as e:
                pass
            
        except Exception as e:
            print(f"Error updating plots: {e}")
    
    def _save_individual_plots(self):
        """Save individual plots to separate files"""
        if not self.fig or not self.plotting_active:
            return
            
        try:
            timestamp = datetime.now().strftime("%H%M%S")
            
            # Save each subplot individually
            plot_names = [
                'cpu_usage',
                'memory_usage', 
                'throughput',
                'packet_loss_rate',
                'latency_distribution',
                'performance_summary'
            ]
            
            for i, (ax, name) in enumerate(zip([self.ax1, self.ax2, self.ax3, self.ax4, self.ax5, self.ax6], plot_names)):
                fig_individual = plt.figure(figsize=(10, 6))
                ax_new = fig_individual.add_subplot(111)
                
                # Copy the plot content
                for line in ax.get_lines():
                    ax_new.plot(line.get_xdata(), line.get_ydata(), 
                              color=line.get_color(), label=line.get_label(),
                              linewidth=line.get_linewidth(), alpha=line.get_alpha())
                
                ax_new.set_title(ax.get_title())
                ax_new.set_xlabel(ax.get_xlabel())
                ax_new.set_ylabel(ax.get_ylabel())
                ax_new.legend()
                ax_new.grid(True, alpha=0.3)
                
                # Save individual plot
                filename = os.path.join(self.output_folder, f"{name}_{timestamp}.png")
                fig_individual.savefig(filename, dpi=150, bbox_inches='tight')
                plt.close(fig_individual)
                
        except Exception as e:
            print(f"Error saving individual plots: {e}")
            
    def add_latency_data(self, latency):
        """Add latency data point"""
        self.latency_data.append(latency)
        
    def add_packet_loss_data(self, packet_loss_percent):
        """Add packet loss data point"""
        self.packet_loss_data.append(packet_loss_percent)
        
    def update_performance_data(self, cpu_percent, memory_percent, 
                              process_cpu, process_memory, message_count, 
                              packet_loss_percent=0):
        """Update performance data for plotting and CSV logging with enhanced tracking"""
        current_time = time.time()
        
        # Calculate throughput
        time_diff = current_time - self.last_time
        if time_diff >= 1.0:  # Update every second
            msg_diff = message_count - self.last_message_count
            current_throughput = msg_diff / time_diff if time_diff > 0 else 0
            
            # Store data including enhanced packet loss
            self.time_stamps.append(current_time)
            self.cpu_data.append(cpu_percent)
            self.memory_data.append(memory_percent)
            self.process_cpu_data.append(process_cpu)
            self.process_memory_data.append(process_memory)
            self.throughput_data.append(current_throughput)
            self.packet_loss_data.append(packet_loss_percent)
            
            # Prepare enhanced data for CSV logging
            csv_data = {
                'relative_time': current_time - self.start_time if self.start_time else 0,
                'cpu_percent': cpu_percent,
                'memory_percent': memory_percent,
                'process_cpu': process_cpu,
                'process_memory': process_memory,
                'throughput': current_throughput,
                'packet_loss': packet_loss_percent
            }
            
            # Write to CSV
            self._write_to_csv(csv_data)
            
            self.last_message_count = message_count
            self.last_time = current_time
            
    def stop_plotting(self):
        """Stop real-time plotting and save final plots"""
        if not self.plotting_active:
            return
            
        self.plotting_active = False
        
        # Stop CSV logging
        self.stop_csv_logging()
        
        if self.plot_thread and self.plot_thread.is_alive():
            self.plot_thread.join(timeout=5)
            
        # Final update and save
        if self.fig:
            self.update_plots()
            self._save_individual_plots()
            
        print("Enhanced real-time plotting stopped")
        
    def save_plots(self, filename=None):
        """Save combined plots to file"""
        if not self.fig:
            return False
            
        try:
            if not filename:
                filename = os.path.join(self.output_folder, f"mqtt_performance_combined_{datetime.now().strftime('%Y%m%d_%H%M%S')}.png")
            elif not os.path.dirname(filename):
                filename = os.path.join(self.output_folder, filename)
                
            # Final update before saving
            self.update_plots()
            
            # Save combined plot with high DPI
            self.fig.savefig(filename, dpi=300, bbox_inches='tight')
            print(f"Enhanced performance graphs saved to: {filename}")
            
            # Also save individual plots
            self._save_individual_plots()
            
            return True
        except Exception as e:
            print(f"Error saving plots: {e}")
            return False
            
    def export_enhanced_summary(self, summary_filename=None):
        """Export enhanced summary with new metrics"""
        if not summary_filename:
            summary_filename = os.path.join(self.output_folder, f"mqtt_enhanced_summary_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
            
        try:
            with open(summary_filename, 'w', newline='', encoding='utf-8') as f:
                writer = csv.writer(f)
                
                # Write enhanced summary headers
                writer.writerow(['Metric', 'Value', 'Unit', 'Status'])
                
                # Enhanced metrics
                writer.writerow(['Messages Sent Total', self.messages_sent_total, 'messages', 'OK'])
                writer.writerow(['Messages Received Total', self.messages_received_total, 'messages', 'OK'])
                writer.writerow(['Messages Lost Total', self.messages_lost_total, 'messages', 
                               'WARNING' if self.messages_lost_total > 0 else 'OK'])
                writer.writerow(['Success Rate', f"{self.success_rate_percent:.2f}", '%', 
                               'OK' if self.success_rate_percent > 95 else 'WARNING'])
                writer.writerow(['Cumulative Bytes Sent', self.cumulative_bytes_sent, 'bytes', 'OK'])
                writer.writerow(['Cumulative Bytes Received', self.cumulative_bytes_received, 'bytes', 'OK'])
                writer.writerow(['Network Bytes Sent', self.network_bytes_sent_total, 'bytes', 'OK'])
                writer.writerow(['Network Bytes Received', self.network_bytes_received_total, 'bytes', 'OK'])
                
                # Traditional metrics
                if self.cpu_data:
                    avg_cpu = sum(self.cpu_data) / len(self.cpu_data)
                    writer.writerow(['Average CPU Usage', f"{avg_cpu:.2f}", '%', 
                                   'OK' if avg_cpu < 80 else 'WARNING'])
                
                if self.throughput_data:
                    avg_throughput = sum(self.throughput_data) / len(self.throughput_data)
                    writer.writerow(['Average Throughput', f"{avg_throughput:.2f}", 'msg/s', 'OK'])
                
                if self.packet_loss_rate_per_sec:
                    avg_loss_rate = sum(self.packet_loss_rate_per_sec) / len(self.packet_loss_rate_per_sec)
                    writer.writerow(['Average Loss Rate', f"{avg_loss_rate:.2f}", 'msg/s', 
                                   'OK' if avg_loss_rate < 1 else 'WARNING'])
            
            print(f"Enhanced summary exported to: {summary_filename}")
            return True
            
        except Exception as e:
            print(f"Error exporting enhanced summary: {e}")
            return False
            
    def cleanup(self):
        """Cleanup plotting and CSV resources with enhanced output"""
        self.stop_plotting()
        
        # Export enhanced summary
        self.export_enhanced_summary()
        
        # Close CSV file
        if self.csv_file:
            try:
                self.csv_file.close()
                print(f"Enhanced CSV file closed: {self.csv_filename}")
            except Exception as e:
                print(f"Error closing CSV file: {e}")
        
        if self.fig:
            plt.close(self.fig)
            self.fig = None
            self.axes = None
            
        print(f"All output files saved to folder: {self.output_folder}")
