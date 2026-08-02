"""
Security Headers Middleware

Provides security headers for HTTP responses.
Implements OWASP recommendations for security headers.
"""

from typing import Dict, Optional, Set


class SecurityHeaders:
    """
    Security headers configuration and generation.
    
    Usage:
        headers = SecurityHeaders.get_headers()
        # Returns dict of security headers
    """

    # Content Security Policy
    CSP_DIRECTIVES = {
        "default-src": "'self'",
        "script-src": "'self' 'unsafe-inline' 'unsafe-eval'",
        "style-src": "'self' 'unsafe-inline'",
        "img-src": "'self' data: https:",
        "font-src": "'self' data:",
        "connect-src": "'self'",
        "frame-ancestors": "'none'",
        "form-action": "'self'",
        "base-uri": "'self'",
        "object-src": "'none'",
    }

    @classmethod
    def get_csp(cls) -> str:
        """Generate Content Security Policy header value."""
        return "; ".join(
            f"{directive} {sources}" 
            for directive, sources in cls.CSP_DIRECTIVES.items()
        )

    @classmethod
    def get_headers(cls, include_strict_transport: bool = True) -> Dict[str, str]:
        """
        Get all security headers.
        
        Args:
            include_strict_transport: Include HSTS header
            
        Returns:
            Dictionary of header name to value
        """
        headers = {
            # Prevent MIME type sniffing
            "X-Content-Type-Options": "nosniff",
            
            # Prevent clickjacking
            "X-Frame-Options": "DENY",
            
            # XSS Protection (legacy browsers)
            "X-XSS-Protection": "1; mode=block",
            
            # Content Security Policy
            "Content-Security-Policy": cls.get_csp(),
            
            # Referrer Policy
            "Referrer-Policy": "strict-origin-when-cross-origin",
            
            # Permissions Policy (disable unnecessary features)
            "Permissions-Policy": (
                "camera=(), "
                "microphone=(), "
                "geolocation=(), "
                "payment=(), "
                "usb=()"
            ),
            
            # Remove server identification
            "Server": "SmartCabinet",
            
            # Cache control for sensitive pages
            "Cache-Control": "no-store, no-cache, must-revalidate, private",
            "Pragma": "no-cache",
            "Expires": "0",
        }
        
        if include_strict_transport:
            headers.update({
                # HTTP Strict Transport Security
                "Strict-Transport-Security": (
                    "max-age=31536000; "
                    "includeSubDomains; "
                    "preload"
                ),
            })
        
        return headers

    @classmethod
    def get_api_headers(cls) -> Dict[str, str]:
        """Get security headers optimized for API responses."""
        return {
            "X-Content-Type-Options": "nosniff",
            "X-Frame-Options": "DENY",
            "X-XSS-Protection": "1; mode=block",
            "Referrer-Policy": "strict-origin-when-cross-origin",
            "Cache-Control": "no-store, no-cache, must-revalidate, private",
            "Pragma": "no-cache",
        }


