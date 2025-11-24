#!/usr/bin/env python3
"""
Test script to verify all imports and basic functionality
"""

import sys
import logging
from pathlib import Path

# Setup logging
logging.basicConfig(
    level=logging.INFO,
    format='%(levelname)s: %(message)s'
)
logger = logging.getLogger(__name__)


def test_core_imports():
    """Test core module imports"""
    logger.info("Testing core module imports...")
    try:
        from core import (
            USBDetector,
            ConnectionManager,
            StateManager,
            ErrorHandler,
            ErrorLevel
        )
        logger.info("✓ Core modules imported successfully")
        return True
    except ImportError as e:
        logger.error(f"✗ Failed to import core modules: {e}")
        return False


def test_controller_imports():
    """Test controller imports"""
    logger.info("Testing controller imports...")
    try:
        from controllers import (
            FlightController,
            LoggingController,
            ParamController,
            MocapController,
            AIController
        )
        logger.info("✓ Controllers imported successfully")
        return True
    except ImportError as e:
        logger.error(f"✗ Failed to import controllers: {e}")
        return False


def test_utils_imports():
    """Test utility imports"""
    logger.info("Testing utility imports...")
    try:
        from utils import (
            Position,
            SafetyValidator,
            euler_to_quaternion,
            battery_percent_from_voltage
        )
        logger.info("✓ Utils imported successfully")
        return True
    except ImportError as e:
        logger.error(f"✗ Failed to import utils: {e}")
        return False


def test_config_loading():
    """Test configuration loading"""
    logger.info("Testing configuration loading...")
    try:
        import yaml
        config_file = Path(__file__).parent / "config.yaml"
        if config_file.exists():
            with open(config_file, 'r') as f:
                config = yaml.safe_load(f)
            logger.info(f"✓ Config loaded successfully ({len(config)} sections)")
            return True
        else:
            logger.warning("Config file not found (optional)")
            return True
    except ImportError:
        logger.warning("PyYAML not installed (optional)")
        return True
    except Exception as e:
        logger.error(f"✗ Failed to load config: {e}")
        return False


def test_server_initialization():
    """Test server initialization without MCP SDK"""
    logger.info("Testing basic server initialization...")
    try:
        # Import without MCP SDK dependency
        from core import StateManager, ErrorHandler
        import tempfile
        import yaml

        config = {
            'persistence': {'enabled': True},
            'radio': {'auto_detect': True},
            'connection': {},
            'safety': {}
        }

        state_manager = StateManager(config)
        error_handler = ErrorHandler(config)

        # Add a test drone
        state_manager.add_drone("radio://0/80/2M/E7E7E7E7E7", "Test Drone")

        logger.info("✓ Server components initialized successfully")
        return True
    except Exception as e:
        logger.error(f"✗ Failed to initialize server: {e}")
        return False


def test_validators():
    """Test validator functions"""
    logger.info("Testing validators...")
    try:
        from utils.validators import (
            validate_uri,
            validate_battery_voltage,
            validate_position,
            validate_velocity
        )

        # Test valid URI
        assert validate_uri("radio://0/80/2M/E7E7E7E7E7"), "Valid URI check failed"

        # Test battery voltage
        assert validate_battery_voltage(3.9), "Battery voltage check failed"
        assert not validate_battery_voltage(5.0), "Invalid battery voltage should fail"

        # Test position
        assert validate_position(0, 0, 0.5), "Valid position check failed"
        assert not validate_position(0, 0, -1), "Negative height should fail"

        # Test velocity
        assert validate_velocity(1.0, 1.0, 0.5), "Valid velocity check failed"
        assert not validate_velocity(10, 10, 10), "Excessive velocity should fail"

        logger.info("✓ Validators working correctly")
        return True
    except Exception as e:
        logger.error(f"✗ Validator test failed: {e}")
        return False


def test_converters():
    """Test converter functions"""
    logger.info("Testing converters...")
    try:
        from utils.converters import (
            euler_to_quaternion,
            quaternion_to_euler,
            battery_percent_from_voltage,
            distance_3d,
            wrap_angle
        )

        # Test Euler to Quaternion
        qx, qy, qz, qw = euler_to_quaternion(0, 0, 0)
        assert abs(qw - 1.0) < 0.01, "Zero rotation should give (0,0,0,1)"

        # Test Quaternion to Euler
        roll, pitch, yaw = quaternion_to_euler(0, 0, 0, 1)
        assert abs(roll) < 0.01 and abs(pitch) < 0.01 and abs(yaw) < 0.01

        # Test battery percent
        percent = battery_percent_from_voltage(4.0)
        assert 80 <= percent <= 100, "4.0V should be ~83% for LiPo 1S"

        # Test distance
        dist = distance_3d(0, 0, 0, 3, 4, 0)
        assert abs(dist - 5.0) < 0.01, "3-4-5 triangle should have distance 5"

        # Test angle wrapping
        wrapped = wrap_angle(370)
        assert abs(wrapped - 10) < 0.01, "370° should wrap to 10°"

        logger.info("✓ Converters working correctly")
        return True
    except Exception as e:
        logger.error(f"✗ Converter test failed: {e}")
        return False


def main():
    """Run all tests"""
    logger.info("=" * 60)
    logger.info("Crazyflie MCP Server - Import and Component Tests")
    logger.info("=" * 60)

    tests = [
        ("Core Imports", test_core_imports),
        ("Controller Imports", test_controller_imports),
        ("Utils Imports", test_utils_imports),
        ("Config Loading", test_config_loading),
        ("Server Initialization", test_server_initialization),
        ("Validators", test_validators),
        ("Converters", test_converters),
    ]

    results = []
    for test_name, test_func in tests:
        try:
            result = test_func()
            results.append((test_name, result))
        except Exception as e:
            logger.error(f"✗ {test_name} - Unexpected error: {e}")
            results.append((test_name, False))

    logger.info("=" * 60)
    logger.info("Test Results Summary:")
    logger.info("=" * 60)

    passed = 0
    failed = 0

    for test_name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        logger.info(f"{status}: {test_name}")
        if result:
            passed += 1
        else:
            failed += 1

    logger.info("=" * 60)
    logger.info(f"Total: {passed} passed, {failed} failed")
    logger.info("=" * 60)

    if failed > 0:
        logger.error("Some tests failed. Please check the errors above.")
        return 1
    else:
        logger.info("All tests passed! Server is ready to use.")
        return 0


if __name__ == "__main__":
    sys.exit(main())
