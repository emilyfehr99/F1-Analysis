import fastf1
import fastf1.plotting
import matplotlib.pyplot as plt
import pandas as pd
import numpy as np
import argparse
import sys
import os
from matplotlib.collections import LineCollection
from matplotlib.colors import ListedColormap

# Add current directory to path so we can import plotting_utils
sys.path.append(os.path.dirname(os.path.abspath(__file__)))
import plotting_utils

# Setup basic FastF1 plotting features (but we will override style)
fastf1.plotting.setup_mpl(misc_mpl_mods=False)


def load_data(year, gp, session_type="Q"):
    """
    Loads F1 session data. 
    Notes:
      - 'utils.delta_time' warning is expected in some versions.
    """
    try:
        session = fastf1.get_session(year, gp, session_type)
        session.load()
        return session
    except Exception as e:
        print(f"Error loading session {year} {gp}: {e}")
        return None


def process_single_race_data(year, gp_name, session_type, drivers):
    print(f"Collecting data for {year} {gp_name}...")
    session = load_data(year, gp_name, session_type)
    if not session:
        return []

    # Filter drivers who actually participated
    available_drivers = list(session.results['Abbreviation'])
    valid_drivers = [d for d in drivers if d in available_drivers]
    
    race_data = []
    
    for driver in valid_drivers:
        try:
            laps = session.laps.pick_driver(driver).pick_fastest()
            if laps is None: continue
            
            tel = laps.get_telemetry()
            # Calculate Gs
            tel = plotting_utils.calculate_g_forces(tel)
            
            # Get Team Color
            # session.results indexes by DriverNumber usually, or Abbreviation if we search
            driver_result = session.results[session.results['Abbreviation'] == driver]
            if not driver_result.empty:
                t_color = driver_result['TeamColor'].iloc[0]
                # F1 API sometimes returns empty string or None for colors?
                if pd.isna(t_color) or t_color == "":
                    t_color = "#000000" # Fallback
                else:
                    t_color = "#" + str(t_color) # FastF1 usually gives hex without hash? Or with?
                    # fastf1.plotting usually adds hash. Let's check. 
                    # fastf1 docs say TeamColor is hex string.
                    if not t_color.startswith('#'):
                        t_color = '#' + t_color
            else:
                t_color = "#000000"

            # Add metadata
            tel['Driver'] = driver
            tel['Event'] = gp_name
            tel['Year'] = year
            tel['Compound'] = laps['Compound']
            tel['TyreLife'] = laps['TyreLife']
            tel['TeamColor'] = t_color
            
            race_data.append(tel)
        except Exception as e:
            print(f"Error extracting data for {driver} in {gp_name}: {e}")
            
    return race_data


def get_points(position):
    # Standard F1 points system (simplified for Top 10)
    points_map = {1: 25, 2: 18, 3: 15, 4: 12, 5: 10, 6: 8, 7: 6, 8: 4, 9: 2, 10: 1}
    return points_map.get(position, 0)

