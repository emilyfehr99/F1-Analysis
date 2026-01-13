import fastf1
import fastf1.plotting
import fastf1.utils
import matplotlib.pyplot as plt
import matplotlib.font_manager as fm
from matplotlib import cm
from matplotlib.collections import LineCollection
from matplotlib.colors import LinearSegmentedColormap
import numpy as np
import pandas as pd
import os

# --- Configuration ---
CACHE_DIR = 'cache'
if not os.path.exists(CACHE_DIR):
    os.makedirs(CACHE_DIR)

fastf1.Cache.enable_cache(CACHE_DIR)

# --- Style Setup ---
def setup_style():
    """Configures Matplotlib for a premium dark F1 look with Russo One."""
    plt.style.use('dark_background')
    
    # Load custom font
    font_path = '../fonts/RussoOne-Regular.ttf'
    if os.path.exists(font_path):
        prop = fm.FontProperties(fname=font_path)
        fm.fontManager.addfont(font_path)
        plt.rcParams['font.family'] = prop.get_name()
    else:
        print(f"Warning: Font not found at {font_path}")

    # Colors
    plt.rcParams['axes.facecolor'] = '#ffffff'
    plt.rcParams['figure.facecolor'] = '#ffffff'
    plt.rcParams['axes.edgecolor'] = '#e5e5e5'
    plt.rcParams['grid.color'] = '#e5e5e5'
    plt.rcParams['text.color'] = '#171717'
    plt.rcParams['axes.labelcolor'] = '#404040'
    plt.rcParams['xtick.color'] = '#404040'
    plt.rcParams['ytick.color'] = '#404040'
    plt.rcParams['axes.unicode_minus'] = False
    
    # Font Sizes
    plt.rcParams['font.size'] = 12
    plt.rcParams['axes.titlesize'] = 24
    plt.rcParams['axes.labelsize'] = 14
    plt.rcParams['legend.fontsize'] = 12

def load_session_data(year, gp, session_type):
    session = fastf1.get_session(year, gp, session_type)
    session.load()
    return session



def get_driver_color(driver, session):
    # Explicit overrides for specific drivers/teams to ensure brand matching
    # User specifically requested "Ferrari Red" - Updated to #A6051A
    custom_colors = {
        'LEC': '#A6051A', # Scuderia Ferrari Red (Darker, Premium)
        'SAI': '#A6051A',
        'VER': '#061D42', # Red Bull Navy
        'NOR': '#FF8000', # McLaren Papaya
        'PIA': '#FF8000',
    }
    
    if driver in custom_colors:
        return custom_colors[driver]
        
    try:
        color = fastf1.plotting.driver_color(driver)
        return color
    except:
        return '#000000'

# ... (omitted code) ...

def plot_throttle_share(data, driver, output_dir):
    """Donut chart of Throttle Application (Season Average or Single Session)."""
    # Accept 'data' which can be a DataFrame (season) or Session object (handled differently?)
    # The previous call passed 'session' and did `session.laps...`
    # We need to support DataFrame input for Season Average.
    
    print(f"Generating Throttle Share for {driver}...")
    
    # Handle input type
    if hasattr(data, 'laps'):
        # It's a Session object
        laps = data.laps.pick_driver(driver).pick_fastest()
        tel = laps.get_telemetry()
        title_suffix = f"{data.event['EventName']} {data.event.year}"
    elif isinstance(data, pd.DataFrame):
        # It's a DataFrame (Season Aggregated)
        # Filter for driver
        tel = data[data['Driver'] == driver]
        title_suffix = "Season Average 2025"
    else:
        print("Invalid data for throttle share")
        return
        
    if tel.empty:
        print(f"No telemetry for {driver}")
        return
    
    # Define buckets
    # Full Throttle (>95%)
    full = tel[tel['Throttle'] >= 95].shape[0]
    partial = tel[(tel['Throttle'] > 5) & (tel['Throttle'] < 95)].shape[0]
    off = tel[tel['Throttle'] <= 5].shape[0]
    
    total = full + partial + off
    if total == 0: return
    
    sizes = [full, partial, off]
    labels = ['Full Throttle', 'Partial', 'Off Throttle']
    
    # Colors: Use Team Color for "Full Throttle"
    driver_color = get_driver_color(driver, None)
    
    # We need complementary colors for Partial/Off
    # Partial = Driver Color but lighter/transparent? Or just Yellow?
    # Off = Gray
    
    colors = [driver_color, '#facc15', '#94a3b8'] 
    
    fig, ax = plt.subplots(figsize=(6, 6))
    
    # Donut
    wedges, texts, autotexts = ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
                                      startangle=90, pctdistance=0.85, 
                                      wedgeprops=dict(width=0.4, edgecolor='w'))
    
    # Center text
    ax.text(0, 0, f"{driver}", ha='center', va='center', fontsize=20, fontweight='bold')
    
    ax.set_title(f"Throttle Efficiency: {title_suffix}")
    
    filename = f"{output_dir}/throttle_share_{driver}_{title_suffix.replace(' ', '_')}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")




