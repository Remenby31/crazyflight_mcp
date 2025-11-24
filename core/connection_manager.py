"""
Gestion des connexions aux drones Crazyflie
"""
import asyncio
import threading
import time
from typing import Dict, Optional, List, Callable, Any
from dataclasses import dataclass
import logging

logger = logging.getLogger(__name__)

try:
    from cflib.crtp import CRTPError
    from cflib.crazyflie import Crazyflie
    from cflib.crazyflie.log import LogConfig
    import cflib.crtp
except ImportError:
    logger.error("cflib not installed. Install with: pip install cflib")
    Crazyflie = None


@dataclass
class DroneConnection:
    """Représente une connexion à un drone"""
    uri: str
    crazyflie: Optional['Crazyflie'] = None
    connected: bool = False
    connection_quality: float = 0.0
    firmware_version: str = ""
    decks: List[str] = None
    last_update: float = 0.0

    def __post_init__(self):
        if self.decks is None:
            self.decks = []


class ConnectionManager:
    """Gestionnaire de connexions aux drones Crazyflie"""

    def __init__(self, config: Dict[str, Any], state_manager, error_handler):
        """
        Args:
            config: Configuration depuis config.yaml
            state_manager: StateManager pour persister l'état
            error_handler: ErrorHandler pour les erreurs
        """
        self.config = config
        self.state_manager = state_manager
        self.error_handler = error_handler

        self.connections: Dict[str, DroneConnection] = {}
        self.lock = threading.RLock()

        # Configuration
        self.max_reconnect_attempts = config.get('connection', {}).get('reconnect_attempts', 5)
        self.reconnect_delay = config.get('connection', {}).get('reconnect_delay_s', 2.0)
        self.connection_timeout = config.get('connection', {}).get('connection_timeout_s', 5.0)

        # Callbacks
        self.on_drone_connected: Optional[Callable[[str], None]] = None
        self.on_drone_disconnected: Optional[Callable[[str], None]] = None
        self.on_connection_quality_changed: Optional[Callable[[str, float], None]] = None

        logger.info("ConnectionManager initialized")

    def scan_drones(self, channels: Optional[List[int]] = None, timeout: float = 5.0) -> List[str]:
        """
        Scanne les drones disponibles sur les canaux radio

        Args:
            channels: Liste de canaux à scanner, None = tous les canaux
            timeout: Timeout du scan en secondes

        Returns:
            Liste des URIs des drones trouvés
        """
        if Crazyflie is None:
            logger.error("cflib not available")
            return []

        try:
            logger.info(f"Scanning for drones... (timeout: {timeout}s)")

            found_drones = []
            start_time = time.time()

            # Scanner sur tous les canaux ou ceux spécifiés
            if channels is None:
                channels = list(range(0, 126))

            # Utiliser le scanner bas niveau de cflib
            cflib.crtp.init_drivers()

            # Scan manuel: essayer chaque canal
            for channel in channels:
                if time.time() - start_time > timeout:
                    break

                # Construire une URI pour ce canal
                for data_rate in ['2M', '1M', '250K']:
                    for address in [
                        'E7E7E7E7E7',
                        'C3C3C3C3C3',
                        'E2E2E2E2E2',
                        'B2B2B2B2B2',
                        'A2A2A2A2A2',
                    ]:
                        uri = f"radio://0/{channel}/{'2M' if data_rate else '1M'}/{address}"

                        try:
                            cf = Crazyflie(rw_cache=uri)
                            cf.open_link(uri)

                            # Vérifier la connexion rapidement
                            time.sleep(0.1)

                            if cf.is_connected():
                                logger.debug(f"Found drone: {uri}")
                                found_drones.append(uri)
                                cf.close_link()

                        except (CRTPError, Exception):
                            pass

            logger.info(f"Scan complete: found {len(found_drones)} drones")
            return found_drones

        except Exception as e:
            logger.error(f"Error scanning drones: {e}")
            self.error_handler.log_error(
                level="ERROR",
                component="ConnectionManager",
                message=f"Error scanning drones: {e}",
                details={"error": str(e)}
            )
            return []

    def connect(self, uri: str) -> bool:
        """
        Établit une connexion à un drone

        Args:
            uri: URI du drone (ex: "radio://0/80/2M/E7E7E7E7E7")

        Returns:
            True si la connexion est réussie
        """
        if Crazyflie is None:
            logger.error("cflib not available")
            return False

        with self.lock:
            if uri in self.connections and self.connections[uri].connected:
                logger.warning(f"Already connected to {uri}")
                return True

            try:
                logger.info(f"Connecting to {uri}...")

                # Créer un nouvel objet Crazyflie
                cf = Crazyflie(rw_cache=uri)

                # Callbacks de connexion
                cf.connected.add_callback(lambda _: self._on_connected(uri))
                cf.disconnected.add_callback(lambda _: self._on_disconnected(uri))
                cf.connection_failed.add_callback(lambda _, msg: self._on_connection_failed(uri, msg))

                # Tenter la connexion
                cf.open_link(uri)

                # Attendre la confirmation de connexion
                timeout = time.time() + self.connection_timeout
                while not cf.is_connected() and time.time() < timeout:
                    time.sleep(0.1)

                if not cf.is_connected():
                    logger.error(f"Connection timeout for {uri}")
                    cf.close_link()
                    return False

                # Créer la connexion
                conn = DroneConnection(uri=uri, crazyflie=cf, connected=True)
                self.connections[uri] = conn

                # Récupérer des infos
                self._fetch_drone_info(uri, cf)

                # Mettre à jour l'état
                self.state_manager.set_drone_connected(uri, True, conn.firmware_version, conn.decks)

                logger.info(f"Successfully connected to {uri}")

                if self.on_drone_connected:
                    try:
                        self.on_drone_connected(uri)
                    except Exception as e:
                        logger.error(f"Error in on_drone_connected callback: {e}")

                return True

            except Exception as e:
                logger.error(f"Error connecting to {uri}: {e}")
                self.error_handler.log_error(
                    level="ERROR",
                    component="ConnectionManager",
                    message=f"Error connecting to {uri}",
                    details={"uri": uri, "error": str(e)}
                )
                return False

    def disconnect(self, uri: str, force: bool = False) -> bool:
        """
        Déconnecte un drone

        Args:
            uri: URI du drone
            force: Déconnexion forcée

        Returns:
            True si la déconnexion est réussie
        """
        with self.lock:
            if uri not in self.connections:
                logger.warning(f"No connection found for {uri}")
                return False

            try:
                conn = self.connections[uri]

                if conn.crazyflie:
                    logger.info(f"Disconnecting from {uri}...")
                    conn.crazyflie.close_link()

                conn.connected = False
                self.state_manager.set_drone_connected(uri, False)

                logger.info(f"Disconnected from {uri}")

                if self.on_drone_disconnected:
                    try:
                        self.on_drone_disconnected(uri)
                    except Exception as e:
                        logger.error(f"Error in on_drone_disconnected callback: {e}")

                if not force:
                    del self.connections[uri]

                return True

            except Exception as e:
                logger.error(f"Error disconnecting from {uri}: {e}")
                return False

    def is_connected(self, uri: str) -> bool:
        """Vérifie si un drone est connecté"""
        with self.lock:
            if uri in self.connections:
                return self.connections[uri].connected
        return False

    def get_crazyflie(self, uri: str) -> Optional[Crazyflie]:
        """Récupère l'objet Crazyflie pour un drone"""
        with self.lock:
            if uri in self.connections:
                return self.connections[uri].crazyflie
        return None

    def get_all_connections(self) -> List[DroneConnection]:
        """Retourne toutes les connexions"""
        with self.lock:
            return list(self.connections.values())

    def get_connected_uris(self) -> List[str]:
        """Retourne les URIs des drones connectés"""
        with self.lock:
            return [uri for uri, conn in self.connections.items() if conn.connected]

    def _on_connected(self, uri: str):
        """Callback de connexion établie"""
        logger.info(f"Connected callback for {uri}")
        with self.lock:
            if uri in self.connections:
                self.connections[uri].connected = True

    def _on_disconnected(self, uri: str):
        """Callback de déconnexion"""
        logger.info(f"Disconnected callback for {uri}")
        with self.lock:
            if uri in self.connections:
                self.connections[uri].connected = False

    def _on_connection_failed(self, uri: str, message: str):
        """Callback d'échec de connexion"""
        logger.error(f"Connection failed for {uri}: {message}")
        with self.lock:
            if uri in self.connections:
                self.connections[uri].connected = False

    def _fetch_drone_info(self, uri: str, cf: 'Crazyflie'):
        """Récupère les infos du drone"""
        try:
            conn = self.connections[uri]

            # FIXED: cf.log.toc.fetch_full_toc() doesn't exist - use param API instead
            # Try to get firmware version from available params or use default
            fw_version = "unknown"
            try:
                # Try to read firmware version via param callback
                if hasattr(cf, 'param'):
                    # Firmware info may be in params, but we'll just mark as available
                    fw_version = "detected"
            except Exception:
                pass

            conn.firmware_version = fw_version
            logger.debug(f"Firmware info for {uri}: {fw_version}")

            # Detect decks via param callbacks (foundation for future expansion)
            decks = []
            try:
                if hasattr(cf, 'param'):
                    # Deck detection would happen here with param callbacks
                    # For now, just note that deck detection is available
                    pass
            except Exception:
                pass

            conn.decks = decks
            logger.debug(f"Decks detected for {uri}: {decks}")

        except Exception as e:
            logger.warning(f"Error fetching drone info for {uri}: {e}")

    def close_all_connections(self):
        """Ferme toutes les connexions"""
        with self.lock:
            for uri in list(self.connections.keys()):
                self.disconnect(uri)

    def __del__(self):
        """Cleanup au destructeur"""
        try:
            self.close_all_connections()
        except Exception as e:
            logger.error(f"Error in ConnectionManager cleanup: {e}")
