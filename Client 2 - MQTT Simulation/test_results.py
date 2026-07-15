# test_results.py - Enhanced with QoS and Packet Loss Analysis
import json
from datetime import datetime

class TestResults:
    def __init__(self):
        """Initialize test results processor with QoS and packet loss support"""
        self.results_data = {}
        
    def process_results(self, test_data):
        """Process raw test data into formatted results with QoS and packet loss analysis"""
        duration = test_data['duration']
        sent_count = test_data['sent_count']
        received_count = test_data['received_count']
        confirmed_sent_count = test_data.get('confirmed_sent_count', sent_count)
        latencies = test_data['latencies']
        total_bytes_sent = test_data['total_bytes_sent']
        total_bytes_received = test_data['total_bytes_received']
        performance_data = test_data['performance_data']
        qos_level = test_data.get('qos_level', 0)
        packet_loss_data = test_data.get('packet_loss_data', {})
        
        # Calculate latency metrics
        if latencies:
            avg_latency = sum(latencies) / len(latencies)
            min_latency = min(latencies)
            max_latency = max(latencies)
            
            # Calculate percentiles
            sorted_latencies = sorted(latencies)
            p50 = sorted_latencies[int(len(sorted_latencies) * 0.5)]
            p95 = sorted_latencies[int(len(sorted_latencies) * 0.95)]
            p99 = sorted_latencies[int(len(sorted_latencies) * 0.99)]
            
            # Calculate jitter (latency variation)
            if len(latencies) > 1:
                jitter = sum(abs(latencies[i] - latencies[i-1]) for i in range(1, len(latencies))) / (len(latencies) - 1)
            else:
                jitter = 0
        else:
            avg_latency = min_latency = max_latency = p50 = p95 = p99 = jitter = 0
            
        # Calculate throughput metrics
        throughput_msg_per_sec = received_count / duration if duration > 0 else 0
        throughput_sent_bps = (total_bytes_sent * 8) / duration if duration > 0 else 0
        throughput_recv_bps = (total_bytes_received * 8) / duration if duration > 0 else 0
        
        # Calculate packet loss (traditional method)
        packet_loss_count = sent_count - received_count
        packet_loss_percentage = (packet_loss_count / sent_count) * 100 if sent_count > 0 else 0
        success_rate = 100 - packet_loss_percentage
        
        # Enhanced packet loss analysis from packet_loss_data
        expected_messages = packet_loss_data.get('expected_messages', sent_count)
        received_messages = packet_loss_data.get('received_messages', received_count)
        lost_count = packet_loss_data.get('lost_count', packet_loss_count)
        duplicate_count = packet_loss_data.get('duplicate_count', 0)
        out_of_order_count = packet_loss_data.get('out_of_order_count', 0)
        delivery_confirmations = packet_loss_data.get('delivery_confirmations', 0)
        
        # Calculate enhanced packet loss rate
        enhanced_loss_rate = (lost_count / expected_messages) * 100 if expected_messages > 0 else 0
        
        # Calculate delivery confirmation rate (for QoS 1,2)
        if qos_level >= 1:
            confirmation_rate = (confirmed_sent_count / sent_count) * 100 if sent_count > 0 else 0
        else:
            confirmation_rate = 100  # QoS 0 doesn't have confirmations
        
        # QoS-specific quality metrics
        qos_quality_score = self._calculate_qos_quality_score(
            qos_level, enhanced_loss_rate, duplicate_count, 
            out_of_order_count, confirmation_rate
        )
        
        # Store processed results with enhanced data
        self.results_data = {
            'test_info': {
                'duration': duration,
                'sent_count': sent_count,
                'received_count': received_count,
                'confirmed_sent_count': confirmed_sent_count,
                'qos_level': qos_level,
                'timestamp': datetime.now().isoformat()
            },
            'latency_metrics': {
                'average_ms': avg_latency * 1000,
                'minimum_ms': min_latency * 1000,
                'maximum_ms': max_latency * 1000,
                'percentile_50_ms': p50 * 1000,
                'percentile_95_ms': p95 * 1000,
                'percentile_99_ms': p99 * 1000,
                'jitter_ms': jitter * 1000,
                'latency_stability': self._calculate_latency_stability(latencies)
            },
            'throughput_metrics': {
                'messages_per_sec': throughput_msg_per_sec,
                'sent_bps': throughput_sent_bps,
                'sent_kbps': throughput_sent_bps / 1024,
                'received_bps': throughput_recv_bps,
                'received_kbps': throughput_recv_bps / 1024,
                'total_bytes_sent': total_bytes_sent,
                'total_bytes_received': total_bytes_received,
                'efficiency_ratio': (total_bytes_received / total_bytes_sent) if total_bytes_sent > 0 else 0
            },
            'reliability_metrics': {
                'packet_loss_count': packet_loss_count,
                'packet_loss_percentage': packet_loss_percentage,
                'enhanced_loss_count': lost_count,
                'enhanced_loss_percentage': enhanced_loss_rate,
                'success_rate': success_rate,
                'duplicate_count': duplicate_count,
                'duplicate_percentage': (duplicate_count / received_messages) * 100 if received_messages > 0 else 0,
                'out_of_order_count': out_of_order_count,
                'out_of_order_percentage': (out_of_order_count / received_messages) * 100 if received_messages > 0 else 0
            },
            'qos_metrics': {
                'qos_level': qos_level,
                'delivery_confirmations': delivery_confirmations,
                'confirmation_rate': confirmation_rate,
                'qos_quality_score': qos_quality_score,
                'expected_behavior': self._get_qos_expected_behavior(qos_level),
                'compliance_status': self._check_qos_compliance(qos_level, enhanced_loss_rate, duplicate_count)
            },
            'performance_metrics': performance_data
        }
        
    def _calculate_qos_quality_score(self, qos_level, loss_rate, duplicate_count, 
                                   out_of_order_count, confirmation_rate):
        """Calculate a quality score based on QoS level and metrics"""
        base_score = 100
        
        if qos_level == 0:
            # QoS 0: Focus on speed, some loss acceptable
            score = base_score - (loss_rate * 0.5)  # Loss penalty reduced
        elif qos_level == 1:
            # QoS 1: At least once delivery, duplicates acceptable
            score = base_score - (loss_rate * 2.0) - (duplicate_count * 0.1)
            score -= (100 - confirmation_rate) * 0.5  # Confirmation penalty
        elif qos_level == 2:
            # QoS 2: Exactly once, no duplicates allowed
            score = base_score - (loss_rate * 3.0) - (duplicate_count * 1.0)
            score -= (100 - confirmation_rate) * 0.8  # Higher confirmation penalty
            score -= out_of_order_count * 0.2  # Order penalty
        
        return max(0, min(100, score))
        
    def _get_qos_expected_behavior(self, qos_level):
        """Get expected behavior description for QoS level"""
        behaviors = {
            0: "At most once delivery - fire and forget, no guarantees",
            1: "At least once delivery - guaranteed delivery, possible duplicates", 
            2: "Exactly once delivery - guaranteed delivery, no duplicates"
        }
        return behaviors.get(qos_level, "Unknown QoS level")
        
    def _check_qos_compliance(self, qos_level, loss_rate, duplicate_count):
        """Check if test results comply with QoS expectations"""
        if qos_level == 0:
            return "COMPLIANT" if loss_rate <= 50 else "NON_COMPLIANT"  # Allow up to 50% loss for QoS 0
        elif qos_level == 1:
            return "COMPLIANT" if loss_rate <= 5 else "NON_COMPLIANT"   # Max 5% loss for QoS 1
        elif qos_level == 2:
            # QoS 2 should have minimal loss and no duplicates
            if loss_rate <= 1 and duplicate_count == 0:
                return "COMPLIANT"
            else:
                return "NON_COMPLIANT"
        return "UNKNOWN"
        
    def _calculate_latency_stability(self, latencies):
        """Calculate latency stability metric (coefficient of variation)"""
        if not latencies or len(latencies) < 2:
            return 100  # Perfect stability for single or no measurements
            
        avg = sum(latencies) / len(latencies)
        if avg == 0:
            return 100
            
        variance = sum((l - avg) ** 2 for l in latencies) / len(latencies)
        std_dev = variance ** 0.5
        cv = (std_dev / avg) * 100  # Coefficient of variation
        
        # Convert to stability score (lower CV = higher stability)
        stability = max(0, 100 - cv)
        return stability
        
    def display_results(self):
        """Display formatted test results with QoS and packet loss analysis"""
        if not self.results_data:
            print("No results data available")
            return
            
        print("\n" + "="*70)
        print("MQTT PERFORMANCE TEST RESULTS - ENHANCED WITH QoS ANALYSIS")
        print("="*70)
        
        # Test Information with QoS
        test_info = self.results_data['test_info']
        print(f"Test Duration: {test_info['duration']:.2f} seconds")
        print(f"QoS Level: {test_info['qos_level']}")
        print(f"Messages Sent: {test_info['sent_count']}")
        print(f"Messages Received: {test_info['received_count']}")
        if test_info['qos_level'] >= 1:
            print(f"Send Confirmations: {test_info['confirmed_sent_count']}")
        print(f"Test Completed: {test_info['timestamp']}")
        print()
        
        # QoS Metrics
        qos_metrics = self.results_data['qos_metrics']
        print("QoS COMPLIANCE ANALYSIS:")
        print(f"  QoS Level: {qos_metrics['qos_level']}")
        print(f"  Expected Behavior: {qos_metrics['expected_behavior']}")
        print(f"  Compliance Status: {qos_metrics['compliance_status']}")
        print(f"  QoS Quality Score: {qos_metrics['qos_quality_score']:.1f}/100")
        if qos_metrics.get('confirmation_rate') < 100:
            print(f"  Delivery Confirmation Rate: {qos_metrics['confirmation_rate']:.2f}%")
        print()
        
        # Enhanced Reliability Metrics
        reliability = self.results_data['reliability_metrics']
        print("ENHANCED RELIABILITY ANALYSIS:")
        print(f"  Basic Packet Loss: {reliability['packet_loss_count']} messages ({reliability['packet_loss_percentage']:.2f}%)")
        print(f"  Enhanced Packet Loss: {reliability['enhanced_loss_count']} messages ({reliability['enhanced_loss_percentage']:.3f}%)")
        print(f"  Success Rate: {reliability['success_rate']:.2f}%")
        
        if reliability['duplicate_count'] > 0:
            print(f"  Duplicate Messages: {reliability['duplicate_count']} ({reliability['duplicate_percentage']:.2f}%)")
            if qos_metrics['qos_level'] == 0:
                print("    ⚠️  Unexpected duplicates for QoS 0")
            elif qos_metrics['qos_level'] == 1:
                print("    ✓  Duplicates are acceptable for QoS 1")
            elif qos_metrics['qos_level'] == 2:
                print("    ❌ Duplicates should not occur with QoS 2")
                
        if reliability['out_of_order_count'] > 0:
            print(f"  Out-of-Order Messages: {reliability['out_of_order_count']} ({reliability['out_of_order_percentage']:.2f}%)")
        print()
        
        # Latency Metrics with Stability
        latency = self.results_data['latency_metrics']
        print("LATENCY ANALYSIS:")
        print(f"  Average Latency: {latency['average_ms']:.2f} ms")
        print(f"  Minimum Latency: {latency['minimum_ms']:.2f} ms")
        print(f"  Maximum Latency: {latency['maximum_ms']:.2f} ms")
        print(f"  Jitter (avg variation): {latency['jitter_ms']:.2f} ms")
        print(f"  Latency Stability: {latency['latency_stability']:.1f}%")
        print(f"  50th Percentile: {latency['percentile_50_ms']:.2f} ms")
        print(f"  95th Percentile: {latency['percentile_95_ms']:.2f} ms")
        print(f"  99th Percentile: {latency['percentile_99_ms']:.2f} ms")
        print()
        
        # Throughput Metrics with Efficiency
        throughput = self.results_data['throughput_metrics']
        print("THROUGHPUT ANALYSIS:")
        print(f"  Message Throughput: {throughput['messages_per_sec']:.2f} messages/sec")
        print(f"  Sent Data Rate: {throughput['sent_bps']:.2f} bps ({throughput['sent_kbps']:.2f} Kbps)")
        print(f"  Received Data Rate: {throughput['received_bps']:.2f} bps ({throughput['received_kbps']:.2f} Kbps)")
        print(f"  Data Efficiency: {throughput['efficiency_ratio']:.3f} (received/sent ratio)")
        print(f"  Total Bytes Sent: {throughput['total_bytes_sent']:,} bytes")
        print(f"  Total Bytes Received: {throughput['total_bytes_received']:,} bytes")
        print()
        
        # Performance Impact Analysis
        self._display_performance_impact_analysis()
        
        # QoS Recommendations
        self._display_qos_recommendations()
        
        print("="*70)
        
    def _display_performance_impact_analysis(self):
        """Display performance impact analysis"""
        perf_data = self.results_data.get('performance_metrics', {})
        qos_level = self.results_data['test_info']['qos_level']
        
        print("PERFORMANCE IMPACT ANALYSIS:")
        
        if 'mqtt_cpu' in perf_data:
            mqtt_cpu = perf_data['mqtt_cpu']
            print(f"  MQTT Process CPU Usage:")
            print(f"    Average: {mqtt_cpu['average']:.2f}%")
            print(f"    Maximum: {mqtt_cpu['maximum']:.2f}%")
            
            # QoS-specific CPU analysis
            if qos_level == 0:
                print(f"    QoS 0 Impact: Minimal overhead (fire-and-forget)")
            elif qos_level == 1:
                print(f"    QoS 1 Impact: Moderate overhead (acknowledgments)")
            elif qos_level == 2:
                print(f"    QoS 2 Impact: Higher overhead (4-way handshake)")
                
        if 'process_memory' in perf_data:
            proc_mem = perf_data['process_memory']
            print(f"  MQTT Process Memory:")
            print(f"    Average: {proc_mem['average']:.2f} MB")
            print(f"    Maximum: {proc_mem['maximum']:.2f} MB")
            
            # Memory impact by QoS
            if qos_level >= 1:
                print(f"    QoS {qos_level} Memory Impact: Higher due to message queuing")
        
        print()
        
    def _display_qos_recommendations(self):
        """Display QoS-specific recommendations"""
        qos_metrics = self.results_data['qos_metrics']
        reliability = self.results_data['reliability_metrics']
        latency = self.results_data['latency_metrics']
        
        print("QoS RECOMMENDATIONS:")
        
        current_qos = qos_metrics['qos_level']
        loss_rate = reliability['enhanced_loss_percentage']
        duplicate_rate = reliability['duplicate_percentage']
        avg_latency = latency['average_ms']
        
        if current_qos == 0:
            if loss_rate > 10:
                print("  ⚠️  High packet loss detected. Consider QoS 1 for better reliability.")
            elif loss_rate < 1:
                print("  ✓  QoS 0 performing well with minimal loss.")
            else:
                print("  ✓  QoS 0 acceptable for fire-and-forget scenarios.")
                
        elif current_qos == 1:
            if loss_rate > 5:
                print("  ⚠️  Unexpected high loss for QoS 1. Check broker configuration.")
            if duplicate_rate > 10:
                print("  ⚠️  High duplicate rate. Application should handle duplicates.")
            if loss_rate < 0.1 and duplicate_rate < 1:
                print("  💡 Low loss/duplicates. QoS 2 might provide exactly-once delivery.")
            else:
                print("  ✓  QoS 1 providing reliable delivery with acceptable duplicates.")
                
        elif current_qos == 2:
            if loss_rate > 1:
                print("  ❌ Unexpected loss for QoS 2. Check broker and network.")
            if duplicate_rate > 0:
                print("  ❌ Duplicates detected with QoS 2. This violates exactly-once guarantee.")
            if avg_latency > 100:
                print("  ⚠️  High latency with QoS 2. Consider QoS 1 for better performance.")
            else:
                print("  ✓  QoS 2 providing exactly-once delivery as expected.")
        
        # General recommendations
        print(f"\n  Performance vs Reliability Trade-off:")
        print(f"    QoS 0: Fastest ({avg_latency * 0.8:.1f}ms est.) - No guarantees")
        print(f"    QoS 1: Moderate ({avg_latency:.1f}ms) - At least once")
        print(f"    QoS 2: Slowest ({avg_latency * 1.3:.1f}ms est.) - Exactly once")
        print()
        
    def save_report(self, filename):
        """Save detailed report to file with QoS and packet loss analysis"""
        if not self.results_data:
            print("No results data to save")
            return False
            
        try:
            # Create detailed report
            report_content = self._generate_detailed_report()
            
            # Save to text file
            with open(filename, 'w') as f:
                f.write(report_content)
                
            # Also save raw data as JSON
            json_filename = filename.replace('.txt', '.json')
            with open(json_filename, 'w') as f:
                json.dump(self.results_data, f, indent=2)
                
            print(f"Enhanced detailed report saved to: {filename}")
            print(f"Raw data saved to: {json_filename}")
            return True
            
        except Exception as e:
            print(f"Error saving report: {e}")
            return False
            
    def _generate_detailed_report(self):
        """Generate detailed text report with QoS and packet loss analysis"""
        report = []
        report.append("MQTT PERFORMANCE TEST - ENHANCED DETAILED REPORT")
        report.append("=" * 70)
        report.append(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append("")
        
        # Test Summary with QoS
        test_info = self.results_data['test_info']
        report.append("TEST SUMMARY:")
        report.append(f"  Duration: {test_info['duration']:.2f} seconds")
        report.append(f"  QoS Level: {test_info['qos_level']}")
        report.append(f"  Messages Sent: {test_info['sent_count']:,}")
        report.append(f"  Messages Received: {test_info['received_count']:,}")
        if test_info['qos_level'] >= 1:
            report.append(f"  Send Confirmations: {test_info['confirmed_sent_count']:,}")
        report.append(f"  Completion Time: {test_info['timestamp']}")
        report.append("")
        
        # QoS Analysis
        qos_metrics = self.results_data['qos_metrics']
        report.append("QoS COMPLIANCE ANALYSIS:")
        report.append(f"  QoS Level: {qos_metrics['qos_level']}")
        report.append(f"  Expected Behavior: {qos_metrics['expected_behavior']}")
        report.append(f"  Compliance Status: {qos_metrics['compliance_status']}")
        report.append(f"  Quality Score: {qos_metrics['qos_quality_score']:.1f}/100")
        report.append(f"  Delivery Confirmations: {qos_metrics['delivery_confirmations']}")
        report.append(f"  Confirmation Rate: {qos_metrics['confirmation_rate']:.2f}%")
        report.append("")
        
        # Enhanced Reliability Analysis
        reliability = self.results_data['reliability_metrics']
        report.append("ENHANCED RELIABILITY ANALYSIS:")
        report.append(f"  Basic Packet Loss: {reliability['packet_loss_count']} messages ({reliability['packet_loss_percentage']:.3f}%)")
        report.append(f"  Enhanced Packet Loss: {reliability['enhanced_loss_count']} messages ({reliability['enhanced_loss_percentage']:.3f}%)")
        report.append(f"  Success Rate: {reliability['success_rate']:.3f}%")
        report.append(f"  Duplicate Messages: {reliability['duplicate_count']} ({reliability['duplicate_percentage']:.3f}%)")
        report.append(f"  Out-of-Order Messages: {reliability['out_of_order_count']} ({reliability['out_of_order_percentage']:.3f}%)")
        report.append("")
        
        # Detailed Latency Analysis
        latency = self.results_data['latency_metrics']
        report.append("DETAILED LATENCY ANALYSIS:")
        report.append(f"  Average: {latency['average_ms']:.3f} ms")
        report.append(f"  Minimum: {latency['minimum_ms']:.3f} ms")
        report.append(f"  Maximum: {latency['maximum_ms']:.3f} ms")
        report.append(f"  Jitter: {latency['jitter_ms']:.3f} ms")
        report.append(f"  Stability Score: {latency['latency_stability']:.1f}%")
        report.append(f"  Median (P50): {latency['percentile_50_ms']:.3f} ms")
        report.append(f"  95th Percentile: {latency['percentile_95_ms']:.3f} ms")
        report.append(f"  99th Percentile: {latency['percentile_99_ms']:.3f} ms")
        report.append("")
        
        # Detailed Throughput Analysis
        throughput = self.results_data['throughput_metrics']
        report.append("DETAILED THROUGHPUT ANALYSIS:")
        report.append(f"  Message Rate: {throughput['messages_per_sec']:.3f} msg/sec")
        report.append(f"  Sent Bandwidth: {throughput['sent_kbps']:.3f} Kbps")
        report.append(f"  Received Bandwidth: {throughput['received_kbps']:.3f} Kbps")
        report.append(f"  Data Efficiency: {throughput['efficiency_ratio']:.3f}")
        report.append(f"  Total Data Sent: {throughput['total_bytes_sent']:,} bytes")
        report.append(f"  Total Data Received: {throughput['total_bytes_received']:,} bytes")
        report.append("")
        
        # Performance Details
        perf_data = self.results_data.get('performance_metrics', {})
        if perf_data:
            report.append("PERFORMANCE DETAILS:")
            
            if 'mqtt_cpu' in perf_data:
                mqtt_cpu = perf_data['mqtt_cpu']
                report.append(f"  MQTT Process CPU: {mqtt_cpu['average']:.2f}% avg, {mqtt_cpu['maximum']:.2f}% max")
                
            if 'process_memory' in perf_data:
                proc_mem = perf_data['process_memory']
                report.append(f"  MQTT Process Memory: {proc_mem['average']:.2f} MB avg, {proc_mem['maximum']:.2f} MB max")
                
            if 'cpu' in perf_data:
                cpu = perf_data['cpu']
                report.append(f"  System CPU: {cpu['average']:.2f}% avg, {cpu['maximum']:.2f}% max")
                
            if 'memory' in perf_data:
                memory = perf_data['memory']
                report.append(f"  System Memory: {memory['average']:.2f}% avg, {memory['maximum']:.2f}% max")
                
            report.append("")
            
        report.append("END OF ENHANCED REPORT")
        report.append("=" * 70)
        
        return "\n".join(report)
        
    def get_results_summary(self):
        """Get results summary for API or integration with QoS data"""
        if not self.results_data:
            return None
            
        reliability = self.results_data['reliability_metrics']
        qos_metrics = self.results_data['qos_metrics']
        
        return {
            'success': reliability['success_rate'] > 95,
            'qos_level': qos_metrics['qos_level'],
            'qos_compliant': qos_metrics['compliance_status'] == 'COMPLIANT',
            'qos_quality_score': qos_metrics['qos_quality_score'],
            'avg_latency_ms': self.results_data['latency_metrics']['average_ms'],
            'throughput_msg_per_sec': self.results_data['throughput_metrics']['messages_per_sec'],
            'packet_loss_percent': reliability['enhanced_loss_percentage'],
            'duplicate_count': reliability['duplicate_count'],
            'out_of_order_count': reliability['out_of_order_count'],
            'test_duration': self.results_data['test_info']['duration'],
            'confirmation_rate': qos_metrics['confirmation_rate']
        }
