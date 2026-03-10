import os
#import pytest
#import pandas as pd
import geopandas as gp
from shapely.geometry import Polygon #, MultiPolygon
from lvl2_env_api.read_env_data import read_ways_data, read_forest_data, read_farmland_data, read_residential_data, read_waypoints_data
from lvl2_env_api.read_env_data import get_data_gdf, get_env_data_path
from lvl2_env_api.env_config import ENV_COLS

from typing import cast

# python -m unittest test_read_env_data.py

class TestGetEnvDataPath:

    def test_get_env_data_path1(self):
        area_type = "forest"
        cell = "AM"
        expected_path = "tests/data/env-forest-dach/AM.txt"
        path = get_env_data_path(cell, area_type, base_path="tests/data")
        assert path == expected_path, f"ERROR - get_env_data_path #1: invalid path - {path} vs {expected_path}"
        assert isinstance(path, str), f"ERROR - get_env_data_path #2: path is not a string - {type(path)}"
        assert len(path) > 0, "ERROR - get_env_data_path #3: path is empty string"

    def test_get_env_data_path2(self, lvl2_base_dir_str):
        area_type = "forest"
        cell = "AM"
        expected_path = f"{lvl2_base_dir_str}/env-forest-dach/AM.txt"
        path = get_env_data_path(cell, area_type, base_path=lvl2_base_dir_str)
        print("PATH", path)
        assert path == expected_path, f"ERROR - get_env_data_path #1: invalid path - {path} vs {expected_path}"
        assert os.path.exists(path), f"ERROR - get_env_data_path #2: path does not exist - {path}"

    def test_get_env_data_path3(self, lvl2_base_dir_str):
        area_type = "terrain-bg"
        cell = "AM"
        expected_path = f"{lvl2_base_dir_str}/env-terrain-dach/AM_bg.txt"
        path = get_env_data_path(cell, area_type, base_path=lvl2_base_dir_str)
        print("PATH", path)
        assert path == expected_path, f"ERROR - get_env_data_path #1: invalid path - {path} vs {expected_path}"

    def test_get_env_data_path4(self, lvl2_base_dir_str):
        area_type = "terrain"
        cell = "AM"
        expected_path = f"{lvl2_base_dir_str}/env-terrain-dach/AM.txt"
        path = get_env_data_path(cell, area_type, base_path=lvl2_base_dir_str)
        print("PATH", path)
        assert path == expected_path, f"ERROR - get_env_data_path #1: invalid path - {path} vs {expected_path}"