def calculate_g_forces(telemetry):
    """
    Calculates longitudinal and lateral G-forces from telemetry data.
    Longitudinal = dv/dt
    Lateral = v^2 / r (derived from coordinates)
    """
    # Convert speed to m/s
    v = telemetry['Speed'] / 3.6
    t = telemetry['Time'].dt.total_seconds()
    
    # Longitudinal Accel (g)
    # Gradient of speed w.r.t time
    # We use numpy gradient
    ag_long = np.gradient(v, t) / 9.81
    
    # Lateral Accel (g)
    # We need curvature. 
    x = telemetry['X']
    y = telemetry['Y']
    
    # First derivatives
    dx = np.gradient(x, t)
    dy = np.gradient(y, t)
    
    # Second derivatives
    ddx = np.gradient(dx, t)
    ddy = np.gradient(dy, t)
    
    # Curvature formula: (x'y'' - y'x'') / (x'^2 + y'^2)^1.5
    # Warning: denominators can be small
    denominator = np.power(dx**2 + dy**2, 1.5)
    # Avoid division by zero
    denominator[denominator == 0] = 1.0 # fallback
    
    curvature = (dx*ddy - dy*ddx) / denominator
    
    # a_lat = k * v^2
    ag_lat = curvature * v**2 / 9.81
    
    # Smoothing often needed for derived data
    # Simple moving average
    window = 5
    telemetry['G_Long'] = pd.Series(ag_long).rolling(window, center=True).mean().fillna(0)
    telemetry['G_Lat'] = pd.Series(ag_lat).rolling(window, center=True).mean().fillna(0)
    
    return telemetry

def plot_friction_circle(session, driver, output_dir):
    print(f"Generating Friction Circle for {driver}...")
    laps = session.laps.pick_driver(driver).pick_fastest()
    tel = laps.get_telemetry()
    
    # Calculate Gs
    tel = calculate_g_forces(tel)
    
    fig, ax = plt.subplots(figsize=(8, 8))
    
    # Plot hexbin or scatter
    # Hexbin looks nicer/more "pro" for density
    hb = ax.hexbin(tel['G_Lat'], tel['G_Long'], gridsize=50, cmap='inferno', mincnt=1, alpha=0.8)
    
    # Add circles for 1G, 1.5G, etc
    for r in [1, 2, 3, 4, 5]:
        circle = plt.Circle((0, 0), r, color='gray', fill=False, linestyle='--', alpha=0.3)
        ax.add_artist(circle)
        
    ax.set_aspect('equal')
    ax.set_xlabel('Lateral G')
    ax.set_ylabel('Longitudinal G')
    ax.set_title(f"{driver} Friction Circle: {session.event['EventName']}")
    
    # Add colorbar
    cb = plt.colorbar(hb, ax=ax, shrink=0.8)
    cb.set_label('Density (Time Spent)')
    
    # Center lines
    ax.axhline(0, color='gray', alpha=0.5)
    ax.axvline(0, color='gray', alpha=0.5)
    
    # Limits (usually F1 cars pull up to 5-6G Lat, 5G Long Braking)
    ax.set_xlim(-6, 6)
    ax.set_ylim(-6, 6)

    filename = f"{output_dir}/friction_circle_{session.event['EventName']}_{session.event.year}_{driver}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")

def plot_delta_heatmap(session, driver1, driver2, output_dir):
    print(f"Generating Delta Heatmap: {driver1} vs {driver2}...")
    
    laps1 = session.laps.pick_driver(driver1).pick_fastest()
    laps2 = session.laps.pick_driver(driver2).pick_fastest()
    
    # Calculate Distance Series for interpolation
    # fastf1.utils.delta_time interpolates to the first lap's distance
    delta_time, ref_tel, _ = fastf1.utils.delta_time(laps1, laps2)
    
    # ref_tel has Distance but MISSING X,Y!
    # We must retrieve full telemetry for geometry and interpolate
    # Get full telemetry for reference lap to map Distance -> X,Y
    full_tel = laps1.get_telemetry()
    
    x = np.interp(ref_tel['Distance'], full_tel['Distance'], full_tel['X'])
    y = np.interp(ref_tel['Distance'], full_tel['Distance'], full_tel['Y'])
    
    points = np.array([x, y]).T.reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)
    
    # Visual mapping:
    # 0 = neutral (gray for white theme)
    # Positive (D1 Faster) = Red
    # Negative (D2 Faster) = Blue
    
    # Create custom diverging colormap
    # Blue -> Light Gray -> Red
    cmap = LinearSegmentedColormap.from_list("Delta", ["#3b82f6", "#d4d4d4", "#ef4444"])
    
    # Normalize centered at 0
    # Let's clip delta to +/- 1 second for better color dynamic range
    limit = 0.5
    norm = plt.Normalize(-limit, limit)
    
    lc = LineCollection(segments, cmap=cmap, norm=norm)
    lc.set_array(delta_time)
    lc.set_linewidth(5)
    
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.add_collection(lc)
    ax.autoscale()
    ax.axis('off')
    
    cbar = plt.colorbar(lc, ax=ax, orientation='horizontal', pad=0.05, aspect=50)
    cbar.set_label(f"< {driver2} Faster (s) | {driver1} Faster (s) >")
    
    ax.set_title(f"Time Delta Heatmap: {driver1} vs {driver2}")
    
    filename = f"{output_dir}/delta_heatmap_{session.event['EventName']}_{session.event.year}_{driver1}_vs_{driver2}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")

