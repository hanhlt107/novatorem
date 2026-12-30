"""
Custom exceptions for the music widget application.

Provides specific exception types for better error handling and user feedback.
"""

from __future__ import annotations


class MusicWidgetError(Exception):
    """Base exception for all music widget errors."""

    def __init__(self, message: str, status_code: int = 500):
        self.message = message
        self.status_code = status_code
        super().__init__(self.message)


class ConfigurationError(MusicWidgetError):
    """Raised when required configuration is missing or invalid."""

    def __init__(self, message: str):
        super().__init__(message, status_code=500)


class ServiceNotConfiguredError(ConfigurationError):
    """Raised when no music service is configured."""

    def __init__(self):
        super().__init__(
            "No music service configured. "
            "Set SPOTIFY_*, LISTENBRAINZ_USERNAME or LAST_FM_*."
        )


class AuthenticationError(MusicWidgetError):
    """Raised when authentication with a music service fails."""

    def __init__(self, service: str, details: str = ""):
        message = f"Authentication failed with {service}"
        if details:
            message += f": {details}"
        super().__init__(message, status_code=401)


class APIError(MusicWidgetError):
    """Raised when an API request fails."""

    def __init__(self, service: str, status_code: int, details: str = ""):
        message = f"{service} API error (HTTP {status_code})"
        if details:
            message += f": {details}"
        super().__init__(message, status_code=502)


class NoTracksError(MusicWidgetError):
    """
    Raised when no tracks are available from the service.

    Note the 200 status code: this is not really an error from the client's
    point of view, and image proxies (GitHub's camo in particular) need a
    body to render.  A 204 would be stripped to zero bytes by the WSGI layer
    per RFC 7231, leaving a broken image in the README.
    """

    def __init__(self, service: str):
        super().__init__(
            f"No tracks available from {service}",
            status_code=200
        )


class ImageProcessingError(MusicWidgetError):
    """Raised when image loading or processing fails."""

    def __init__(self, details: str = ""):
        message = "Failed to process album art"
        if details:
            message += f": {details}"
        super().__init__(message, status_code=500)


class InvalidParameterError(MusicWidgetError):
    """Raised when a request parameter is invalid."""

    def __init__(self, param_name: str, details: str = ""):
        message = f"Invalid parameter: {param_name}"
        if details:
            message += f" - {details}"
        super().__init__(message, status_code=400)
