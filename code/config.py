# Constants
N_LAGS = 4
BIG_GAP_THRES = 3

# Identifying columns needed to parse
COLS_TO_PARSE_TEMP = ['date', 'hour', 'wmo_index', 'temp_c', 'existence']
COLS_TO_PARSE_PRECIP = ['date', 'hour', 'wmo_index', 'precip_mm', 'precip_duration', 'existence']

# Identifying alternative stations for basic ones
ALTERNATIVES = {
    '11858': '12836',
    '11903': '11900',
    '11978': None
    }

def get_original_station(wmo_station):
    for key in ALTERNATIVES.keys():
        if ALTERNATIVES[key] == wmo_station:
           return key

# Identifying coinciding mosquito spots for synop stations
SYNOP_TO_MOSQUITO_STATIONS = {
    '11858': 'KN',
    '11903': 'BB',
    '11978': 'MI.1'
}

def get_mosquito_spot(wmo_station):
  return SYNOP_TO_MOSQUITO_STATIONS[wmo_station]