def plot_pedal_map(session, driver, output_dir):
    print(f"Generating Pedal Map for {driver}...")
    
    laps = session.laps.pick_driver(driver).pick_fastest()
    tel = laps.get_telemetry()
    
    x = tel['X']
    y = tel['Y']
    throttle = tel['Throttle']
    brake = tel['Brake']
    
    # We create two maps or a dual-color map?
    # Let's do a map where Green = Throttle, Red = Brake
    # Actually, gradient: Red (Braking) -> Gray (Coasting) -> Green (Full Throttle)
    
    # Combine signals: Brake is 0-100, Throttle is 0-100.
    # Create a composite signal: -1 (Full Brake) to +1 (Full Throttle)
    
    # Using 'Brake' > 0 -> negative value
    # Using 'Throttle' > 0 -> positive value
    # Usually they don't overlap much (left foot braking is fast but transition is separate)
    
    signal = (throttle / 100.0) - (brake / 100.0)
    
    points = np.array([x, y]).T.reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)
    
    # Red -> Gray -> Green
    # Use lighter gray for white background
    cmap = LinearSegmentedColormap.from_list("Pedal", ["#ef4444", "#d4d4d4", "#22c55e"])
    norm = plt.Normalize(-1, 1)
    
    lc = LineCollection(segments, cmap=cmap, norm=norm)
    lc.set_array(signal)
    lc.set_linewidth(4)
    
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.add_collection(lc)
    ax.autoscale()
    ax.axis('off')
    
    cbar = plt.colorbar(lc, ax=ax, orientation='horizontal', pad=0.05, aspect=50)
    cbar.set_label('Braking <---> Throttle')
    
    ax.set_title(f"Pedal Work: {driver} - {session.event['EventName']}")
    
    filename = f"{output_dir}/pedal_map_{session.event['EventName']}_{session.event.year}_{driver}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")

def plot_theoretical_lap(session, driver, output_dir):
    print(f"Generating Theoretical Lap for {driver}...")
    
    laps = session.laps.pick_driver(driver)
    
    # Best sectors
    s1 = laps['Sector1Time'].min()
    s2 = laps['Sector2Time'].min()
    s3 = laps['Sector3Time'].min()
    
    theoretical_best = s1 + s2 + s3
    actual_fastest = laps.pick_fastest()['LapTime']
    
    delta = actual_fastest - theoretical_best
    
    # Plot
    fig, ax = plt.subplots(figsize=(8, 6))
    
    # Simple Bar Chart
    times = [theoretical_best.total_seconds(), actual_fastest.total_seconds()]
    labels = ['Theoretical Best', 'Actual Pole']
    colors = ['#a855f7', get_driver_color(driver, session)]
    
    bars = ax.bar(labels, times, color=colors, width=0.5)
    
    # Add value labels
    for bar in bars:
        height = bar.get_height()
        ax.text(bar.get_x() + bar.get_width()/2., height,
                f'{height:.3f}s',
                ha='center', va='bottom', fontsize=14, fontweight='bold')
        
    # Zoom in Y axis to show difference
    min_val = min(times) * 0.98
    ax.set_ylim(bottom=min_val)
    
    ax.set_title(f"Theoretical vs Actual Lap: {driver}")
    ax.set_ylabel("Time (s)")
    
    # Add delta text
    ax.text(0.5, 0.9, f"Potential Gain: {delta.total_seconds():.3f}s", 
            transform=ax.transAxes, ha='center', fontsize=16, color='#ef4444')

    filename = f"{output_dir}/theoretical_lap_{session.event['EventName']}_{session.event.year}_{driver}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")

