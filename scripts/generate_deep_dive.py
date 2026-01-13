
import fastf1
import argparse
import os
import plotting_utils
import pandas as pd

# Enable cache
fastf1.Cache.enable_cache('cache')

def main():
    parser = argparse.ArgumentParser(description="Generate Deep Dive F1 Visuals")
    parser.add_argument("--year", type=int, default=2025, help="Season Year")
    parser.add_argument("--gp", type=str, default="Monaco", help="Grand Prix Name")
    parser.add_argument("--driver", type=str, default="LEC", help="Driver to Analyze")
    parser.add_argument("--benchmark", type=str, default="VER", help="Benchmark Driver")
    
    args = parser.parse_args()
    
    plotting_utils.setup_style()
    output_dir = "../output"
    os.makedirs(output_dir, exist_ok=True)
    
    print(f"--- Deep Dive Analysis: Automatic Best Race Selection for {args.driver} ---")
    
    # 1. Find Best Race
    schedule = fastf1.get_event_schedule(args.year)
    races = schedule[schedule['EventFormat'].isin(['conventional', 'sprint'])]
    
    best_race = None
    best_pos = 999
    
    # Iterate and find best result
    # We might need to cache results or this will be slow checking every race?
    # Let's perform a quick scan of results if possible.
    
    print("Scanning season results...")
    for index, row in races.iterrows():
        if row['EventDate'] > pd.Timestamp.now():
            continue
            
        try:
            # Load basic session info (no telemetry)
            race_session = fastf1.get_session(args.year, row['EventName'], 'R')
            race_session.load(telemetry=False, laps=False, weather=False, messages=False)
            
            results = race_session.results
            if results.empty: continue
            
            # Find driver result
            driver_res = results[results['Abbreviation'] == args.driver]
            if not driver_res.empty:
                pos = driver_res['Position'].iloc[0]
                print(f"  {row['EventName']}: P{pos}")
                
                if pos < best_pos:
                    best_pos = pos
                    best_race = row['EventName']
                    
        except Exception as e:
            print(f"  Skipping {row['EventName']}: {e}")
            
    best_race_results = None

    if best_race:
        print(f"\n>>> Best Race Found: {best_race} (P{best_pos})")
        target_gp = best_race
        
        # Determine Benchmark (P2 or other)
        # We need to re-find the results for this specific race to get the P2 driver
        # Just re-load the session results wrapper
        try:
            rs = fastf1.get_session(args.year, target_gp, 'R')
            rs.load(telemetry=False, laps=False, weather=False, messages=False)
            best_race_results = rs.results
        except:
            print("Failed to reload results for benchmark selection.")
            
    else:
        print("\nCould not determine best race. Defaulting to Monaco.")
        target_gp = "Monaco"

    # Identify Benchmark
    benchmark_driver = args.benchmark # Default fallback
    
    if best_race_results is not None:
        try:
            # If our driver is P1, pick P2
            if best_pos == 1:
                p2_driver = best_race_results[best_race_results['Position'] == 2]['Abbreviation'].iloc[0]
                benchmark_driver = p2_driver
                print(f"Driver is P1. Benchmark set to P2: {benchmark_driver}")
            elif best_pos == 2:
                # If our driver is P2, pick P1
                p1_driver = best_race_results[best_race_results['Position'] == 1]['Abbreviation'].iloc[0]
                benchmark_driver = p1_driver
                print(f"Driver is P2. Benchmark set to P1: {benchmark_driver}")
            else:
                # Driver is P3 or lower. The request says "vs the person who came in 2nd place"
                # This phrasing implies comparing to the P2 finisher regardless?
                # "make it vs the person who came in 2nd place"
                # I'll stick to P2 unless P2 IS the driver.
                p2_driver = best_race_results[best_race_results['Position'] == 2]['Abbreviation'].iloc[0]
                if p2_driver == args.driver:
                    benchmark_driver = best_race_results[best_race_results['Position'] == 1]['Abbreviation'].iloc[0] # Fallback to P1
                else:
                    benchmark_driver = p2_driver
                print(f"Driver is P{best_pos}. Benchmark set to P2: {benchmark_driver}")
                
        except Exception as e:
            print(f"Error selecting benchmark: {e}. Using default {args.benchmark}")


    # Load Session (Qualifying) for the Best Race to show ultimate pace dominance
    print(f"Loading Qualifying Telemetry for {target_gp}...")
    try:
        session = fastf1.get_session(args.year, target_gp, 'Q') 
        session.load(telemetry=True, laps=True)
    except Exception as e:
        print(f"Error loading session: {e}")
        return

    # Generate Visuals
    # Generate Visuals
    plotting_utils.plot_dominance_map(session, args.driver, benchmark_driver, output_dir)
    # Throttle Share is now in season aggregation, but we can keep it here for specific race context too?
    # User asked for "Average of all races combined" for throttle.
    # But maybe nice to compare? I'll leave it out to avoid confusion vs average.
    # plotting_utils.plot_throttle_share(session, args.driver, output_dir)
    
    print("Deep Dive Complete.")

if __name__ == "__main__":
    main()
