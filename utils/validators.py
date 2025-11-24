"""
Validation utilities pour les paramètres MCP tools
"""
from typing import Any, Dict, List, Union
from dataclasses import dataclass
import re


@dataclass
class Position:
    """Modèle pour une position 3D"""
    x: float
    y: float
    z: float
    yaw: float = 0.0


@dataclass
class DroneURI:
    """Validation d'un URI de drone"""
    uri: str


@dataclass
class VelocitySetpoint:
    """Modèle pour un setpoint de vitesse"""
    vx: float
    vy: float
    vz: float
    yaw_rate: float = 0.0


@dataclass
class Quaternion:
    """Modèle pour un quaternion"""
    x: float = 0.0
    y: float = 0.0
    z: float = 0.0
    w: float = 1.0


def validate_uri(uri: str) -> bool:
    """Valide le format d'un URI Crazyflie"""
    pattern = r"radio://\d+/\d+/\d+M/[0-9A-Fa-f]{10}"
    return bool(re.match(pattern, uri))


def validate_battery_voltage(voltage: float) -> bool:
    """Valide qu'une tension batterie est raisonnable"""
    # Batterie LiPo 2S: 6.0V (charged) à 5.0V (discharged)
    # Mais cflib utilise souvent une cellule donc 3.0V à 4.2V
    return 2.5 <= voltage <= 4.3


def validate_position(x: float, y: float, z: float) -> bool:
    """Valide une position 3D"""
    if z < 0:
        return False
    # Limites raisonnables pour une cage (à adapter selon la cage réelle)
    return -5 <= x <= 5 and -5 <= y <= 5 and 0 <= z <= 5


def validate_velocity(vx: float, vy: float, vz: float) -> bool:
    """Valide un vecteur de vitesse"""
    MAX_VEL = 5.0  # m/s max raisonnable
    return -MAX_VEL <= vx <= MAX_VEL and -MAX_VEL <= vy <= MAX_VEL and -MAX_VEL <= vz <= MAX_VEL


def validate_frequency(freq_hz: float) -> bool:
    """Valide une fréquence"""
    return 0.1 <= freq_hz <= 1000


def validate_duration(duration_s: float) -> bool:
    """Valide une durée"""
    return 0.1 <= duration_s <= 600  # 0.1s à 10 minutes max


def validate_battery_level(percent: float) -> bool:
    """Valide un pourcentage batterie"""
    return 0 <= percent <= 100
