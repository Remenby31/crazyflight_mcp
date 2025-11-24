"""
Gestion centralisée des erreurs et logging
"""
from typing import List, Dict, Any, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
import logging
from collections import deque
import threading

logger = logging.getLogger(__name__)


class ErrorLevel(Enum):
    """Niveaux d'erreur"""
    DEBUG = "debug"
    INFO = "info"
    WARNING = "warning"
    ERROR = "error"
    CRITICAL = "critical"


@dataclass
class ErrorEvent:
    """Événement d'erreur"""
    timestamp: str
    level: ErrorLevel
    component: str
    message: str
    details: Dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> Dict[str, Any]:
        return {
            "timestamp": self.timestamp,
            "level": self.level.value,
            "component": self.component,
            "message": self.message,
            "details": self.details
        }


class ErrorHandler:
    """Gestionnaire centralisé d'erreurs"""

    def __init__(self, config: Dict[str, Any], max_errors: int = 500):
        """
        Args:
            config: Configuration depuis config.yaml
            max_errors: Nombre max d'erreurs à garder en mémoire
        """
        self.config = config
        self.max_errors = max_errors
        self.error_history: deque = deque(maxlen=max_errors)
        self.lock = threading.RLock()

        # Statistiques
        self.error_counts: Dict[ErrorLevel, int] = {level: 0 for level in ErrorLevel}
        self.component_errors: Dict[str, int] = {}

    def log_error(self, level: ErrorLevel, component: str, message: str, details: Optional[Dict[str, Any]] = None):
        """
        Enregistre une erreur

        Args:
            level: Niveau d'erreur
            component: Composant d'où vient l'erreur
            message: Message d'erreur
            details: Détails supplémentaires
        """
        with self.lock:
            event = ErrorEvent(
                timestamp=datetime.now().isoformat(),
                level=level,
                component=component,
                message=message,
                details=details or {}
            )

            self.error_history.append(event)
            self.error_counts[level] += 1
            self.component_errors[component] = self.component_errors.get(component, 0) + 1

            # Log aussi dans le logger standard
            if level == ErrorLevel.DEBUG:
                logger.debug(f"[{component}] {message}", extra={"details": details})
            elif level == ErrorLevel.INFO:
                logger.info(f"[{component}] {message}", extra={"details": details})
            elif level == ErrorLevel.WARNING:
                logger.warning(f"[{component}] {message}", extra={"details": details})
            elif level == ErrorLevel.ERROR:
                logger.error(f"[{component}] {message}", extra={"details": details})
            elif level == ErrorLevel.CRITICAL:
                logger.critical(f"[{component}] {message}", extra={"details": details})

    def get_errors(self, level: Optional[ErrorLevel] = None, component: Optional[str] = None, limit: int = 50) -> List[Dict[str, Any]]:
        """
        Retourne les erreurs enregistrées avec filtres optionnels

        Args:
            level: Filtrer par niveau
            component: Filtrer par composant
            limit: Nombre max d'erreurs à retourner

        Returns:
            Liste des erreurs (les plus récentes en premier)
        """
        with self.lock:
            errors = list(self.error_history)

            # Appliquer les filtres
            if level is not None:
                errors = [e for e in errors if e.level == level]
            if component is not None:
                errors = [e for e in errors if e.component == component]

            # Retourner les plus récentes en premier
            errors = list(reversed(errors))[:limit]

            return [e.to_dict() for e in errors]

    def get_last_error(self) -> Optional[Dict[str, Any]]:
        """Retourne la dernière erreur"""
        with self.lock:
            if self.error_history:
                return self.error_history[-1].to_dict()
        return None

    def get_stats(self) -> Dict[str, Any]:
        """Retourne les statistiques d'erreurs"""
        with self.lock:
            return {
                "total_errors": len(self.error_history),
                "by_level": {level.value: count for level, count in self.error_counts.items()},
                "by_component": dict(self.component_errors),
                "most_recent_error": self.get_last_error()
            }

    def clear_errors(self):
        """Efface tout l'historique des erreurs"""
        with self.lock:
            self.error_history.clear()
            self.error_counts = {level: 0 for level in ErrorLevel}
            self.component_errors = {}
            logger.info("Error history cleared")

    def get_summary(self) -> Dict[str, Any]:
        """Retourne un résumé du statut des erreurs"""
        stats = self.get_stats()
        critical_count = stats['by_level'].get('critical', 0)
        error_count = stats['by_level'].get('error', 0)

        health_status = "healthy"
        if critical_count > 0:
            health_status = "critical"
        elif error_count > 2:
            health_status = "degraded"
        elif error_count > 0:
            health_status = "warning"

        return {
            "health_status": health_status,
            "error_stats": stats
        }


class ConnectionErrorHandler:
    """Gestionnaire spécialisé pour les erreurs de connexion"""

    def __init__(self, error_handler: ErrorHandler):
        """
        Args:
            error_handler: Gestionnaire d'erreurs global
        """
        self.error_handler = error_handler
        self.reconnection_attempts: Dict[str, int] = {}
        self.lock = threading.RLock()

    def handle_connection_lost(self, uri: str, reason: str):
        """Gère une perte de connexion"""
        with self.lock:
            self.error_handler.log_error(
                ErrorLevel.ERROR,
                "ConnectionManager",
                f"Connection lost to {uri}",
                {"uri": uri, "reason": reason}
            )

    def handle_reconnection_attempt(self, uri: str, attempt: int, max_attempts: int):
        """Enregistre une tentative de reconnexion"""
        with self.lock:
            self.reconnection_attempts[uri] = attempt
            self.error_handler.log_error(
                ErrorLevel.INFO,
                "ConnectionManager",
                f"Reconnection attempt {attempt}/{max_attempts} for {uri}",
                {"uri": uri, "attempt": attempt, "max_attempts": max_attempts}
            )

    def handle_reconnection_success(self, uri: str):
        """Enregistre une reconnexion réussie"""
        with self.lock:
            self.reconnection_attempts.pop(uri, None)
            self.error_handler.log_error(
                ErrorLevel.INFO,
                "ConnectionManager",
                f"Successfully reconnected to {uri}",
                {"uri": uri}
            )

    def handle_reconnection_failed(self, uri: str, max_attempts: int):
        """Enregistre un échec de reconnexion"""
        with self.lock:
            self.reconnection_attempts.pop(uri, None)
            self.error_handler.log_error(
                ErrorLevel.CRITICAL,
                "ConnectionManager",
                f"Failed to reconnect to {uri} after {max_attempts} attempts",
                {"uri": uri, "max_attempts": max_attempts}
            )

    def get_reconnection_status(self, uri: str) -> Optional[int]:
        """Retourne le nombre de tentatives de reconnexion"""
        with self.lock:
            return self.reconnection_attempts.get(uri)
