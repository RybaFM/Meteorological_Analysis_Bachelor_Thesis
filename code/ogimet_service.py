import pandas as pd
import requests
import time
from datetime import timedelta
import calendar
from enum import Enum

class DataExistence(str, Enum):
    YES = 'yes'
    NO = 'no'
    NIL = 'NIL'

class OgimetService:
    def __init__(self):
        pass

    def download_all(self, stations=['11858', '11903', '11978'],
              years=[2024, 2025],
              months=[5, 6, 7, 8, 9, 10]):
        for year in years:
            for month in months:
                _, max_day = calendar.monthrange(year, int(month))
                temp = self.download_ogimet_txt(
                    stations=stations,
                    year=year, month=month, day=1, hour=0,
                    yearf=year, monthf=month, dayf=max_day, hourf=23, output_path=""
                )
                time.sleep(20)

    def download_ogimet_txt(self, stations: list[str], 
                            year: int, month: int, 
                            day: int, hour: int, 
                            yearf: int, monthf: int, 
                            dayf: int, hourf: int, 
                            output_path="../data/", filler=False):
        if not filler:
            out_path = f"{output_path}{year}{str(month).zfill(2)}ogimet.txt"
        else:
            out_path = f"{output_path}{stations[0]}{year}{str(month).zfill(2)}{str(day).zfill(2)}{yearf}{str(monthf).zfill(2)}{str(dayf).zfill(2)}ogimetfiller.txt"
        url = "https://www.ogimet.com/display_synops2.php"
        params = {
            "lang": "en",
            "lugar": ",".join(stations),
            "wigos": "",
            "tipo": "ALL",
            "ord": "DIR",
            "nil": "SI",
            "fmt": "txt",
            "ano": str(year), "mes": str(month).zfill(2), 
            "day": str(day).zfill(2), "hora": str(hour).zfill(2),
            "anof": str(year), "mesf": str(monthf).zfill(2), 
            "dayf": str(dayf).zfill(2), "horaf": str(hourf).zfill(2),
            "send": "send",
        }
        headers = {
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/124.0 Safari/537.36",
            "Referer": "https://www.ogimet.com/display_synops2.php",
        }

        resp = requests.get(url, params=params, headers=headers, timeout=30)
        resp.raise_for_status()
        if resp.status_code == 200 and "Error" not in resp.text:
            with open(out_path, 'w', encoding="utf-8") as file:
                file.write(resp.text)
                return True
        else:
            print(f"Error occured in query with params: {params}")
            return False

    def parse_all(self,
              years=[2024, 2025],
              months=[5, 6, 7, 8, 9, 10], path=""):
        df_list = [self.parse_ogimet_txt(year=year, month=month, path=path) for year in years for month in months]
        return pd.concat(df_list, ignore_index=True)

    def parse_ogimet_txt(self, year: int, month: int, day: int | None = None, 
                         yearf: int | None = None, monthf: int | None = None, dayf: int | None = None, 
                         stations: list[int] | None = None, 
                         path="../data/ogimet/", filler=False):
        if not filler:
            filename = f"{path}{year}{str(month).zfill(2)}ogimet.txt"
        else:
            filename = f"{path}{stations[0]}{year}{str(month).zfill(2)}{str(day).zfill(2)}{yearf}{str(monthf).zfill(2)}{str(dayf).zfill(2)}ogimetfiller.txt"
        records = []
        prev_date = None
        prev_hour = None
        prev_wmo_index = None
        with open(filename, 'r', encoding="utf-8") as file:
            temp = ""
            for line in file:
                line = line.strip()
                if (not line or
                    not line[0].isdigit()):
                    continue
                temp += " " + line
                
                if line.endswith("==") or line.endswith("="):
                    tokens = []
                    if line.endswith("=="):
                        tokens = temp.replace("==", "").strip().split()
                    elif line.endswith("="):
                        tokens = temp.replace("=", "").strip().split()
                    temp = ""

                    timestamp = tokens[0]
                    date = pd.to_datetime(timestamp[:8])
                    hour = int(timestamp[8:10])
                    date_str = timestamp[:8]
                    hour_str = timestamp[8:10]
                    wmo_index = tokens[2]

                    if prev_date is not None and prev_wmo_index == wmo_index:
                        prev_datetime = pd.to_datetime(
                            f"{prev_date.strftime('%Y%m%d')}{prev_hour:02d}", 
                            format='%Y%m%d%H'
                        )
                        curr_datetime = pd.to_datetime(
                            f"{date_str}{hour:02d}",
                            format='%Y%m%d%H'
                        )
                        time_diff = (curr_datetime - prev_datetime).total_seconds() / 3600
                        if time_diff > 1:
                            missing_hours = []
                            check_dt = prev_datetime + timedelta(hours=1)
                            
                            while check_dt < curr_datetime:
                                missing_hours.append(check_dt)
                                check_dt += timedelta(hours=1)
                            
                            for missing_dt in missing_hours:
                                nil_record = {
                                    'date': missing_dt.normalize(),
                                    'hour': missing_dt.hour,
                                    'wmo_index': prev_wmo_index,
                                    'cloud_cover_base_code': None,
                                    'wind_dir_sp': None,
                                    'temp_c': None,
                                    'dew_point_c': None,
                                    'pressure_station_hpa': None,
                                    'pressure_sea_hpa': None,
                                    'pressure_tendency_hpa': None,
                                    'precip_mm': None,
                                    'precip_duration': None,
                                    'weather_code_present_past': None,
                                    'cloud_layer_code': None,
                                    'existence': DataExistence.NO.value
                                }
                                records.append(nil_record)

                    prev_date = date
                    prev_hour = hour
                    prev_wmo_index = wmo_index

                    if len(tokens) <= 7:
                        if tokens[-1] == "NIL":
                            records.append({'date': date,
                                    'hour': hour,
                                    'wmo_index': wmo_index,
                                    'cloud_cover_base_code': None,
                                    'wind_dir_sp': None,
                                    'temp_c': None,
                                    'dew_point_c': None,
                                    'pressure_station_hpa': None,
                                    'pressure_sea_hpa': None,
                                    'pressure_tendency_hpa': None,
                                    'precip_mm': None,
                                    'precip_duration': None,
                                    'weather_code_present_past': None,
                                    'cloud_layer_code': None,
                                    'existence': DataExistence.NIL.value
                            })
                        continue

                    cloud_cover_base_code = tokens[6]
                    wind_dir_sp = tokens[7]
                        
                    row = {'date': date,#pd.to_datetime(date),
                            'hour': hour,
                            'wmo_index': wmo_index,
                            'cloud_cover_base_code': cloud_cover_base_code,
                            'wind_dir_sp': wind_dir_sp,
                            'temp_c': None,
                            'dew_point_c': None,
                            'pressure_station_hpa': None,
                            'pressure_sea_hpa': None,
                            'pressure_tendency_hpa': None,
                            'precip_mm': None,
                            'precip_duration': None,
                            'weather_code_present_past': None,
                            'cloud_layer_code': None,
                            'existence': DataExistence.YES.value
                    }

                    features = tokens[8:]
                    for feature in features:
                        if feature == "333": break
                        elif feature.startswith('1'):
                            try:
                                row['temp_c'] = float(feature[2:])/10 if feature[1] == '0' else -float(feature[2:])/10
                            except:
                                row['temp_c'] = None
                        elif feature.startswith('2'):
                            try:
                                row['dew_point_c'] = float(feature[2:])/10 if feature[1] == '0' else -float(feature[2:])/10
                            except:
                                row['dew_point_c'] = None
                        elif feature.startswith('3'):
                            row['pressure_station_hpa'] = feature[1:]
                        elif feature.startswith('4'):
                            row['pressure_sea_hpa'] = feature[1:]#float(feature[1:]) + 1000
                        elif feature.startswith('5'):
                            row['pressure_tendency_hpa'] = feature[1:]
                        elif feature.startswith('6'):
                            precip_code = feature[1:-1]
                            if precip_code == '///': continue
                            precip_value = float(precip_code)
                            if feature[1:3] == '99':
                                precip_value = float(feature[3])/10
                            row['precip_mm'] = precip_value
                            duration = int(feature[-1])
                            row['precip_duration'] = 6 * duration
                        elif feature.startswith('7'):
                            row['weather_code_present_past'] = feature[1:]
                        elif feature.startswith('8'):
                            row['cloud_layer_code'] = feature[1:]
                    records.append(row)
                        
        df = pd.DataFrame(records)
        return df

'''self.session = requests.Session()
        self.session.headers.update({
            "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
                          "AppleWebKit/537.36 (KHTML, like Gecko) "
                          "Chrome/124.0 Safari/537.36",
            "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
            "Accept-Language": "en-US,en;q=0.9",
            "Accept-Encoding": "gzip, deflate, br",
            "Referer": "https://www.ogimet.com/display_synops2.php",
        })
        self.session.get("https://www.ogimet.com/display_synops2.php", timeout=30)'''
