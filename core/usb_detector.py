"""
Détection automatique de la Crazyradio 2.0 via USB
"""
import threading
import time  # FIXED: For proper thread sleep
from typing import Callable, Optional, List, Dict, Any
from dataclasses import dataclass
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


@dataclass
class USBDevice:
    """Représentation d'un appareil USB détecté"""
    vendor_id: int
    product_id: int
    bus: int
    address: int
    serial_number: Optional[str] = None
    path: Optional[str] = None
    timestamp: datetime = None

    def __post_init__(self):
        if self.timestamp is None:
            self.timestamp = datetime.now()

    def to_dict(self) -> Dict[str, Any]:
        return {
            "vendor_id": f"0x{self.vendor_id:04x}",
            "product_id": f"0x{self.product_id:04x}",
            "bus": self.bus,
            "address": self.address,
            "serial_number": self.serial_number,
            "path": self.path,
            "timestamp": self.timestamp.isoformat()
        }


class USBDetector:
    """Détecteur USB avec support du hot-plug"""

    # IDs Bitcraze
    BITCRAZE_VENDOR_ID = 0x1915
    CRAZYRADIO_2_PRODUCT_ID = 0x7777
    CRAZYFLIE_VENDOR_ID = 0x0483  # STMicroelectronics
    CRAZYFLIE_PRODUCT_ID = 0x5740  # CORRECT Crazyflie USB ID

    def __init__(self, config: Dict[str, Any]):
        """
        Args:
            config: Configuration depuis config.yaml
        """
        self.config = config
        self.vendor_id = config.get('radio', {}).get('vendor_id', self.BITCRAZE_VENDOR_ID)
        self.product_id = config.get('radio', {}).get('product_id', self.CRAZYRADIO_2_PRODUCT_ID)
        self.scan_interval = config.get('radio', {}).get('scan_interval_s', 5)

        self.connected_devices: Dict[str, USBDevice] = {}
        self.devices_lock = threading.Lock()  # FIXED: Add thread lock for concurrent access
        self.watch_thread: Optional[threading.Thread] = None
        self.watching = False

        # Callbacks
        self.on_device_connected: Optional[Callable[[USBDevice], None]] = None
        self.on_device_disconnected: Optional[Callable[[USBDevice], None]] = None

    def scan_devices(self) -> List[USBDevice]:
        """
        Scanne les appareils USB connectés

        Returns:
            Liste des appareils USB Bitcraze trouvés
        """
        try:
            import usb.core
            import usb.backend.libusb1

            backend = usb.backend.libusb1.get_backend()
            if backend is None:
                logger.warning("libusb1 backend not available, trying default backend")
                devices = usb.core.find(find_all=True)
            else:
                devices = usb.core.find(find_all=True, backend=backend)

            bitcraze_devices = []

            for dev in devices:
                if dev.idVendor == self.BITCRAZE_VENDOR_ID:
                    try:
                        device_info = USBDevice(
                            vendor_id=dev.idVendor,
                            product_id=dev.idProduct,
                            bus=dev.bus,
                            address=dev.address,
                            serial_number=None,
                            path=str(dev)
                        )
                        bitcraze_devices.append(device_info)
                        logger.debug(f"Found Bitcraze device: {device_info.to_dict()}")
                    except Exception as e:
                        logger.warning(f"Error scanning device: {e}")

            return bitcraze_devices

        except ImportError:
            logger.error("pyusb not installed. Install with: pip install pyusb libusb1")
            return []
        except Exception as e:
            logger.error(f"Error scanning USB devices: {e}")
            return []

    def get_crazyradio_devices(self) -> List[USBDevice]:
        """Retourne uniquement les Crazyradio 2.0 connectées"""
        all_devices = self.scan_devices()
        return [d for d in all_devices if d.product_id == self.CRAZYRADIO_2_PRODUCT_ID]

    def get_crazyflie_devices(self) -> List[USBDevice]:
        """Retourne les Crazyflie connectées directement en USB"""
        try:
            import usb.core
            import usb.backend.libusb1

            backend = usb.backend.libusb1.get_backend()
            if backend is None:
                devices = usb.core.find(find_all=True)
            else:
                devices = usb.core.find(find_all=True, backend=backend)

            crazyflie_devices = []
            for dev in devices:
                # FIXED: Use correct Crazyflie vendor and product IDs (0x0483:0x5740)
                if dev.idVendor == self.CRAZYFLIE_VENDOR_ID and dev.idProduct == self.CRAZYFLIE_PRODUCT_ID:
                    try:
                        device_info = USBDevice(
                            vendor_id=dev.idVendor,
                            product_id=dev.idProduct,
                            bus=dev.bus,
                            address=dev.address,
                            serial_number=None,
                            path=str(dev)
                        )
                        crazyflie_devices.append(device_info)
                        logger.debug(f"Found Crazyflie device: {device_info.to_dict()}")
                    except Exception as e:
                        logger.warning(f"Error scanning Crazyflie device: {e}")

            return crazyflie_devices

        except ImportError:
            logger.error("pyusb not installed. Install with: pip install pyusb libusb1")
            return []
        except Exception as e:
            logger.error(f"Error scanning Crazyflie USB devices: {e}")
            return []

    def start_watching(self):
        """Démarre la surveillance USB en arrière-plan"""
        if self.watching:
            logger.warning("USB watching already started")
            return

        self.watching = True
        self.watch_thread = threading.Thread(target=self._watch_loop, daemon=True)
        self.watch_thread.start()
        logger.info("USB watching started")

    def stop_watching(self):
        """Arrête la surveillance USB"""
        self.watching = False
        if self.watch_thread:
            self.watch_thread.join(timeout=5)
        logger.info("USB watching stopped")

    def _watch_loop(self):
        """Boucle de surveillance USB"""
        previous_devices = set()

        while self.watching:
            try:
                current_devices = self.scan_devices()
                current_device_ids = {(d.vendor_id, d.product_id, d.bus, d.address) for d in current_devices}

                # FIXED: Use lock for thread-safe access to connected_devices
                with self.devices_lock:
                    # Déterminer les nouveaux appareils
                    for device in current_devices:
                        device_key = (device.vendor_id, device.product_id, device.bus, device.address)
                        if device_key not in previous_devices:
                            logger.info(f"Device connected: {device.to_dict()}")
                            self.connected_devices[device_key] = device
                            if self.on_device_connected:
                                try:
                                    self.on_device_connected(device)
                                except Exception as e:
                                    logger.error(f"Error in on_device_connected callback: {e}")

                    # Déterminer les appareils déconnectés
                    for device_key in list(self.connected_devices.keys()):
                        if device_key not in current_device_ids:
                            device = self.connected_devices.pop(device_key)
                            logger.info(f"Device disconnected: {device.to_dict()}")
                            if self.on_device_disconnected:
                                try:
                                    self.on_device_disconnected(device)
                                except Exception as e:
                                    logger.error(f"Error in on_device_disconnected callback: {e}")

                previous_devices = current_device_ids

            except Exception as e:
                logger.error(f"Error in USB watch loop: {e}")

            # Attendre avant le prochain scan (FIXED: use time.sleep not asyncio.sleep in thread)
            for _ in range(int(self.scan_interval * 10)):
                if not self.watching:
                    break
                time.sleep(0.1)

    def get_connected_count(self) -> int:
        """Retourne le nombre d'appareils Bitcraze connectés"""
        return len(self.scan_devices())

    def is_crazyradio_connected(self) -> bool:
        """Vérifie si une Crazyradio 2.0 est connectée"""
        return len(self.get_crazyradio_devices()) > 0
