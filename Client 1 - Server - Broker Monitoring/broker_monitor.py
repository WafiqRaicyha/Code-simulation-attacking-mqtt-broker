#!/usr/bin/env python3
"""
MQTT Broker Monitoring System v2.4
- Fixed: Network bytes received diukur dari 0 sejak program dimulai
- CSV Export dengan kolom sesuai kebutuhan
- Grafik real-time: CPU, Memory, Network
"""

import os
import sys
import json
import time
import threading
import psutil
import paho.mqtt.client as mqtt
import subprocess
import csv
from datetime import datetime
from collections import deque
from typing import Dict, Optional
from pathlib import Path
import matplotlib.pyplot as plt
import pandas as pd
from colorama import Fore, Style, init

init(autoreset=True)

BROKER_PORTS = {
    'mosquitto': 1883,
    'moquette': 1884,
    'vertx.mqtt': 1885,
    'vernemq': 1886
}

class MQTTBrokerMonitor:
    def __init__(self, config: Dict):
        self.config = config
        self.broker_name = config['broker_name']
        self.broker_host = config['broker_host']
        self.broker_port = config['broker_port']
        self.broker_pid = config.get('broker_pid', None)
        self.monitoring_duration = config.get('monitoring_duration', 300)
        self.sample_interval = config.get('sample_interval', 1)
        self.base_output_dir = "mqtt_monitoring_results"
        self._create_output_directories()
        self.metrics_history = []
        self.mqtt_client = None
        self.is_running = False
        self.start_time = None
        self.end_time = None
        self.messages_received = 0
        self.total_bytes_received = 0
        
        # Network tracking - BASELINE (nilai awal saat program start)
        self.net_io_baseline = None  # Akan diset saat monitoring dimulai
        
        self.process = None
        if self.broker_pid:
            try:
                self.process = psutil.Process(self.broker_pid)
                print(f"{Fore.GREEN}✓ Process dengan PID {self.broker_pid} ditemukan: {self.process.name()}{Style.RESET_ALL}")
            except psutil.NoSuchProcess:
                print(f"{Fore.YELLOW}⚠ PID {self.broker_pid} tidak ditemukan{Style.RESET_ALL}")
                self.process = None
        
        self.csv_filename = self._generate_csv_filename()
        self.csv_filepath = os.path.join(self.session_dir, self.csv_filename)
        self.csv_file = None
        self.csv_writer = None

    def _create_output_directories(self):
        Path(self.base_output_dir).mkdir(exist_ok=True)
        broker_dir = os.path.join(self.base_output_dir, self.broker_name.lower())
        Path(broker_dir).mkdir(exist_ok=True)
        session_timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_dir = os.path.join(broker_dir, f"session_{session_timestamp}")
        Path(self.session_dir).mkdir(exist_ok=True)
        print(f"{Fore.GREEN}✓ Output directory: {self.session_dir}{Style.RESET_ALL}")

    def _generate_csv_filename(self) -> str:
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        broker_short = self.broker_name[:8]
        return f"mqtt_performance_{broker_short}_{timestamp}.csv"

    def setup_csv_export(self) -> bool:
        try:
            self.csv_file = open(self.csv_filepath, 'w', newline='')
            fieldnames = [
                'timestamp',
                'relative_time_sec',
                'cpu_percent',
                'memory_percent',
                'process_cpu_percent',
                'process_memory_mb',
                'throughput_msg_per_sec',
                'messages_received_total',
                'cumulative_bytes_received',
                'network_bytes_received_total'
            ]
            self.csv_writer = csv.DictWriter(self.csv_file, fieldnames=fieldnames)
            self.csv_writer.writeheader()
            print(f"{Fore.GREEN}✓ CSV aktif: {self.csv_filepath}{Style.RESET_ALL}")
            return True
        except Exception as e:
            print(f"{Fore.RED}✗ Error setup CSV: {str(e)}{Style.RESET_ALL}")
            return False

    def setup_mqtt_client(self) -> bool:
        try:
            self.mqtt_client = mqtt.Client(
                client_id=f"monitor_{self.broker_name}_{int(time.time())}",
                clean_session=True,
                protocol=mqtt.MQTTv311
            )
            self.mqtt_client.on_connect = self._on_connect
            self.mqtt_client.on_disconnect = self._on_disconnect
            self.mqtt_client.on_message = self._on_message

            if self.config.get('mqtt_username'):
                self.mqtt_client.username_pw_set(
                    self.config.get('mqtt_username'),
                    self.config.get('mqtt_password','')
                )
            
            self.mqtt_client.connect(self.broker_host, self.broker_port, keepalive=60)
            self.mqtt_client.loop_start()
            
            elapsed = 0
            while not self.mqtt_client.is_connected() and elapsed < 5:
                time.sleep(0.1)
                elapsed += 0.1
            
            if self.mqtt_client.is_connected():
                print(f"{Fore.GREEN}✓ Connected to MQTT Broker{Style.RESET_ALL}")
                return True
            else:
                print(f"{Fore.RED}✗ Failed to connect{Style.RESET_ALL}")
                return False
        except Exception as e:
            print(f"{Fore.RED}✗ MQTT Connect Error: {str(e)}{Style.RESET_ALL}")
            return False

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            print(f"{Fore.GREEN}✓ MQTT Connected (rc: {rc}){Style.RESET_ALL}")
            client.subscribe(self.config.get('topic', '#'))
            print(f"{Fore.GREEN}✓ Subscribed to {self.config.get('topic','#')}{Style.RESET_ALL}")
        else:
            print(f"{Fore.RED}✗ MQTT Connection failed (rc: {rc}){Style.RESET_ALL}")

    def _on_disconnect(self, client, userdata, rc):
        if rc != 0:
            print(f"{Fore.YELLOW}⚠ Unexpected MQTT disconnect (rc: {rc}){Style.RESET_ALL}")

    def _on_message(self, client, userdata, msg):
        self.messages_received += 1
        self.total_bytes_received += len(msg.payload)

    def get_system_metrics(self):
        metrics = {
            'timestamp': datetime.now().strftime('%Y-%m-%d %H:%M:%S'),
            'cpu_percent': 0, 
            'memory_percent': 0,
            'process_cpu_percent': 0, 
            'process_memory_mb': 0,
            'network_bytes_received_delta': 0  # Delta sejak program start
        }
        
        # System-wide
        metrics['cpu_percent'] = psutil.cpu_percent(interval=0.05)
        metrics['memory_percent'] = psutil.virtual_memory().percent
        
        # Network - hitung delta dari baseline
        net_io_current = psutil.net_io_counters()
        if self.net_io_baseline is not None:
            # Delta = nilai sekarang - nilai saat program mulai
            metrics['network_bytes_received_delta'] = net_io_current.bytes_recv - self.net_io_baseline.bytes_recv
        else:
            metrics['network_bytes_received_delta'] = 0
        
        # Process-specific
        if self.process:
            try:
                metrics['process_cpu_percent'] = min(self.process.cpu_percent(interval=0.05), 100)
                mem_info = self.process.memory_info()
                metrics['process_memory_mb'] = mem_info.rss / (1024 * 1024)
            except (psutil.NoSuchProcess, psutil.AccessDenied):
                pass
        
        return metrics

    def monitor_loop(self):
        self.is_running = True
        self.start_time = time.time()
        
        # SET BASELINE - ambil nilai network counter saat program mulai
        self.net_io_baseline = psutil.net_io_counters()
        print(f"{Fore.CYAN}✓ Network baseline set: {self.net_io_baseline.bytes_recv} bytes{Style.RESET_ALL}")
        
        print(f"\n{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Monitoring Started... (Output: {self.session_dir}){Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}\n")
        
        while (time.time() - self.start_time) < self.monitoring_duration and self.is_running:
            try:
                sys_metrics = self.get_system_metrics()
                elapsed = time.time() - self.start_time
                
                # Data yang diminta
                csv_data = {
                    'timestamp': sys_metrics['timestamp'],
                    'relative_time_sec': round(elapsed, 2),
                    'cpu_percent': round(sys_metrics['cpu_percent'], 2),
                    'memory_percent': round(sys_metrics['memory_percent'], 2),
                    'process_cpu_percent': round(sys_metrics['process_cpu_percent'], 2),
                    'process_memory_mb': round(sys_metrics['process_memory_mb'], 2),
                    'throughput_msg_per_sec': round(self.messages_received / elapsed if elapsed > 0 else 0, 2),
                    'messages_received_total': self.messages_received,
                    'cumulative_bytes_received': self.total_bytes_received,
                    'network_bytes_received_total': sys_metrics['network_bytes_received_delta']  # DELTA dari baseline
                }
                
                self.write_metric_to_csv(csv_data)
                self.metrics_history.append(csv_data)
                
                time.sleep(self.sample_interval)
                
            except KeyboardInterrupt:
                print(f"\n{Fore.YELLOW}Monitoring interrupted{Style.RESET_ALL}")
                self.is_running = False
                break
            except Exception as e:
                print(f"{Fore.RED}✗ Monitoring error: {str(e)}{Style.RESET_ALL}")
                time.sleep(self.sample_interval)
        
        self.end_time = time.time()
        self.cleanup()

    def write_metric_to_csv(self, metric: Dict) -> None:
        if self.csv_writer:
            try:
                self.csv_writer.writerow(metric)
                self.csv_file.flush()
            except Exception as e:
                print(f"{Fore.RED}✗ Error writing to CSV: {str(e)}{Style.RESET_ALL}")

    def cleanup(self) -> None:
        if self.mqtt_client:
            self.mqtt_client.loop_stop()
            self.mqtt_client.disconnect()
        if self.csv_file:
            self.csv_file.close()
            print(f"\n{Fore.GREEN}✓ CSV completed: {self.csv_filepath}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Monitoring finished{Style.RESET_ALL}")

    def generate_graphs(self):
        """Generate 3 grafik: CPU, Memory, Network"""
        try:
            df = pd.read_csv(self.csv_filepath)
            
            # 1. Grafik CPU
            plt.figure(figsize=(10, 3))
            plt.plot(df['relative_time_sec'], df['cpu_percent'], 
                    color='mediumseagreen', linewidth=1.8, alpha=0.70)
            plt.fill_between(df['relative_time_sec'], df['cpu_percent'], 
                            color='mediumseagreen', alpha=0.18)
            plt.ylim(0, 120)
            plt.title('System CPU Usage (%)', fontsize=12, fontweight='bold')
            plt.ylabel('CPU %')
            plt.xlabel('Time (seconds)')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            cpu_path = os.path.join(self.session_dir, 'cpu_realtime.jpg')
            plt.savefig(cpu_path, dpi=120)
            plt.close()
            print(f"{Fore.GREEN}✓ CPU graph saved: cpu_realtime.jpg{Style.RESET_ALL}")
            
            # 2. Grafik Memory
            plt.figure(figsize=(10, 3))
            plt.plot(df['relative_time_sec'], df['memory_percent'], 
                    color='deepskyblue', linewidth=1.8, alpha=0.82)
            plt.fill_between(df['relative_time_sec'], df['memory_percent'], 
                            color='deepskyblue', alpha=0.16)
            plt.ylim(0, 120)
            plt.title('System Memory Usage (%)', fontsize=12, fontweight='bold')
            plt.ylabel('Memory %')
            plt.xlabel('Time (seconds)')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            mem_path = os.path.join(self.session_dir, 'memori_realtime.jpg')
            plt.savefig(mem_path, dpi=120)
            plt.close()
            print(f"{Fore.GREEN}✓ Memory graph saved: memori_realtime.jpg{Style.RESET_ALL}")
            
            # 3. Grafik Network - Convert bytes to MB, mulai dari 0
            plt.figure(figsize=(10, 3))
            network_mb = df['network_bytes_received_total'] / (1024 * 1024)
            plt.plot(df['relative_time_sec'], network_mb, 
                    color='coral', linewidth=1.8, alpha=0.75)
            plt.fill_between(df['relative_time_sec'], network_mb, 
                            color='coral', alpha=0.20)
            plt.ylim(bottom=0)  # Mulai dari 0
            plt.title('Network Bytes Received (MB) - Session Only', fontsize=12, fontweight='bold')
            plt.ylabel('MB')
            plt.xlabel('Time (seconds)')
            plt.grid(True, alpha=0.3)
            plt.tight_layout()
            net_path = os.path.join(self.session_dir, 'network_realtime.jpg')
            plt.savefig(net_path, dpi=120)
            plt.close()
            print(f"{Fore.GREEN}✓ Network graph saved: network_realtime.jpg{Style.RESET_ALL}")
            
        except Exception as e:
            print(f"{Fore.YELLOW}⚠ Error generating graphs: {e}{Style.RESET_ALL}")


