import os
import requests
import pandas as pd
from typing import Dict, List
from datetime import datetime

class DONKIAnalyzer:
    def __init__(self, api_key: str = "227w5HNht14UabTv1uPIPel9cvSfZ6mUMGYak8UH"):
        self.base_url = "https://api.nasa.gov/DONKI"
        self.api_key = api_key
        
    def get_space_weather_events(self, start_date: str, end_date: str, event_types: List[str] = None) -> Dict:
        events = {}
        priority_events = {
            'FLR': 'Flares',
            'CME': 'Coronal Mass Ejections',
            'SEP': 'Solar Energetic Particles',
            'GST': 'Geomagnetic Storms'
        }
        
        if event_types is None:
            event_types = list(priority_events.keys())
            
        for event_type in event_types:
            try:
                url = f"{self.base_url}/{event_type}"
                params = {'startDate': start_date, 'endDate': end_date, 'api_key': self.api_key}
                response = requests.get(url, params=params)
                response.raise_for_status()
                events[event_type] = response.json()
                print(f"Retrieved {len(events[event_type])} {priority_events.get(event_type, event_type)} events")
            except Exception as e:
                print(f"Error fetching {event_type}: {e}")
        return events

    def safe_parse_datetime(self, dt_string: str) -> pd.Timestamp:
        if not dt_string:
            return None
        try:
            dt = pd.to_datetime(dt_string)
            if dt.tz is None:
                return dt.tz_localize('UTC')
            else:
                return dt.tz_convert('UTC')
        except:
            return None

    def analyze_launch_window(self, analysis_start: str, analysis_end: str) -> pd.DataFrame:
        events = self.get_space_weather_events(analysis_start, analysis_end)
    
        timeline = pd.date_range(start=analysis_start, end=analysis_end, freq='1D', tz='UTC')
        df = pd.DataFrame({'time': timeline})
        df['risk_score'] = 0
        df['event_flags'] = ''
    
        # Flares
        if 'FLR' in events and events['FLR']:
            print("Processing flares...")
            for flare in events['FLR']:
                flare_time = self.safe_parse_datetime(flare.get('peakTime') or flare.get('beginTime'))
                if flare_time is None:
                    continue
                    
                flare_class = (flare.get('class') or flare.get('flareClass', 'A'))[0].upper()
                weight = {'X':10, 'M':7, 'C':4, 'B':2, 'A':1}.get(flare_class, 1)
                
                mask = (df['time'] >= flare_time - pd.Timedelta(days=0.5)) & \
                       (df['time'] <= flare_time + pd.Timedelta(days=0.5))
                df.loc[mask, 'risk_score'] += weight
                df.loc[mask, 'event_flags'] += f"FLR-{flare_class};"
    
        # CMEs
        if 'CME' in events and events['CME']:
            print("Processing CMEs...")
            for cme in events['CME']:
                cme_time = self.safe_parse_datetime(cme.get('eventTime'))
                if cme_time is None or cme['eventTime'] == 'NOT OBSERVED':
                    continue
                    
                mask = (df['time'] >= cme_time - pd.Timedelta(days=1)) & \
                       (df['time'] <= cme_time + pd.Timedelta(days=1))
                df.loc[mask, 'risk_score'] += 5
                df.loc[mask, 'event_flags'] += "CME;"
    
        # GST
        if 'GST' in events and events['GST']:
            print("Processing geomagnetic storms...")
            try:
                gst = events['GST'][0]
                gst_time = self.safe_parse_datetime(gst.get('startTime'))
                if gst_time is not None:
                    mask = (df['time'] >= gst_time - pd.Timedelta(days=1.5)) & \
                           (df['time'] <= gst_time + pd.Timedelta(days=1.5))
                    df.loc[mask, 'risk_score'] += 8
                    df.loc[mask, 'event_flags'] += "GST;"
            except Exception as e:
                print(f"GST skipped: {e}")
    
        # Normalize & categorize
        if df['risk_score'].max() > 0:
            df['risk_score'] = df['risk_score'] / df['risk_score'].max()
        
        df['risk_level'] = pd.cut(df['risk_score'], [0, 0.3, 0.6, 1.0], 
                                labels=['GOOD', 'MAYBE', 'BAD'])
    
        print(f"\nAnalysis complete!")
        no_go_periods = df[df['risk_level'].isin(['MAYBE','BAD'])][['time', 'risk_score', 'risk_level', 'event_flags']]
        if len(no_go_periods) > 0:
            print("NO-GO LAUNCH DAYS:")
            display_df = no_go_periods.copy()
            numeric_cols = display_df.select_dtypes(include=['float64', 'int64']).columns
            display_df[numeric_cols] = display_df[numeric_cols].round(3)
            print(display_df.to_string(index=False))
        else:
            print("NO NO-GO DAYS FOUND!")
            
        return df

    def find_best_launch_windows(self, df: pd.DataFrame, window_hours: int = 24, max_risk: float = 0.2) -> List[Dict]:
        best_windows = []
        step_hours = 6  # 6h timeline steps
        for i in range(len(df) - window_hours//step_hours):
            window = df.iloc[i:i+window_hours//step_hours]
            avg_risk = window['risk_score'].mean()
            if avg_risk <= max_risk:
                best_windows.append({
                    'start': window['time'].iloc[0],
                    'end': window['time'].iloc[-1],
                    'avg_risk': avg_risk,
                    'max_risk': window['risk_score'].max(),
                    'risk_level': str(window['risk_level'].iloc[0])
                })
        return sorted(best_windows, key=lambda x: x['avg_risk'])[0:5]

    def save_analysis(self, df: pd.DataFrame, filename: str = None, base_dir: str = None):
    
        if filename is None:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            filename = f'space_weather_analysis_{timestamp}.csv'
    
    # Use custom directory if provided
        if base_dir:
            os.makedirs(base_dir, exist_ok=True)  # Creates folder if missing
            full_path = os.path.join(base_dir, os.path.basename(filename))
        else:
            full_path = filename
    
        try:
            df.to_csv(full_path, index=False)
            print(f"SAVED: {os.path.abspath(full_path)}")
            print(f"Folder: {os.path.dirname(full_path)}")
            return True
        except Exception as e:
            print(f"Failed to save: {e}")
            print("\nDATA PREVIEW:")
            print(df[['time', 'risk_score', 'risk_level', 'event_flags']].round(3).to_csv(index=False))
            return False

# === RUN === #
analyzer = DONKIAnalyzer()
analysis_start = "2024-02-20"
analysis_end = "2024-03-05"

print("Analyzing space weather for ISS refueling mission...")
df = analyzer.analyze_launch_window(analysis_start, analysis_end)

print("\nSAVING ANALYSIS...")
base_folder = r"C:\Users\dghes\GitHub_Projects\project\spaceWeatherAPI"
success = analyzer.save_analysis(df, base_dir=base_folder)
    
if success:
    print("\nAnalysis complete and saved successfully!")
else:
    print("\nCould not save file - data shown above for manual copy")