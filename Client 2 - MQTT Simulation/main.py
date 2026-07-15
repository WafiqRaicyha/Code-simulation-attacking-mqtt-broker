# main.py - Enhanced with Output Folder Management
from mqtt_performance_tester import MQTTPerformanceTester
from config import MQTTConfig, TestConfig, get_qos_config, get_qos_thresholds, EXAMPLE_CONFIGS
import sys
import argparse
import threading
import matplotlib
import os
from datetime import datetime

# Set matplotlib backend early for thread safety
if not os.environ.get('DISPLAY'):
    matplotlib.use('Agg')

def print_qos_info():
    """Print information about QoS levels"""
    print("\nMQTT QoS (Quality of Service) Levels:")
    print("="*50)
    print("QoS 0 - At Most Once (Fire and Forget)")
    print("  • Fastest delivery")
    print("  • No delivery guarantees")
    print("  • Possible message loss")
    print("  • No duplicates")
    print("  • Best for: Sensor data, frequent updates")
    print()
    print("QoS 1 - At Least Once")
    print("  • Guaranteed delivery")
    print("  • Possible duplicates")
    print("  • Acknowledgment required")
    print("  • Best for: Important notifications, commands")
    print()
    print("QoS 2 - Exactly Once")
    print("  • Guaranteed delivery")
    print("  • No duplicates")
    print("  • 4-way handshake (highest overhead)")
    print("  • Best for: Critical commands, financial transactions")
    print("="*50)

def select_qos_level():
    """Interactive QoS level selection"""
    print_qos_info()
    
    while True:
        try:
            qos = int(input("\nSelect QoS level (0, 1, or 2): "))
            if qos in [0, 1, 2]:
                return qos
            else:
                print("❌ Invalid QoS level. Please enter 0, 1, or 2.")
        except ValueError:
            print("❌ Please enter a valid number (0, 1, or 2).")
        except KeyboardInterrupt:
            print("\n❌ Cancelled by user")
            sys.exit(0)

def select_test_scenario():
    """Interactive test scenario selection"""
    print("\nAvailable Test Scenarios:")
    print("="*40)
    
    scenarios = list(TestConfig.SCENARIOS.keys())
    for i, scenario in enumerate(scenarios, 1):
        config = TestConfig.SCENARIOS[scenario]
        print(f"{i}. {scenario}")
        print(f"   {config.get('description', 'No description')}")
        if 'qos' in config:
            print(f"   QoS: {config['qos']}, Messages: {config['message_count']}, Timeout: {config['timeout']}s")
        print()
    
    while True:
        try:
            choice = int(input(f"Select scenario (1-{len(scenarios)}): "))
            if 1 <= choice <= len(scenarios):
                return scenarios[choice - 1]
            else:
                print(f"❌ Please enter a number between 1 and {len(scenarios)}.")
        except ValueError:
            print("❌ Please enter a valid number.")
        except KeyboardInterrupt:
            print("\n❌ Cancelled by user")
            sys.exit(0)

def create_custom_config():
    """Create custom configuration interactively"""
    print("\nCreating Custom Configuration:")
    print("="*40)
    
    try:
        # Basic settings
        broker = input(f"Broker IP [{MQTTConfig.BROKER_HOST}]: ").strip() or MQTTConfig.BROKER_HOST
        
        try:
            port = int(input(f"Broker Port [{MQTTConfig.BROKER_PORT}]: ") or MQTTConfig.BROKER_PORT)
        except ValueError:
            port = MQTTConfig.BROKER_PORT
        
        topic = input(f"Topic [{MQTTConfig.TOPIC}]: ").strip() or MQTTConfig.TOPIC
        
        # QoS selection
        qos = select_qos_level()
        
        # Test parameters
        try:
            message_count = int(input("Number of messages [1000000]: ") or 1000000)
            message_delay = float(input("Delay between messages in seconds [0.01]: ") or 0.01)
            timeout = int(input("Test timeout in seconds [90]: ") or 90)
        except ValueError:
            print("Using default values for invalid inputs.")
            message_count = 1000000
            message_delay = 0.01
            timeout = 90
        
        return {
            'broker': broker,
            'port': port,
            'topic': topic,
            'qos': qos,
            'message_count': message_count,
            'message_delay': message_delay,
            'timeout': timeout
        }
    except KeyboardInterrupt:
        print("\n❌ Configuration cancelled by user")
        sys.exit(0)