def plot_speed_trace(session, driver1, driver2, output_dir):
    """Generates a speed trace comparison."""
    print(f"Generating Speed Trace: {driver1} vs {driver2}...")
    
    laps1 = session.laps.pick_driver(driver1).pick_fastest()
    laps2 = session.laps.pick_driver(driver2).pick_fastest()
    
    if laps1 is None or laps2 is None:
        print(f"Error: Could not find laps for {driver1} or {driver2}")
        return

    tel1 = laps1.get_car_data().add_distance()
    tel2 = laps2.get_car_data().add_distance()
    
    color1 = get_driver_color(driver1, session)
    color2 = get_driver_color(driver2, session)
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    ax.plot(tel1['Distance'], tel1['Speed'], color=color1, label=driver1, linewidth=2)
    ax.plot(tel2['Distance'], tel2['Speed'], color=color2, label=driver2, linewidth=2)
    
    ax.set_xlabel('Distance (m)')
    ax.set_ylabel('Speed (km/h)')
    ax.set_title(f"Speed Trace Comparison: {session.event['EventName']} {session.event.year}")
    ax.legend()
    
    # Add subtle grid
    ax.grid(True, alpha=0.3)
    
    # Save
    filename = f"{output_dir}/speed_trace_{session.event['EventName']}_{session.event.year}_{driver1}_vs_{driver2}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")

def plot_track_map(session, driver, output_dir):
    """Generates a track map with speed visualization."""
    print(f"Generating Track Map for {driver}...")
    
    lap = session.laps.pick_driver(driver).pick_fastest()
    x = lap.telemetry['X']
    y = lap.telemetry['Y']
    speed = lap.telemetry['Speed']
    
    points = np.array([x, y]).T.reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)
    
    # Create a continuous norm to map from data points to colors
    norm = plt.Normalize(speed.min(), speed.max())
    lc = LineCollection(segments, cmap='plasma', norm=norm)
    lc.set_array(speed)
    lc.set_linewidth(4)
    
    fig, ax = plt.subplots(figsize=(10, 8)) # Square-ish aspect ratio depending on track
    ax.add_collection(lc)
    ax.autoscale()
    ax.axis('off') # Hide axes for clean track map
    
    # Add colorbar
    cbar = plt.colorbar(lc, ax=ax, orientation='horizontal', pad=0.05, aspect=50)
    cbar.set_label('Speed (km/h)')
    
    ax.set_title(f"{driver} - {session.event['EventName']} Track Map")
    
    filename = f"{output_dir}/track_map_{session.event['EventName']}_{session.event.year}_{driver}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight', transparent=False) # Keep background for contrast
    plt.close()
    print(f"Saved: {filename}")

