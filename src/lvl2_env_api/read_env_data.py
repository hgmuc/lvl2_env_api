from __future__ import annotations
import os
import pandas as pd
import geopandas as gp
from shapely.geometry import Point, Polygon, MultiPolygon
#from shapely.geometry.base import BaseGeometry
from typing import BinaryIO, cast

from lvl2_env_api.env_config import D_BY_TAGSET_ID, ENV_COLS
from lvl2_env_api.shape_helpers import analyze_polygon_fast, get_poly_area_fast

from geom_helpers.latlon_rc import get_sub_rc_code
from geom_helpers.distance_helper import get_dist_circle_coords
from shape2code.code2shape import codestr_to_shape
from basic_helpers.file_helper import get_c01_from_cell

from basic_helpers.types_osm import CellKey
from shape2code.code2shape import Geometry

DestsDict = dict[int, dict[str, tuple[int, str]]]


# Wrapper
def get_data_gdf(cell: CellKey, area_type: str, region: str = "dach", 
                 base_path: str = "/kaggle/input") -> gp.GeoDataFrame | pd.DataFrame | tuple[pd.DataFrame, DestsDict] | None:
    
    env_data_path = get_env_data_path(cell, area_type, region, base_path)
    #print("env_data_path", env_data_path)
    #if env_data_path[len(base_path)+1:len(base_path)+9] == 'env-ways':
    #    env_data_path = env_data_path.replace("env-", "")[:len(base_path)+11] + env_data_path[-6] + "/" + env_data_path[-6:]
    #elif env_data_path[len(base_path)+1:len(base_path)+9] == 'env-guid':
    #    env_data_path = env_data_path.replace("env-", "ways-") #[:24] + env_data_path[-6] + "/" + env_data_path[-6:]
    #    dir_data_path = env_data_path.replace(".txt", "_Destinations.txt")
    #elif env_data_path[len(base_path)+1:len(base_path)+10] == 'env-admin':
    #    env_data_path = env_data_path.replace("env-admin", "admin")
    env_data_path, dir_data_path = get_modified_env_data_path(env_data_path, base_path)
    cols = ENV_COLS[area_type]
    
    if not os.path.exists(env_data_path):
        print(f"ADMIN / ENV data does not exist. Created empty GDF - requested path: {env_data_path}")
        empty_gdf = gp.GeoDataFrame(columns=cols + ["geometry"])
        empty_gdf.set_geometry("geometry", inplace=True) 
        empty_gdf.set_crs("EPSG:4326", inplace=True)     
        return empty_gdf

    with open(env_data_path, "rb") as file:
        if area_type == "ways":
            df = read_ways_data(file, {}, cols, False)
            # DF is correct here - the nodes column is not transformed into a geometry
            return df
        elif area_type == "residential":
            gdf = read_residential_data(file, {}, cols, False)
        elif area_type == "farmland":
            gdf = read_farmland_data(file, {}, cols, False)
        elif area_type == "forest":
            gdf = read_forest_data(file, {}, cols, False)
        elif area_type == "nature-reserve":
            gdf = read_data(file, {}, cols, area_type, False)
        elif area_type == "region":
            gdf = read_data(file, {}, cols, area_type, False)
        elif area_type == "terrain":
            gdf = read_data(file, {}, cols, area_type, False)
        elif area_type == "locality-nodes":
            gdf = read_locality_nodes_data(file, {}, cols, bffr=100, print_details=False)
        elif area_type == "tourism-nodes":
            gdf = read_tourism_nodes_data(file, {}, cols, bffr=100, print_details=False)
        elif area_type == "tourism-areas":
            gdf = read_tourism_areas_data(file, {}, cols, False)
        elif area_type == "waypoints":
            gdf = read_waypoints_data(file, {}, cols, bffr=100, print_details=False)
        elif area_type[:5] == 'admin':
            gdf = read_admin_data(file, {}, cols, print_details=False)
        elif area_type == "barrier-nodes":
            df = read_barrier_nodes_data(file, {}, cols)
            return df
        elif area_type == 'guideposts':
            df = read_guidepost_data(file, {}, cols)
            dests_dict = read_dir_data(cast(str, dir_data_path))
            return df, dests_dict
        elif area_type in ['coastline', 'railways', 'waterways', 'highways', 'treerows']:
            gdf = read_line_data(file, {}, cols, area_type, print_details=False)
        elif area_type in ['natural-peaks', 'mountain-passes']:
            #print("cols", area_type, cols)
            gdf = read_pts_data(file, {}, cols, area_type, print_details=False)
        elif area_type in ['shops', 'lighthouses', 'vending_machines', 'fast_food']:
            gdf = read_feat_data(file, {}, cols, area_type, False)
        else:
            return None
    
        gdf.set_geometry("geometry", inplace=True)
        gdf.set_crs("EPSG:4326", inplace=True)

    return gdf

