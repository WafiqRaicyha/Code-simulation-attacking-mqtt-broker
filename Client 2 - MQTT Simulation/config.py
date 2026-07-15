# config.py - Enhanced with QoS Configuration
"""
Enhanced Configuration settings for MQTT Performance Tester with QoS Support
"""

class MQTTConfig:
    """MQTT Configuration Settings with QoS Support"""
    
    # MQTT Broker Settings
    BROKER_HOST = "192.168.43.128"  # Change to your broker IP
    BROKER_PORT = 1883
    TOPIC = "test/topic"
    
    # Test Parameters
    MESSAGE_COUNT = 10000000
    MESSAGE_DELAY = 0.01  # 10ms delay between messages
    TEST_TIMEOUT = 90     # 60 seconds timeout
    
    # Quality of Service Settings
    QOS_LEVEL = 0  # 0 = At most once, 1 = At least once, 2 = Exactly once
    
    # QoS-specific configurations
    QOS_CONFIGS = {
        0: {
            'clean_session': True,
            'retry_attempts': 0,
            'ack_timeout': 0,
            'description': 'Fire and forget - fastest delivery, no guarantees'
        },
        1: {
            'clean_session': False,
            'retry_attempts': 3,
            'ack_timeout': 5,  # seconds
            'description': 'At least once - guaranteed delivery, possible duplicates'
        },
        2: {
            'clean_session': False,
            'retry_attempts': 3,
            'ack_timeout': 10,  # seconds
            'description': 'Exactly once - guaranteed delivery, no duplicates'
        }
    }
    
    # Connection Settings
    KEEP_ALIVE = 60
    CONNECTION_TIMEOUT = 10
    
    # Performance Monitoring
    MONITOR_INTERVAL = 0.5  # Monitor every 0.5 seconds
    PLOT_UPDATE_INTERVAL = 2.0  # Update plots every 2 seconds
    
    # Data Storage Limits
    MAX_LATENCY_SAMPLES = 10000
    MAX_TIMESERIES_SAMPLES = 300  # 5 minutes at 1 second intervals
    MAX_PACKET_LOSS_SAMPLES = 300  # Track packet loss over time
    
    # Output Settings
    ENABLE_REAL_TIME_PLOTS = True
    SAVE_PLOTS = True
    SAVE_DETAILED_REPORT = True
    ENABLE_PROGRESS_INDICATORS = True
    ENABLE_QOS_ANALYSIS = True
    ENABLE_PACKET_LOSS_TRACKING = True
    
    # Message Settings
    MESSAGE_TEMPLATE = {
        'data_field': 'Test message',
        'include_timestamp': True,
        'include_message_id': True,
        'include_qos_info': True,
        'additional_payload_size': 0  # Extra bytes to add to each message
    }