class TestReadWaypointsData:
    def test_read_waypoints_data1(self, lvl2_base_dir_str):
        area_type = "waypoints"
        cell = "BN"
        env_data_path = get_env_data_path(cell, area_type, base_path=lvl2_base_dir_str)
        with open(env_data_path, "rb") as file:
            cols = ENV_COLS[area_type]
            df = read_waypoints_data(file, {}, cols, True)

        assert df.shape[0] > 0, f"ERROR - read_waypoints_data #1: no data read from {env_data_path}"
        assert df.shape == (16, 14), f"ERROR - read_waypoints_data #2: invalid shape - {df.shape} vs {(16, 14)}"
        assert list(df.columns) == cols + ['geometry'], f"ERROR - read_waypoints_data #3: invalid columns - {list(df.columns)} vs {cols + ['geometry']}"

        exp_vals = ['BN68-450058', 'Gaden', '', '', 'Gaden', 47.934611, 12.757389, 'BN68', 
                    'BN68-1018', '', 4158, 'BN68-45PHWQ', 1289160084]
        #print("ROW", df.iloc[0].to_list()[:-1])
        assert df.iloc[0].to_list()[:-1] == exp_vals, f"ERROR - read_waypoints_data #4: invalid first row values - {df.iloc[0].to_list()[:-1]} vs {exp_vals}"
        assert isinstance(df.iloc[0, -1], Polygon), f"ERROR - read_waypoints_data #4: invalid first row values - {type(df.iloc[0, -1])} vs 'Polygon'"

        exp_col0 = ['BN68-450058', 'BN68-450087', 'BN68-510008', 'BN68-550015', 'BN68-550026', 'BN68-580009', 
                    'BN68-640002', 'BN68-640015', 'BN68-650016', 'BN68-670014', 'BN68-690005', 'BN68-940016', 
                    'BN68-990067', 'BN69-150013', 'BN69-190006', 'BN69-220009']
        #print("COL0", df.iloc[:, 0].to_list())
        assert df.iloc[:, 0].to_list() == exp_col0, f"ERROR - read_waypoints_data #5.0: invalid column values - {df.iloc[:, 0].to_list()} vs {exp_col0}"

        exp_col1 = ['Gaden', 'Waging am See Abzweig Gaden', 'Tettelham', 'NN Waging am See Strandbadallee 1', 
                    'Fisching', 'Lampoding', 'Abzweig Tettenhausen', 'Taching am See', 'Tettenhausen', 
                    'Wolkersdorf (Tettenhausen)', 'Herrnöd', 'Tengling', 'Fridolfing', 'Abtsdorf', 
                    'Acharting Bahnhof', 'Abzweig Kafling - Ehemoosen']
        #print("COL1", df.iloc[:, 1].to_list())
        assert df.iloc[:, 1].to_list() == exp_col1, f"ERROR - read_waypoints_data #5.1: invalid column values - {df.iloc[:, 1].to_list()} vs {exp_col1}"

        exp_col5 = [47.934611, 47.937734, 47.9449, 47.940481, 47.942461, 47.940162, 47.953595, 
                    47.960769, 47.955898, 47.954424, 47.954703, 47.993803, 47.999966, 47.898447, 
                    47.890923, 47.911544]
        #print("COL5", df.iloc[:, 5].to_list())
        assert df.iloc[:, 5].to_list() == exp_col5, f"ERROR - read_waypoints_data #5.5: invalid column values - {df.iloc[:, 5].to_list()} vs {exp_col5}"


class TestReadResidentialData:
    def test_read_residential_data1(self, lvl2_base_dir_str):
        area_type = "residential"
        cell = "AM"
        env_data_path = get_env_data_path(cell, area_type, base_path=lvl2_base_dir_str)
        print("ENV DATA PATH", env_data_path)
        with open(env_data_path, "rb") as file:
            cols = ENV_COLS[area_type]
            df = read_residential_data(file, {}, cols, True)

        assert df.shape[0] > 0, f"ERROR - read_residential_data #1: no data read from {env_data_path}"
        assert df.shape == (14, 7), f"ERROR - read_residential_data #2: invalid shape - {df.shape} vs {(14, 7)}"
        assert list(df.columns) == cols[:9] + ['geometry'], f"ERROR - read_residential_data #3: invalid columns - {list(df.columns)} vs {cols[:9] + ['geometry']}"

        exp_vals = ['Obergurgl', 'residential', 'village', 981, 782, 18]
        print("ROW", df.iloc[0].to_list()[:-1])
        assert df.iloc[0].to_list()[:-1] == exp_vals, f"ERROR - read_residential_data #4: invalid first row values - {df.iloc[0].to_list()[:-1]} vs {exp_vals}"
        assert isinstance(df.iloc[0, -1], Polygon), f"ERROR - read_residential_data #4: invalid first row geom - {type(df.iloc[0, -1])} vs 'Polygon'"

        exp_col0 = ['Obergurgl', 'Zwieselstein', 'Hochgurgl', 'Kaisers', 'Untergurgl', 'None', 'None', 'None', 'Granstein', 
                    'Sölden', 'Infang', 'Schmiedhof', 'Lochlehn', 'Grünwald']
        #print("COL0", df.iloc[:, 0].to_list())
        assert df.iloc[:, 0].to_list() == exp_col0, f"ERROR - read_residential_data #5.0: invalid column values - {df.iloc[:, 0].to_list()[:15]} vs {exp_col0}"

        exp_col5 = [18, 6, 3, 1, 2, 0, 0, 0, 0, 0, 1, 2, 0, 4]
        #print("COL5", df.iloc[:, 5].to_list())
        assert df.iloc[:, 5].to_list() == exp_col5, f"ERROR - read_residential_data #5.5: invalid column values - {df.iloc[:, 5].to_list()} vs {exp_col5}"


