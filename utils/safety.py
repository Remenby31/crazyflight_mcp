"""
Vérifications de sécurité pour les drones Crazyflie
"""
from typing import List, Tuple, Dict, Any
from dataclasses import dataclass
from enum import Enum


class SafetyLevel(Enum):
    """Niveaux de sécurité"""
    SAFE = "safe"
    WARNING = "warning"
    CRITICAL = "critical"
    BLOCKED = "blocked"


@dataclass
class SafetyCheck:
    """Résultat d'une vérification de sécurité"""
    name: str
    level: SafetyLevel
    message: str
    passed: bool


class SafetyValidator:
    """Validateur de sécurité pour les opérations de vol"""

    def __init__(self, config: Dict[str, Any]):
        """
        Args:
            config: Configuration de sécurité depuis config.yaml
        """
        self.config = config
        self.checks: List[SafetyCheck] = []

    def reset_checks(self):
        """Réinitialise la liste des vérifications"""
        self.checks = []

    def check_battery_voltage(self, voltage: float) -> SafetyCheck:
        """Vérifie la tension batterie"""
        critical_v = self.config.get('battery_critical_threshold_v', 3.0)
        warning_v = self.config.get('battery_warning_threshold_v', 3.2)
        min_v = self.config.get('min_battery_for_flight_v', 3.1)

        if voltage < critical_v:
            return SafetyCheck(
                name="battery_critical",
                level=SafetyLevel.BLOCKED,
                message=f"Batterie critique: {voltage:.2f}V < {critical_v}V",
                passed=False
            )
        elif voltage < warning_v:
            return SafetyCheck(
                name="battery_warning",
                level=SafetyLevel.WARNING,
                message=f"Batterie faible: {voltage:.2f}V < {warning_v}V",
                passed=True
            )
        elif voltage < min_v:
            return SafetyCheck(
                name="battery_below_min_flight",
                level=SafetyLevel.CRITICAL,
                message=f"Batterie insuffisante pour voler: {voltage:.2f}V < {min_v}V",
                passed=False
            )
        else:
            return SafetyCheck(
                name="battery_ok",
                level=SafetyLevel.SAFE,
                message=f"Batterie OK: {voltage:.2f}V",
                passed=True
            )

    def check_position_in_bounds(self, x: float, y: float, z: float) -> SafetyCheck:
        """Vérifie que la position est dans les limites de la cage"""
        max_height = self.config.get('max_flight_height_m', 2.5)

        if z < 0:
            return SafetyCheck(
                name="position_negative_height",
                level=SafetyLevel.BLOCKED,
                message=f"Hauteur négative: {z}m",
                passed=False
            )
        elif z > max_height:
            return SafetyCheck(
                name="position_too_high",
                level=SafetyLevel.BLOCKED,
                message=f"Hauteur trop haute: {z}m > {max_height}m",
                passed=False
            )
        else:
            return SafetyCheck(
                name="position_ok",
                level=SafetyLevel.SAFE,
                message=f"Position valide: ({x:.2f}, {y:.2f}, {z:.2f})",
                passed=True
            )

    def check_velocity_magnitude(self, vx: float, vy: float, vz: float) -> SafetyCheck:
        """Vérifie la magnitude de la vitesse"""
        max_vel = self.config.get('max_flight_velocity_m_s', 2.0)

        mag = (vx**2 + vy**2 + vz**2) ** 0.5

        if mag > max_vel:
            return SafetyCheck(
                name="velocity_too_high",
                level=SafetyLevel.BLOCKED,
                message=f"Vitesse trop élevée: {mag:.2f}m/s > {max_vel}m/s",
                passed=False
            )
        else:
            return SafetyCheck(
                name="velocity_ok",
                level=SafetyLevel.SAFE,
                message=f"Vitesse OK: {mag:.2f}m/s",
                passed=True
            )

    def check_connection_quality(self, quality_percent: float) -> SafetyCheck:
        """Vérifie la qualité de connexion radio"""
        if quality_percent < 30:
            return SafetyCheck(
                name="connection_poor",
                level=SafetyLevel.CRITICAL,
                message=f"Connexion radio faible: {quality_percent:.0f}%",
                passed=False
            )
        elif quality_percent < 50:
            return SafetyCheck(
                name="connection_warning",
                level=SafetyLevel.WARNING,
                message=f"Connexion radio dégradée: {quality_percent:.0f}%",
                passed=True
            )
        else:
            return SafetyCheck(
                name="connection_ok",
                level=SafetyLevel.SAFE,
                message=f"Connexion OK: {quality_percent:.0f}%",
                passed=True
            )

    def validate_takeoff(self, drone_state: Dict[str, Any]) -> Tuple[bool, List[SafetyCheck]]:
        """
        Valide qu'un décollage est sûr

        Returns:
            Tuple (is_safe, checks)
        """
        self.reset_checks()

        # Vérifications critiques
        voltage_check = self.check_battery_voltage(drone_state.get('battery_voltage', 0))
        self.checks.append(voltage_check)

        connection_check = self.check_connection_quality(drone_state.get('connection_quality', 0))
        self.checks.append(connection_check)

        # Vérifier que le drone est au sol
        z = drone_state.get('position_z', 0)
        if z > 0.1:  # Plus de 10cm du sol
            ground_check = SafetyCheck(
                name="not_on_ground",
                level=SafetyLevel.BLOCKED,
                message=f"Drone trop haut: {z:.2f}m (doit être au sol)",
                passed=False
            )
            self.checks.append(ground_check)

        # Déterminer si le décollage est sûr
        is_safe = all(check.passed for check in self.checks)
        has_blocker = any(check.level == SafetyLevel.BLOCKED for check in self.checks)

        return not has_blocker and is_safe, self.checks

    def validate_land(self, drone_state: Dict[str, Any]) -> Tuple[bool, List[SafetyCheck]]:
        """
        Valide qu'un atterrissage est sûr

        Returns:
            Tuple (is_safe, checks)
        """
        self.reset_checks()

        # L'atterrissage est généralement sûr, sauf en cas de perte de connexion
        connection_check = self.check_connection_quality(drone_state.get('connection_quality', 0))
        self.checks.append(connection_check)

        is_safe = all(check.passed for check in self.checks)
        return is_safe, self.checks

    def validate_flight(self, drone_state: Dict[str, Any], target_position: Tuple[float, float, float]) -> Tuple[bool, List[SafetyCheck]]:
        """
        Valide qu'un vol vers une position cible est sûr

        Returns:
            Tuple (is_safe, checks)
        """
        self.reset_checks()

        # Batterie
        voltage_check = self.check_battery_voltage(drone_state.get('battery_voltage', 0))
        self.checks.append(voltage_check)

        # Connexion
        connection_check = self.check_connection_quality(drone_state.get('connection_quality', 0))
        self.checks.append(connection_check)

        # Position cible
        pos_check = self.check_position_in_bounds(*target_position)
        self.checks.append(pos_check)

        is_safe = all(check.passed for check in self.checks)
        has_blocker = any(check.level == SafetyLevel.BLOCKED for check in self.checks)

        return not has_blocker and is_safe, self.checks

    def get_summary(self) -> Dict[str, Any]:
        """Retourne un résumé des vérifications"""
        if not self.checks:
            return {"status": "no_checks_performed"}

        return {
            "total_checks": len(self.checks),
            "passed": sum(1 for c in self.checks if c.passed),
            "warnings": sum(1 for c in self.checks if c.level == SafetyLevel.WARNING),
            "critical": sum(1 for c in self.checks if c.level == SafetyLevel.CRITICAL),
            "blocked": sum(1 for c in self.checks if c.level == SafetyLevel.BLOCKED),
            "checks": [
                {
                    "name": c.name,
                    "level": c.level.value,
                    "message": c.message,
                    "passed": c.passed
                }
                for c in self.checks
            ]
        }