class TestConfig:
    """Test Configuration Settings with QoS-aware thresholds"""
    
    # QoS-specific Performance Thresholds
    QOS_THRESHOLDS = {
        0: {  # QoS 0 - Fire and forget
            'max_acceptable_latency_ms': 50,
            'max_acceptable_loss_percent': 50,  # High loss acceptable
            'min_acceptable_success_rate': 50.0,
            'max_acceptable_duplicates': 0,  # No duplicates expected
            'max_acceptable_out_of_order': 5  # Some reordering acceptable
        },
        1: {  # QoS 1 - At least once
            'max_acceptable_latency_ms': 100,
            'max_acceptable_loss_percent': 5,   # Low loss expected
            'min_acceptable_success_rate': 95.0,
            'max_acceptable_duplicates': 100,   # Duplicates acceptable
            'max_acceptable_out_of_order': 10
        },
        2: {  # QoS 2 - Exactly once
            'max_acceptable_latency_ms': 200,   # Higher latency due to handshake
            'max_acceptable_loss_percent': 1,   # Very low loss expected
            'min_acceptable_success_rate': 99.0,
            'max_acceptable_duplicates': 0,     # No duplicates allowed
            'max_acceptable_out_of_order': 0    # Perfect ordering expected
        }
    }
    
    # General Performance Thresholds
    MAX_ACCEPTABLE_CPU_PERCENT = 80.0
    MAX_ACCEPTABLE_JITTER_MS = 50
    MIN_ACCEPTABLE_STABILITY = 70.0  # Latency stability percentage
    
    # Warning Thresholds
    WARNING_LATENCY_MS = 50
    WARNING_CPU_PERCENT = 60.0
    WARNING_MEMORY_PERCENT = 80.0
    WARNING_PACKET_LOSS_PERCENT = 2.0
    
    # Test Scenarios with QoS variations
    SCENARIOS = {
        'qos0_light': {
            'message_count': 100,
            'message_delay': 0.1,  # 100ms
            'timeout': 15,
            'qos': 0,
            'description': 'Light load test with QoS 0'
        },
        'qos0_normal': {
            'message_count': 1000,
            'message_delay': 0.01,  # 10ms
            'timeout': 30,
            'qos': 0,
            'description': 'Normal load test with QoS 0'
        },
        'qos1_normal': {
            'message_count': 1000,
            'message_delay': 0.01,  # 10ms
            'timeout': 45,  # Longer timeout for acknowledgments
            'qos': 1,
            'description': 'Normal load test with QoS 1'
        },
        'qos2_normal': {
            'message_count': 500,   # Reduced count due to overhead
            'message_delay': 0.02,  # 20ms
            'timeout': 60,  # Much longer timeout for handshake
            'qos': 2,
            'description': 'Normal load test with QoS 2'
        },
        'qos_comparison': {
            'message_count': 500,
            'message_delay': 0.02,
            'timeout': 60,
            'run_all_qos': True,  # Special flag to run all QoS levels
            'description': 'Compare all QoS levels'
        },
        'heavy_load_qos0': {
            'message_count': 5000,
            'message_delay': 0.001,  # 1ms
            'timeout': 60,
            'qos': 0,
            'description': 'Heavy load test with QoS 0'
        },
        'heavy_load_qos1': {
            'message_count': 2000,  # Reduced for QoS 1
            'message_delay': 0.005,  # 5ms
            'timeout': 120,
            'qos': 1,
            'description': 'Heavy load test with QoS 1'
        },
        'stress_test_qos2': {
            'message_count': 1000,  # Much reduced for QoS 2
            'message_delay': 0.01,   # 10ms
            'timeout': 180,  # 3 minutes
            'qos': 2,
            'description': 'Stress test with QoS 2'
        }
    }

class PlotConfig:
    """Plotting Configuration Settings with Packet Loss Support"""
    
    # Plot Appearance - Updated for 6 plots
    FIGURE_SIZE = (18, 12)  # Larger for 6 subplots
    DPI = 300
    COLORS = {
        'system_cpu': 'blue',
        'process_cpu': 'red',
        'system_memory': 'green',
        'process_memory': 'orange',
        'latency': 'purple',
        'throughput': 'cyan',
        'packet_loss': 'red',      # New color for packet loss
        'qos_quality': 'gold'      # New color for QoS quality
    }
    
    # Plot Settings
    GRID_ALPHA = 0.3
    LINE_WIDTH = 2
    MARKER_SIZE = 3
    
    # Packet Loss Plot Settings
    PACKET_LOSS_WARNING_THRESHOLD = 5.0    # Yellow warning at 5%
    PACKET_LOSS_CRITICAL_THRESHOLD = 10.0  # Red critical at 10%
    
    # Update Settings
    INTERACTIVE_MODE = True
    AUTO_SCALE = True
    
    # QoS-specific plot configurations
    QOS_PLOT_SETTINGS = {
        0: {
            'color_scheme': 'blues',
            'title_suffix': '(QoS 0 - Fire & Forget)'
        },
        1: {
            'color_scheme': 'greens', 
            'title_suffix': '(QoS 1 - At Least Once)'
        },
        2: {
            'color_scheme': 'reds',
            'title_suffix': '(QoS 2 - Exactly Once)'
        }
    }