# READ DATA

def read_pts_data(file: BinaryIO, data_dict: dict[int, list[str]], cols: list[str], 
                  area_type: str, print_details: bool = False) -> gp.GeoDataFrame:
    print("read_pts_data A", cols, area_type) if print_details else None
    n_cols = len(cols)
    print("read_pts_data B", n_cols, area_type) if print_details else None
    #len_set = set()
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            if len(item) > 1:
                data_dict[int(item[0])] = item[1:n_cols+1]
        except Exception as e:
            print("read_pts_data - Error reading line:", e, line)
            continue

    df = pd.DataFrame(data_dict).transpose()
    df.columns = cols[:n_cols] #+ ['geometry']
    df['tagset_id'] = df['tagset_id'].astype(int)
    df['lat'] = df['lat'].astype(float)
    df['lon'] = df['lon'].astype(float)
    df['geometry'] = df.apply(lambda x: Point(x.lon, x.lat), axis=1)
       
    return gp.GeoDataFrame(df)


def read_data(file: BinaryIO, data_dict: dict[str, list[str | Geometry | None]], cols: list[str], 
              area_type: str, print_details: bool = False) -> gp.GeoDataFrame:
    print("read_data A", cols, area_type) if print_details else None
    n_cols = len(cols)
    print("read_data B", n_cols, area_type) if print_details else None
    len_set = set()
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            new_line = codestr_to_shape(item[-1])
            # Simplify geometries - split MultiPolygons in single Polygons
            new_line_ls = []
            if new_line and new_line.geom_type == 'MultiPolygon':
                new_line = cast(MultiPolygon, new_line)
                if len(new_line.geoms) == 1:
                    new_line = new_line.geoms[0]
                elif len(new_line.geoms) > 1:
                    new_line_ls = [(n, g) for n, g in enumerate(new_line.geoms)]

            if len(item) != n_cols + 2:
                if len(item) not in len_set:
                    print("read_data", area_type, len(item), n_cols, item[:-1], 
                        item[-1][:50]) if print_details else None
                    len_set.add(len(item))
                #if len(data_dict) > 0:
                #    break
            elif new_line_ls:
                for n, new_line in new_line_ls:
                    data_dict[f"{item[0]}-{n:02d}"] = cast(list[str | Geometry | None], 
                                                           item[1:-1] + [new_line])
            else:
                data_dict[item[0]] = item[1:-1] + [new_line]
        except Exception as e:
            print("read_data - Error reading line:", e, line)
            continue

    gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
    gdf.columns = cols + ['geometry']
    gdf.set_geometry("geometry", inplace=True)

    return gdf[gdf.geometry.is_valid]