class MonitoringConfig:
    @staticmethod
    def get_broker_info() -> Dict:
        print(f"\n{Fore.CYAN}{'='*80}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}MQTT BROKER MONITORING CONFIGURATION{Style.RESET_ALL}")
        print(f"{Fore.CYAN}{'='*80}{Style.RESET_ALL}\n")
        
        # Broker selection
        print(f"{Fore.YELLOW}Available Brokers:{Style.RESET_ALL}")
        print(f"  1. Mosquitto (port 1883)")
        print(f"  2. Moquette (port 1884)")
        print(f"  3. Vertx.MQTT (port 1885)")
        print(f"  4. VerneMQ (port 1886)")
        
        broker_map = {
            1: ('mosquitto', 1883),
            2: ('moquette', 1884),
            3: ('vertx.mqtt', 1885),
            4: ('vernemq', 1886)
        }
        
        while True:
            try:
                choice = int(input(f"\n{Fore.YELLOW}Broker yang ingin digunakan (1-4): {Style.RESET_ALL}"))
                if choice in broker_map:
                    broker_name, broker_port = broker_map[choice]
                    print(f"{Fore.GREEN}✓ Selected: {broker_name.upper()} on port {broker_port}{Style.RESET_ALL}")
                    break
                else:
                    print(f"{Fore.RED}Invalid choice. Select 1-4.{Style.RESET_ALL}")
            except ValueError:
                print(f"{Fore.RED}Invalid input. Enter a number 1-4.{Style.RESET_ALL}")
        
        # Broker host
        default_host = "192.168.43.128"
        broker_host = input(f"{Fore.YELLOW}Broker Host [{default_host}]: {Style.RESET_ALL}").strip() or default_host
        
        # Broker PID
        print(f"\n{Fore.YELLOW}Broker PID (optional, press ENTER to skip):{Style.RESET_ALL}")
        pid_input = input(f"{Fore.YELLOW}PID: {Style.RESET_ALL}").strip()
        broker_pid = int(pid_input) if pid_input else None
        
        # MQTT Authentication
        print(f"\n{Fore.YELLOW}MQTT Authentication (Optional):{Style.RESET_ALL}")
        mqtt_username = input(f"{Fore.YELLOW}Username (Enter skip): {Style.RESET_ALL}").strip()
        mqtt_username = mqtt_username if mqtt_username.lower() != 'skip' and mqtt_username else None
        mqtt_password = None
        if mqtt_username:
            mqtt_password = input(f"{Fore.YELLOW}Password: {Style.RESET_ALL}").strip()
        
        # Topic
        print(f"\n{Fore.YELLOW}Topic to Monitor (Press ENTER for all):{Style.RESET_ALL}")
        topic_input = input(f"{Fore.YELLOW}Topic: {Style.RESET_ALL}").strip() or "#"
        
        # Duration
        default_duration = 300
        duration_input = input(f"\n{Fore.YELLOW}Monitoring Duration (Seconds) [{default_duration}]: {Style.RESET_ALL}").strip()
        monitoring_duration = int(duration_input) if duration_input else default_duration
        
        # Interval
        default_interval = 1
        interval_input = input(f"{Fore.YELLOW}Sample Interval (seconds) [{default_interval}]: {Style.RESET_ALL}").strip()
        sample_interval = int(interval_input) if interval_input else default_interval
        
        config = {
            'broker_name': broker_name,
            'broker_host': broker_host,
            'broker_port': broker_port,
            'broker_pid': broker_pid,
            'mqtt_username': mqtt_username,
            'mqtt_password': mqtt_password,
            'topic': topic_input,
            'monitoring_duration': monitoring_duration,
            'sample_interval': sample_interval
        }
        
        return config