class TestReadFarmlandData:
    def test_read_farmland_data1(self, lvl2_base_dir_str):
        area_type = "farmland"
        cell = "AM"
        env_data_path = get_env_data_path(cell, area_type, base_path=lvl2_base_dir_str)
        with open(env_data_path, "rb") as file:
            cols = ENV_COLS[area_type]
            df = read_farmland_data(file, {}, cols, True)

        assert df.shape[0] > 0, f"ERROR - read_farmland_data #1: no data read from {env_data_path}"
        assert df.shape == (39, 7), f"ERROR - read_farmland_data #2: invalid shape - {df.shape} vs {(39, 7)}"
        assert list(df.columns) == cols[:9] + ['geometry'], f"ERROR - read_farmland_data #3: invalid columns - {list(df.columns)} vs {cols[:9] + ['geometry']}"
        # Check vals of first row
        exp_vals = ['None', 'farmyard', 'farmyard', 76, 31, 0]
        print("ROW", df.iloc[0].to_list()[:-1])
        assert df.iloc[0].to_list()[:-1] == exp_vals, f"ERROR - read_farmland_data #4: invalid first row values - {df.iloc[0].to_list()[:-1]} vs {exp_vals}"
        assert isinstance(df.iloc[0, -1], Polygon), f"ERROR - read_farmland_data #4: invalid first row values - {type(df.iloc[0, -1])} vs 'Polygon'"

        exp_col0 = ['None', 'None', 'None', 'None', 'Reiter', 'None', 'None', 'Brunner', 'Staffels - Scaglioni', 
                    'Sulè', 'None', 'Gadner', 'Pfleger', 'Streitlhof', 'Tenner']
        #print("COL0", df.iloc[:, 0].to_list()[:15])
        assert df.iloc[:, 0].to_list()[:15] == exp_col0, f"ERROR - read_farmland_data #5.0: invalid first column values - {df.iloc[:, 0].to_list()[:15]} vs {exp_col0}"

        exp_col1 = ['farmland', 'farmland', 'farmyard', 'farmyard', 'farmyard', 'farmland', 'farmyard', 'farmyard', 
                    'farmyard', 'farmyard', 'farmyard', 'farmyard', 'farmyard', 'farmyard', 'farmyard']
        #print("COL1", df.iloc[:, 1].to_list()[5:20])
        assert df.iloc[:, 1].to_list()[5:20] == exp_col1, f"ERROR - read_farmland_data #5.1: invalid first column values - {df.iloc[:, 1].to_list()[5:20]} vs {exp_col1}"

        exp_col2 = ['farmyard', 'farmyard', 'farmland', 'farmland', 'farm', 'farmland', 'farmland', 'isolated_dwelling', 
                    'farmyard', 'farmyard', 'farmland', 'farmyard', 'farmyard', 'farmyard', 'farmyard', 'hamlet', 
                    'farmyard', 'hamlet', 'farm', 'farmyard', 'farmyard', 'isolated_dwelling', 'farm', 'farmyard', 
                    'farmyard', 'farmyard', 'farmyard', 'farmyard', 'farm', 'farm', 'village', 'village', 'village', 
                    'village', 'farmyard', 'farm', 'farm', 'farm', 'farm']
        #print("COL2", df.iloc[:, 2].to_list())
        assert df.iloc[:, 2].to_list() == exp_col2, f"ERROR - read_farmland_data #5.2: invalid column values - {df.iloc[:, 2].to_list()} vs {exp_col2}"

        exp_col3 = [76, 70, 100, 88, 184, 263, 77, 49, 151, 56, 261, 54, 60, 63, 77, 79, 59, 45, 116, 56, 47, 69, 
                    80, 89, 64, 69, 84, 187, 56, 97, 70, 55, 77, 111, 84, 143, 90, 92, 82]
        #print("COL3", df.iloc[:, 3].to_list())
        assert df.iloc[:, 3].to_list() == exp_col3, f"ERROR - read_farmland_data #5.3: invalid column values - {df.iloc[:, 3].to_list()} vs {exp_col3}"

        exp_col5 = [0, 0, 0, 0, 2, 2, 1, 0, 0, 0, 5, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 0, 1, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]
        #print("COL5", df.iloc[:, 5].to_list())
        assert df.iloc[:, 5].to_list() == exp_col5, f"ERROR - read_farmland_data #5.5: invalid column values - {df.iloc[:, 5].to_list()} vs {exp_col5}"

    def test_get_data_gdf_farmland(self, lvl2_base_dir_str):
        area_type = "farmland"
        cell = "AM"
        exp_cols = ENV_COLS[area_type]

        df = get_data_gdf(cell, area_type, base_path=lvl2_base_dir_str)
        df = cast(gp.GeoDataFrame, df)
        assert df.shape[0] > 0, f"ERROR - get_data_gdf > farmland #1: no data read from {lvl2_base_dir_str}"
        assert df.shape == (39, 7), f"ERROR - get_data_gdf > farmland #2: invalid shape - {df.shape} vs {(39, 7)}"
        assert list(df.columns) == exp_cols[:9] + ['geometry'], f"ERROR - get_data_gdf > farmland #3: invalid columns - {list(df.columns)} vs {exp_cols[:9] + ['geometry']}"
        # Check vals of first row
        exp_vals = ['None', 'farmyard', 'farmyard', 76, 31, 0]
        print("ROW", df.iloc[0].to_list()[:-1])
        assert df.iloc[0].to_list()[:-1] == exp_vals, f"ERROR - get_data_gdf > farmland #4: invalid first row values - {df.iloc[0].to_list()[:-1]} vs {exp_vals}"
        assert isinstance(df.iloc[0, -1], Polygon), f"ERROR - get_data_gdf > farmland #4: invalid first row values - {type(df.iloc[0, -1])} vs 'Polygon'"