def read_feat_data(file: BinaryIO, data_dict: dict[str, list[str | int | Geometry | None]], cols: list[str], 
                   area_type: str, print_details: bool = False) -> gp.GeoDataFrame:
    print("read_feat_data A", cols, area_type) if print_details else None
    n_cols = len(cols)
    print("read_feat_data B", n_cols, area_type) if print_details else None
    len_set = set()
    #line = None
    
    for line in file:
        try:
            item = cast(list[str | int], line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|"))
            item[0] = int(item[0])
            item[1] = int(item[1])
            item[-3] = eval(cast(str, item[-3]))
            item[-2] = eval(cast(str, item[-2]))
            new_line = codestr_to_shape(cast(str, item[-1]))
            
            # Simplify geometries - split MultiPolygons in single Polygons
            new_line_ls = []
            if new_line and new_line.geom_type == 'MultiPolygon':
                new_line = cast(MultiPolygon, new_line)
                if len(new_line.geoms) == 1:
                    new_line = new_line.geoms[0]
                elif len(new_line.geoms) > 1:
                    new_line_ls = [(n, g) for n, g in enumerate(new_line.geoms)]

            if len(item) != n_cols + 2:
                if len(item) not in len_set:
                    print("read_data", area_type, len(item), n_cols, item[:-1], 
                          cast(str, item[-1])[:50]) if print_details else None
                    len_set.add(len(item))
                #if len(data_dict) > 0:
                #    break
            elif new_line_ls:
                for n, new_line in new_line_ls:
                    data_dict[f"{item[0]}-{n:02d}"] = cast(list[str | int | Geometry | None], 
                                                           item[1:-1] + [new_line])
            else:
                
                data_dict[str(item[0])] = item[1:-1] + [new_line]
        except Exception as e:
            print("read_feat_data - Error reading line:", e, line)
            continue

    if len(data_dict) > 0:
        gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
        gdf.columns = cols + ['geometry']
        gdf['code_rc'] = gdf.apply(lambda g: get_sub_rc_code(g.geometry.centroid.y, 
                                                             g.geometry.centroid.x), axis=1)
        gdf.set_geometry("geometry", inplace=True)
        return gdf[gdf.geometry.is_valid]
    else:
        return gp.GeoDataFrame(pd.DataFrame(columns=cols + ['geometry', 'code_rc']))


def read_admin_data(file: BinaryIO, data_dict: dict[str, list[str | int | Geometry | None]], 
                    cols: list[str], print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    print("read_admin", n_cols) if print_details else None
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            new_line = codestr_to_shape(item[-1])
            data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                      item[1:-1] + [new_line])
        except Exception as e:
            print("read_admin - Error reading line:", e, line)
            continue

    gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
    gdf.columns = cols + ['geometry']
    gdf.set_geometry("geometry", inplace=True)
        
    return gdf[gdf.geometry.is_valid]


def read_ways_data(file: BinaryIO, data_dict: dict[int, list[str]], 
                   cols: list[str], print_details: bool=False) -> pd.DataFrame:
    n_cols = len(cols)
    print("read_ways_data", n_cols) if print_details else None
    #len_dict = {n: None for n in range(1,15)}
    for line in file:
        item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
        if len(item) > 1:
            data_dict[int(item[0])] = item[1:10]

    df = pd.DataFrame(data_dict).transpose()
    df.columns = cols[:9] #+ ['geometry']
    df['tc_id'] = df['tc_id'].astype(int)
    df['hike_tag_id'] = df['hike_tag_id'].astype(int)
       
    return df    

def get_env_data_path(cell: CellKey, area_type: str, 
                      region: str = "dach", base_path: str = "/kaggle/input") -> str:
    #if area_type == 'ways':
    #    print("INSIDE get_env_data_path", cell, area_type, region, base_path)
    c0, c1 = get_c01_from_cell(cell)
    if area_type[-3:] == '-bg':
        return f"{base_path}/env-{area_type[:-3]}-{region}/{c0}{c1}_bg.txt"
    elif area_type in ['shops', 'lighthouses', 'vending_machines', 'fast_food']:
        return f"{base_path}/add-features-{region}/{area_type}/{c0}{c1}.txt"
    #elif area_type == 'ways':
    #    return f"{base_path}/ways-{region}/{c0}/{c0}{c1}.txt"
    else:
        return f"{base_path}/env-{area_type}-{region}/{c0}{c1}.txt"

def get_modified_env_data_path(env_data_path: str, base_path: str) -> tuple[str, str | None]:
    dir_data_path = None
    if env_data_path[len(base_path)+1:len(base_path)+9] == 'env-ways':
        env_data_path = env_data_path.replace("env-", "")[:len(base_path)+11] + env_data_path[-6] + "/" + env_data_path[-6:]
    elif env_data_path[len(base_path)+1:len(base_path)+9] == 'env-guid':
        env_data_path = env_data_path.replace("env-", "ways-") #[:24] + env_data_path[-6] + "/" + env_data_path[-6:]
        dir_data_path = env_data_path.replace(".txt", "_Destinations.txt")
    elif env_data_path[len(base_path)+1:len(base_path)+10] == 'env-admin':
        env_data_path = env_data_path.replace("env-admin", "admin")
    elif env_data_path[len(base_path)+1:len(base_path)+9] == 'env-barr':
        env_data_path = env_data_path.replace("env-", "ways-")
    elif env_data_path[len(base_path)+1:len(base_path)+9] == 'env-add-':
        env_data_path = env_data_path.replace("env-add-", "add-")
    return env_data_path, dir_data_path
    
def read_residential_data(file: BinaryIO, data_dict: dict[str, list[str | int | Geometry | None]], 
                          cols: list[str], print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            new_line = codestr_to_shape(item[-1])
            # Simplify geometries - split MultiPolygons in single Polygons
            new_line_ls = []
            if new_line and new_line.geom_type == 'MultiPolygon':
                new_line = cast(MultiPolygon, new_line)
                if len(new_line.geoms) == 1:
                    new_line = new_line.geoms[0]
                elif len(new_line.geoms) > 1:
                    new_line_ls = [(n, g) for n, g in enumerate(new_line.geoms)]

            if len(item) == 4 and new_line:
                min_lon, min_lat, max_lon, max_lat = new_line.bounds
                w, h = analyze_polygon_fast(min_lon, min_lat, max_lon, max_lat)
                area_m2 = get_poly_area_fast(new_line.area, w, h, min_lon, min_lat, max_lon, max_lat)
                #item += [item[2], f"{w}", f"{h}", f"{area_m2:.0f}"]
                data_dict[item[0]] = [item[1], item[2], 'residential', f"{h}", f"{w}", 
                                    f"{round(area_m2/10000):.0f}", new_line]
            elif len(item) != n_cols + 2:
                print("read_residential", len(item), n_cols, item[:-1], 
                    item[-1][:50]) if print_details else None
                break
            elif new_line_ls:
                for n, new_line in new_line_ls:
                    data_dict[f"{item[0]}-{n:02d}"] = cast(list[str | int | Geometry | None], 
                                                           item[1:-1] + [new_line])
            else:
                data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                          item[1:-1] + [new_line])
        except Exception as e:
            print("read_residential_data - Error reading line:", e, line)
            continue

    gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
    gdf.columns = cols + ['geometry']
    gdf.set_geometry("geometry", inplace=True) 

    for col in ['h', 'w', 'area_ha']:
        gdf[col] = gdf[col].astype(int)
    
    return gdf[gdf.geometry.is_valid]

#def read_farmland_data(file, data_dict, cols, print_details=False):


def read_farmland_data(file: BinaryIO, data_dict: dict[str, list[str | int | Geometry | None]], 
                       cols: list[str], print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    print("read_farmland", n_cols) if print_details else None
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            new_line = codestr_to_shape(item[-1])
            # Simplify geometries - split MultiPolygons in single Polygons
            new_line_ls = []
            if new_line and new_line.geom_type == 'MultiPolygon':
                new_line = cast(MultiPolygon, new_line)
                if len(new_line.geoms) == 1:
                    new_line = new_line.geoms[0]
                elif len(new_line.geoms) > 1:
                    new_line_ls = [(n, g) for n, g in enumerate(new_line.geoms)]

            if len(item) == 4 and new_line:
                min_lon, min_lat, max_lon, max_lat = new_line.bounds
                w, h = analyze_polygon_fast(min_lon, min_lat, max_lon, max_lat)
                area_m2 = get_poly_area_fast(new_line.area, w, h, min_lon, min_lat, max_lon, max_lat)
                #item += [item[2], f"{h}", f"{w}", f"{area_m2/10000:.0f}"]
                data_dict[item[0]] = [item[1], item[2], 'farmland', f"{h}", f"{w}", 
                                      f"{round(area_m2/10000):.0f}", new_line]
            elif len(item) != n_cols + 2:
                print("read_farmland", len(item), n_cols, item[:-1], 
                    item[-1][:50]) if print_details else None
                break
            elif new_line_ls:
                for n, new_line in new_line_ls:
                    data_dict[f"{item[0]}-{n:02d}"] = cast(list[str | int | Geometry | None], 
                                                           item[1:-1] + [new_line])
            else:
                data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                          item[1:-1] + [new_line])
        except Exception as e:
            print("read_farmland_data - Error reading line:", e, line)
            continue

    gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
    gdf.columns = cols + ['geometry']
    gdf.set_geometry("geometry", inplace=True)  

    for col in ['h', 'w', 'area_ha']:
        gdf[col] = gdf[col].astype(int)
        
    return gdf[gdf.geometry.is_valid]

def read_forest_data(file: BinaryIO, data_dict: dict[str, list[str | int | Geometry | None]], 
                     cols: list[str], print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    #print("read_forest", n_cols, cols) if print_details else None
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            #print(len(item), item[:-1])
            new_line = codestr_to_shape(item[-1])
            if new_line:            
                min_lon, min_lat, max_lon, max_lat = new_line.bounds
                w, h = analyze_polygon_fast(min_lon, min_lat, max_lon, max_lat)
                area_m2 = get_poly_area_fast(new_line.area, w, h, min_lon, min_lat, max_lon, max_lat)
            else:
                w = h = area_m2 = 0

            # Simplify geometries - split MultiPolygons in single Polygons
            new_line_ls = []
            if new_line and new_line.geom_type == 'MultiPolygon':
                new_line = cast(MultiPolygon, new_line)
                if len(new_line.geoms) == 1:
                    new_line = new_line.geoms[0]
                elif len(new_line.geoms) > 1:
                    new_line_ls = [(n, g) for n, g in enumerate(new_line.geoms)]

            if len(item) == 4:
                data_dict[item[0]] = [item[2] if item[1] == 'None' else item[1], item[2], 
                                      w, h, f"{round(area_m2/10000):.0f}", new_line]
            elif len(item) == 6:
                data_dict[item[0]] = [item[3] if item[1] == 'None' else item[1], item[3], 
                                      w, h, f"{round(area_m2/10000):.0f}", new_line]
            elif len(item) != n_cols + 2:
                print("read_forest", len(item), n_cols, item[:-1], 
                    item[-1][:50]) if print_details else None
                break
            elif new_line_ls:
                for n, new_line in new_line_ls:
                    data_dict[f"{item[0]}-{n:02d}"] = cast(list[str | int | Geometry | None], 
                                                           item[1:-1] + [new_line])
            else:
                data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                          item[1:-1] + [new_line])
        except Exception as e:
            print("read_forest_data - Error reading line:", e, line)
            continue

    gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
    gdf.columns = cols + ['geometry']
    gdf.set_geometry("geometry", inplace=True)

    for col in ['h', 'w', 'area_ha']:
        gdf[col] = gdf[col].astype(int)

    return gdf[gdf.geometry.is_valid]

def read_tourism_areas_data(file: BinaryIO, data_dict: dict[str, list[str | int | Geometry | None]], 
                            cols: list[str], print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    print("read_tourism_areas", n_cols) if print_details else None
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            new_line = codestr_to_shape(item[-1])
            # Simplify geometries - split MultiPolygons in single Polygons
            new_line_ls = []
            if new_line and new_line.geom_type == 'MultiPolygon':
                new_line = cast(MultiPolygon, new_line)
                if len(new_line.geoms) == 1:
                    new_line = new_line.geoms[0]
                elif len(new_line.geoms) > 1:
                    new_line_ls = [(n, g) for n, g in enumerate(new_line.geoms)]
            
            if len(item[1:-1]) < len(cols):
                data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                          item[1:-1] + [None] * (len(cols)-len(item[1:-1])) + [new_line])
            elif len(item) > len(cols):
                data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                          item[1:-1] + [new_line])
                print("read_tourism_areas", len(item), n_cols, item[:-1], item[-1][:50]) if print_details else None
            elif new_line_ls:
                for n, new_line in new_line_ls:
                    data_dict[f"{item[0]}-{n:02d}"] = cast(list[str | int | Geometry | None], 
                                                           item[1:-1] + [new_line])
            else:
                data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                          item[1:-1] + [new_line])
        except Exception as e:
            print("read_tourism_areas_data - Error reading line:", e, line)
            continue

    gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
    gdf.columns = cols + ['geometry']
    gdf.set_geometry("geometry", inplace=True)
    return gdf[gdf.geometry.is_valid]

