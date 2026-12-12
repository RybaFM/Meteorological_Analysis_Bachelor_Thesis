import numpy as np
import pandas as pd
import joblib
from ogimet_service import DataExistence
from config import (ALTERNATIVES,
                    COLS_TO_PARSE_TEMP, BIG_GAP_THRES)

def data_validity_setter(df):
    df = df.copy()
    # Setting data validity status
    df['data_valid'] = True
    df.loc[df['temp_c'].isna(), 'data_valid'] = False

    # Evaluating UNVALID period lengths and group indices
    is_unvalid = df['data_valid'] == False
    group_id = (~is_unvalid).cumsum()
    group_id_nils = group_id[is_unvalid]

    df['nil_period_length'] = np.nan
    df['nil_period_id'] = np.nan

    df.loc[is_unvalid, 'nil_period_id'] = (
        df.loc[is_unvalid, 'wmo_index'].astype(str) +
        group_id_nils.astype(str)
        ).astype(int)

    df.loc[is_unvalid, 'nil_period_length'] = (
        df.groupby('nil_period_id')['data_valid']
        .transform('size')[is_unvalid]
        )

    return df

'''
def fill_big_missing_periods(df, ogimetService, 
                             alternatives=ALTERNATIVES, 
                             huge_gap_thres=HUGE_GAP_THRES,
                             cols_to_parse=COLS_TO_PARSE_TEMP):
    df = data_validity_setter(df)

    # Getting beginning and ending dates of the missing period
    df_filler_periods = df[df['nil_period_length'] > huge_gap_thres].groupby(
        by=['nil_period_id', 'wmo_index']
        )['date'].agg(['min', 'max']).reset_index()

    # Downloading and parsing missing periods
    df_filler_pieces = []
    for _, period in df_filler_periods.iterrows():
        start_date = period['min']
        end_date = period['max']
        if end_date - start_date > pd.Timedelta(days=30):
            # Enormous gaps must be skipped, because substitution can ruin the pattern
            continue
        wmo_index = period['wmo_index']
        ogimetService.download_ogimet_txt(
            stations=[alternatives[wmo_index]],
            year=start_date.isocalendar().year,
            month=start_date.month,
            day=start_date.day,
            hour=0,
            yearf=end_date.isocalendar().year,
            monthf=end_date.month,
            dayf=end_date.day,
            hourf=23,
            output_path="",
            filler=True
        )
        temp_df = ogimetService.parse_ogimet_txt(
            stations=[alternatives[wmo_index]],
            year=start_date.isocalendar().year,
            month=start_date.month,
            day=start_date.day,
            yearf=end_date.isocalendar().year,
            monthf=end_date.month,
            dayf=end_date.day,
            path="",
            filler=True
        )[cols_to_parse]
        temp_df['wmo_index'] = wmo_index
        df_filler_pieces.append(temp_df)

    if not df_filler_pieces:
        return df
    df_filler = pd.concat(df_filler_pieces)

    # Filling original dataset with found values
    merged = df.merge(
        df_filler[['date', 'hour', 'wmo_index', 'temp_c']],
        on=['date', 'hour', 'wmo_index'],
        how='left',
        suffixes=('', '_filler')
    )
    df['temp_c'] = merged['temp_c'].fillna(merged['temp_c_filler'])
    df.loc[
        (df['nil_period_length'] > huge_gap_thres) &
        (df['temp_c'].notna()),
        'data_valid'] = True

    return df'''

# These rules are sufficient for given dataset
# Might be not perfectly appliable for every possible dataset
# Approach is architecturally better than hardcoding for specific periods

def build_heat_curve(df, date, hour, window_days=3):
    mask = (
        (df['date'] >= date - pd.Timedelta(days=window_days)) &
        (df['date'] <= date + pd.Timedelta(days=window_days)) &
        (df['date'] != date)
    )
    df_mean = df.loc[mask].groupby('hour')['temp_c'].mean().reset_index()

    obs = df[df['date'] == date][['hour', 'temp_c']].dropna()

    template = df_mean.set_index('hour')['temp_c']
    x = template.loc[obs['hour']].values
    y = obs['temp_c'].values

    a, b = np.polyfit(x, y, 1)

    df_fit = df_mean.copy()
    df_fit['temp_fit'] = a * df_fit['temp_c'] + b
    return df_fit['temp_fit'].iloc[hour]


def fill_missing_periods(
    df, df_alt=None,
    big_gap_thres=BIG_GAP_THRES,
    fill_big_with_alternative=True):

    df = data_validity_setter(df)
    df = df.sort_values(['wmo_index', 'date', 'hour']).reset_index(drop=True)

    if fill_big_with_alternative:
        df = df.merge(df_alt, on=['wmo_index', 'date', 'hour'], how='left').reset_index().sort_values(by=['wmo_index', 'date', 'hour'])

        model_temp_11858 = joblib.load('model_temp_11858.pkl')
        model_temp_11903 = joblib.load('model_temp_11903.pkl')

        mask_1 = ((df['wmo_index'] == '11858') & (df['temp_c'].isna()) & (df['nil_period_length'] > big_gap_thres) & (df['temp_c_alt'].notna()))
        mask_12 = ((df['wmo_index'] == '11903') & (df['temp_c'].isna()) & (df['nil_period_length'] > big_gap_thres) & (df['temp_c_alt'].notna()))
        df.loc[mask_1, 'temp_c'] = model_temp_11858.predict(df.loc[mask_1, ['temp_c_alt']])
        df.loc[mask_12, 'temp_c'] = model_temp_11903.predict(df.loc[mask_12, ['temp_c_alt']])
        df.loc[mask_1, 'data_valid'] = True
        df.loc[mask_12, 'data_valid'] = True
        df = df.drop(columns=['temp_c_alt'])
    else:
        mask_1 = ((df['temp_c'].isna()) & (df['nil_period_length'] > big_gap_thres))
        df.loc[mask_1, 'temp_c'] = df.loc[mask_1].apply(
            lambda row: build_heat_curve(df, row['date'], row['hour']),
            axis=1
        )
        df.loc[mask_1, 'data_valid'] = True


    # Small gaps - filled using linear interpolation
    interpolated_temp = (
        df.groupby('wmo_index')['temp_c']
        .transform(lambda x: x.interpolate(method='linear', limit_area='inside'))
    )
    mask_2 = (
        ((df['existence'] == DataExistence.NO.value) |
        ((df['existence'] == DataExistence.YES.value) & (df['temp_c'].isna())) |
        (df['existence'] == DataExistence.NIL.value)) & 
        df['nil_period_length'] < big_gap_thres
    )
    df.loc[mask_2, 'temp_c'] = interpolated_temp
    df.loc[mask_2, 'data_valid'] = True

    return df

# Recalculating average hourly temp_c within the week
    '''df_temp_means = df[df['existence'] == DataExistence.YES.value].pivot_table(
        index = ['year', 'wmo_index', 'week_number', 'hour'],
        values = 'temp_c',
        aggfunc = 'mean'
    ).reset_index().rename(columns={'temp_c': 'avg_temp_c'})
    df = df.merge(
        df_temp_means,
        on = ['year', 'wmo_index', 'week_number', 'hour'],
        how = 'left')'''