class TestReadForestData:
    def test_read_forest_data1(self, lvl2_base_dir_str):
        area_type = "forest"
        cell = "AM"
        env_data_path = get_env_data_path(cell, area_type, base_path=lvl2_base_dir_str)
        with open(env_data_path, "rb") as file:
            cols = ENV_COLS[area_type]
            df = read_forest_data(file, {}, cols, False)

        assert df.shape[0] > 0,f"ERROR - read_forest_data #1: no data read from {env_data_path}"
        assert df.shape == (15, 6), f"ERROR - read_forest_data #2: invalid shape - {df.shape} vs {(15, 6)}"
        assert list(df.columns) == cols[:9] + ['geometry'], f"ERROR - read_forest_data #3: invalid columns - {list(df.columns)} vs {cols[:9] + ['geometry']}"
        # Check vals of first row
        exp_vals = ['Brunnebenwald', 'forest', 2180, 1183, 149]
        #print("ROW", df.iloc[0].to_list())
        assert df.iloc[0].to_list()[:5] == exp_vals, f"ERROR - read_forest_data #4: invalid first row values - {df.iloc[0].to_list()[:5]} vs {exp_vals}"
        assert isinstance(df.iloc[0, 5], Polygon), f"ERROR - read_forest_data #4: invalid first row values - {type(df.iloc[0, 5])} vs 'Polygon'"
        
        exp_col0 = ['Brunnebenwald', 'forest', 'Nederwald', 'Nederwald', 'forest', 'forest', 'forest', 'forest', 
                    'forest', 'forest', 'forest', 'forest', 'forest', 'forest', 'scrub']
        assert df.iloc[:, 0].to_list() == exp_col0, f"ERROR - read_forest_data #5.0: invalid first column values - {df.iloc[:, 0].to_list()} vs {exp_col0}"

        exp_col1 = ['forest'] * 14 + ['scrub']
        assert df.iloc[:, 1].to_list() == exp_col1, f"ERROR - read_forest_data #5.1: invalid first column values - {df.iloc[:, 1].to_list()} vs {exp_col1}"

        exp_col4 = [149, 97, 132, 2, 15, 69, 56, 3, 1, 3, 1, 7, 26, 0, 0]
        #print("COL4", df.iloc[:, 4].to_list())
        assert df.iloc[:, 4].to_list() == exp_col4, f"ERROR - read_forest_data #5.4: invalid first column values - {df.iloc[:, 4].to_list()} vs {exp_col4}"

    def test_get_data_gdf_forest(self, lvl2_base_dir_str):
        area_type = "forest"
        cell = "AM"
        exp_cols = ENV_COLS[area_type]

        df = get_data_gdf(cell, area_type, base_path=lvl2_base_dir_str)
        df = cast(gp.GeoDataFrame, df)
        assert df.shape[0] > 0, f"ERROR - get_data_gdf > forest #1: no data read from {lvl2_base_dir_str}"
        assert df.shape == (15, 6), f"ERROR - get_data_gdf > forest #2: invalid shape - {df.shape} vs {(15, 6)}"
        assert list(df.columns) == exp_cols[:9] + ['geometry'], f"ERROR - get_data_gdf > forest #3: invalid columns - {list(df.columns)} vs {exp_cols[:9] + ['geometry']}"
        # Check vals of first row
        exp_vals = ['Brunnebenwald', 'forest', 2180, 1183, 149]
        print("ROW", df.iloc[0].to_list()[:-1])
        assert df.iloc[0].to_list()[:-1] == exp_vals, f"ERROR - get_data_gdf > farmland #4: invalid first row values - {df.iloc[0].to_list()[:-1]} vs {exp_vals}"
        assert isinstance(df.iloc[0, -1], Polygon), f"ERROR - get_data_gdf > farmland #4: invalid first row values - {type(df.iloc[0, -1])} vs 'Polygon'"

