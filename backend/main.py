from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import analysis
import uvicorn
import os

app = FastAPI()

# Configure CORS
origins = [
    "http://localhost:3000",
    "http://localhost:3001", 
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

class SessionRequest(BaseModel):
    year: int
    gp: str
    session_type: str

@app.get("/")
def read_root():
    return {"message": "F1 Telemetry API"}

@app.get("/api/session/{year}/{gp}/{session_type}/drivers")
def get_drivers(year: int, gp: str, session_type: str):
    session = analysis.load_session(year, gp, session_type)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    drivers = session.drivers
    driver_info = []
    for d in drivers:
        # Some basic info if available, or just the code
        try:
            info = session.get_driver(d)
            driver_info.append({
                "code": d,
                "name": info['BroadcastName'] if 'BroadcastName' in info else d,
                "team": info['TeamName'] if 'TeamName' in info else "Unknown"
            })
        except:
            driver_info.append({"code": d, "name": d})
            
    return driver_info

@app.get("/api/telemetry/{year}/{gp}/{session_type}/{driver}")
def get_telemetry(year: int, gp: str, session_type: str, driver: str):
    session = analysis.load_session(year, gp, session_type)
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
        
    data = analysis.get_driver_telemetry(session, driver)
    if data is None:
        raise HTTPException(status_code=404, detail="Telemetry not found for driver")
        
    return data

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