def plot_corner_analysis(session, driver1, driver2, output_dir):
    """
    Generates a corner analysis chart comparing minimum speeds.
    NOTE: Real corner detection requires track map segmentation. 
    Here we visualize the speed difference histogram/distribution as a proxy for style 
    or a delta trace.
    """
    print(f"Generating Speed Delta for {driver1} vs {driver2}...")
    
    laps1 = session.laps.pick_driver(driver1).pick_fastest()
    laps2 = session.laps.pick_driver(driver2).pick_fastest()
    
    delta_time, ref_tel, compare_tel = fastf1.utils.delta_time(laps1, laps2)
    
    fig, ax = plt.subplots(figsize=(12, 5))
    
    # Plotting Delta Time
    # Positive delta means Driver 2 is slower (behind), Negative means Driver 2 is faster (ahead)
    # Be careful with interpretation: delta_time function returns time gap.
    
    ax.plot(ref_tel['Distance'], delta_time, color='#333333', linewidth=1.5) # Dark gray for data line on white
    
    # Add a zero line
    ax.axhline(0, color='gray', linestyle='--', alpha=0.5)
    
    ax.set_xlabel('Distance (m)')
    ax.set_ylabel(f'Gap (s) - {driver2} relative to {driver1}')
    ax.set_title(f"Gap Analysis: {driver1} (Ref) vs {driver2}")
    
    # Shade areas
    ax.fill_between(ref_tel['Distance'], delta_time, 0, where=delta_time>0, facecolor=get_driver_color(driver1, session), alpha=0.3, interpolate=True)
    ax.fill_between(ref_tel['Distance'], delta_time, 0, where=delta_time<0, facecolor=get_driver_color(driver2, session), alpha=0.3, interpolate=True)

    filename = f"{output_dir}/gap_analysis_{session.event['EventName']}_{session.event.year}_{driver1}_vs_{driver2}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def plot_season_friction_circle(data, driver, output_dir):
    print(f"Generating Season Friction Circle for {driver}...")
    
    # If driver is "Top 3 Average", we use ALL data passed in (which is already filtered for Top 3)
    if driver == "Top 3 Average":
        driver_data = data.copy()
    else:
        driver_data = data[data['Driver'] == driver].copy()
    
    if driver_data.empty:
        print(f"No data for {driver}")
        return

    # Create figure
    fig, ax = plt.subplots(figsize=(10, 10))
    
    # Weights for normalization (Percentage)
    n_samples = len(driver_data)
    weights = np.ones(n_samples) / n_samples * 100.0
    
    # Create Custom Neon Red -> Neon Green Colormap
    # Skipping the middle muddy colors
    # We want Red (Bad) -> Green (Good) directly
    colors = ["#FF0040", "#00FF40"] # Neon Red to Neon Green
    neon_cmap = LinearSegmentedColormap.from_list("NeonRedGreen", colors)

    # Hexbin plot using custom neon cmap
    hb = ax.hexbin(driver_data['G_Lat'], driver_data['G_Long'], C=weights, reduce_C_function=np.sum,
                   gridsize=75, cmap=neon_cmap, mincnt=0.001, alpha=0.9, bins='log')
    
    # Add circles
    for r in [1, 2, 3, 4, 5]:
        circle = plt.Circle((0, 0), r, color='#404040', fill=False, linestyle='--', alpha=0.3)
        ax.add_artist(circle)
        
    ax.set_aspect('equal')
    ax.set_xlabel('Lateral G')
    ax.set_ylabel('Longitudinal G')
    ax.set_title(f"{driver} Friction Circle (2025)")
    
    cb = plt.colorbar(hb, ax=ax, shrink=0.8)
    cb.set_label('Frequency (% Time Spent)')
    
    ax.axhline(0, color='gray', alpha=0.5)
    ax.axvline(0, color='gray', alpha=0.5)
    
    ax.set_xlim(-6, 6)
    ax.set_ylim(-6, 6)

    filename = f"{output_dir}/season_friction_circle_2025_Top3_Avg.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def plot_pedal_distribution(data, drivers, output_dir):
    print(f"Generating Season Throttle Distribution...")
    
    data = data.copy()
    data['Throttle'] = data['Throttle'].astype(float)
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # Plot Benchmark (Top 3 Average) - Filled Black
    ax.hist(data['Throttle'], bins=50, density=True, histtype='stepfilled', 
            label="Top 3 Avg", color='#000000', alpha=0.3, edgecolor='none')
            
    # Plot Individual Drivers - Lines
    for driver in drivers:
        if driver == "Top 3 Average": continue 
        
        driver_data = data[data['Driver'] == driver]
        if driver_data.empty: continue
            
        # Try to get color from data first (API source)
        if 'TeamColor' in driver_data.columns:
             color = driver_data['TeamColor'].iloc[0]
             # Check for override still (LEC)
             if driver in ['LEC', 'SAI']:
                 color = '#A6051A'
        else:
            color = get_driver_color(driver, None)
            
        ax.hist(driver_data['Throttle'], bins=50, density=True, histtype='step', 
                label=f"{driver}", color=color, linewidth=2.5)

    ax.set_xlabel('Throttle Application (%)')
    ax.set_ylabel('Density')
    ax.set_title('Season Throttle: Driver vs Top 3 Benchmark')
    ax.legend(loc='upper center')
    
    filename = f"{output_dir}/season_pedal_dist_2025_Benchmark.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def plot_speed_distribution(data, drivers, output_dir):
    print(f"Generating Season Speed Distribution...")
    
    data = data.copy()
    data['Speed'] = data['Speed'].astype(float)
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # Plot Benchmark (Top 3 Average) - Filled Black
    ax.hist(data['Speed'], bins=100, density=True, histtype='stepfilled', 
            label="Top 3 Avg", color='#000000', alpha=0.3, edgecolor='none')
    
    # Plot Individual Drivers
    for driver in drivers:
        if driver == "Top 3 Average": continue
        
        driver_data = data[data['Driver'] == driver]
        if driver_data.empty: continue
        
        if 'TeamColor' in driver_data.columns:
             color = driver_data['TeamColor'].iloc[0]
             if driver in ['LEC', 'SAI']: color = '#A6051A'
        else:
            color = get_driver_color(driver, None)
            
        ax.hist(driver_data['Speed'], bins=100, density=True, histtype='step', 
                label=driver, color=color, linewidth=2.5)
        
    ax.set_xlabel('Speed (km/h)')
    ax.set_ylabel('Density')
    ax.set_title('Season Speed: Driver vs Top 3 Benchmark')
    ax.legend()
    
    filename = f"{output_dir}/season_speed_dist_2025_Benchmark.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def plot_gear_distribution(data, drivers, output_dir):
    print(f"Generating Season Gear Distribution (Bar Chart)...")
    
    data = data.copy()
    data['nGear'] = data['nGear'].astype(int)
    
    # Filter valid gears (1-8)
    data = data[data['nGear'].between(1, 8)]
    
    # Calculate Benchmarks (Top 3)
    total_samples = len(data)
    if total_samples == 0: return

    benchmark_counts = data['nGear'].value_counts(normalize=True).sort_index()
    for g in range(1, 9):
        if g not in benchmark_counts:
            benchmark_counts[g] = 0.0
            
    fig, ax = plt.subplots(figsize=(12, 6))
    
    gears = np.arange(1, 9)
    width = 0.35
    
    # Plot Benchmark Bar (Left) - Black
    rects1 = ax.bar(gears - width/2, benchmark_counts.values * 100, width, 
                    label='Top 3 Avg', color='#000000', alpha=0.7)
    
    # Plot Driver Bar (Right)
    target_driver = None
    for d in drivers:
        if d != "Top 3 Average":
            target_driver = d
            break
            
    if target_driver:
        driver_data = data[data['Driver'] == target_driver]
        if not driver_data.empty:
            driver_counts = driver_data['nGear'].value_counts(normalize=True).sort_index()
            driver_vals = []
            for g in range(1, 9):
                driver_vals.append(driver_counts.get(g, 0.0) * 100)
                
            if 'TeamColor' in driver_data.columns:
                 color = driver_data['TeamColor'].iloc[0]
                 if target_driver in ['LEC', 'SAI']: color = '#A6051A'
            else:
                color = get_driver_color(target_driver, None)
                
            rects2 = ax.bar(gears + width/2, driver_vals, width, 
                            label=target_driver, color=color, alpha=0.9)
    
    ax.set_xlabel('Gear Selected')
    ax.set_ylabel('Usage (%)')
    ax.set_title('Season Gear Usage: Driver vs Top 3 Benchmark')
    ax.set_xticks(gears)
    ax.legend()
    ax.grid(axis='y', linestyle='--', alpha=0.3)
    
    filename = f"{output_dir}/season_gear_dist_2025_Benchmark.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")

    ax.legend()
    
    filename = f"{output_dir}/season_tyre_life_2025_Benchmark.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


    print(f"Saved: {filename}")


