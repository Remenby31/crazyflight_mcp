"""
Contrôleur de vol pour les drones Crazyflie
"""
import time
import logging
from typing import Tuple, List, Dict, Any, Optional
from dataclasses import dataclass

logger = logging.getLogger(__name__)

try:
    from cflib.crazyflie import Crazyflie
    from cflib.crazyflie.high_level_commander import HighLevelCommander
    from cflib.crazyflie.motion_commander import MotionCommander
except ImportError:
    logger.error("cflib not installed")
    Crazyflie = None


@dataclass
class Waypoint:
    """Un waypoint pour les trajectoires"""
    x: float
    y: float
    z: float
    yaw: float = 0.0
    duration: float = 1.0  # Durée jusqu'à ce waypoint en secondes


class FlightController:
    """Contrôleur de vol haut niveau"""

    def __init__(self, connection_manager, state_manager, error_handler):
        """
        Args:
            connection_manager: ConnectionManager
            state_manager: StateManager
            error_handler: ErrorHandler
        """
        self.connection_manager = connection_manager
        self.state_manager = state_manager
        self.error_handler = error_handler

        self.active_flights: Dict[str, Dict[str, Any]] = {}

    def takeoff(self, uri: str, height_m: float = 0.5, duration_s: float = 2.0) -> Dict[str, Any]:
        """
        Décolle un drone

        Args:
            uri: URI du drone
            height_m: Hauteur de décollage en mètres
            duration_s: Durée du décollage en secondes

        Returns:
            Dict avec statut et détails
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None or not cf.is_connected():
                return {
                    "success": False,
                    "error": f"Drone {uri} not connected"
                }

            logger.info(f"Taking off {uri} to height {height_m}m")

            # FIXED: HighLevelCommander is NOT a context manager!
            # Access it via cf.high_level_commander directly
            cf.high_level_commander.takeoff(height_m, duration_s)

            # Marquer comme en vol
            self.active_flights[uri] = {
                "type": "takeoff",
                "height": height_m,
                "start_time": time.time()
            }

            return {
                "success": True,
                "uri": uri,
                "height_m": height_m,
                "duration_s": duration_s
            }

        except Exception as e:
            logger.error(f"Error taking off {uri}: {e}")
            self.error_handler.log_error(
                "ERROR",
                "FlightController",
                f"Takeoff error for {uri}",
                {"uri": uri, "error": str(e)}
            )
            return {
                "success": False,
                "error": str(e)
            }

    def land(self, uri: str, duration_s: float = 2.0) -> Dict[str, Any]:
        """
        Atterrit un drone

        Args:
            uri: URI du drone
            duration_s: Durée de l'atterrissage en secondes

        Returns:
            Dict avec statut et détails
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None or not cf.is_connected():
                return {
                    "success": False,
                    "error": f"Drone {uri} not connected"
                }

            logger.info(f"Landing {uri}")

            # FIXED: HighLevelCommander is NOT a context manager!
            cf.high_level_commander.land(0.0, duration_s)

            # Retirer des vols actifs
            self.active_flights.pop(uri, None)

            return {
                "success": True,
                "uri": uri,
                "duration_s": duration_s
            }

        except Exception as e:
            logger.error(f"Error landing {uri}: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def goto(self, uri: str, x: float, y: float, z: float, yaw: float = 0,
             duration_s: float = 2.0) -> Dict[str, Any]:
        """
        Déplace un drone à une position absolue

        Args:
            uri: URI du drone
            x, y, z: Position cible
            yaw: Orientation
            duration_s: Durée du mouvement

        Returns:
            Dict avec statut et détails
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None or not cf.is_connected():
                return {
                    "success": False,
                    "error": f"Drone {uri} not connected"
                }

            logger.info(f"Going to position ({x}, {y}, {z}) for {uri}")

            # FIXED: HighLevelCommander is NOT a context manager!
            cf.high_level_commander.go_to(x, y, z, yaw, duration_s)

            # Mettre à jour la position estimée
            self.state_manager.update_drone_position(uri, x, y, z)

            return {
                "success": True,
                "uri": uri,
                "position": {"x": x, "y": y, "z": z, "yaw": yaw},
                "duration_s": duration_s
            }

        except Exception as e:
            logger.error(f"Error going to position {uri}: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def hover(self, uri: str) -> Dict[str, Any]:
        """
        Maintient un drone en vol stationnaire

        Args:
            uri: URI du drone

        Returns:
            Dict avec statut et détails
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None or not cf.is_connected():
                return {
                    "success": False,
                    "error": f"Drone {uri} not connected"
                }

            logger.info(f"Hovering {uri}")

            # Maintenir la position actuelle
            drone_state = self.state_manager.get_drone(uri)
            if drone_state:
                # FIXED: HighLevelCommander is NOT a context manager!
                cf.high_level_commander.go_to(
                    drone_state.position_x,
                    drone_state.position_y,
                    drone_state.position_z,
                    drone_state.yaw,
                    0.5  # Durée courte pour maintenir
                )

            return {
                "success": True,
                "uri": uri
            }

        except Exception as e:
            logger.error(f"Error hovering {uri}: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def trajectory(self, uri: str, waypoints: List[Waypoint], speed_m_s: float = 0.5) -> Dict[str, Any]:
        """
        Exécute une trajectoire avec plusieurs waypoints

        Args:
            uri: URI du drone
            waypoints: Liste de waypoints
            speed_m_s: Vitesse moyenne

        Returns:
            Dict avec statut et détails
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None or not cf.is_connected():
                return {
                    "success": False,
                    "error": f"Drone {uri} not connected"
                }

            logger.info(f"Executing trajectory with {len(waypoints)} waypoints for {uri}")

            # FIXED: HighLevelCommander is NOT a context manager!
            hlc = cf.high_level_commander
            for wp in waypoints:
                hlc.go_to(wp.x, wp.y, wp.z, wp.yaw, wp.duration)

            # Mettre à jour la position finale
            if waypoints:
                final_wp = waypoints[-1]
                self.state_manager.update_drone_position(uri, final_wp.x, final_wp.y, final_wp.z)

            return {
                "success": True,
                "uri": uri,
                "waypoints_count": len(waypoints)
            }

        except Exception as e:
            logger.error(f"Error executing trajectory for {uri}: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def emergency_stop(self, uri: Optional[str] = None) -> Dict[str, Any]:
        """
        Arrêt d'urgence (coupe les moteurs)

        Args:
            uri: URI du drone, ou None pour tous

        Returns:
            Dict avec statut et détails
        """
        try:
            if uri:
                uris = [uri]
            else:
                uris = self.connection_manager.get_connected_uris()

            stopped = []
            for u in uris:
                cf = self.connection_manager.get_crazyflie(u)
                if cf and cf.is_connected():
                    try:
                        # FIXED: Use proper emergency stop API that cuts motors immediately
                        cf.commander.send_stop_setpoint()
                        self.active_flights.pop(u, None)
                        stopped.append(u)
                        logger.warning(f"Emergency stop for {u}")
                    except Exception as e:
                        logger.error(f"Error emergency stop for {u}: {e}")

            return {
                "success": True,
                "stopped_drones": stopped
            }

        except Exception as e:
            logger.error(f"Error in emergency stop: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def get_active_flights(self) -> List[str]:
        """Retourne les drones actuellement en vol"""
        return list(self.active_flights.keys())

    def is_flying(self, uri: str) -> bool:
        """Vérifie si un drone est en vol"""
        return uri in self.active_flights

    def move_distance(self, uri: str, forward_m: float = 0, right_m: float = 0,
                      up_m: float = 0, duration_s: float = 1.0) -> Dict[str, Any]:
        """
        Déplace un drone d'une distance relative

        Args:
            uri: URI du drone
            forward_m: Distance avant/arrière
            right_m: Distance droite/gauche
            up_m: Distance vertical
            duration_s: Durée du mouvement

        Returns:
            Dict avec statut et détails
        """
        try:
            drone_state = self.state_manager.get_drone(uri)
            if not drone_state:
                return {"success": False, "error": f"Drone {uri} not found"}

            # Calculer la position cible
            target_x = drone_state.position_x + forward_m
            target_y = drone_state.position_y + right_m
            target_z = drone_state.position_z + up_m

            return self.goto(uri, target_x, target_y, target_z, duration_s=duration_s)

        except Exception as e:
            logger.error(f"Error moving drone {uri}: {e}")
            return {
                "success": False,
                "error": str(e)
            }
