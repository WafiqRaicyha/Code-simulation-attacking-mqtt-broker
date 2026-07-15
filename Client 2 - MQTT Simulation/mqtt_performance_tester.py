# mqtt_performance_tester.py - Enhanced with Improved Real-time Tracking
import paho.mqtt.client as mqtt
import time
import threading
import json
import os
import psutil
from datetime import datetime
from performance_monitor import PerformanceMonitor
from real_time_plotter import RealTimePlotter
from test_results import TestResults

class MQTTPerformanceTester:
    def __init__(self, config):
        """Initialize MQTT Performance Tester with enhanced tracking"""
        self.config = config
        self.broker = config['broker']
        self.port = config['port']
        self.topic = config['topic']
        self.message_count = config['message_count']
        self.message_delay = config.get('message_delay', 0.01)
        self.timeout = config.get('timeout', 30)
        self.qos = config.get('qos', 0)
        
        # QoS validation
        if self.qos not in [0, 1, 2]:
            raise ValueError("QoS must be 0, 1, or 2")
        
        # Test tracking variables
        self.latencies = []
        self.received_count = 0
        self.sent_count = 0
        self.confirmed_sent_count = 0
        self.start_time = None
        self.end_time = None
        self.total_bytes_sent = 0
        self.total_bytes_received = 0
        
        # QoS-specific tracking
        self.published_messages = {}
        self.delivery_confirmations = {}
        self.duplicate_messages = set()
        self.out_of_order_count = 0
        self.last_received_id = -1
        
        # Enhanced packet loss tracking
        self.expected_messages = set()
        self.received_messages = set()
        self.lost_messages = set()
        self.delivery_timeouts = {}
        
        # Network tracking
        self.network_start_stats = None
        self.network_end_stats = None
        
        # MQTT client
        self.client = None
        self.connected = False
        
        # Create output folder
        self.output_folder = f"mqtt_test_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Components with enhanced tracking
        self.performance_monitor = PerformanceMonitor()
        self.plotter = RealTimePlotter(output_folder=self.output_folder)
        self.results = TestResults()
        
        # Threading
        self.publish_thread = None
        self.test_active = False
        self.packet_loss_monitor_thread = None
        self.metrics_update_thread = None
        
        # Statistics lock for thread safety
        self.stats_lock = threading.Lock()
        
    def setup_mqtt_client(self):
        """Setup MQTT client with callbacks and QoS support"""
        self.client = mqtt.Client()
        self.client.on_connect = self._on_connect
        self.client.on_message = self._on_message
        self.client.on_disconnect = self._on_disconnect
        self.client.on_publish = self._on_publish
        
        # Set clean_session based on QoS level
        if self.qos >= 1:
            self.client.clean_session = False
        else:
            self.client.clean_session = True
            
    def _get_network_stats(self):
        """Get current network statistics"""
        try:
            net_io = psutil.net_io_counters()
            return {
                'bytes_sent': net_io.bytes_sent,
                'bytes_recv': net_io.bytes_recv,
                'packets_sent': net_io.packets_sent,
                'packets_recv': net_io.packets_recv
            }
        except:
            return {'bytes_sent': 0, 'bytes_recv': 0, 'packets_sent': 0, 'packets_recv': 0}
            
    def _on_connect(self, client, userdata, flags, rc):
        """Callback when connected to broker"""
        if rc == 0:
            print(f"Connected to MQTT broker (QoS {self.qos})")
            self.connected = True
            client.subscribe(self.topic, qos=self.qos)
        else:
            print(f"Connection failed with code {rc}")
            self.connected = False
            
    def _on_message(self, client, userdata, msg):
        """Enhanced callback when message received"""
        recv_time = time.time()
        
        try:
            payload_data = json.loads(msg.payload.decode())
            sent_time = payload_data['timestamp']
            message_id = payload_data['id']
            
            with self.stats_lock:
                # Check for duplicates
                if message_id in self.received_messages:
                    self.duplicate_messages.add(message_id)
                    print(f"Duplicate message received: {message_id}")
                    return
                
                # Track received message
                self.received_messages.add(message_id)
                
                # Check for out-of-order delivery
                if message_id < self.last_received_id:
                    self.out_of_order_count += 1
                else:
                    self.last_received_id = message_id
                
                # Calculate latency and update counters
                latency = recv_time - sent_time
                self.latencies.append(latency)
                self.received_count += 1
                self.total_bytes_received += len(msg.payload)
                
                # Update real-time data
                self.plotter.add_latency_data(latency)
                
                # Progress indicator
                if self.received_count % 100 == 0:
                    loss_rate = self._calculate_current_packet_loss()
                    print(f"Received {self.received_count}/{self.message_count} messages (Loss: {loss_rate:.1f}%)")
                
        except (json.JSONDecodeError, KeyError) as e:
            print(f"Error decoding message: {e}")
            
    def _on_publish(self, client, userdata, mid):
        """Callback when message publish is confirmed (QoS 1,2)"""
        if mid in self.published_messages:
            with self.stats_lock:
                self.confirmed_sent_count += 1
                self.delivery_confirmations[mid] = time.time()
                
                if mid in self.delivery_timeouts:
                    del self.delivery_timeouts[mid]
            
    def _on_disconnect(self, client, userdata, rc):
        """Callback when disconnected from broker"""
        self.connected = False
        print("Disconnected from MQTT broker")
        
    def connect_to_broker(self):
        """Connect to MQTT broker"""
        try:
            self.setup_mqtt_client()
            self.client.connect(self.broker, self.port, 60)
            self.client.loop_start()
            
            # Wait for connection
            timeout = time.time() + 10
            while not self.connected and time.time() < timeout:
                time.sleep(0.1)
                
            if not self.connected:
                raise Exception("Failed to connect to broker within timeout")
                
            return True
        except Exception as e:
            print(f"Failed to connect to broker: {e}")
            return False
            
    def publish_messages(self):
        """Publish messages with enhanced tracking"""
        self.start_time = time.time()
        
        for i in range(self.message_count):
            if not self.test_active:
                break
                
            # Create payload with timestamp and message ID
            payload = {
                'timestamp': time.time(),
                'id': i,
                'data': f'Test message {i} (QoS {self.qos})',
                'qos': self.qos
            }
            payload_json = json.dumps(payload)
            
            try:
                # Track expected message
                with self.stats_lock:
                    self.expected_messages.add(i)
                
                # Publish with specified QoS
                result = self.client.publish(self.topic, payload_json, qos=self.qos)
                
                if result.rc == mqtt.MQTT_ERR_SUCCESS:
                    with self.stats_lock:
                        self.sent_count += 1
                        self.total_bytes_sent += len(payload_json.encode())
                        
                        # For QoS 1,2, track message for delivery confirmation
                        if self.qos >= 1:
                            self.published_messages[result.mid] = time.time()
                            self.delivery_timeouts[result.mid] = time.time() + 5.0
                        else:
                            self.confirmed_sent_count += 1
                else:
                    print(f"Failed to publish message {i} (rc: {result.rc})")
            except Exception as e:
                print(f"Error publishing message {i}: {e}")
            
            time.sleep(self.message_delay)
            
            # Progress indicator
            if (i + 1) % 100 == 0:
                print(f"Sent {i + 1}/{self.message_count} messages (QoS {self.qos})")
                
    def _monitor_packet_loss(self):
        """Enhanced packet loss monitoring"""
        while self.test_active:
            try:
                current_time = time.time()
                
                # Check for delivery timeouts (QoS 1,2)
                if self.qos >= 1:
                    timed_out_messages = []
                    with self.stats_lock:
                        for mid, timeout_time in list(self.delivery_timeouts.items()):
                            if current_time > timeout_time:
                                timed_out_messages.append(mid)
                                
                        for mid in timed_out_messages:
                            if mid in self.delivery_timeouts:
                                del self.delivery_timeouts[mid]
                            if mid in self.published_messages:
                                del self.published_messages[mid]
                
                time.sleep(1.0)
                
            except Exception as e:
                print(f"Error in packet loss monitoring: {e}")
                break
                
    def _update_real_time_metrics(self):
        """Update real-time metrics for plotter"""
        while self.test_active:
            try:
                # Get current network stats
                current_network = self._get_network_stats()
                
                # Calculate network usage since start
                if self.network_start_stats:
                    network_sent = current_network['bytes_sent'] - self.network_start_stats['bytes_sent']
                    network_recv = current_network['bytes_recv'] - self.network_start_stats['bytes_recv']
                else:
                    network_sent = network_recv = 0
                
                # Update plotter with cumulative data
                with self.stats_lock:
                    self.plotter.update_cumulative_data(
                        self.sent_count,
                        self.received_count,
                        self.total_bytes_sent,
                        self.total_bytes_received,
                        network_sent,
                        network_recv
                    )
                    
                    # Calculate and update current packet loss
                    current_loss_rate = self._calculate_current_packet_loss()
                    self.plotter.add_packet_loss_data(current_loss_rate)
                
                time.sleep(1.0)  # Update every second
                
            except Exception as e:
                print(f"Error updating real-time metrics: {e}")
                break
                
    def _calculate_current_packet_loss(self):
        """Calculate current packet loss percentage"""
        if not self.expected_messages:
            return 0.0
            
        lost_count = len(self.expected_messages) - len(self.received_messages)
        return (lost_count / len(self.expected_messages)) * 100
        
    def run_test(self):
        """Run the complete performance test with enhanced tracking"""
        print("Initializing enhanced test components...")
        print(f"QoS Level: {self.qos}")
        print(f"Output folder: {self.output_folder}")
        
        # Get initial network stats
        self.network_start_stats = self._get_network_stats()
        
        # Connect to broker
        if not self.connect_to_broker():
            return False
            
        self.test_active = True
        
        # Start performance monitoring
        self.performance_monitor.start_monitoring()
        
        # Start enhanced real-time plotting
        self.plotter.start_plotting()
        
        # Start enhanced packet loss monitoring
        self.packet_loss_monitor_thread = threading.Thread(target=self._monitor_packet_loss)
        self.packet_loss_monitor_thread.daemon = True
        self.packet_loss_monitor_thread.start()
        
        # Start real-time metrics updating
        self.metrics_update_thread = threading.Thread(target=self._update_real_time_metrics)
        self.metrics_update_thread.daemon = True
        self.metrics_update_thread.start()
        
        # Start publishing messages
        self.publish_thread = threading.Thread(target=self.publish_messages)
        self.publish_thread.daemon = True
        self.publish_thread.start()
        
        # Wait for all messages or timeout
        timeout = time.time() + self.timeout
        while (self.received_count < self.message_count and 
               time.time() < timeout and 
               self.test_active):
            time.sleep(0.1)
            
            # Update real-time plots with monitoring data
            perf_data = self.performance_monitor.get_current_metrics()
            if perf_data:
                current_loss = self._calculate_current_packet_loss()
                self.plotter.update_performance_data(
                    perf_data['cpu_percent'],
                    perf_data['memory_percent'],
                    perf_data['process_cpu'],
                    perf_data['process_memory'],
                    self.received_count,
                    current_loss
                )
        
        self.end_time = time.time()
        self.test_active = False
        
        # Get final network stats
        self.network_end_stats = self._get_network_stats()
        
        # Wait for publish thread to complete
        if self.publish_thread and self.publish_thread.is_alive():
            self.publish_thread.join(timeout=5)
            
        # Wait for QoS 1,2 confirmations
        if self.qos >= 1:
            print("Waiting for delivery confirmations...")
            time.sleep(2.0)
        
        # Stop monitoring and plotting
        self.performance_monitor.stop_monitoring()
        self.plotter.stop_plotting()
        
        # Generate and display results
        self._generate_enhanced_results()
        
        return True
        
    def _generate_enhanced_results(self):
        """Generate enhanced results with network tracking"""
        if not self.start_time or not self.end_time:
            print("ERROR: Insufficient data for results generation")
            return
            
        # Calculate final packet loss statistics
        with self.stats_lock:
            final_lost_messages = self.expected_messages - self.received_messages
            
        # Calculate test metrics
        total_duration = self.end_time - self.start_time
        
        # Get performance data
        perf_data = self.performance_monitor.get_summary_data()
        
        # Calculate network usage
        if self.network_start_stats and self.network_end_stats:
            network_bytes_sent = self.network_end_stats['bytes_sent'] - self.network_start_stats['bytes_sent']
            network_bytes_recv = self.network_end_stats['bytes_recv'] - self.network_start_stats['bytes_recv']
        else:
            network_bytes_sent = network_bytes_recv = 0
        
        # Store enhanced results
        test_data = {
            'duration': total_duration,
            'sent_count': self.sent_count,
            'received_count': self.received_count,
            'confirmed_sent_count': self.confirmed_sent_count,
            'latencies': self.latencies,
            'total_bytes_sent': self.total_bytes_sent,
            'total_bytes_received': self.total_bytes_received,
            'network_bytes_sent': network_bytes_sent,
            'network_bytes_received': network_bytes_recv,
            'performance_data': perf_data,
            'qos_level': self.qos,
            'packet_loss_data': {
                'expected_messages': len(self.expected_messages),
                'received_messages': len(self.received_messages),
                'lost_messages': list(final_lost_messages),
                'lost_count': len(final_lost_messages),
                'duplicate_count': len(self.duplicate_messages),
                'out_of_order_count': self.out_of_order_count,
                'delivery_confirmations': len(self.delivery_confirmations)
            }
        }
        
        # Generate results
        self.results.process_results(test_data)
        
        # Display results
        self.results.display_results()
        
        # Display enhanced analysis
        self._display_enhanced_analysis()
        
        # Save enhanced plots and reports
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.plotter.save_plots(f"mqtt_performance_qos{self.qos}_{timestamp}.png")
        
        # Save detailed report to output folder
        report_filename = os.path.join(self.output_folder, f"mqtt_report_qos{self.qos}_{timestamp}.txt")
        self.results.save_report(report_filename)
        
        print(f"\n📁 Enhanced output files generated in folder: {self.output_folder}")
        
    def _display_enhanced_analysis(self):
        """Display enhanced analysis with network metrics"""
        print("\n" + "="*70)
        print(f"ENHANCED QoS {self.qos} ANALYSIS")
        print("="*70)
        
        with self.stats_lock:
            lost_messages = self.expected_messages - self.received_messages
            
            print(f"QoS Level: {self.qos}")
            print(f"Expected Messages: {len(self.expected_messages)}")
            print(f"Received Messages: {len(self.received_messages)}")
            print(f"Lost Messages: {len(lost_messages)}")
            print(f"Success Rate: {(len(self.received_messages) / len(self.expected_messages) * 100) if self.expected_messages else 0:.2f}%")
            
            # Enhanced metrics
            print(f"\nENHANCED METRICS:")
            print(f"  Application Bytes Sent: {self.total_bytes_sent:,} bytes")
            print(f"  Application Bytes Received: {self.total_bytes_received:,} bytes")
            
            if self.network_start_stats and self.network_end_stats:
                net_sent = self.network_end_stats['bytes_sent'] - self.network_start_stats['bytes_sent']
                net_recv = self.network_end_stats['bytes_recv'] - self.network_start_stats['bytes_recv']
                print(f"  Network Bytes Sent: {net_sent:,} bytes")
                print(f"  Network Bytes Received: {net_recv:,} bytes")
                
                # Calculate overhead
                if self.total_bytes_sent > 0:
                    overhead_ratio = (net_sent / self.total_bytes_sent) if self.total_bytes_sent > 0 else 0
                    print(f"  Network Overhead Ratio: {overhead_ratio:.2f}x")
        
        print("="*70)
        
    def stop(self):
        """Stop the test gracefully"""
        print("Stopping enhanced test...")
        self.test_active = False
        
        if self.performance_monitor:
            self.performance_monitor.stop_monitoring()
            
        if self.plotter:
            self.plotter.stop_plotting()
            
    def cleanup(self):
        """Enhanced cleanup with output folder management"""
        if self.client:
            self.client.loop_stop()
            self.client.disconnect()
            
        if self.performance_monitor:
            self.performance_monitor.cleanup()
            
        if self.plotter:
            self.plotter.cleanup()
            
        print(f"Enhanced cleanup completed. All files saved to: {self.output_folder}")
        
    def get_qos_statistics(self):
        """Get enhanced QoS statistics"""
        with self.stats_lock:
            lost_messages = self.expected_messages - self.received_messages
            
            return {
                'qos_level': self.qos,
                'expected_count': len(self.expected_messages),
                'received_count': len(self.received_messages),
                'lost_count': len(lost_messages),
                'duplicate_count': len(self.duplicate_messages),
                'out_of_order_count': self.out_of_order_count,
                'confirmation_count': len(self.delivery_confirmations),
                'confirmed_sent_count': self.confirmed_sent_count,
                'packet_loss_rate': (len(lost_messages) / len(self.expected_messages)) * 100 if self.expected_messages else 0,
                'success_rate': (len(self.received_messages) / len(self.expected_messages)) * 100 if self.expected_messages else 0,
                'total_bytes_sent': self.total_bytes_sent,
                'total_bytes_received': self.total_bytes_received,
                'network_bytes_sent': (self.network_end_stats['bytes_sent'] - self.network_start_stats['bytes_sent']) if self.network_start_stats and self.network_end_stats else 0,
                'network_bytes_received': (self.network_end_stats['bytes_recv'] - self.network_start_stats['bytes_recv']) if self.network_start_stats and self.network_end_stats else 0
            }