def plot_tyre_life_distribution(data, drivers, output_dir):
    print(f"Generating Season Tyre Life Distribution...")
    
    data = data.copy()
    data['TyreLife'] = data['TyreLife'].astype(float)
    
    fig, ax = plt.subplots(figsize=(12, 6))
    
    # Benchmark - Black
    ax.hist(data['TyreLife'], bins=range(0, 20), density=True, histtype='stepfilled', 
            label="Top 3 Avg", color='#000000', alpha=0.3, edgecolor='none')
            
    for driver in drivers:
        if driver == "Top 3 Average": continue
        driver_data = data[data['Driver'] == driver]
        if driver_data.empty: continue
        
        if 'TeamColor' in driver_data.columns:
             color = driver_data['TeamColor'].iloc[0]
             if driver in ['LEC', 'SAI']: color = '#A6051A'
        else:
            color = get_driver_color(driver, None)
            
        ax.hist(driver_data['TyreLife'], bins=range(0, 20), density=True, histtype='step', 
                label=driver, color=color, linewidth=2.5)
                
    ax.set_xlabel('Tyre Age (Laps)')
    ax.set_ylabel('Density')
    ax.set_title('Season Tyre Age (Fastest Laps): Driver vs Benchmark')
    ax.legend()
    
    filename = f"{output_dir}/season_tyre_life_2025_Benchmark.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def calculate_dna_metrics(data):
    """Calculates 5 key style metrics from telemetry."""
    # 1. Braking Confidence: Max Deceleration (Negative Long G)
    # We use 98th percentile of negative G to ignore outliers/crashes
    # Invert sign so positive is 'better' magnitude
    braking = abs(data['G_Long'][data['G_Long'] < 0].quantile(0.02)) if not data['G_Long'].empty else 0
    
    # 2. Cornering Grip: Max Lateral G (Absolute)
    # 98th percentile
    cornering = abs(data['G_Lat']).quantile(0.98) if not data['G_Lat'].empty else 0
    
    # 3. Aggression: Max Acceleration (Positive Long G)
    aggression = data['G_Long'][data['G_Long'] > 0].quantile(0.98) if not data['G_Long'].empty else 0
    
    # 4. Efficiency: % of samples at Full Throttle (>98%)
    full_throttle_count = data[data['Throttle'] > 98].shape[0]
    total_count = data.shape[0]
    efficiency = (full_throttle_count / total_count) * 10 if total_count > 0 else 0
    # Scale efficiency: usually 50-70% of lap is full throttle. 
    # Let's keep it as raw percentage (0-100) then normalize later? 
    # Actually let's return raw PROPORTION (0-1) for consistency
    efficiency = (full_throttle_count / total_count) if total_count > 0 else 0

    # 5. Smoothness: One over (Std Dev of Throttle Derivative)
    # Less derivative variance = smoother inputs
    # Throttle is 0-100.
    if 'Throttle' in data:
        throt_diff = data['Throttle'].diff().abs()
        # Filter small noise
        throt_diff = throt_diff[throt_diff > 1] 
        smoothness_score = 100 / (throt_diff.mean() + 1) # Arbitrary scaling
    else:
        smoothness_score = 0
        
    return {
        "Braking": braking,       # approx 4-6 G
        "Cornering": cornering,   # approx 4-6 G
        "Aggression": aggression, # approx 1-1.5 G
        "Throttle %": efficiency * 10, # Scale 0-1 to 0-10ish (e.g. 0.6 -> 6)
        "Smoothness": smoothness_score # approx 2-10
    }

