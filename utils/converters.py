"""
Convertisseurs et utilitaires mathématiques pour Crazyflie
"""
import math
from typing import Tuple, List
import numpy as np


def euler_to_quaternion(roll: float, pitch: float, yaw: float) -> Tuple[float, float, float, float]:
    """
    Convertit angles Euler (en degrés) vers quaternion (x, y, z, w)

    Args:
        roll: Rotation autour de l'axe X en degrés
        pitch: Rotation autour de l'axe Y en degrés
        yaw: Rotation autour de l'axe Z en degrés

    Returns:
        Tuple (qx, qy, qz, qw)
    """
    # Convertir en radians
    roll_rad = math.radians(roll)
    pitch_rad = math.radians(pitch)
    yaw_rad = math.radians(yaw)

    # Formule de conversion
    cr = math.cos(roll_rad * 0.5)
    sr = math.sin(roll_rad * 0.5)
    cp = math.cos(pitch_rad * 0.5)
    sp = math.sin(pitch_rad * 0.5)
    cy = math.cos(yaw_rad * 0.5)
    sy = math.sin(yaw_rad * 0.5)

    qw = cr * cp * cy + sr * sp * sy
    qx = sr * cp * cy - cr * sp * sy
    qy = cr * sp * cy + sr * cp * sy
    qz = cr * cp * sy - sr * sp * cy

    return qx, qy, qz, qw


def quaternion_to_euler(qx: float, qy: float, qz: float, qw: float) -> Tuple[float, float, float]:
    """
    Convertit quaternion vers angles Euler (en degrés)

    Args:
        qx, qy, qz, qw: Composantes du quaternion

    Returns:
        Tuple (roll, pitch, yaw) en degrés
    """
    # Roll (rotation autour de X)
    sinr_cosp = 2 * (qw * qx + qy * qz)
    cosr_cosp = 1 - 2 * (qx * qx + qy * qy)
    roll = math.atan2(sinr_cosp, cosr_cosp)

    # Pitch (rotation autour de Y)
    sinp = 2 * (qw * qy - qz * qx)
    if abs(sinp) >= 1:
        pitch = math.copysign(math.pi / 2, sinp)
    else:
        pitch = math.asin(sinp)

    # Yaw (rotation autour de Z)
    siny_cosp = 2 * (qw * qz + qx * qy)
    cosy_cosp = 1 - 2 * (qy * qy + qz * qz)
    yaw = math.atan2(siny_cosp, cosy_cosp)

    # Convertir en degrés
    return math.degrees(roll), math.degrees(pitch), math.degrees(yaw)


def normalize_quaternion(qx: float, qy: float, qz: float, qw: float) -> Tuple[float, float, float, float]:
    """Normalise un quaternion"""
    norm = math.sqrt(qx*qx + qy*qy + qz*qz + qw*qw)
    if norm == 0:
        return 0, 0, 0, 1  # Quaternion par défaut
    return qx/norm, qy/norm, qz/norm, qw/norm


def distance_3d(x1: float, y1: float, z1: float, x2: float, y2: float, z2: float) -> float:
    """Calcule la distance Euclidienne entre deux points 3D"""
    return math.sqrt((x2-x1)**2 + (y2-y1)**2 + (z2-z1)**2)


def velocity_from_positions(x1: float, y1: float, z1: float,
                            x2: float, y2: float, z2: float,
                            dt: float) -> Tuple[float, float, float]:
    """
    Calcule la vitesse entre deux positions et un intervalle de temps

    Args:
        x1, y1, z1: Position initiale
        x2, y2, z2: Position finale
        dt: Intervalle de temps en secondes

    Returns:
        Tuple (vx, vy, vz)
    """
    if dt == 0:
        return 0, 0, 0
    return (x2-x1)/dt, (y2-y1)/dt, (z2-z1)/dt


def battery_percent_from_voltage(voltage: float) -> float:
    """
    Convertit une tension batterie en pourcentage
    Basé sur courbe de décharge LiPo 1S (3.0V à 4.2V)
    """
    # Calibration empirique LiPo 1S
    MIN_V = 3.0
    MAX_V = 4.2

    if voltage <= MIN_V:
        return 0.0
    if voltage >= MAX_V:
        return 100.0

    # Interpolation linéaire simple
    percent = ((voltage - MIN_V) / (MAX_V - MIN_V)) * 100
    return max(0, min(100, percent))


def voltage_from_battery_percent(percent: float) -> float:
    """Convertit un pourcentage batterie vers tension estimée"""
    MIN_V = 3.0
    MAX_V = 4.2
    return MIN_V + (percent / 100.0) * (MAX_V - MIN_V)


def wrap_angle(angle_deg: float) -> float:
    """Ramène un angle entre -180 et 180 degrés"""
    while angle_deg > 180:
        angle_deg -= 360
    while angle_deg < -180:
        angle_deg += 360
    return angle_deg


def rotate_vector_yaw(vx: float, vy: float, yaw_deg: float) -> Tuple[float, float]:
    """
    Rotate un vecteur (vx, vy) autour de l'axe Z (yaw)

    Args:
        vx, vy: Composantes du vecteur
        yaw_deg: Angle de rotation en degrés

    Returns:
        Tuple (vx_rotated, vy_rotated)
    """
    yaw_rad = math.radians(yaw_deg)
    cos_y = math.cos(yaw_rad)
    sin_y = math.sin(yaw_rad)

    vx_rot = vx * cos_y - vy * sin_y
    vy_rot = vx * sin_y + vy * cos_y

    return vx_rot, vy_rot


def bearing_to_waypoint(x_from: float, y_from: float, x_to: float, y_to: float) -> float:
    """
    Calcule le relèvement (bearing) en degrés pour aller de (x_from, y_from) à (x_to, y_to)

    Returns:
        Angle en degrés (0=Nord, 90=Est)
    """
    dx = x_to - x_from
    dy = y_to - y_from

    angle_rad = math.atan2(dx, dy)
    angle_deg = math.degrees(angle_rad)

    return wrap_angle(angle_deg)


def sigmoid(x: float) -> float:
    """Fonction sigmoïde pour ramping doux"""
    return 1 / (1 + math.exp(-x))


def smooth_acceleration(current: float, target: float, max_accel: float, dt: float) -> float:
    """
    Accélération lisse avec limite d'accélération

    Args:
        current: Valeur actuelle
        target: Valeur cible
        max_accel: Accélération maximale (changement par seconde)
        dt: Intervalle de temps en secondes

    Returns:
        Nouvelle valeur
    """
    max_change = max_accel * dt
    diff = target - current

    if diff > max_change:
        return current + max_change
    elif diff < -max_change:
        return current - max_change
    else:
        return target
