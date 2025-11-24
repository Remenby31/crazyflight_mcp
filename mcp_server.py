#!/usr/bin/env python3
"""
Serveur MCP Crazyflie
Expose tous les outils pour contrôler les drones Crazyflie
"""

import asyncio
import logging
import sys
import json
from typing import Any, Dict, List, Optional
from pathlib import Path

# Configuration logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('crazyflie_mcp.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Import MCP SDK
try:
    from mcp.server import Server
    from mcp.types import Tool, TextContent, ToolResult
except ImportError:
    logger.error("MCP SDK not installed. Install with: pip install mcp")
    sys.exit(1)

# Importer les modules
from core import (
    USBDetector,
    ConnectionManager,
    StateManager,
    ErrorHandler,
    ErrorLevel
)
from controllers import (
    FlightController,
    LoggingController,
    ParamController,
    MocapController,
    AIController
)

# Configuration
CONFIG_FILE = Path(__file__).parent / "config.yaml"


class CrazyflieServer:
    """Serveur MCP pour Crazyflie"""

    def __init__(self, config_file: Optional[Path] = None):
        """
        Initialise le serveur

        Args:
            config_file: Chemin vers le fichier de configuration
        """
        self.config_file = config_file or CONFIG_FILE
        self.config = self._load_config()

        # Initialiser les composants
        self.error_handler = ErrorHandler(self.config)
        self.state_manager = StateManager(self.config)
        self.usb_detector = USBDetector(self.config)
        self.connection_manager = ConnectionManager(
            self.config,
            self.state_manager,
            self.error_handler
        )

        # Initialiser les contrôleurs
        self.flight_controller = FlightController(
            self.connection_manager,
            self.state_manager,
            self.error_handler
        )
        self.logging_controller = LoggingController(
            self.connection_manager,
            self.state_manager,
            self.error_handler
        )
        self.param_controller = ParamController(
            self.connection_manager,
            self.state_manager,
            self.error_handler
        )
        self.mocap_controller = MocapController(
            self.connection_manager,
            self.state_manager,
            self.error_handler
        )
        self.ai_controller = AIController(
            self.connection_manager,
            self.state_manager,
            self.error_handler
        )

        # Créer le serveur MCP
        self.mcp_server = Server("crazyflie-mcp")
        self._register_tools()

        logger.info("Crazyflie MCP Server initialized")

    def _load_config(self) -> Dict[str, Any]:
        """Charge la configuration depuis YAML"""
        try:
            import yaml
            with open(self.config_file, 'r') as f:
                config = yaml.safe_load(f)
            return config.get('mcp_crazyflie', {})
        except ImportError:
            logger.warning("PyYAML not installed, using empty config")
            return {}
        except Exception as e:
            logger.error(f"Error loading config: {e}")
            return {}

    def _register_tools(self):
        """Enregistre tous les tools MCP"""

        # Tools de découverte et connexion (cf_*)
        self._register_cf_tools()

        # Tools de contrôle de vol (flight_*)
        self._register_flight_tools()

        # Tools de logging (log_*)
        self._register_logging_tools()

        # Tools de paramètres (param_*)
        self._register_param_tools()

        # Tools Motion Capture (mocap_*)
        self._register_mocap_tools()

        # Tools AI Deck (ai_*)
        self._register_ai_tools()

        # Tools de diagnostic (diag_*)
        self._register_diag_tools()

        logger.info(f"Registered {len(self.mcp_server.tools)} MCP tools")

    def _register_cf_tools(self):
        """Enregistre les tools de découverte et connexion"""

        @self.mcp_server.call_tool
        async def cf_scan_drones(channels: Optional[List[int]] = None, timeout_seconds: float = 5) -> ToolResult:
            """Scanne tous les drones disponibles"""
            try:
                drones = self.connection_manager.scan_drones(channels, timeout_seconds)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps({
                            "drones_found": drones,
                            "count": len(drones)
                        }, indent=2)
                    )],
                    is_error=False
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

        @self.mcp_server.call_tool
        async def cf_connect(uri: str, auto_reconnect: bool = True) -> ToolResult:
            """Connecte au drone"""
            try:
                success = self.connection_manager.connect(uri)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps({
                            "success": success,
                            "uri": uri,
                            "message": "Connected" if success else "Failed to connect"
                        }, indent=2)
                    )],
                    is_error=not success
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

        @self.mcp_server.call_tool
        async def cf_disconnect(uri: str, force: bool = False) -> ToolResult:
            """Déconnecte du drone"""
            try:
                success = self.connection_manager.disconnect(uri, force)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps({
                            "success": success,
                            "uri": uri
                        }, indent=2)
                    )],
                    is_error=not success
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

        @self.mcp_server.call_tool
        async def cf_list_connected() -> ToolResult:
            """Liste les drones connectés"""
            try:
                connected = self.connection_manager.get_connected_uris()
                summary = self.state_manager.get_summary()
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(summary, indent=2)
                    )],
                    is_error=False
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

        @self.mcp_server.call_tool
        async def cf_get_radio_status() -> ToolResult:
            """Statut de la Crazyradio"""
            try:
                is_connected = self.usb_detector.is_crazyradio_connected()
                device_count = self.usb_detector.get_connected_count()
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps({
                            "radio_detected": is_connected,
                            "device_count": device_count,
                            "crazyradio_2_0": is_connected
                        }, indent=2)
                    )],
                    is_error=False
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

    def _register_flight_tools(self):
        """Enregistre les tools de contrôle de vol"""

        @self.mcp_server.call_tool
        async def flight_takeoff(uri: str, height_m: float = 0.5, duration_s: float = 2.0) -> ToolResult:
            """Décollage automatique"""
            try:
                result = self.flight_controller.takeoff(uri, height_m, duration_s)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(result, indent=2)
                    )],
                    is_error=not result.get("success", False)
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

        @self.mcp_server.call_tool
        async def flight_land(uri: str, duration_s: float = 2.0) -> ToolResult:
            """Atterrissage automatique"""
            try:
                result = self.flight_controller.land(uri, duration_s)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(result, indent=2)
                    )],
                    is_error=not result.get("success", False)
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

        @self.mcp_server.call_tool
        async def flight_goto(uri: str, x: float, y: float, z: float,
                            yaw: float = 0, duration_s: float = 2.0) -> ToolResult:
            """Déplacement vers une position"""
            try:
                result = self.flight_controller.goto(uri, x, y, z, yaw, duration_s)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(result, indent=2)
                    )],
                    is_error=not result.get("success", False)
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

        @self.mcp_server.call_tool
        async def flight_emergency_stop(uri: Optional[str] = None) -> ToolResult:
            """Arrêt d'urgence"""
            try:
                result = self.flight_controller.emergency_stop(uri)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(result, indent=2)
                    )],
                    is_error=not result.get("success", False)
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

        @self.mcp_server.call_tool
        async def flight_get_position(uri: str) -> ToolResult:
            """Récupère la position actuelle"""
            try:
                drone = self.state_manager.get_drone(uri)
                if not drone:
                    return ToolResult(
                        content=[TextContent(type="text", text=f"Drone {uri} not found")],
                        is_error=True
                    )

                position = {
                    "x": drone.position_x,
                    "y": drone.position_y,
                    "z": drone.position_z,
                    "yaw": drone.yaw,
                    "timestamp": drone.last_update
                }
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(position, indent=2)
                    )],
                    is_error=False
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

    def _register_logging_tools(self):
        """Enregistre les tools de logging"""

        @self.mcp_server.call_tool
        async def log_get_telemetry(uri: str) -> ToolResult:
            """Récupère la télémétrie complète"""
            try:
                telemetry = self.logging_controller.get_telemetry(uri)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(telemetry, indent=2)
                    )],
                    is_error="error" in telemetry
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

        @self.mcp_server.call_tool
        async def log_get_variables(uri: str, filter: str = ".*") -> ToolResult:
            """Liste les variables disponibles"""
            try:
                result = self.logging_controller.get_available_variables(uri, filter)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(result, indent=2)
                    )],
                    is_error="error" in result
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

    def _register_param_tools(self):
        """Enregistre les tools de paramètres"""

        @self.mcp_server.call_tool
        async def param_list(uri: str) -> ToolResult:
            """Liste les paramètres"""
            try:
                result = self.param_controller.list_parameters(uri)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(result, indent=2)
                    )],
                    is_error="error" in result
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

    def _register_mocap_tools(self):
        """Enregistre les tools Motion Capture"""

        @self.mcp_server.call_tool
        async def mocap_send_position(uri: str, x: float, y: float, z: float,
                                     qx: float = 0, qy: float = 0, qz: float = 0, qw: float = 1) -> ToolResult:
            """Envoie une position Motion Capture"""
            try:
                result = self.mocap_controller.send_position(uri, x, y, z, qx, qy, qz, qw)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(result, indent=2)
                    )],
                    is_error=not result.get("success", False)
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

    def _register_ai_tools(self):
        """Enregistre les tools AI Deck"""

        @self.mcp_server.call_tool
        async def ai_deck_detect(uri: str) -> ToolResult:
            """Détecte AI Deck"""
            try:
                result = self.ai_controller.detect_ai_deck(uri)
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps(result, indent=2)
                    )],
                    is_error="error" in result
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

    def _register_diag_tools(self):
        """Enregistre les tools de diagnostic"""

        @self.mcp_server.call_tool
        async def diag_get_error_log(max_errors: int = 50) -> ToolResult:
            """Récupère l'historique des erreurs"""
            try:
                errors = self.error_handler.get_errors(limit=max_errors)
                summary = self.error_handler.get_summary()
                return ToolResult(
                    content=[TextContent(
                        type="text",
                        text=json.dumps({
                            "summary": summary,
                            "recent_errors": errors
                        }, indent=2)
                    )],
                    is_error=False
                )
            except Exception as e:
                return ToolResult(
                    content=[TextContent(type="text", text=str(e))],
                    is_error=True
                )

    async def run(self):
        """Lance le serveur MCP"""
        logger.info("Starting Crazyflie MCP Server...")

        # Démarrer la détection USB
        self.usb_detector.start_watching()

        # Démarrer le serveur
        async with self.mcp_server:
            logger.info("Crazyflie MCP Server is running")
            # Maintenir le serveur actif
            while True:
                await asyncio.sleep(1)

    def cleanup(self):
        """Nettoyage à l'arrêt"""
        logger.info("Cleaning up...")
        self.usb_detector.stop_watching()
        self.connection_manager.close_all_connections()
        self.state_manager.save_state()
        logger.info("Cleanup complete")


async def main():
    """Point d'entrée principal"""
    server = CrazyflieServer()

    try:
        await server.run()
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
    finally:
        server.cleanup()
        logger.info("Server stopped")


if __name__ == "__main__":
    asyncio.run(main())