class TestReadWaysData:
    def test_read_ways_data1(self, lvl2_base_dir_str):
        env_data_path = f"{lvl2_base_dir_str}/ways-dach/A/AL.txt"
        area_type = "ways"
        with open(env_data_path, "rb") as file:
            cols = ENV_COLS[area_type]
            df = read_ways_data(file, {}, cols, False)

        assert df.shape[0] > 0, f"ERROR - read_ways_data #1: no data read from {env_data_path}"
        assert df.shape == (10, 4), f"ERROR - read_ways_data #2: invalid shape - {df.shape} vs {(10, 4)}"
        assert list(df.columns) == cols[:9], f"ERROR - read_ways_data #3: invalid columns - {list(df.columns)} vs {cols[:9]}"
        # Check vals of first row
        exp_vals = [85, 3, 'SP58', 'AL11-155A3M,AL11-15592W']
        assert df.iloc[0].to_list() == exp_vals, f"ERROR - read_ways_data #4: invalid first row values - {df.iloc[0].to_list()} vs {exp_vals}"
        
        exp_col0 = [85, 17, 17, 7069, 1044, 61, 240, 240, 78, 2981]
        assert df.iloc[:, 0].to_list() == exp_col0, f"ERROR - read_ways_data #5.0: invalid first column values - {df.iloc[:, 0].to_list()} vs {exp_col0}"

        exp_col2 = ['SP58', 'SP58', 'Via Onorevole Tarcisio Pacati', 'Strada Provinciale 49 della Valle Seriana Superiore', 'Via San Lorenzo', 'None', 'None', 'None', 'None', 'Via Pianlivere']
        assert df.iloc[:, 2].to_list() == exp_col2, f"ERROR - read_ways_data #5.2: invalid first column values - {df.iloc[:, 2].to_list()} vs {exp_col2}"

        exp_col31 = 'AL11-150U1S,9L57-95Z81H,9L57-95Xb0b,9L57-95X40K,9L57-95WT0H,9L57-95W50K,9L57-95VL0L,9L57-95US0F,9L57-95UD06,9L57-94TQaI,9L57-94T5aA,9L57-94S2a2,9L57-94RLa2,9L57-94QYa9,9L57-94QAaG,9L57-95MY0Q,9L57-95MJ0X,9L57-95KZ1H,9L57-95JI1U,9L57-95JC1V,9L57-95I223,9L57-95H12D'
        assert df.iloc[1, 3] == exp_col31, f"ERROR - read_ways_data #5.3: invalid first column values - {df.iloc[1, 3]} vs {exp_col31}"

        exp_idx = [31014313, 31014314, 38790971, 45147887, 45147888, 
                   56734561, 129996184, 129996185, 132085615, 132085617]
        assert df.index.to_list() == exp_idx, f"ERROR - read_ways_data #6: invalid index values - {df.index.to_list()} vs {exp_idx}"
