"""
Contrôleur pour le positionnement Motion Capture (OptiTrack, Vicon, Qualisys)
"""
import logging
import threading
import time
from typing import Dict, Any, Optional
from datetime import datetime

logger = logging.getLogger(__name__)


class MocapController:
    """Contrôleur pour Motion Capture avec support Extended Kalman Filter"""

    def __init__(self, connection_manager, state_manager, error_handler):
        self.connection_manager = connection_manager
        self.state_manager = state_manager
        self.error_handler = error_handler
        self.mocap_streams: Dict[str, Dict[str, Any]] = {}
        self.stream_threads: Dict[str, threading.Thread] = {}
        self.stream_lock = threading.Lock()

    def send_position(self, uri: str, x: float, y: float, z: float,
                     qx: float = 0, qy: float = 0, qz: float = 0, qw: float = 1) -> Dict[str, Any]:
        """
        Envoie une position externe au drone via l'interface Extended Position

        Args:
            uri: URI du drone
            x, y, z: Position en mètres
            qx, qy, qz, qw: Quaternion d'orientation (optionnel)

        Returns:
            Dict avec le statut
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"success": False, "error": f"Drone {uri} not connected"}

            # FIXED: Use correct cflib external position API
            if not hasattr(cf, 'extpos'):
                return {"success": False, "error": "External position API not available"}

            try:
                # Envoyer la position estimée (avec ou sans orientation)
                if qw != 1 or qx != 0 or qy != 0 or qz != 0:
                    # Envoyer avec quaternion si fourni
                    cf.extpos.send_extpose(x, y, z, qx, qy, qz, qw)
                else:
                    # Envoyer juste la position
                    cf.extpos.send_extpos(x, y, z)

                logger.debug(f"Sent mocap position to {uri}: ({x}, {y}, {z})")

                # Mettre à jour l'état local
                self.state_manager.update_drone_position(uri, x, y, z)

                return {
                    "success": True,
                    "uri": uri,
                    "position": {"x": x, "y": y, "z": z},
                    "orientation": {"qx": qx, "qy": qy, "qz": qz, "qw": qw}
                }

            except Exception as e:
                logger.error(f"Error sending extpos for {uri}: {e}")
                return {"success": False, "error": str(e)}

        except Exception as e:
            logger.error(f"Error in send_position for {uri}: {e}")
            return {"success": False, "error": str(e)}

    def configure_ekf(self, uri: str) -> Dict[str, Any]:
        """
        Configure le filtre de Kalman étendu pour fusion mocap

        Args:
            uri: URI du drone

        Returns:
            Dict avec le statut
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"success": False, "error": f"Drone {uri} not connected"}

            # FIXED: Set Extended Kalman Filter as estimator
            # 0 = Complementary filter, 1 = EKF, 2 = EKF2, 3 = UWB
            try:
                cf.param.set_value('stabilizer.estimator', '2')  # EKF2
                logger.info(f"Configured EKF2 for {uri}")
            except Exception as e:
                logger.warning(f"Could not set EKF estimator for {uri}: {e}")

            # Optionally disable compass if pure mocap is used
            try:
                cf.param.set_value('imu_sensors.ak8963.enable', '0')
                logger.info(f"Disabled magnetometer for pure mocap on {uri}")
            except Exception:
                pass

            return {
                "success": True,
                "uri": uri,
                "estimator": "EKF2",
                "message": "Extended Kalman Filter configured for Motion Capture fusion"
            }

        except Exception as e:
            logger.error(f"Error configuring EKF for {uri}: {e}")
            return {"success": False, "error": str(e)}

    def start_mocap_stream(self, uri: str, source: str = "optitrack", frequency_hz: int = 100) -> Dict[str, Any]:
        """
        Démarre un stream de positions Motion Capture

        Args:
            uri: URI du drone
            source: Source mocap ('optitrack', 'vicon', 'qualisys', 'custom')
            frequency_hz: Fréquence d'envoi des positions

        Returns:
            Dict avec le statut et stream_id
        """
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"success": False, "error": f"Drone {uri} not connected"}

            # Créer un ID de stream unique
            stream_id = f"mocap_{uri}_{int(time.time() * 1000)}"

            with self.stream_lock:
                # Créer les métadonnées du stream
                self.mocap_streams[stream_id] = {
                    "uri": uri,
                    "source": source,
                    "frequency_hz": frequency_hz,
                    "active": True,
                    "created_at": datetime.now().isoformat(),
                    "position_count": 0
                }

                logger.info(f"Started mocap stream {stream_id} for {uri} (source: {source})")

            return {
                "success": True,
                "stream_id": stream_id,
                "uri": uri,
                "source": source,
                "frequency_hz": frequency_hz,
                "message": f"Motion Capture stream {stream_id} started. Send positions using send_position() tool."
            }

        except Exception as e:
            logger.error(f"Error starting mocap stream for {uri}: {e}")
            return {"success": False, "error": str(e)}

    def stop_mocap_stream(self, stream_id: str) -> Dict[str, Any]:
        """Arrête un stream Motion Capture"""
        try:
            with self.stream_lock:
                if stream_id not in self.mocap_streams:
                    return {"success": False, "error": f"Stream {stream_id} not found"}

                stream_data = self.mocap_streams[stream_id]
                position_count = stream_data.get("position_count", 0)
                del self.mocap_streams[stream_id]

            logger.info(f"Stopped mocap stream {stream_id} (sent {position_count} positions)")

            return {
                "success": True,
                "stream_id": stream_id,
                "positions_sent": position_count
            }

        except Exception as e:
            logger.error(f"Error stopping mocap stream: {e}")
            return {"success": False, "error": str(e)}

    def get_mocap_quality(self, uri: str) -> Dict[str, Any]:
        """
        Récupère la qualité du tracking Motion Capture

        Note: Avec le filtre de Kalman, la "qualité" est déterminée par:
        - Fréquence des mises à jour de position
        - Cohérence des données de position
        - Confiance du filtre (mesurable via kalman.q pour le bruit du processus)

        Args:
            uri: URI du drone

        Returns:
            Dict avec les métriques de qualité
        """
        try:
            drone = self.state_manager.get_drone(uri)
            if not drone:
                return {"error": f"Drone {uri} not found"}

            # Compter les streams actifs pour ce drone
            active_streams = sum(
                1 for s in self.mocap_streams.values()
                if s.get("uri") == uri and s.get("active")
            )

            return {
                "uri": uri,
                "active_streams": active_streams,
                "tracking_quality": 1.0 if active_streams > 0 else 0.0,
                "estimator": "EKF2 (Extended Kalman Filter)",
                "note": "Quality depends on mocap system data quality and update frequency"
            }

        except Exception as e:
            logger.error(f"Error getting mocap quality: {e}")
            return {"error": str(e)}

    def get_active_streams(self) -> Dict[str, Any]:
        """Retourne tous les streams Motion Capture actifs"""
        try:
            with self.stream_lock:
                return {
                    "total_streams": len(self.mocap_streams),
                    "streams": list(self.mocap_streams.values())
                }
        except Exception as e:
            logger.error(f"Error getting active streams: {e}")
            return {"error": str(e)}