class QoSAnalysisConfig:
    """Configuration for QoS-specific analysis"""
    
    # Quality Score Weights
    QUALITY_SCORE_WEIGHTS = {
        'latency': 0.3,
        'packet_loss': 0.4,
        'duplicates': 0.2,
        'out_of_order': 0.1
    }
    
    # Compliance Check Settings
    COMPLIANCE_GRACE_PERIOD = 5  # seconds to allow for test stabilization
    
    # Expected QoS Behavior Definitions
    QOS_BEHAVIOR_DEFINITIONS = {
        0: {
            'delivery_guarantee': 'None',
            'duplicate_handling': 'Not applicable',
            'ordering_guarantee': 'None',
            'typical_use_cases': ['Sensor data', 'Frequent updates', 'Fire-and-forget notifications']
        },
        1: {
            'delivery_guarantee': 'At least once',
            'duplicate_handling': 'Application must handle duplicates',
            'ordering_guarantee': 'None',
            'typical_use_cases': ['Important notifications', 'Commands', 'Configuration updates']
        },
        2: {
            'delivery_guarantee': 'Exactly once',
            'duplicate_handling': 'No duplicates guaranteed',
            'ordering_guarantee': 'Message ordering preserved',
            'typical_use_cases': ['Financial transactions', 'Critical commands', 'State changes']
        }
    }
    
    # Performance Impact Estimates (relative to QoS 0)
    QOS_PERFORMANCE_IMPACT = {
        0: {
            'latency_multiplier': 1.0,
            'cpu_overhead': 1.0,
            'memory_overhead': 1.0,
            'network_overhead': 1.0
        },
        1: {
            'latency_multiplier': 1.2,  # 20% increase
            'cpu_overhead': 1.3,        # 30% increase
            'memory_overhead': 1.5,     # 50% increase for queuing
            'network_overhead': 1.1     # 10% increase for ACKs
        },
        2: {
            'latency_multiplier': 1.8,  # 80% increase
            'cpu_overhead': 1.6,        # 60% increase
            'memory_overhead': 2.0,     # 100% increase for state tracking
            'network_overhead': 1.3     # 30% increase for handshake
        }
    }

# Utility functions for configuration
def get_qos_config(qos_level):
    """Get configuration for specific QoS level"""
    return MQTTConfig.QOS_CONFIGS.get(qos_level, MQTTConfig.QOS_CONFIGS[0])

def get_qos_thresholds(qos_level):
    """Get performance thresholds for specific QoS level"""
    return TestConfig.QOS_THRESHOLDS.get(qos_level, TestConfig.QOS_THRESHOLDS[0])

def validate_qos_level(qos_level):
    """Validate QoS level"""
    if qos_level not in [0, 1, 2]:
        raise ValueError(f"Invalid QoS level: {qos_level}. Must be 0, 1, or 2.")
    return True

def get_recommended_scenario_for_qos(qos_level, load_type='normal'):
    """Get recommended test scenario for QoS level and load type"""
    scenario_key = f"qos{qos_level}_{load_type}"
    if scenario_key in TestConfig.SCENARIOS:
        return TestConfig.SCENARIOS[scenario_key]
    else:
        # Fallback to basic scenario with QoS
        basic_scenario = TestConfig.SCENARIOS.get(f'{load_type}_load', TestConfig.SCENARIOS['qos0_normal'])
        basic_scenario['qos'] = qos_level
        return basic_scenario

# Example usage configurations
EXAMPLE_CONFIGS = {
    'basic_qos0': {
        'broker': "192.168.43.128",
        'port': 1883,
        'topic': "test/performance/qos0",
        'qos': 0,
        'message_count': 1000,
        'message_delay': 0.01,
        'timeout': 30
    },
    'reliable_qos1': {
        'broker': "192.168.43.128", 
        'port': 1883,
        'topic': "test/performance/qos1",
        'qos': 1,
        'message_count': 1000,
        'message_delay': 0.01,
        'timeout': 45
    },
    'critical_qos2': {
        'broker': "192.168.43.128",
        'port': 1883,
        'topic': "test/performance/qos2", 
        'qos': 2,
        'message_count': 500,
        'message_delay': 0.02,
        'timeout': 60
    }
}