def read_meadows_data(file: BinaryIO, data_dict: dict[str, list[str | int | Geometry | None]], 
                      cols: list[str], print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    print("read_meadows", n_cols) if print_details else None
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            new_line = codestr_to_shape(item[-1])
            # Simplify geometries - split MultiPolygons in single Polygons
            new_line_ls = []
            if new_line and new_line.geom_type == 'MultiPolygon':
                new_line = cast(MultiPolygon, new_line)
                if len(new_line.geoms) == 1:
                    new_line = new_line.geoms[0]
                elif len(new_line.geoms) > 1:
                    new_line_ls = [(n, g) for n, g in enumerate(new_line.geoms)]
            
            if len(item) == 6:
                data_dict[item[0]] = [item[2] if item[1] is None else item[1], item[3], new_line]
            elif len(item) != n_cols + 2:
                print("read_meadows", len(item), n_cols, item[:-1], item[-1][:50]) if print_details else None
                break
            elif new_line_ls:
                for n, new_line in new_line_ls:
                    data_dict[f"{item[0]}-{n:02d}"] = cast(list[str | int | Geometry | None], 
                                                           item[1:-1] + [new_line])
            else:
                data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                          item[1:-1] + [new_line])
        except Exception as e:
            print("read_meadows_data - Error reading line:", e, line)
            continue

    gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
    gdf.columns = cols + ['geometry']
    gdf.set_geometry("geometry", inplace=True)

    return gdf[gdf.geometry.is_valid]