def main():
    print(f"\n{Fore.GREEN}{'='*80}{Style.RESET_ALL}")
    print(f"{Fore.GREEN}MQTT BROKER MONITORING SYSTEM v2.4{Style.RESET_ALL}")
    print(f"{Fore.GREEN}Fixed: Network bytes received reset to 0 MB setiap session baru{Style.RESET_ALL}")
    print(f"{Fore.GREEN}{'='*80}{Style.RESET_ALL}")
    
    config = MonitoringConfig.get_broker_info()
    
    print(f"\n{Fore.CYAN}Initializing monitor...{Style.RESET_ALL}")
    monitor = MQTTBrokerMonitor(config)
    
    if not monitor.setup_csv_export():
        print(f"{Fore.RED}Failed to setup CSV export. Exiting.{Style.RESET_ALL}")
        return
    
    if not monitor.setup_mqtt_client():
        print(f"{Fore.RED}Failed to setup MQTT client. Exiting.{Style.RESET_ALL}")
        return
    
    try:
        monitor.monitor_loop()
        monitor.generate_graphs()
        
        print(f"\n{Fore.GREEN}{'='*80}{Style.RESET_ALL}")
        print(f"{Fore.GREEN}Monitoring Complete!{Style.RESET_ALL}")
        print(f"{Fore.GREEN}{'='*80}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}Output folder: {monitor.session_dir}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}  - CSV: {monitor.csv_filename}{Style.RESET_ALL}")
        print(f"{Fore.CYAN}  - Graphs: cpu_realtime.jpg, memori_realtime.jpg, network_realtime.jpg{Style.RESET_ALL}")
        
    except KeyboardInterrupt:
        print(f"\n{Fore.YELLOW}Monitoring interrupted by user{Style.RESET_ALL}")
        monitor.cleanup()
    except Exception as e:
        print(f"{Fore.RED}Error during monitoring: {str(e)}{Style.RESET_ALL}")
        import traceback
        traceback.print_exc()
        monitor.cleanup()


if __name__ == "__main__":
    main()
