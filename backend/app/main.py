from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.errors import register_error_handlers
from app.routes import router

# Route function names become operation IDs, which orval turns into hook names (useGetHandoff, ...).
app = FastAPI(title='Developer Handoff API', version='0.1.0', generate_unique_id_function=lambda route: route.name)
app.add_middleware(
    CORSMiddleware,
    allow_origins=get_settings().cors_origin_list,
    allow_methods=['*'],
    allow_headers=['*'],
)
register_error_handlers(app)
app.include_router(router)
