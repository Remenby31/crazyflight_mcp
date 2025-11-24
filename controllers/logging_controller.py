"""
Contrôleur de logging et télémétrie
"""
import logging
from typing import Dict, List, Any, Optional
import time

logger = logging.getLogger(__name__)

try:
    from cflib.crazyflie.log import LogConfig
except ImportError:
    logger.error("cflib not installed")
    LogConfig = None


class LoggingController:
    """Contrôleur de logging et télémétrie"""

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

        self.active_logs: Dict[str, List[str]] = {}  # uri -> liste des logs actifs

    def get_telemetry(self, uri: str) -> Dict[str, Any]:
        """
        Retourne la télémétrie complète d'un drone

        Args:
            uri: URI du drone

        Returns:
            Dict avec les données de télémétrie
        """
        try:
            drone = self.state_manager.get_drone(uri)
            if not drone:
                return {"error": f"Drone {uri} not found"}

            return {
                "uri": uri,
                "connected": drone.connected,
                "battery": {
                    "voltage": drone.battery_voltage,
                    "percent": drone.battery_percent
                },
                "position": {
                    "x": drone.position_x,
                    "y": drone.position_y,
                    "z": drone.position_z,
                },
                "attitude": {
                    "roll": drone.roll,
                    "pitch": drone.pitch,
                    "yaw": drone.yaw
                },
                "imu": {
                    "accelerometer": {
                        "x": drone.imu_ax,
                        "y": drone.imu_ay,
                        "z": drone.imu_az
                    },
                    "gyroscope": {
                        "x": drone.imu_gx,
                        "y": drone.imu_gy,
                        "z": drone.imu_gz
                    }
                },
                "barometer": {
                    "pressure": drone.baro_pressure,
                    "temperature": drone.baro_temperature,
                    "asl": drone.baro_asl
                },
                "connection_quality": drone.connection_quality,
                "firmware": drone.firmware_version,
                "decks": drone.decks_installed,
                "is_flying": drone.is_flying,
                "last_update": drone.last_update
            }

        except Exception as e:
            logger.error(f"Error getting telemetry for {uri}: {e}")
            return {
                "error": str(e)
            }

    def get_available_variables(self, uri: str, filter_pattern: str = ".*") -> Dict[str, Any]:
        """
        Retourne les variables disponibles pour logging

        Args:
            uri: URI du drone
            filter_pattern: Filtre regex

        Returns:
            Dict avec les variables disponibles
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"error": f"Drone {uri} not connected"}

            # Essayer de récupérer le TOC des logs
            if hasattr(cf, 'log') and hasattr(cf.log, 'toc'):
                variables = []
                try:
                    for group in cf.log.toc.groups:
                        for var in cf.log.toc.get_variables_in_group(group):
                            variables.append({
                                "name": f"{group}.{var.name}",
                                "type": str(var.type),
                                "group": group
                            })
                except Exception:
                    pass

                return {
                    "uri": uri,
                    "total_variables": len(variables),
                    "variables": variables[:50]  # Limiter pour la réponse
                }
            else:
                return {
                    "uri": uri,
                    "error": "TOC not available"
                }

        except Exception as e:
            logger.error(f"Error getting variables for {uri}: {e}")
            return {
                "error": str(e)
            }

    def start_logging(self, uri: str, variables: List[str], frequency_hz: int = 10) -> Dict[str, Any]:
        """
        Démarre le logging de variables spécifiques

        Args:
            uri: URI du drone
            variables: Liste des variables à logger
            frequency_hz: Fréquence d'échantillonnage

        Returns:
            Dict avec le statut
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"success": False, "error": f"Drone {uri} not connected"}

            if LogConfig is None:
                return {"success": False, "error": "cflib not available"}

            logger.info(f"Starting logging for {uri}: {variables}")

            # Créer une config de log
            log_config = LogConfig(name=f"logging_{int(time.time())}", period_in_ms=int(1000/frequency_hz))

            for var in variables:
                try:
                    log_config.add_variable(var)
                except Exception as e:
                    logger.warning(f"Could not add variable {var}: {e}")

            # Ajouter le callback pour les données
            def log_callback(timestamp, data, logconf):
                # Mettre à jour l'état du drone avec les données
                self.state_manager.update_drone_telemetry(uri, **data)

            # FIXED: Correct attribute name is data_received_cb, not data_received_callback
            log_config.data_received_cb.add_callback(log_callback)

            # Démarrer le logging
            if hasattr(cf, 'log'):
                cf.log.add_config(log_config)
                log_config.start()

            self.active_logs[uri] = variables

            return {
                "success": True,
                "uri": uri,
                "variables_count": len(variables),
                "frequency_hz": frequency_hz
            }

        except Exception as e:
            logger.error(f"Error starting logging for {uri}: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def stop_logging(self, uri: str) -> Dict[str, Any]:
        """
        Arrête le logging pour un drone

        Args:
            uri: URI du drone

        Returns:
            Dict avec le statut
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"success": False, "error": f"Drone {uri} not connected"}

            # Arrêter tous les logs actifs
            if hasattr(cf, 'log'):
                for log_config in cf.log.log_blocks:
                    try:
                        log_config.stop()
                        cf.log.remove_config(log_config)
                    except Exception as e:
                        logger.warning(f"Error stopping log config: {e}")

            self.active_logs.pop(uri, None)

            logger.info(f"Stopped logging for {uri}")

            return {
                "success": True,
                "uri": uri
            }

        except Exception as e:
            logger.error(f"Error stopping logging for {uri}: {e}")
            return {
                "success": False,
                "error": str(e)
            }

    def get_console_logs(self, uri: str, max_lines: int = 50) -> Dict[str, Any]:
        """
        Retourne les messages de console du drone

        Args:
            uri: URI du drone
            max_lines: Nombre max de lignes

        Returns:
            Dict avec les logs
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"error": f"Drone {uri} not connected"}

            console_logs = []
            if hasattr(cf, 'console'):
                try:
                    # Récupérer les logs de console s'ils sont disponibles
                    console_logs = []  # À compléter selon l'API cflib
                except Exception as e:
                    logger.warning(f"Error reading console logs: {e}")

            return {
                "uri": uri,
                "console_logs": console_logs
            }

        except Exception as e:
            logger.error(f"Error getting console logs for {uri}: {e}")
            return {
                "error": str(e)
            }
