import fastf1
import numpy as np
import pandas as pd
import os

# Enable cache
CACHE_DIR = 'cache'
if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

fastf1.Cache.enable_cache(CACHE_DIR)

def load_session(year, gp, session_type):
    """Load a session and return it."""
    try:
        session = fastf1.get_session(int(year), gp, session_type)
        session.load()
        return session
    except Exception as e:
        print(f"Error loading session: {e}")
        return None

def get_driver_telemetry(session, driver_code):
    """
    Get telemetry for a specific driver.
    Returns a list of dictionaries with Distance, Speed, Throttle, Brake, nGear, RPM.
    """
    try:
        laps = session.laps.pick_driver(driver_code)
        fastest_lap = laps.pick_fastest()
        if fastest_lap is None:
            return None
            
        telemetry = fastest_lap.get_telemetry()
        
        # Downsample for frontend performance if needed, but for now send all
        # Converting to dict
        telemetry_data = []
        for i in range(len(telemetry)):
            row = telemetry.iloc[i]
            telemetry_data.append({
                "Distance": float(row['Distance']),
                "Speed": float(row['Speed']),
                "Throttle": float(row['Throttle']),
                "Brake": float(row['Brake']),
                "nGear": int(row['nGear']),
                "RPM": int(row['RPM']),
                "Time": row['Time'].total_seconds()
            })
        return telemetry_data
    except Exception as e:
        print(f"Error getting telemetry for {driver_code}: {e}")
        return None

def get_corner_analysis(session, driver_code):
    """
    Analyze corner performance.
    This is a simplified analysis identifying min speeds in 'corners'.
    Ideally we would use track map data to identify real corners.
    """
    try:
        laps = session.laps.pick_driver(driver_code)
        fastest_lap = laps.pick_fastest()
        telemetry = fastest_lap.get_telemetry()
        
        # Identify local minima in speed which usually correspond to corners
        # This is a heuristic. A better approach uses the track map info.
        
        # We can also return just the speed trace and let the frontend highlight minima
        # But for "Corner Analysis" we want specific metrics.
        
        # Let's simple find local minima below a threshold
        
        # For a robust implementation, we might want to return sector times or specialized metrics
        # For now, let's return the full telemetry and some summary stats
        
        max_speed = telemetry['Speed'].max()
        avg_speed = telemetry['Speed'].mean()
        
        return {
            "max_speed": float(max_speed),
            "avg_speed": float(avg_speed),
            # Add more advanced metrics here
        }
    except Exception as e:
        return None
