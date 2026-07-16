from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from rue.api import routes
from rue.understanding.store.database import engine, Base

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(title="Repository Understanding Engine (RUE)")

app.include_router(routes.router, prefix="/api/v1")

# Mount static files for visualization
app.mount("/visualize", StaticFiles(directory="static", html=True), name="static")

@app.get("/")
def read_root():
    return {"message": "Welcome to RUE API"}