def run_single_test(config, test_name=""):
    """Run a single MQTT performance test with enhanced output management"""
    print(f"\n🔄 {'Testing ' + test_name if test_name else 'Running enhanced test'}...")
    
    # Display test configuration
    print(f"📋 Enhanced Configuration:")
    print(f"   Broker: {config['broker']}:{config['port']}")
    print(f"   Topic: {config['topic']}")
    print(f"   QoS Level: {config['qos']}")
    print(f"   Messages: {config['message_count']}")
    print(f"   Message Delay: {config['message_delay']}s")
    print(f"   Timeout: {config['timeout']}s")
    
    # Display QoS-specific expectations
    try:
        qos_config = get_qos_config(config['qos'])
        thresholds = get_qos_thresholds(config['qos'])
        print(f"\n🎯 QoS {config['qos']} Expectations:")
        print(f"   {qos_config['description']}")
        print(f"   Max acceptable latency: {thresholds['max_acceptable_latency_ms']}ms")
        print(f"   Max acceptable loss: {thresholds['max_acceptable_loss_percent']}%")
    except Exception as e:
        print(f"Warning: Could not load QoS configuration: {e}")
    
    print("="*70)
    
    # Create and run enhanced tester
    tester = MQTTPerformanceTester(config)
    
    try:
        print(f"\n🔄 Starting Enhanced MQTT Performance Test...")
        print(f"📁 Output folder: {tester.output_folder}")
        success = tester.run_test()
        
        if success:
            print(f"\n✅ {'Test ' + test_name if test_name else 'Enhanced test'} completed successfully!")
            
            # Get enhanced QoS statistics
            try:
                qos_stats = tester.get_qos_statistics()
                
                # Check compliance with QoS expectations
                print(f"\n📊 Enhanced QoS {config['qos']} Compliance Check:")
                loss_rate = qos_stats['packet_loss_rate']
                success_rate = qos_stats['success_rate']
                
                try:
                    thresholds = get_qos_thresholds(config['qos'])
                    if loss_rate <= thresholds['max_acceptable_loss_percent']:
                        print(f"   ✅ Packet loss: {loss_rate:.2f}% (within {thresholds['max_acceptable_loss_percent']}% threshold)")
                    else:
                        print(f"   ❌ Packet loss: {loss_rate:.2f}% (exceeds {thresholds['max_acceptable_loss_percent']}% threshold)")
                        
                    if success_rate >= thresholds['min_acceptable_success_rate']:
                        print(f"   ✅ Success rate: {success_rate:.2f}% (above {thresholds['min_acceptable_success_rate']}% threshold)")
                    else:
                        print(f"   ❌ Success rate: {success_rate:.2f}% (below {thresholds['min_acceptable_success_rate']}% threshold)")
                        
                    # Enhanced metrics display
                    print(f"\n📈 Enhanced Metrics:")
                    print(f"   Application Data Sent: {qos_stats['total_bytes_sent']:,} bytes")
                    print(f"   Application Data Received: {qos_stats['total_bytes_received']:,} bytes")
                    print(f"   Network Data Sent: {qos_stats['network_bytes_sent']:,} bytes")
                    print(f"   Network Data Received: {qos_stats['network_bytes_received']:,} bytes")
                    
                    # Calculate efficiency
                    if qos_stats['network_bytes_sent'] > 0:
                        efficiency = (qos_stats['total_bytes_sent'] / qos_stats['network_bytes_sent']) * 100
                        print(f"   Network Efficiency: {efficiency:.1f}%")
                        
                except Exception as e:
                    print(f"   Warning: Could not check thresholds: {e}")
                
                # Enhanced output summary
                print(f"\n📁 Enhanced Output Files Generated:")
                print(f"   📊 Real-time performance graphs (individual & combined)")
                print(f"   📋 Detailed CSV log with enhanced metrics")
                print(f"   📄 Comprehensive analysis report")
                print(f"   📈 Enhanced summary statistics")
                print(f"   🔍 Raw data (JSON format)")
                print(f"   📂 All files saved in: {tester.output_folder}")
                
                return qos_stats
                
            except Exception as e:
                print(f"Warning: Could not get enhanced QoS statistics: {e}")
                return None
        else:
            print(f"\n❌ {'Test ' + test_name if test_name else 'Enhanced test'} failed or incomplete!")
            return None
            
    except KeyboardInterrupt:
        print(f"\n\n⛔ {'Test ' + test_name if test_name else 'Enhanced test'} interrupted by user")
        tester.stop()
        return None
    except Exception as e:
        print(f"\n❌ Error during {'test ' + test_name if test_name else 'enhanced test'}: {e}")
        tester.stop()
        return None
    finally:
        # Enhanced cleanup
        try:
            tester.cleanup()
        except Exception as e:
            print(f"Warning during enhanced cleanup: {e}")

