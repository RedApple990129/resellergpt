"""
Authentication package for ResellerGPT

This package contains authentication services, middleware, and utilities.
"""
 
from .auth_service import AuthService, get_auth_service, AuthenticationError
from .middleware import AuthenticationMiddleware 