class SecurityHeadersMiddleware:
    """
    ASGI middleware for adding security headers.
    
    Usage:
        app.add_middleware(SecurityHeadersMiddleware)
        
        # Or with custom options:
        app.add_middleware(
            SecurityHeadersMiddleware,
            include_csp=True,
            include_hsts=True,
            exclude_paths=["/health", "/metrics"]
        )
    """

    def __init__(
        self,
        app,
        include_csp: bool = True,
        include_hsts: bool = True,
        exclude_paths: Optional[Set[str]] = None,
    ):
        self.app = app
        self.include_csp = include_csp
        self.include_hsts = include_hsts
        self.exclude_paths = exclude_paths or set()

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        path = scope.get("path", "")
        
        # Skip headers for excluded paths
        if path in self.exclude_paths:
            await self.app(scope, receive, send)
            return

        async def send_with_headers(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                
                if self.include_csp and self.include_hsts:
                    headers_config = SecurityHeaders.get_headers(include_strict_transport=True)
                elif self.include_csp:
                    headers_config = SecurityHeaders.get_headers(include_strict_transport=False)
                else:
                    headers_config = SecurityHeaders.get_api_headers()
                
                for name, value in headers_config.items():
                    headers.append((name.lower().encode(), value.encode()))
                
                message["headers"] = headers
            
            await send(message)

        await self.app(scope, receive, send_with_headers)


class CORSMiddleware:
    """
    CORS middleware with strict configuration.
    
    Usage:
        app.add_middleware(
            CORSMiddleware,
            allowed_origins=["https://app.example.com"],
            allowed_methods=["GET", "POST"],
            allowed_headers=["Authorization", "Content-Type"],
            max_age=600,
            allow_credentials=True
        )
    """

    def __init__(
        self,
        app,
        allowed_origins: Optional[Set[str]] = None,
        allowed_methods: Optional[Set[str]] = None,
        allowed_headers: Optional[Set[str]] = None,
        max_age: int = 600,
        allow_credentials: bool = True,
        allow_wildcard: bool = False,
    ):
        self.app = app
        self.allowed_origins = allowed_origins or {"*"} if allow_wildcard else set()
        self.allowed_methods = allowed_methods or {"GET", "POST", "PUT", "DELETE", "OPTIONS"}
        self.allowed_headers = allowed_headers or {
            "Authorization",
            "Content-Type",
            "X-Request-ID",
            "X-API-Version",
        }
        self.max_age = max_age
        self.allow_credentials = allow_credentials
        self.allow_wildcard = allow_wildcard

    async def __call__(self, scope, receive, send):
        if scope["type"] != "http":
            await self.app(scope, receive, send)
            return

        if scope["method"] == "OPTIONS":
            await self._handle_preflight(scope, send)
            return

        async def send_with_cors(message):
            if message["type"] == "http.response.start":
                headers = list(message.get("headers", []))
                
                origin = self._get_origin(scope)
                if origin and self._is_origin_allowed(origin):
                    headers.append((b"Access-Control-Allow-Origin", origin.encode()))
                    if self.allow_credentials:
                        headers.append(
                            (b"Access-Control-Allow-Credentials", b"true")
                        )
                
                message["headers"] = headers
            
            await send(message)

        await self.app(scope, receive, send_with_cors)

    async def _handle_preflight(self, scope, receive, send):
        """Handle CORS preflight request."""
        origin = self._get_origin(scope)
        request_method = self._get_request_header(scope, "Access-Control-Request-Method")
        request_headers = self._get_request_header(
            scope, "Access-Control-Request-Headers"
        )

        headers = [
            (b"Content-Type", b"text/plain"),
        ]

        if origin and self._is_origin_allowed(origin):
            headers.append((b"Access-Control-Allow-Origin", origin.encode()))
            
            if self.allow_credentials:
                headers.append((b"Access-Control-Allow-Credentials", b"true"))

        if request_method:
            headers.append(
                (b"Access-Control-Allow-Methods", request_method.upper().encode())
            )

        if request_headers:
            headers.append(
                (b"Access-Control-Allow-Headers", request_headers.lower().encode())
            )

        headers.append((b"Access-Control-Max-Age", str(self.max_age).encode()))

        await send({
            "type": "http.response.start",
            "status": 204,
            "headers": headers,
        })
        await send({
            "type": "http.response.body",
            "body": b"",
        })

    def _get_origin(self, scope) -> Optional[str]:
        """Get Origin header from request."""
        for name, value in scope.get("headers", []):
            if name == b"origin":
                return value.decode()
        return None

    def _get_request_header(self, scope, header: str) -> Optional[str]:
        """Get header value from request."""
        header_lower = header.lower().encode()
        for name, value in scope.get("headers", []):
            if name == header_lower:
                return value.decode()
        return None

    def _is_origin_allowed(self, origin: str) -> bool:
        """Check if origin is allowed."""
        if self.allow_wildcard:
            return True
        return origin in self.allowed_origins