def run_qos_comparison_test(base_config):
    """Run enhanced comparison test across all QoS levels"""
    print("\n" + "="*60)
    print("RUNNING ENHANCED QoS COMPARISON TEST")
    print("="*60)
    
    # Create master output folder for comparison
    master_folder = f"mqtt_qos_comparison_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
    if not os.path.exists(master_folder):
        os.makedirs(master_folder)
    
    print(f"📁 Master comparison folder: {master_folder}")
    
    results = {}
    
    for qos_level in [0, 1, 2]:
        # Create config for this QoS level
        config = base_config.copy()
        config['qos'] = qos_level
        config['topic'] = f"{base_config['topic']}/qos{qos_level}"
        
        # Adjust parameters based on QoS level for better success rates
        if qos_level == 1:
            config['timeout'] = int(config['timeout'] * 1.5)
        elif qos_level == 2:
            config['timeout'] = int(config['timeout'] * 2.0)
            config['message_count'] = int(config['message_count'] * 0.7)
        
        # Run test
        result = run_single_test(config, f"QoS {qos_level}")
        results[qos_level] = result
        
        # Small delay between tests
        if qos_level < 2:
            import time
            print("Waiting 3 seconds before next test...")
            time.sleep(3)
    
    # Generate comparison report
    _generate_comparison_report(results, master_folder)
    
    # Display comparison results
    print_enhanced_qos_comparison_results(results)
    
    print(f"\n📁 All comparison results saved in: {master_folder}")
    return results