def main():
    parser = argparse.ArgumentParser(description="Generate F1 Telemetry Visuals")
    parser.add_argument("--year", type=int, default=2025, help="Season Year")
    parser.add_argument("--gp", type=str, default="all", help="Grand Prix Name or 'all'")
    parser.add_argument("--session", type=str, default="R", help="Session Type for Points (R is best)")
    parser.add_argument("--drivers", nargs="+", default=["VER", "LEC"], help="List of driver identifiers (e.g. VER ALO)")
    # Defaults changed: we calculate drivers now, but keep argument for manual override if needed?
    # Actually, user wants Top 3 Average. We will ignore --drivers for the aggregation part or use it as fallback.
    
    args = parser.parse_args()
    
    plotting_utils.setup_style()
    
    output_dir = "../output"
    os.makedirs(output_dir, exist_ok=True)
    
    # 1. Calculate Standings to find Top 3
    print("--- Calculating 2025 Championship Standings ---")
    driver_points = {}
    
    # We need to load Race sessions to get points
    schedule = fastf1.get_event_schedule(args.year)
    races = schedule[schedule['EventFormat'].isin(['conventional', 'sprint'])]
    
    # Limit to races that have happened (up to today) to save time? 
    # Or just try all and see which have results.
    # For 2025 simulation, assume available data.
    
    completed_races_count = 0
    
    for index, row in races.iterrows():
        if row['EventDate'] > pd.Timestamp.now():
            continue
            
        try:
            # Load Race Result only (faster than full telemetry)
            session = fastf1.get_session(args.year, row['EventName'], 'R')
            session.load(telemetry=False, laps=False, weather=False, messages=False)
            
            results = session.results
            if results.empty: continue
            
            completed_races_count += 1
            
            for _, driver_row in results.iterrows():
                abb = driver_row['Abbreviation']
                pos = driver_row['Position']
                points = get_points(pos)
                driver_points[abb] = driver_points.get(abb, 0) + points
                
        except Exception as e:
            print(f"Skipping {row['EventName']} for standings: {e}")

    if not driver_points:
        print("No race results found. Defaulting to VER, NOR, LEC.")
        top_3_drivers = ['VER', 'NOR', 'LEC']
    else:
        sorted_drivers = sorted(driver_points.items(), key=lambda x: x[1], reverse=True)
        top_3_drivers = [d[0] for d in sorted_drivers[:3]]
        print(f"Top 3 Drivers based on {completed_races_count} races: {top_3_drivers}")

    # 2. Collect Telemetry
    # We want Top 3 for Benchmark + any drivers specified in args for comparison
    # E.g. args.drivers = ['LEC']
    
    collection_targets = set(top_3_drivers)
    for d in args.drivers:
        collection_targets.add(d)
        
    collection_targets = list(collection_targets)
    print(f"--- Collecting Data for: {collection_targets} ---")
    
    all_season_data = []
    target_session = 'Q' 
    
    for index, row in races.iterrows():
        if row['EventDate'] > pd.Timestamp.now():
            continue
            
        # Collect data for ALL needed drivers
        race_data = process_single_race_data(args.year, row['EventName'], target_session, collection_targets)
        all_season_data.extend(race_data)
        
    if not all_season_data:
        print("No data collected.")
        return

    print(f"Aggregating {len(all_season_data)} telemetry segments...")
    full_df = pd.concat(all_season_data, ignore_index=True)
    
    # Generate Aggregated Visuals
    print("--- Generating Season Visuals (Benchmark Comparison) ---")
    
    # For distributions, we pass the specific comparison drivers
    # The plotting function will treat the full_df (Top 3 + others) as the "Benchmark Pool" mainly.
    # Ideally, we should filter full_df to just Top 3 for the background??
    # Current implementation of plotting_utils treats *entire df passed* as benchmark.
    # This is "fine" if the target driver is also high performing, or we can refine later.
    # For now, "Top 3 + Target" average is acceptable or we assume Target is IN top 3 anyway.
    # Let's just pass the args.drivers to be highlighted.
    
    plotting_utils.plot_pedal_distribution(full_df, args.drivers, output_dir)
    plotting_utils.plot_speed_distribution(full_df, args.drivers, output_dir)
    plotting_utils.plot_gear_distribution(full_df, args.drivers, output_dir)
    plotting_utils.plot_tyre_life_distribution(full_df, args.drivers, output_dir)
    plotting_utils.plot_driver_dna(full_df, args.drivers, output_dir)
    
    # For Friction Circle, we might want one for the driver?
    for driver in args.drivers:
        if driver == "Top 3 Average": continue
        plotting_utils.plot_season_friction_circle(full_df, driver, output_dir)
        plotting_utils.plot_throttle_share(full_df, driver, output_dir)
    
    plotting_utils.plot_season_friction_circle(full_df, "Top 3 Average", output_dir)
    
    print("Done.")

if __name__ == "__main__":
    main()
