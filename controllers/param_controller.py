"""
Contrôleur de paramètres
"""
import logging
from typing import Dict, List, Any, Optional

logger = logging.getLogger(__name__)


class ParamController:
    """Contrôleur de paramètres du drone"""

    def __init__(self, connection_manager, state_manager, error_handler):
        self.connection_manager = connection_manager
        self.state_manager = state_manager
        self.error_handler = error_handler

    def list_parameters(self, uri: str, group: Optional[str] = None) -> Dict[str, Any]:
        """Liste les paramètres disponibles"""
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"error": f"Drone {uri} not connected"}

            parameters = []
            if hasattr(cf, 'param') and hasattr(cf.param, 'toc'):
                try:
                    for p in cf.param.toc.get_all_params():
                        params_dict = {
                            "name": p.name,
                            "type": str(p.ctype),
                            "access": p.access
                        }
                        if not group or group in p.name:
                            parameters.append(params_dict)
                except Exception as e:
                    logger.warning(f"Error listing params: {e}")

            return {
                "uri": uri,
                "total_parameters": len(parameters),
                "parameters": parameters
            }

        except Exception as e:
            logger.error(f"Error listing parameters for {uri}: {e}")
            return {"error": str(e)}

    def get_parameter(self, uri: str, param_name: str) -> Dict[str, Any]:
        """Récupère la valeur d'un paramètre"""
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"error": f"Drone {uri} not connected"}

            # Récupérer le paramètre (à compléter selon API cflib)
            value = None
            if hasattr(cf, 'param'):
                try:
                    value = cf.param.get_value(param_name)
                except Exception as e:
                    logger.warning(f"Error getting param {param_name}: {e}")

            return {
                "uri": uri,
                "parameter": param_name,
                "value": value
            }

        except Exception as e:
            logger.error(f"Error getting parameter {param_name}: {e}")
            return {"error": str(e)}

    def set_parameter(self, uri: str, param_name: str, value: Any) -> Dict[str, Any]:
        """Modifie un paramètre"""
        try:
            cf = self.connection_manager.get_crazyflie(uri)
            if cf is None:
                return {"success": False, "error": f"Drone {uri} not connected"}

            logger.info(f"Setting {param_name} = {value} for {uri}")

            if hasattr(cf, 'param'):
                try:
                    cf.param.set_value(param_name, value)
                except Exception as e:
                    logger.error(f"Error setting param {param_name}: {e}")
                    return {"success": False, "error": str(e)}

            return {
                "success": True,
                "uri": uri,
                "parameter": param_name,
                "value": value
            }

        except Exception as e:
            logger.error(f"Error setting parameter {param_name}: {e}")
            return {"success": False, "error": str(e)}