def plot_driver_dna(data, drivers, output_dir):
    print(f"Generating Driver DNA Radar Chart...")
    from math import pi

    # Calculate Benchmark Metrics
    total_metrics = calculate_dna_metrics(data) # 'Top 3 Average' is the full dataset passed in mostly?
    # Wait, 'data' contains ALL drivers if we didn't filter.
    # We must filter data for Benchmark vs Driver.
    
    # Actually generate_visuals passes `full_df` which is ONLY top 3 data.
    # So `data` IS the benchmark dataset.
    benchmark_metrics = calculate_dna_metrics(data)
    
    # Categories
    categories = list(benchmark_metrics.keys())
    N = len(categories)
    
    # Prepare angles
    angles = [n / float(N) * 2 * pi for n in range(N)]
    angles += angles[:1]
    
    fig, ax = plt.subplots(figsize=(8, 8), subplot_kw={'projection': 'polar'})
    
    # Helper to plot a profile
    def plot_profile(metrics, label, color, fill=True):
        values = [metrics[cat] for cat in categories]
        
        # We need to Normalize values to 0-10 scale relative to something?
        # Or relative to Benchmark = 5 (Center)?
        # Let's use a "Max Scale" assumption for F1:
        # Braking: Max ~6G
        # Cornering: Max ~6G
        # Aggression: Max ~1.5G
        # Throttle %: Max ~8 (80%)
        # Smoothness: Max ~20?
        
        # Simple normalization map
        scales = {
            "Braking": 6.0,
            "Cornering": 6.0,
            "Aggression": 1.5,
            "Throttle %": 8.0,
            "Smoothness": 25.0
        }
        
        norm_values = []
        for i, cat in enumerate(categories):
            val = values[i]
            max_val = scales.get(cat, 10.0)
            norm_val = (val / max_val) * 10 # Scale to 0-10
            norm_values.append(min(norm_val, 10)) # Cap at 10
            
        norm_values += norm_values[:1]
        
        ax.plot(angles, norm_values, linewidth=2, linestyle='solid', label=label, color=color)
        if fill:
            ax.fill(angles, norm_values, color=color, alpha=0.25)

    # Plot Benchmark (Black)
    plot_profile(benchmark_metrics, "Top 3 Avg", "#000000", fill=True)
    
    # Plot Drivers
    for driver in drivers:
        if driver == "Top 3 Average": continue
        
        # Filter for driver
        d_data = data[data['Driver'] == driver]
        if d_data.empty: continue
        
        d_metrics = calculate_dna_metrics(d_data)
        color = get_driver_color(driver, None)
        plot_profile(d_metrics, driver, color, fill=False)

    # Styling
    ax.set_theta_offset(pi / 2)
    ax.set_theta_direction(-1)
    
    ax.set_xticks(angles[:-1])
    ax.set_xticklabels(categories, fontsize=12, fontweight='bold')
    
    ax.set_rlabel_position(0)
    plt.yticks([2, 4, 6, 8, 10], ["2", "4", "6", "8", "10"], color="grey", size=8)
    plt.ylim(0, 10)
    
    ax.legend(loc='upper right', bbox_to_anchor=(1.1, 1.1))

    filename = f"{output_dir}/season_driver_dna_2025_Benchmark.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")


