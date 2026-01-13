
import fastf1
import pandas as pd
import warnings

# Suppress futures
warnings.simplefilter(action='ignore', category=FutureWarning)

# Enable cache
fastf1.Cache.enable_cache('cache')

try:
    print("Loading session...")
    # Load 2025 Monaco Qualifying (or similar)
    session = fastf1.get_session(2025, 'Monaco', 'Q')
    session.load(telemetry=True, laps=True)
    
    laps = session.laps.pick_fastest()
    tel = laps.get_telemetry()
    
    print("\n--- Telemetry Columns ---")
    print(list(tel.columns))
    
    if 'SteeringAngle' in tel.columns:
        print("\n[YES] SteeringAngle IS available.")
        print(tel['SteeringAngle'].describe())
    else:
        print("\n[NO] SteeringAngle is NOT available.")
        
except Exception as e:
    print(f"Error: {e}")
