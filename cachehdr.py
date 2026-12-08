"""Caché de posters (2026-12-08): las imágenes de /poster salían sin Cache-Control, así que
Cloudflare no las guardaba (DYNAMIC) y la app tampoco sabía cuánto conservarlas.
- /poster.jpg = alias de /poster: Cloudflare solo guarda en su caché rutas con extensión de imagen.
- Respuesta 200 de imagen sin Cache-Control -> public, max-age=86400 (1 día: las insignias
  LAT/calidad pueden cambiar; la URL ya lleva versión v=... para cambios de diseño)."""

CACHE_VALUE = b"public, max-age=86400"
POSTER_PATHS = {"/poster", "/poster.jpg", "/poster.jpeg"}


class PosterCacheMiddleware:
    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        if scope.get("type") != "http" or scope.get("path") not in POSTER_PATHS:
            return await self.app(scope, receive, send)
        if scope["path"] != "/poster":
            scope = dict(scope, path="/poster", raw_path=b"/poster")

        async def wrapped(message):
            if message["type"] == "http.response.start" and message.get("status") == 200:
                headers = list(message.get("headers", []))
                names = {k.lower() for k, _ in headers}
                ctype = next((v for k, v in headers if k.lower() == b"content-type"), b"")
                if ctype.startswith(b"image/") and b"cache-control" not in names:
                    headers.append((b"cache-control", CACHE_VALUE))
                    message = dict(message, headers=headers)
            await send(message)

        await self.app(scope, receive, wrapped)