def _generate_comparison_report(results, output_folder):
    """Generate comprehensive comparison report"""
    try:
        report_filename = os.path.join(output_folder, f"qos_comparison_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        
        with open(report_filename, 'w') as f:
            f.write("MQTT QoS COMPARISON REPORT\n")
            f.write("=" * 60 + "\n")
            f.write(f"Generated: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n\n")
            
            # Write detailed comparison
            for qos in [0, 1, 2]:
                f.write(f"QoS {qos} RESULTS:\n")
                f.write("-" * 20 + "\n")
                
                if results.get(qos):
                    data = results[qos]
                    f.write(f"Expected Messages: {data.get('expected_count', 'N/A')}\n")
                    f.write(f"Received Messages: {data.get('received_count', 'N/A')}\n")
                    f.write(f"Lost Messages: {data.get('lost_count', 'N/A')}\n")
                    f.write(f"Success Rate: {data.get('success_rate', 'N/A'):.2f}%\n")
                    f.write(f"Packet Loss Rate: {data.get('packet_loss_rate', 'N/A'):.3f}%\n")
                    f.write(f"Duplicate Messages: {data.get('duplicate_count', 'N/A')}\n")
                    f.write(f"Application Bytes Sent: {data.get('total_bytes_sent', 'N/A'):,}\n")
                    f.write(f"Network Bytes Sent: {data.get('network_bytes_sent', 'N/A'):,}\n")
                else:
                    f.write("TEST FAILED\n")
                f.write("\n")
            
            # Write recommendations
            f.write("RECOMMENDATIONS:\n")
            f.write("=" * 20 + "\n")
            f.write("QoS 0: Best for high-throughput, loss-tolerant applications\n")
            f.write("QoS 1: Best for reliable delivery with duplicate handling\n")
            f.write("QoS 2: Best for critical applications requiring exactly-once delivery\n")
        
        print(f"Comparison report saved to: {report_filename}")
        
    except Exception as e:
        print(f"Error generating comparison report: {e}")

def print_enhanced_qos_comparison_results(results):
    """Print enhanced comparison results for all QoS levels"""
    print("\n" + "="*80)
    print("ENHANCED QoS COMPARISON RESULTS")
    print("="*80)
    
    try:
        print(f"{'Metric':<30} {'QoS 0':<20} {'QoS 1':<20} {'QoS 2':<20}")
        print("-" * 80)
        
        enhanced_metrics = [
            ('Expected Messages', 'expected_count'),
            ('Received Messages', 'received_count'),
            ('Lost Messages', 'lost_count'),
            ('Success Rate %', 'success_rate'),
            ('Packet Loss %', 'packet_loss_rate'),
            ('Duplicate Messages', 'duplicate_count'),
            ('Out-of-Order', 'out_of_order_count'),
            ('App Bytes Sent', 'total_bytes_sent'),
            ('App Bytes Received', 'total_bytes_received'),
            ('Network Bytes Sent', 'network_bytes_sent'),
            ('Network Bytes Received', 'network_bytes_received'),
            ('Confirmations', 'confirmation_count')
        ]
        
        for metric_name, metric_key in enhanced_metrics:
            row = f"{metric_name:<30}"
            for qos in [0, 1, 2]:
                if results.get(qos):
                    value = results[qos].get(metric_key, 'N/A')
                    if metric_key in ['success_rate', 'packet_loss_rate'] and isinstance(value, (int, float)):
                        row += f"{value:<20.2f}"
                    elif metric_key in ['total_bytes_sent', 'total_bytes_received', 'network_bytes_sent', 'network_bytes_received'] and isinstance(value, int):
                        row += f"{value:<20,}"
                    else:
                        row += f"{str(value):<20}"
                else:
                    row += f"{'FAILED':<20}"
            print(row)
        
        print("-" * 80)
        
        # Enhanced Analysis
        print("\nENHANCED QoS COMPARISON ANALYSIS:")
        for qos in [0, 1, 2]:
            if results.get(qos):
                data = results[qos]
                success_rate = data.get('success_rate', 0)
                duplicates = data.get('duplicate_count', 0)
                
                print(f"\nQoS {qos} Enhanced Analysis:")
                if qos == 0:
                    if success_rate > 90:
                        print("  ✅ Excellent performance for fire-and-forget delivery")
                    elif success_rate > 70:
                        print("  ⚠️  Acceptable performance with some loss")
                    else:
                        print("  ❌ High packet loss - consider QoS 1 for reliability")
                elif qos == 1:
                    if success_rate > 95:
                        print("  ✅ Excellent reliable delivery achieved")
                        if duplicates > 0:
                            print(f"  ℹ️  {duplicates} duplicates (normal for QoS 1)")
                    else:
                        print("  ❌ Unexpected delivery issues for QoS 1")
                elif qos == 2:
                    if success_rate > 98 and duplicates == 0:
                        print("  ✅ Perfect exactly-once delivery")
                    else:
                        if success_rate <= 98:
                            print("  ❌ Unexpected delivery issues for QoS 2")
                        if duplicates > 0:
                            print("  ❌ Unexpected duplicates for QoS 2")
                
                # Network efficiency analysis
                if data.get('network_bytes_sent', 0) > 0:
                    efficiency = (data.get('total_bytes_sent', 0) / data.get('network_bytes_sent', 1)) * 100
                    print(f"  📈 Network Efficiency: {efficiency:.1f}%")
            else:
                print(f"\nQoS {qos}: ❌ Test failed")
                
    except Exception as e:
        print(f"Error displaying enhanced comparison results: {e}")

def main():
    """Enhanced main application with output folder management"""
    # Set up argument parser
    parser = argparse.ArgumentParser(description='Enhanced MQTT Performance Tester with QoS Support')
    parser.add_argument('--qos', type=int, choices=[0, 1, 2], help='QoS level (0, 1, or 2)')
    parser.add_argument('--broker', type=str, help='MQTT broker IP address')
    parser.add_argument('--port', type=int, help='MQTT broker port')
    parser.add_argument('--topic', type=str, help='MQTT topic')
    parser.add_argument('--messages', type=int, help='Number of messages to send')
    parser.add_argument('--delay', type=float, help='Delay between messages (seconds)')
    parser.add_argument('--timeout', type=int, help='Test timeout (seconds)')
    parser.add_argument('--scenario', type=str, help='Predefined test scenario')
    parser.add_argument('--compare-qos', action='store_true', help='Run comparison test for all QoS levels')
    parser.add_argument('--interactive', action='store_true', help='Interactive mode')
    parser.add_argument('--no-plots', action='store_true', help='Disable real-time plotting (for headless systems)')
    parser.add_argument('--output-folder', type=str, help='Custom output folder name')
    
    args = parser.parse_args()
    
    print("🚀 ENHANCED MQTT Performance Tester - QoS & Packet Loss Analysis with Output Management")
    print("="*80)
    
    # Handle headless systems
    if args.no_plots or not os.environ.get('DISPLAY'):
        print("ℹ️  Running in headless mode - plots will be saved to files only")
        matplotlib.use('Agg')
    
    try:
        # Determine configuration method
        if args.interactive or len(sys.argv) == 1:
            # Interactive mode
            print("Running in enhanced interactive mode...")
            
            print("\nEnhanced Configuration Options:")
            print("1. Use predefined scenario")
            print("2. Create custom configuration")
            print("3. Run enhanced QoS comparison test")
            
            while True:
                try:
                    choice = int(input("\nSelect option (1-3): "))
                    if choice in [1, 2, 3]:
                        break
                    else:
                        print("❌ Please enter 1, 2, or 3.")
                except ValueError:
                    print("❌ Please enter a valid number.")
                except KeyboardInterrupt:
                    print("\n❌ Cancelled by user")
                    return
            
            if choice == 1:
                scenario_name = select_test_scenario()
                config = TestConfig.SCENARIOS[scenario_name].copy()
                config.update({
                    'broker': MQTTConfig.BROKER_HOST,
                    'port': MQTTConfig.BROKER_PORT,
                    'topic': MQTTConfig.TOPIC
                })
            elif choice == 2:
                config = create_custom_config()
            else:  # choice == 3
                base_config = {
                    'broker': MQTTConfig.BROKER_HOST,
                    'port': MQTTConfig.BROKER_PORT,
                    'topic': MQTTConfig.TOPIC,
                    'message_count': 500,
                    'message_delay': 0.02,
                    'timeout': 60
                }
                run_qos_comparison_test(base_config)
                return
                
        elif args.compare_qos:
            # Enhanced QoS comparison mode
            base_config = {
                'broker': args.broker or MQTTConfig.BROKER_HOST,
                'port': args.port or MQTTConfig.BROKER_PORT,
                'topic': args.topic or MQTTConfig.TOPIC,
                'message_count': args.messages or 500,
                'message_delay': args.delay or 0.02,
                'timeout': args.timeout or 60
            }
            run_qos_comparison_test(base_config)
            return
            
        elif args.scenario:
            # Predefined scenario mode
            if args.scenario in TestConfig.SCENARIOS:
                config = TestConfig.SCENARIOS[args.scenario].copy()
                config.update({
                    'broker': args.broker or MQTTConfig.BROKER_HOST,
                    'port': args.port or MQTTConfig.BROKER_PORT,
                    'topic': args.topic or MQTTConfig.TOPIC
                })
            else:
                print(f"❌ Unknown scenario: {args.scenario}")
                print("Available scenarios:", list(TestConfig.SCENARIOS.keys()))
                return
                
        else:
            # Command line arguments mode
            config = {
                'broker': args.broker or MQTTConfig.BROKER_HOST,
                'port': args.port or MQTTConfig.BROKER_PORT,
                'topic': args.topic or MQTTConfig.TOPIC,
                'qos': args.qos if args.qos is not None else MQTTConfig.QOS_LEVEL,
                'message_count': args.messages or MQTTConfig.MESSAGE_COUNT,
                'message_delay': args.delay or MQTTConfig.MESSAGE_DELAY,
                'timeout': args.timeout or MQTTConfig.TEST_TIMEOUT
            }
        
        # Confirm before starting (interactive mode only)
        if args.interactive or len(sys.argv) == 1:
            try:
                input("\nPress Enter to start the enhanced test (Ctrl+C to cancel)...")
            except KeyboardInterrupt:
                print("\n❌ Cancelled by user")
                return
        
        # Run single enhanced test
        result = run_single_test(config)
        
        if result:
            print("\n🎉 ENHANCED TEST COMPLETED SUCCESSFULLY!")
            print("\n📁 Enhanced output includes:")
            print("   📊 Real-time performance graphs (individual files)")
            print("   📈 Combined performance dashboard")
            print("   📋 Detailed CSV with enhanced metrics")
            print("   📄 Comprehensive analysis report")
            print("   📊 Enhanced summary statistics")
            print("   🔍 Raw data (JSON format)")
        
    except KeyboardInterrupt:
        print("\n❌ Enhanced application interrupted by user")
    except Exception as e:
        print(f"\n❌ Unexpected error in enhanced application: {e}")
        import traceback
        traceback.print_exc()
    finally:
        print("\n🧹 Enhanced application cleanup completed")

if __name__ == "__main__":
    main()