def plot_dominance_map(session, driver, benchmark, output_dir):
    """
    Plots track map colored by where Driver is faster vs Benchmark.
    Green = Driver Faster
    Red = Driver Slower (Benchmark Faster)
    """
    print(f"Generating Dominance Map: {driver} vs {benchmark}...")
    
    # Pick Fastest Laps
    laps_d = session.laps.pick_driver(driver).pick_fastest()
    laps_b = session.laps.pick_driver(benchmark).pick_fastest()
    
    if laps_d is None or laps_b is None:
        print("Missing data for dominance map")
        return

    # Calculate Delta
    # We use fastf1's delta_time to get the gap at every point of the DRIVER'S lap
    delta_time, ref_tel, compare_tel = fastf1.utils.delta_time(laps_d, laps_b)
    
    # Get telemetry with X,Y coordinates
    full_tel = laps_d.get_telemetry()
    
    # Interpolate X,Y to match the delta_time series (indexed by Distance usually)
    # fastf1.utils.delta_time returns series indexed by Distance of ref_tel
    
    # We need to map `ref_tel` (contains Distance) to X,Y
    # Get X, Y from full_tel interpolated to ref_tel.Distance
    x = np.interp(ref_tel['Distance'], full_tel['Distance'], full_tel['X'])
    y = np.interp(ref_tel['Distance'], full_tel['Distance'], full_tel['Y'])
    
    points = np.array([x, y]).T.reshape(-1, 1, 2)
    segments = np.concatenate([points[:-1], points[1:]], axis=1)
    
    # Delta Time: Positive = Driver is BEHIND (Slower) -> Red
    # Negative = Driver is AHEAD (Faster) -> Green
    # Wait, simple delta: gap at distance D.
    # If gap is increasing (positive slope of delta), driver is losing time.
    # If gap is decreasing (negative slope), driver is gaining time.
    # Color based on SLOPE of delta?
    # Or just absolute delta? Absolute delta shows accumulative gap.
    # We want "Instantaneous Advantage".
    # Derivative of delta_time w.r.t distance?
    
    # Let's approximate: Color by `Speed_Driver - Speed_Benchmark`.
    # Speed is easier.
    # Get speeds
    speed_d = np.interp(ref_tel['Distance'], full_tel['Distance'], full_tel['Speed'])
    
    # Get benchmark speed
    # We need benchmark telemetry X,Y? No just Speed at matching distance.
    full_tel_b = laps_b.get_telemetry()
    speed_b = np.interp(ref_tel['Distance'], full_tel_b['Distance'], full_tel_b['Speed'])
    
    speed_delta = speed_d - speed_b
    
    # Visual: Green = Faster (Positive Speed Delta), Red = Slower
    # White = Equal
    
    # Custom cmap
    # Red -> White -> Green
    cmap = LinearSegmentedColormap.from_list("Dominance", ["#ef4444", "#ffffff", "#22c55e"])
    norm = plt.Normalize(-20, 20) # +/- 20 kph range
    
    lc = LineCollection(segments, cmap=cmap, norm=norm)
    lc.set_array(speed_delta)
    lc.set_linewidth(5)
    
    fig, ax = plt.subplots(figsize=(10, 8))
    ax.add_collection(lc)
    ax.autoscale()
    ax.axis('off')
    
    ax.set_title(f"Speed Dominance: {driver} (Green) vs {benchmark} (Red)\n{session.event['EventName']}")
    
    # Legend manually
    # Add dummy lines for legend
    from matplotlib.lines import Line2D
    legend_elements = [
        Line2D([0], [0], color='#22c55e', lw=4, label=f'{driver} Faster'),
        Line2D([0], [0], color='#ef4444', lw=4, label=f'{benchmark} Faster'),
    ]
    ax.legend(handles=legend_elements, loc='upper right')
    
    filename = f"{output_dir}/dominance_map_{session.event['EventName']}_{session.event.year}_{driver}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")



def plot_throttle_share(data, driver, output_dir):
    """Donut chart of Throttle Application (Season Average or Single Session)."""
    # Accept 'data' which can be a DataFrame (season) or Session object (handled differently?)
    print(f"Generating Throttle Share for {driver}...")
    
    # Handle input type
    if hasattr(data, 'laps'):
        # It's a Session object
        laps = data.laps.pick_driver(driver).pick_fastest()
        tel = laps.get_telemetry()
        title_suffix = f"{data.event['EventName']} {data.event.year}"
    elif isinstance(data, pd.DataFrame):
        # It's a DataFrame (Season Aggregated)
        # Filter for driver
        tel = data[data['Driver'] == driver]
        title_suffix = "Season Average 2025"
    else:
        print("Invalid data for throttle share")
        return
        
    if tel.empty:
        print(f"No telemetry for {driver}")
        return
    
    # Define buckets
    # Full Throttle (>95%)
    full = tel[tel['Throttle'] >= 95].shape[0]
    partial = tel[(tel['Throttle'] > 5) & (tel['Throttle'] < 95)].shape[0]
    off = tel[tel['Throttle'] <= 5].shape[0]
    
    total = full + partial + off
    if total == 0: return
    
    sizes = [full, partial, off]
    labels = ['Full Throttle', 'Partial', 'Off Throttle']
    
    # Colors: Use Team Color for "Full Throttle"
    driver_color = get_driver_color(driver, None)
    
    # We need complementary colors for Partial/Off
    # Partial = Gold/Yellow (Neutral Warning?)
    # Off = Slate Gray
    
    colors = [driver_color, '#facc15', '#94a3b8'] 
    
    fig, ax = plt.subplots(figsize=(6, 6))
    
    # Donut
    wedges, texts, autotexts = ax.pie(sizes, labels=labels, colors=colors, autopct='%1.1f%%',
                                      startangle=90, pctdistance=0.85, 
                                      wedgeprops=dict(width=0.4, edgecolor='w'))
    
    # Center text
    ax.text(0, 0, f"{driver}", ha='center', va='center', fontsize=20, fontweight='bold')
    
    ax.set_title(f"Throttle Efficiency: {title_suffix}")
    
    safe_title = title_suffix.replace(' ', '_')
    filename = f"{output_dir}/throttle_share_{driver}_{safe_title}.png"
    plt.tight_layout()
    plt.savefig(filename, dpi=300, bbox_inches='tight')
    plt.close()
    print(f"Saved: {filename}")