def read_water_data(file: BinaryIO, data_dict: dict[str, list[str | int | Geometry | None]], 
                    cols: list[str], print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    print("read_water", n_cols) if print_details else None
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            new_line = codestr_to_shape(item[-1])
            # Simplify geometries - split MultiPolygons into single Polygons
            new_line_ls = []
            if new_line and new_line.geom_type == 'MultiPolygon':
                new_line = cast(MultiPolygon, new_line)
                if len(new_line.geoms) == 1:
                    new_line = new_line.geoms[0]
                elif len(new_line.geoms) > 1:
                    new_line_ls = [(n, g) for n, g in enumerate(new_line.geoms)]
            
            if len(item) == 4:
                data_dict[item[0]] = [item[1], None, item[2], None, new_line]
            elif len(item) != n_cols + 2:
                print("read_water", len(item), n_cols, item[:-1], item[-1][:50]) if print_details else None
                break
            elif new_line_ls:
                for n, new_line in new_line_ls:
                    data_dict[f"{item[0]}-{n:02d}"] = cast(list[str | int | Geometry | None], 
                                                           item[1:-1] + [new_line])
            else:
                data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                          item[1:-1] + [new_line])
        except Exception as e:
            print("read_water_data - Error reading line:", e, line)
            continue

    gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
    gdf.columns = cols + ['geometry']
    gdf.set_geometry("geometry", inplace=True)

    return gdf[gdf.geometry.is_valid]

