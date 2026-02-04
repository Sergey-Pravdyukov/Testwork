from fastapi import HTTPException, Request
from fastapi import Depends, FastAPI
from fastapi.openapi.docs import get_redoc_html
from starlette.responses import HTMLResponse

from app.auth import require_api_key
from app.errors import AppError
from app.routers import activities, buildings, organizations, search
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse


tags_metadata = [
    {
        "name": "buildings",
        "description": "Здания и связанные с ними организации.",
    },
    {
        "name": "organizations",
        "description": "Организации: получение по id и поиск по названию.",
    },
    {
        "name": "activities",
        "description": "Деятельности: дерево до 3 уровней и выборка организаций по activity.",
    },
    {
        "name": "search",
        "description": "Поиск организаций по гео (radius/bbox) и по activity (id/name, include_children).",
    },
]

app = FastAPI(
    title="Secunda Directory API",
    version="0.1.0",
    description=(
        "REST API справочник организаций, зданий и деятельностей.\n\n"
        "### Авторизация\n"
        "- Основной способ: передайте API ключ в заголовке `X-API-Key`.\n"
        "- Альтернативно поддерживается: `Authorization: ApiKey <key>`.\n\n"
        "Swagger UI: `/docs`, Redoc: `/redoc`."
    ),
    openapi_tags=tags_metadata,
    # We'll serve a custom /redoc route below to avoid relying on cdn.jsdelivr.net.
    redoc_url=None,
)

# ReDoc tooling can be sensitive to OpenAPI 3.1 in some environments.
# FastAPI exposes `app.openapi_version` as a runtime attribute; force 3.0.x for maximum compatibility.
app.openapi_version = "3.0.2"
app.openapi_schema = None  # reset cached schema (if generated)


@app.get("/redoc", include_in_schema=False)
def redoc() -> HTMLResponse:
    # Use Redocly CDN instead of the FastAPI default cdn.jsdelivr.net (often blocked in some networks).
    # Also disable Google Fonts to reduce external dependencies (prevents blank UI if fonts are blocked).
    return get_redoc_html(
        openapi_url=app.openapi_url,
        title=f"{app.title} - ReDoc",
        redoc_js_url="https://cdn.redoc.ly/redoc/latest/bundles/redoc.standalone.js",
        with_google_fonts=False,
    )


# Unified error format across the API.
@app.exception_handler(AppError)
def handle_app_error(_request: Request, exc: AppError) -> JSONResponse:
    return JSONResponse(status_code=exc.status_code, content=exc.to_response(), headers=exc.headers)


@app.exception_handler(HTTPException)
def handle_http_exception(_request: Request, exc: HTTPException) -> JSONResponse:
    # If someone raises already-formatted payload, pass through.
    if isinstance(exc.detail, dict) and "error" in exc.detail:
        return JSONResponse(status_code=exc.status_code, content=exc.detail, headers=exc.headers)
    payload = {"error": {"code": f"http_{exc.status_code}", "message": str(exc.detail)}}
    return JSONResponse(status_code=exc.status_code, content=payload, headers=exc.headers)


@app.exception_handler(RequestValidationError)
def handle_validation_error(_request: Request, exc: RequestValidationError) -> JSONResponse:
    payload = {
        "error": {
            "code": "validation_error",
            "message": "Validation failed",
            "details": exc.errors(),
        }
    }
    return JSONResponse(status_code=422, content=payload)


# Apply API-key requirement to all routers (Swagger will expose it as API Key auth).
common_dependencies = [Depends(require_api_key)]

app.include_router(
    buildings.router, prefix="/buildings", tags=["buildings"], dependencies=common_dependencies
)
app.include_router(
    organizations.router,
    prefix="/organizations",
    tags=["organizations"],
    dependencies=common_dependencies,
)
app.include_router(
    activities.router, prefix="/activities", tags=["activities"], dependencies=common_dependencies
)
app.include_router(
    search.router, prefix="/organizations/search", tags=["search"], dependencies=common_dependencies
)
