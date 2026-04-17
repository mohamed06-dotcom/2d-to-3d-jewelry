from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from app.routers import images
from app.routers import tests
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="app/static"), name="static")

app.include_router(images.router,prefix="/upload",tags=["Images"])
app.include_router(tests.router,prefix="/upload",tags=["Tests"])
@app.get("/")
def root():
    return {"message": "app is running"}