# Lines
def read_line_data(file: BinaryIO, data_dict: dict[str, list[str | int | Geometry | None]], 
                   cols: list[str], area_type: str, print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    print("read_line_data", n_cols, cols, area_type, 
          area_type.startswith("coastline")) if print_details else None
    if not area_type.startswith("coastline"):
        for line in file:
            try:
                item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
                new_line = codestr_to_shape(item[-1])
                if len(item) != n_cols + 2:
                    print("read_line_data", len(item), n_cols, item[:-1], item[-1][:50]) if print_details else None
                    break
                else:
                    data_dict[item[0]] = cast(list[str | int | Geometry | None], 
                                              item[1:-1] + [new_line])
            except Exception as e:
                print("read_line_data A - Error reading line:", e, line)
                continue
    else:
        for line in file:
            try:
                item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
                new_line = codestr_to_shape(item[-1])
                if item[2] == "[]":
                    ctry_key = "-"
                    relat_id = -1
                else:
                    ctry_key, relat_id = eval(item[2])[0]
                    #print("    ctry_key, relat_id", ctry_key, relat_id)
                    
                if len(item) != n_cols + 1:
                    print("read_line_data", len(item), n_cols, item[:-1], 
                        item[-1][:50]) if print_details else None
                    break
                else:
                    data_dict[item[0]] = [item[1], ctry_key, int(relat_id), new_line]
            except Exception as e:
                print("read_line_data B - Error reading line:", e, line)
                continue

    gdf = gp.GeoDataFrame(pd.DataFrame(data_dict).transpose())
    print("read_line_data gdf", gdf.shape, gdf.columns) if print_details else None
    gdf.columns = cols + ['geometry']
    gdf.set_geometry("geometry", inplace=True)  

    return gdf[gdf.geometry.length > 0]

# Nodes
def read_waypoints_data(file: BinaryIO, data_dict: dict[int, list[str | int | None]], 
                        cols: list[str], bffr: int = 25, print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    print("read_waypoints", n_cols, bffr) if print_details else None
    print("cols", cols) if print_details else None
    #len_dict = {n: None for n in range(1,15)}
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            if len(item) > 1:
                data_dict[int(item[0])] = cast(list[str | int | None], item[1:n_cols+1])
        except Exception as e:
            print("read_waypoints_data - Error reading line:", e, line)
            continue

    df = pd.DataFrame(data_dict).transpose()
    df.columns = cols[:n_cols] #+ ['geometry']
    df['lat'] = df['lat'].astype(float)
    df['lon'] = df['lon'].astype(float)
    df['old_id'] = df['old_id'].astype(int)
    df['osmid'] = df['osmid'].astype('int64')
    if bffr > 0:
        df['geometry'] = df.apply(lambda x: Polygon(get_dist_circle_coords(bffr, x.lat, x.lon, 
                                                                           num_points=17)), axis=1)
    else:
        df['geometry'] = df.apply(lambda x: Point(x.lat, x.lon), axis=1)
    
    return gp.GeoDataFrame(df)

def read_tourism_nodes_data(file: BinaryIO, data_dict: dict[int, list[str | int | None]], 
                            cols: list[str], bffr: int = 1, print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    print("read_tourism_nodes", n_cols, bffr, len(D_BY_TAGSET_ID)) if print_details else None
    #len_dict = {n: None for n in range(1,15)}
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            if len(item) > 1:
                data_dict[int(item[0])] = cast(list[str | int | None], item[1:10])
        except Exception as e:
            print("read_tourism_nodes_data - Error reading line:", e, line)
            continue

    df = pd.DataFrame(data_dict).transpose()
    df.columns = cols[:9] #+ ['geometry']
    df['tagset_id'] = df['tagset_id'].astype(int)
    df['tag_category'] = df['tagset_id'].apply(lambda x: D_BY_TAGSET_ID[x][1] if x in D_BY_TAGSET_ID else '-')
    df['lat'] = df['lat'].astype(float)
    df['lon'] = df['lon'].astype(float)
    df['geometry'] = df.apply(lambda x: Polygon(get_dist_circle_coords(bffr if x.tagset_id not in D_BY_TAGSET_ID \
                                                                       else D_BY_TAGSET_ID[x.tagset_id][0], 
                                                                       x.lat, x.lon, 
                                                                       num_points=15)), axis=1)
       
    return gp.GeoDataFrame(df)

def read_locality_nodes_data(file: BinaryIO, data_dict: dict[int, list[str | int | None]], 
                             cols: list[str], bffr: int = 10, print_details: bool = False) -> gp.GeoDataFrame:
    n_cols = len(cols)
    print("read_locality_nodes", n_cols, bffr, len(D_BY_TAGSET_ID)) if not print_details else None
    #len_dict = {n: None for n in range(1,15)}
    for line in file:
        try:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            if len(item) > 1:
                data_dict[int(item[0])] = cast(list[str | int | None], item[1:7])
        except Exception as e:
            print("read_locality_nodes_data - Error reading line:", e, line)
            continue

    df = pd.DataFrame(data_dict).transpose()
    df.columns = cols[:6]
    df['tagset_id'] = df['tagset_id'].astype(int)
    df['tag_category'] = df['tagset_id'].apply(lambda x: D_BY_TAGSET_ID[x][1])
    df['lat'] = df['lat'].astype(float)
    df['lon'] = df['lon'].astype(float)
    df['geometry'] = df.apply(lambda x: Polygon(get_dist_circle_coords(bffr if x.tagset_id not in D_BY_TAGSET_ID \
                                                                       else D_BY_TAGSET_ID[x.tagset_id][0], 
                                                                       x.lat, x.lon, 
                                                                       num_points=15)), axis=1)
       
    return gp.GeoDataFrame(df)

# Read barrier nodes
def read_barrier_nodes_data(file: BinaryIO, data_dict: dict[int, list[str | int | None]], 
                            cols: list[str]) -> pd.DataFrame:
    for line in file:
        item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
        if len(item) > 1:
            data_dict[int(item[0])] = cast(list[str | int | None], 
                                           item[1:])

    df = pd.DataFrame(data_dict).transpose()
    df.columns = cols
    df["tagset_id"] = df["tagset_id"].astype(int)
    df["lat"] = df["lat"].astype(float)
    df["lon"] = df["lon"].astype(float)
    df["code_rc"] = df.apply(lambda x: get_sub_rc_code(x.lat, x.lon), axis=1)

    return df

# Read guidepost data
def read_guidepost_data(file: BinaryIO, data_dict: dict[int, list[str | int | None]], 
                        cols: list[str]) -> pd.DataFrame:
    for line in file:
        item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
        if len(item) > 1:
            data_dict[int(item[0])] = cast(list[str | int | None], 
                                           item[1:])
            
    df = pd.DataFrame(data_dict).transpose()
    df.columns = cols
    df["tagset_id"] = df["tagset_id"].astype(int)
    df["lat"] = df["lat"].astype(float)
    df["lon"] = df["lon"].astype(float)
    df["num_dirs"] = df["num_dirs"].astype(int)
    df["gp_bicycle"] = df["gp_bicycle"].astype(bool)
    df["gp_hiking"] = df["gp_hiking"].astype(bool)
    df["gp_mtb"] = df["gp_mtb"].astype(bool)
    df["code_rc"] = df.apply(lambda x: get_sub_rc_code(x.lat, x.lon), axis=1)

    return df


# Read guidepost direction data
def read_dir_data(dir_data_path: str, dests_dict: DestsDict = {}) -> DestsDict:
    #cols = ['dir_type', 'num_dests', 'dests']

    with open(dir_data_path, "rb") as file:
        for line in file:
            item = line.decode('utf-8').replace("\n", "").replace("\r", "").split("|#|")
            dests = item[3].replace("$$$", ";").replace(",", ";")
            if len(item) > 1:
                gp_id = int(item[0])
                dir_type = item[1]
                if gp_id in dests_dict:
                    dests_dict[gp_id][dir_type] = (len(dests.split(";")), dests)
                else:
                    dests_dict[gp_id] = {dir_type: (len(dests.split(";")), dests)}

    return dests_dict
