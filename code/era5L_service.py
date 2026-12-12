import os
import cdsapi
import calendar
import pandas as pd
import xarray as xr
from dotenv import load_dotenv

load_dotenv()

class Era5Service:
    def __init__(self):
        self.dataset = "reanalysis-era5-land"
        api_key = os.getenv("CDS_API_KEY")
        self.client = cdsapi.Client(
            url="https://cds.climate.copernicus.eu/api",
            key=api_key,
        )

    def download_all(self,
                     coords_list=[[47.9, 17.9, 47.7, 18.0],
                                  [48.8, 19.1, 48.6, 19.2],
                                  [48.8, 22.0, 48.6, 22.1]],
                     years=[2024, 2025],
                     months=[5, 6, 7, 8, 9, 10],
                     variables=["total_precipitation"],
                     data_format="grib",
                     download_format="unarchived"):
        for coords in coords_list:
            for year in years:
                for month in months:
                    _, max_day = calendar.monthrange(year, int(month))
                    temp = self.download_era5(
                        coords=coords,
                        year=year, month=month,
                        days_amount=max_day,
                        data_format=data_format, variables=variables,
                        download_format=download_format
                    )

    def download_era5(self, coords,
                      year, month,
                      days_amount,
                      variables,
                      data_format="grib",
                      download_format="unarchived"):
        request = {
            "variable": variables,
            "year": str(year),
            "month": str(month).zfill(2),
            "day": [str(day).zfill(2) for day in range(1, days_amount+1)],
            "time": [str(hour).zfill(2) + ":00" for hour in range(24)],
            "data_format": data_format,
            "download_format": download_format,
            "area": coords
        }
        filename = f"{str(month).zfill(2)}{year}{'_'.join(map(str,coords))}era5.{data_format}"
        self.client.retrieve(self.dataset, request).download(target=filename)

    def parse_all(self,
                  coords_list=[[47.9, 17.9, 47.7, 18.0],
                                  [48.8, 19.1, 48.6, 19.2],
                                  [48.8, 22.0, 48.6, 22.1]],
                  years=[2024, 2025],
                  months=[5, 6, 7, 8, 9, 10],
                  file_format="grib"):
        df_list = [self.parse_era5(coords=coords,
                                   year=year,
                                   month=month,
                                   data_format=file_format)
                   for coords in coords_list
                   for year in years
                   for month in months]
        return pd.concat(df_list, ignore_index=True)

    def parse_era5(self,
                   coords,
                   year,
                   month,
                   data_format="grib"):
        # add measurement station - coords dependency
        dataset = xr.open_dataset(f"{str(month).zfill(2)}{year}{'_'.join(map(str,coords))}era5.{data_format}", engine="cfgrib")
        df = dataset["tp"].to_dataframe().reset_index()
        df["precip_mm"] = df["tp"] * 1000
        df = df.drop(columns=['tp'])
        return df
