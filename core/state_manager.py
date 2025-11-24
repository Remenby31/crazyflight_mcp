"""
Gestion de l'état persistant des drones
"""
import json
import threading
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict, field
from datetime import datetime
import logging
import os

logger = logging.getLogger(__name__)


@dataclass
class DroneState:
    """État d'un drone individuel"""
    uri: str
    name: str = ""
    connected: bool = False
    connection_quality: float = 0.0

    # Position et orientation
    position_x: float = 0.0
    position_y: float = 0.0
    position_z: float = 0.0
    roll: float = 0.0
    pitch: float = 0.0
    yaw: float = 0.0

    # Télémétrie
    battery_voltage: float = 0.0
    battery_percent: float = 0.0

    # Capteurs
    imu_ax: float = 0.0
    imu_ay: float = 0.0
    imu_az: float = 0.0
    imu_gx: float = 0.0
    imu_gy: float = 0.0
    imu_gz: float = 0.0

    # Barometrique
    baro_pressure: float = 0.0
    baro_temperature: float = 0.0
    baro_asl: float = 0.0

    # État
    is_flying: bool = False
    last_update: str = field(default_factory=lambda: datetime.now().isoformat())
    firmware_version: str = ""
    decks_installed: List[str] = field(default_factory=list)

    # Historique des positions (dernières 100)
    position_history: List[Dict[str, Any]] = field(default_factory=list)
    max_history_size: int = 100

    def update_position(self, x: float, y: float, z: float):
        """Mets à jour la position et l'historique"""
        self.position_x = x
        self.position_y = y
        self.position_z = z
        self.last_update = datetime.now().isoformat()

        # Ajouter à l'historique
        self.position_history.append({
            "x": x,
            "y": y,
            "z": z,
            "timestamp": self.last_update
        })

        # Garder seulement les 100 dernières positions
        if len(self.position_history) > self.max_history_size:
            self.position_history = self.position_history[-self.max_history_size:]

    def to_dict(self) -> Dict[str, Any]:
        """Convertit en dictionnaire"""
        d = asdict(self)
        return d

    def from_dict(self, data: Dict[str, Any]) -> None:
        """Restaure depuis un dictionnaire"""
        for key, value in data.items():
            if hasattr(self, key):
                setattr(self, key, value)


class StateManager:
    """Gestionnaire d'état global pour tous les drones"""

    def __init__(self, config: Dict[str, Any]):
        """
        Args:
            config: Configuration depuis config.yaml
        """
        self.config = config
        self.drone_states: Dict[str, DroneState] = {}
        self.lock = threading.RLock()

        # Persistence
        self.persistence_enabled = config.get('persistence', {}).get('enabled', True)
        self.state_file = config.get('persistence', {}).get('state_file', './state.json')
        self.auto_save_interval = config.get('persistence', {}).get('auto_save_interval_s', 10)

        self._load_state()

    def add_drone(self, uri: str, name: str = "") -> DroneState:
        """
        Ajoute ou retourne un drone

        Args:
            uri: URI du drone
            name: Nom optionnel du drone

        Returns:
            L'état du drone
        """
        with self.lock:
            if uri not in self.drone_states:
                self.drone_states[uri] = DroneState(uri=uri, name=name or f"CF-{uri[-8:]}")
                logger.info(f"Added drone: {uri}")
            return self.drone_states[uri]

    def get_drone(self, uri: str) -> Optional[DroneState]:
        """Récupère l'état d'un drone"""
        with self.lock:
            return self.drone_states.get(uri)

    def remove_drone(self, uri: str) -> bool:
        """Supprime un drone de l'état"""
        with self.lock:
            if uri in self.drone_states:
                del self.drone_states[uri]
                logger.info(f"Removed drone: {uri}")
                return True
        return False

    def get_all_drones(self) -> List[DroneState]:
        """Retourne tous les drones"""
        with self.lock:
            return list(self.drone_states.values())

    def get_connected_drones(self) -> List[DroneState]:
        """Retourne les drones connectés"""
        with self.lock:
            return [d for d in self.drone_states.values() if d.connected]

    def update_drone_position(self, uri: str, x: float, y: float, z: float) -> bool:
        """Mets à jour la position d'un drone"""
        with self.lock:
            if uri in self.drone_states:
                self.drone_states[uri].update_position(x, y, z)
                return True
        return False

    def update_drone_telemetry(self, uri: str, **kwargs) -> bool:
        """Mets à jour la télémétrie d'un drone"""
        with self.lock:
            if uri in self.drone_states:
                drone = self.drone_states[uri]
                for key, value in kwargs.items():
                    if hasattr(drone, key):
                        setattr(drone, key, value)
                drone.last_update = datetime.now().isoformat()
                return True
        return False

    def set_drone_connected(self, uri: str, connected: bool, firmware: str = "", decks: List[str] = None):
        """Marque un drone comme connecté/déconnecté"""
        with self.lock:
            if uri in self.drone_states:
                self.drone_states[uri].connected = connected
                if connected:
                    self.drone_states[uri].firmware_version = firmware
                    self.drone_states[uri].decks_installed = decks or []
                    logger.info(f"Drone connected: {uri} (FW: {firmware})")
                else:
                    logger.info(f"Drone disconnected: {uri}")

    def _save_state(self) -> bool:
        """Sauvegarde l'état sur disque"""
        if not self.persistence_enabled:
            return False

        try:
            with self.lock:
                data = {
                    "timestamp": datetime.now().isoformat(),
                    "drones": {uri: drone.to_dict() for uri, drone in self.drone_states.items()}
                }

            # Créer le répertoire si nécessaire
            os.makedirs(os.path.dirname(self.state_file) or ".", exist_ok=True)

            with open(self.state_file, 'w') as f:
                json.dump(data, f, indent=2)

            logger.debug(f"State saved to {self.state_file}")
            return True

        except Exception as e:
            logger.error(f"Error saving state: {e}")
            return False

    def _load_state(self) -> bool:
        """Charge l'état depuis le disque"""
        if not self.persistence_enabled or not os.path.exists(self.state_file):
            logger.debug("No saved state file found")
            return False

        try:
            with open(self.state_file, 'r') as f:
                data = json.load(f)

            with self.lock:
                for uri, drone_data in data.get('drones', {}).items():
                    drone_state = DroneState(uri=uri)
                    drone_state.from_dict(drone_data)
                    self.drone_states[uri] = drone_state

            logger.info(f"State loaded from {self.state_file} ({len(self.drone_states)} drones)")
            return True

        except Exception as e:
            logger.error(f"Error loading state: {e}")
            return False

    def save_state(self) -> bool:
        """Force la sauvegarde immédiate de l'état"""
        return self._save_state()

    def get_summary(self) -> Dict[str, Any]:
        """Retourne un résumé de l'état"""
        with self.lock:
            return {
                "total_drones": len(self.drone_states),
                "connected_drones": len(self.get_connected_drones()),
                "drones": [
                    {
                        "uri": drone.uri,
                        "name": drone.name,
                        "connected": drone.connected,
                        "position": {
                            "x": drone.position_x,
                            "y": drone.position_y,
                            "z": drone.position_z,
                        },
                        "battery_voltage": drone.battery_voltage,
                        "battery_percent": drone.battery_percent,
                        "firmware": drone.firmware_version,
                        "decks": drone.decks_installed,
                    }
                    for drone in self.drone_states.values()
                ]
            }
