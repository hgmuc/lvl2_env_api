from __future__ import annotations
import os
import numpy as np
import numpy.typing as npt
import pandas as pd
import geopandas as gp
from typing import TypeAlias, NamedTuple, cast

from basic_helpers.file_helper import do_unpickle, do_ungzip_pkl
#from basic_helpers.config import data_base_path
from basic_helpers.types_osm import CellKey, RevTagsetCombiDict, RevTagsetDict, TagsetId, TagVal
from basic_helpers.types_osm import TagsetDict, HikeTagsetId, TagsetCombiId, RevTagsetCombiVals
from basic_helpers.types_osm import TourismTagset, Quality, HikeSurface, ValidSmoothness, WghtFct

# ALTERNATIVE zum NamedTuple unten
# EvalPathConfig = tuple[int, int, int, int, int, int, str, 
# npt.NDArray[np.number], int | None, list[str]]

class EvalPathConfig(NamedTuple):
    val1: int
    val2: int
    val3: int
    val4: int
    val5: int
    val6: int
    # Use Literal to restrict strings to specific allowed values
    location_type: str #Literal['Start/Via', 'Dest']
    weights: npt.NDArray[np.float64]
    # This was the culprit: it must be Optional[int] to allow None
    multiplier: int | None
    tags: list[str]


GeocodeBaseDataGdf: TypeAlias = gp.GeoDataFrame
RevHikeTagsetVals: TypeAlias = tuple[
    Quality, Quality, WghtFct, WghtFct, WghtFct, WghtFct, WghtFct, WghtFct, TagVal, HikeSurface, ValidSmoothness, TagVal,
    TagVal, TagVal, TagVal, TagVal, TagVal, TagVal, TagVal, TagVal, TagVal, TagVal, TagVal, TagVal, TagVal]

RevHikeTagsetDict = dict[HikeTagsetId, RevHikeTagsetVals]


# Initialize GEOCODE_DICT
GEOCODE_DICT: dict[CellKey, GeocodeBaseDataGdf] = {}

# API request len - how many ways will be bundled to a chunk (based on node cnt)
API_REQUEST_LEN: int = 1000

# Initialize D_BY_TAGSET_ID
D_BY_TAGSET_ID: dict[int, tuple[int, str]] = {}
D_BY_FEAT_TAGSET_ID: dict[int, tuple[int, str]] = {}   # WIRD WOHL NICHT VERWENDET (weder im Notebook noch hier im Code)


ENV_COLS: dict[str, list[str]] = {}
ENV_COLS['nature-reserve'] = ['name', 'name_de', 'otype', 'boundary', 'wikipedia']
ENV_COLS['wetland'] = ['name', 'name_de', 'otype', 'wetland', 'wetland_type', 'wikipedia']
ENV_COLS['water'] = ['name', 'name_de', 'wtype', 'wikipedia']  # ref_id - not used
ENV_COLS['geology'] = ['name', 'name_de', 'otype', 'wikipedia']
ENV_COLS['terrain'] = ['terrain', 'orient_slope', 'orient_poly', 'area_km2', 'river', 'lake', 
                       'reservoir', 'canal', 'stream', 'national_park', 'protected_area', 
                       'saddle', 'peak', 'mountain_range', 'bare_rock', 'rock', 'reef_cliff', 
                       'scree', 'sand', 'glacier']
ENV_COLS['terrain-bg'] = ['terrain', 'area_km2']
ENV_COLS['meadows'] = ['name', 'landuse']
ENV_COLS['industrial'] = ['name', 'landuse']
ENV_COLS['plantation'] = ['name', 'landuse']

#ENV_COLS['region'] = ['name', 'name_de', 'region_type', 'wikipedia']
ENV_COLS['region'] = ['name', 'name_de', 'name_en', 'otype', 'wikipedia', 'wikidata', 'region_type', 'geom_type']

ENV_COLS['farmland'] = ['name', 'landuse', 'loc_type', 'h', 'w', 'area_ha']
ENV_COLS['forest'] = ['name', 'otype', 'h', 'w', 'area_ha']
ENV_COLS['residential'] = ['name', 'landuse', 'loc_type', 'h', 'w', 'area_ha']
ENV_COLS['tourism-areas'] = ['name', 'name_de', 'name_en', 'addr_city', 'wikipedia', 'website', 
                             'heritage', 'ntype', 'subntype', 'tourism', 'amenity', 'historic_landuse', 
                             'building_nat_info', 'add_info1', 'add_info2']
ENV_COLS['tourism-nodes'] = ['tagset_id', 'name', 'name_de', 'name_en', 'lat', 'lon', 
                             'addr_city', 'wikipedia', 'website'] # 'description', 'radius',
ENV_COLS['locality-nodes'] = ['tagset_id', 'name', 'name_de', 'name_en', 'lat', 'lon', 'ref']


ENV_COLS['natural-peaks'] = ['tagset_id', 'name', 'name_de', 'name_en', 'elev', 'lat', 'lon']
ENV_COLS['mountain-passes'] = ['tagset_id', 'name', 'name_de', 'name_en', 'elev', 'lat', 'lon']

ENV_COLS['waterways'] = ['waterway', 'name', 'name_de', 'is_tunnel', 'is_intermittent']
ENV_COLS['railways'] = ['railway', 'name', 'is_tunnel', 'is_bridge']
#ENV_COLS['highways'] = ['hgwy', 'name', 'lanes', 'maxspeed', 'oneway', 'is_tunnel']
ENV_COLS['highways'] = ['hgwy', 'name', 'lanes', 'maxspeed', 'oneway', 'is_tunnel', 'scenic', 'scenic_ids']
ENV_COLS['coastline'] = ['name', 'ctry_key', 'relat_id']

ENV_COLS['waypoints'] = ['wpt_id', 'name', 'strasse', 'plz', 'ort', 'lat', 'lon', 'region', 'alias', 
                         'neuer_name', 'old_id', 'latlon_code', 'osmid']
ENV_COLS['treerows'] = ['otype']
ENV_COLS['park'] = ['name', 'name_de', 'otype', 'swimming', 'wikipedia']
ENV_COLS['geology'] = ['name', 'name_de', 'otype', 'wikipedia']
ENV_COLS['ways'] = ['tc_id', 'hike_tag_id', 'name', 'nodes']
ENV_COLS['guideposts'] = ['tagset_id', 'lat', 'lon', 'name', 'num_dirs', 'gp_bicycle', 'gp_hiking', 'gp_mtb']
ENV_COLS['barrier-nodes'] = ['tagset_id', 'lat', 'lon']

ENV_COLS['admin2'] = ['name', 'name_de', 'admin_type', 'code']
ENV_COLS['admin4'] = ['name', 'name_de', 'admin_type', 'code']
ENV_COLS['admin5'] = ['name', 'name_de', 'admin_type', 'code']
ENV_COLS['admin6'] = ['name', 'name_de', 'admin_type', 'code']
ENV_COLS['admin7'] = ['name', 'name_de', 'admin_type', 'code']
ENV_COLS['admin8'] = ['name', 'name_de', 'admin_type', 'code']  
ENV_COLS['admin9'] = ['name', 'name_de', 'admin_type', 'code']
ENV_COLS['admin10'] = ['name', 'name_de', 'admin_type', 'code']

ENV_COLS['shops'] = ['tagset_id', 'name', 'name_de', 'name_en', 'addr_city', 'addr_street', 'addr_housenumber', 
                    'addr_postcode', 'addr_ctry', 'opening_hours', 'lat', 'lon']
ENV_COLS['lighthouses'] = ['tagset_id', 'name', 'name_de', 'name_en', 'lat', 'lon']
ENV_COLS['vending_machines'] = ['tagset_id', 'name', 'name_de', 'name_en', 'operator', 'website',  
                               'opening_hours', 'lat', 'lon']
ENV_COLS['fast_food'] = ['tagset_id', 'name', 'name_de', 'name_en', 'website', 'addr_city', 'addr_street', 
                         'addr_housenumber', 'addr_postcode', 'addr_ctry', 'opening_hours', 'lat', 'lon']

# WEIGHTS for cluster analysis
NETW_LS: list[str] = ['icn', 'ncn', 'rcn', 'lcn', 'iwn', 'nwn', 'rwn', 'lwn']
NETW_SET: set[str] = set(NETW_LS)

HIST_WGHT_TOURISM: dict[str, int] = {
    'aqueduct': 5, 'building': 5, 'castle': 10, 'chapel': 3, 'church': 5, 'city_gate': 5, 
    'memorial': 2, 'monastery': 10, 'monument': 3, 'roman_road': 4, 'ruins': 1, 'wayside_chapel': 2}

BUIL_WGHT_TOURISM: dict[str, int] = {
    'bakehouse': 2, 'baking_oven': 2, 'castle': 10, 'cathedral': 10, 'chapel': 3, 'church': 5, 
    'marketplace': 5, 'monastery': 10, 'museum': 5, 'stadium': 4, 'tower': 10, 'villa': 5}

WEIGHT_TOURISM_NODES: dict[str, int] = {
    'alpine_hut': 5, 'aquarium': 2, 'aqueduct': 5, 'archaeological_site': 2, 'art': 1, 
    'arts_centre': 5, 'artwork': 1, 'bakehouse': 2, 'baking_oven': 2, 'barefootpath': 2, 
    'bathing_place': 2, 'beach': 2, 'beach_resort': 4, 'biergarten': 5, 'bridge': 5, 
    'bicycle_rental': 33, 'bicycle_charging': 100, 'drinking_water': 1, 'cafe': 2, 'camp_site': 2, 
    'castle': 10, 'castle_wall': 10, 'cathedral': 10, 'chapel': 3, 'church': 5, 'city_gate': 5, 
    'citywalls': 5, 'college': 3, 'colonnade': 2, 'fitness_station': 2, 'fountain': 5, 
    'heritage': 5, 'heritage_building': 5, 'hospital': 2, 'hotel': 5, 'information': 2, 
    'kneipp_water_cure': 1, 'marketplace': 1, 'memorial': 2, 'monastery': 10, 'monument': 3, 'mortuary': 3, 
    'museum': 5, 'nature_reserve': 10, 'palais': 10, 'park': 10, 'parking': 2, 'parking_space': 1, 
    'picnic_site': 1, 'shelter': 11, 'picnic_table': 4, 'planetarium': 2, 'pub': 2, 'public_building': 4, 
    'recreation_ground': 2, 'restaurant': 4, 'roman_road': 4, 'ruins': 1, 'shrine': 1, 
    'sports_centre': 2, 'sports_hall': 2, 'stadium': 4, 'swimming_area': 3, 'technical_monument': 4, 
    'theatre': 10, 'tomb': 2, 'tower': 10, 'townhall': 10, 'university': 10, 'water_park': 2, 
    'wayside_chapel': 3, 'wine_cellar': 4, 'winery': 4, 'villa': 5, 'zoo': 5, 'map': 5, 
    'panorama': 10, 'map topo': 5, 'map toposcope': 5, 'natural_monument': 5, 'water_wheel': 3, 
    'windmill': 10, 'watermill': 10, 'hostel': 1, 'motel': 2, 'guest_house': 2, 'viewpoint': 25, 
    'tourism/amenity': 0, 'diverse': 0, 'ice_cream': 2, 'bakery': 2}

WEIGHT_LOC_NODES: dict[str, int] = {
    'square': 25, 'locality': 0, 'isolated_dwelling': 0, 'hamlet': 0, 'city_block': 5, 
    'municipality': 0, 'village': 0, 'town': 0, 'neighbourhood': 0, 'suburb': 0, 'farm': 0,
    'quarter': 0, 'island': 0, 'city': 0, 'residential': 0, 'cemetery': 0, 'education': 0,
    'farmyard': 0, 'ferry_terminal': 10, 'station': 10, 'halt': 10, 
    'peak': 2, 'mountain_pass': 5}

BRIDGE_WGHTS: dict[str, tuple[int, int]] = {
    'yes': (2, 1), 'viaduct': (4, 2), 'movable': (4, 2), 
    'covered': (4, 4), 'boardwalk': (0, 4)}


BONUS_WGHTS: dict[str, dict[str, int]] = {
    'bici': {'is_platz': 1, 'named_intersection': 3, 'named_area': 3, 'parking_aisle': 1, 'roundabouts': 5, 
             'guidepost_bicycle': 1, 'guidepost_hiking': 0, 'guidepost_bonus': 1, 
             'bridge_bicycle': 1, 'bridge_hiking': 0, 'tunnel_bicycle': 1, 'is_wpt': 1,
             'icn': 1, 'ncn': 1, 'rcn': 1, 'lcn': 1, 'iwn': 0, 'nwn': 0, 'rwn': 0, 'lwn': 0}, 
    'hike': {'is_platz': 1, 'named_intersection': 1, 'named_area': 3, 'parking_aisle': 5, 'roundabouts': 0,  
             'guidepost_bicycle': 0, 'guidepost_hiking': 1, 'guidepost_bonus': 1, 
             'bridge_bicycle': 0, 'bridge_hiking': 1, 'tunnel_bicycle': 0, 'is_wpt': 1,
             'icn': 0, 'ncn': 0, 'rcn': 0, 'lcn': 0, 'iwn': 1, 'nwn': 1, 'rwn': 1, 'lwn': 1,}}

bonus_cats: list[str] = [
    'is_platz', 'named_intersection', 'named_area', 'parking_aisle', 'roundabouts', 
    'bridge_bicycle', 'bridge_hiking', 'tunnel_bicycle', 'is_wpt', 'guidepost_bicycle', 
    'guidepost_hiking', 'guidepost_bonus'] + NETW_LS

DIM3: int = 26

NODE_TAG_KEYS: list[str] = sorted(set(list(HIST_WGHT_TOURISM) + list(BUIL_WGHT_TOURISM) + list(WEIGHT_TOURISM_NODES)))
NODE_TAG_KEYS += sorted(list(WEIGHT_LOC_NODES) + ['peak_hiking', 'mountain_pass_hiking'])

# ACCESS FILTER - general, bicycle, hiking => REPLACED by faster functions - see below

# qstr = "(access.isna() or access in ['yes', 'agriforest', 'conditional=yes'])"
# qstr2 = qstr + " and (access_cond.isna() or access_cond in ['yes', '=yes', '', 'foot', 'unknown'])"

# bicycle
# bqstr = "(bicycle.isna() or bicycle not in ['no', 'private', 'discouraged'])"
# bqstr2 = bqstr + " and (bicycle_cond.isna() or bicycle_cond in ['yes', '', 'dismount'])"
# bqstr3 = bqstr2 + " or (" + qstr2 + " and bicycle not in ['no', 'private', 'discouraged'])"

#hqstr = "hike_condition.isna() and trail_visibility != 'bad' and safety_rope.isna() and (ford.isna() or ford == 'no') \
#         and mtb_scale_imba.isna() and hike_overgrown.isna() and ladder.isna() and mtb_scale in [None, 0, 1, 10] \
#         and mtb_scale_uphill in [None, 0, 1, 2] and sac_scale in [None, 'hiking', 'strolling'] \
#         and mtb_type.str.lower() not in ['pumptrack', 'downhill', 'pumptrail', 'dirtjump'] \
#         and (width.isna() or (width not in @width_vals and width not in @width_vals2))"

width_vals: list[float | int | str] = [1.0, 0.5, 1.5, 0.3, 0.4, 0.8, 1.25, 0.6, 0.7, 0, 0.2, 1.75, 0.9, 0.1, -1, 'narrow', -2, 1.1]

rc_arr_dims: dict[int, list[int]] = {
    0: [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 23, 24, 25, 26, 29, 
        30, 32, 40, 50, 60, 70, 90],  # 31, 33, 34, 36, 37, 38, 39, 
    # Gravel
    1: [46, 51, 52, 56, 66],
    # MTB
    2: [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 30, 32, 40,  # 31, 33, 37, 38, 39, 
        46, 50, 52, 56, 60, 100, 101, 105, 106, 107, 108, 109, 123, 124, 125, 126, 127, 129], 
    # MTB - Spezial
    3: [102, 103, 104, 107, 108, 109],
    # Hiking
    4: [10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 30, 32, 50, 90], # 31, 33, 37, 38, 39, 
    # Hiking - Spezial
    5: [91, 92, 95, 96, 97, 123, 124, 126, 127, 130, 131, 132, 136, 190],
    # OTHER RC_ARR DIMS:
    # 6: IS_RESIDENTIAL
    # 7: IS_FARMYARD
    # 8: LOCALITY_NODES <=> WEIGHT_LOC_NODES (z.B. station, halt, ferry_terminal, square, city_block)
    # 9: TOURISM_NODES - HISTORIC
    # 10: TOURISM_NODES - BUILDING
    # 11: TOURISM_NODES - TOURISM
    # 12: BONUS      # Parking, Roundabouts, Bridges + Tunnels
    # 13: BONUS BICYCLE + MTB ROUTES
    # 14: BONUS HIKING ROUTES
    # 15: PARKING 
    # 16: BICYCLE_CHARGING
    # 17: NATURE_RESERVE
    # 18: GUIDEPOSTS BICI
    # 19: GUIDEPOSTS HIKING
    # 20: WIKIPEDIA entry
    # 21: WEBSITE url
    # 22: LIGHTHOUSES
    # 23: SHOPS
    # 24: FAST FOOD
    # 25: VENDING_MACHINE
    }

DIM3_IDX_RESIDENTIAL: int = 6
DIM3_IDX_FARMYARD: int = 7
DIM3_IDX_LOCALITY: int = 8
DIM3_IDX_HISTORIC: int = 9
DIM3_IDX_BUILDING: int = 10
DIM3_IDX_TOURISM: int = 11
DIM3_IDX_BONUS: int = 12
DIM3_IDX_BONUS_BICI: int = 13
DIM3_IDX_BONUS_HIKE: int = 14
DIM3_IDX_PARKING: int = 15
DIM3_IDX_BICYCLE_CHARGING: int = 16
DIM3_IDX_NATURE_RESERVE: int = 17
DIM3_IDX_GP_BICI: int = 18
DIM3_IDX_GP_HIKE: int = 19
DIM3_IDX_WIKI: int = 20
DIM3_IDX_WEB: int = 21
DIM3_IDX_LIGHTHOUSE: int = 22
DIM3_IDX_SHOP: int = 23
DIM3_IDX_FASTFOOD: int = 24
DIM3_IDX_VENDING: int = 25

N1: int = 150
N2: int = 100


epv: dict[str, EvalPathConfig] = {
    'priority_bicycle_gp': EvalPathConfig(
        10, 10, 10, 10, 0, 0, 'Start/Via', 
        np.array([0.1, 0.1, 0.1, 0.1, 0, 0, 
                    0.5, 0, 0.25, 0, 0.25, 0.25, 
                    0.25, 0.1, 0, 0, 0, 0, 
                    5, 0, 0, 0, 0, 0, 0, 0]), 
        N1, ['guidepost_bicycle', 'guidepost_bonus', 'is_platz', 'is_wpt', 'marketplace', 'square', ])

}

# Prios: Cycling, MTB, Gravel, Rennrad, Hiking, Other
CLUSTER_EVALUATION_PATHS: dict[str, EvalPathConfig] = {
    'priority_bicycle_gp': EvalPathConfig(
        10, 10, 10, 10, 0, 0, 'Start/Via', 
        np.array([0.1, 0.1, 0.1, 0.1, 0, 0, 
                    0.5, 0, 0.25, 0, 0.25, 0.25, 
                    0.25, 0.1, 0, 0, 0, 0, 
                    5, 0, 0, 0, 0, 0, 0, 0]), 
        N1, ['guidepost_bicycle', 'guidepost_bonus', 'is_platz', 'is_wpt', 'marketplace', 'square', ]),
    'priority_hiking_gp': EvalPathConfig(
        0, 0, 0, 0, 10, 10, 'Start/Via', 
        np.array([0, 0, 0, 0, 0.1, 0.1, 
                    0.25, 0, 0.25, 0, 0.25, 0.25, 
                    0.25, 0, 0.1, 0, 0, 0, 
                    0, 5, 0, 0, 0, 0, 0, 0]), 
        N2, ['guidepost_hiking', 'guidepost_bonus', 'is_platz', 'is_wpt', 'marketplace', 'square', ]), 
    'named_bicycle_gp': EvalPathConfig(
        10, 10, 10, 10, 0, 0, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                0.5, 0, 0, 0, 0, 0, 
                1, 1, 0, 0, 0, 0, 
                5, 0, 0, 0, 0, 0, 0, 0]),                          
        N1, ['guidepost_bicycle', 'guidepost_bonus', 'named_intersection', 'named_area', 'icn', 'ncn', 'rcn', 'lcn']),
    'named_hiking_gp': EvalPathConfig(
        0, 0, 0, 0, 10, 10, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                0.25, 0, 0, 0, 0, 0, 
                1, 0, 1, 0, 0, 0, 
                0, 5, 0, 0, 0, 0, 0, 0]),                          
        N2, ['guidepost_hiking', 'guidepost_bonus', 'named_intersection', 'named_area', 'iwn', 'nwn', 'rwn', 'lwn']), 
    'hist_buildings': EvalPathConfig(
        20, 20, 20, 20, 20, 20, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                1, 0, 0, 10, 5, 1, 
                0.1, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 0, 3, 1]),                          
        N1, ['castle', 'castle_wall', 'cathedral', 'chapel', 'church', 'monastery', 
            'palais', 'heritage', 'heritage_building', 'tower', 'townhall', 'city_gate',]), 
    'hist_monuments': EvalPathConfig(
        20, 25, 25, 30, 20, 20, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                1, 0, 0, 5, 0, 1, 
                0.1, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 0, 3, 1]),                          
        N1, ['fountain', 'memorial', 'monument', 'park']), 
    'tech_monuments': EvalPathConfig(
        20, 25, 25, 30, 20, 20, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                0, 0, 0, 5, 3, 1, 
                0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 0, 3, 1]),                          
        N2, ['aqueduct', 'technical_monument', 'windmill', 'villa', ]), 
    'cultural_monuments': EvalPathConfig(
        20, 25, 25, 30, 20, 20, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                0, 0, 0, 5, 0, 1, 
                0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 0, 3, 1]),                          
        N1, ['art', 'artwork', 'bakehouse', 'baking_oven', 'shrine', 'wayside_chapel', 'wine_cellar', 
            'winery', 'roman_road', 'ruins', 'archaeological_site', 'arts_centre', ]), 
    'traffic_infra': EvalPathConfig(
        11, 11, 11, 11, 11, 11, 'Start/Via', 
        np.array([0.1, 0, 0.1, 0, 0.1, 0, 
                0.5, 0, 2, 0, 0.25, 0.25, 
                0, 1, 0, 0, 0, 0, 
                0.1, 0.1, 0, 0, 0, 0, 0, 0]), 
        N1, ['bridge', 'bridge_bicycle', 'halt', 'ferry_terminal', 'station', 'tunnel_bicycle', ]), 
    'hiking_infra': EvalPathConfig(
        0, 0, 0, 0, 11, 0, 'Start/Via', 
        np.array([0, 0, 0, 0, 0.1, 0, 
                0, 0, 0, 0, 0, 0, 
                0, 0, 1, 0, 0, 0, 
                0, 0.1, 0, 0, 0, 0, 0, 0]), 
        N2, ['bridge_hiking']), 
    'ebike_infra': EvalPathConfig(
        20, 20, 20, 0, 0, 0, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 1, 0, 
                0.25, 0, 0, 0, 0, 0, 0, 0]), 
        None, ['bicycle_charging']), 
    'gravel': EvalPathConfig(
        15, 22, 10, 0, 0, 0, 'Start/Via',  
        np.array([1, 0, 0.5, 0, 0, 0, 
                    1, 0, 2, 0, 0, 0, 
                    1.5, 0, 0, 0, 0.1, 0.2, 
                    1, 0, 0, 0, 0, 0, 0, 0]), 
        None, ['qual050', 'qual052', 'qual055', 'qual056', ]), 
    'localities': EvalPathConfig(
        20, 20, 20, 20, 20, 20, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 3, 0, 0, 1, 
                    0, 0, 0, 0, 0, 0, 
                    0.1, 0, 0, 0, 0, 0, 0.2, 0.1]), 
        N1, ['city_block', 'college', 'island', 'locality', 'neighbourhood', 'quarter', 
            'square', 'suburb', 'university', 'named_area']), 
    'small_locations': EvalPathConfig(
        23, 23, 23, 23, 23, 23, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 3, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0.1, 0, 0, 0, 0, 0, 2, 1]), 
        N1*3, ['farm', 'farmyard', 'hamlet', 'isolated_dwelling', 'named_area']), 
    'public_infra': EvalPathConfig(
        30, 30, 30, 30, 30, 30, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 3, 1, 
                0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 0, 2, 1]),                          
        N1, ['hospital', 'zoo', 'museum', 'theatre', 'stadium', ]), 
    'priority_place': EvalPathConfig(
        10, 10, 10, 20, 10, 10, 'Start/Via', 
        np.array([0.1, 0, 0.1, 0, 0.1, 0, 
                    1, 0, 1, 0, 3, 2, 
                    3, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 1, 0]),                          
        N1*2, ['is_platz', 'is_wpt', 'marketplace', 'square', ]), 
    'named_intersection': EvalPathConfig(
        27, 27, 27, 27, 27, 27, 'Start/Via', 
        np.array([0.1, 0, 0.1, 0, 0.1, 0, 
                    1, 0, 0, 0, 0, 0, 
                    3, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]),                          
        N1*2, ['named_intersection', ]), 
    'named_area': EvalPathConfig(
        27, 27, 27, 27, 27, 27, 'Start/Via', 
        np.array([0.1, 0, 0.1, 0, 0.1, 0, 
                    1, 0, 0, 0, 0, 0, 
                    3, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]),                          
        N1*2, ['named_area', ]), 
    'roundabouts': EvalPathConfig(
        28, 28, 28, 28, 35, 35, 'Start/Via', 
        np.array([0.1, 0, 0, 0, 0, 0, 
                    1, 0, 0, 0, 0, 0, 
                    3, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]),                          
        N1, ['roundabouts']), 
    'parking': EvalPathConfig(
        0, 11, 40, 0, 11, 11, 'Start/Via', 
        np.array([0, 0, 0.1, 0, 0.2, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 10, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]),                          
        N1, ['parking', 'parking_aisle', 'parking_space', ]), 
    
    'viewpoints': EvalPathConfig(
        10, 10, 10, 20, 10, 10, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0.1, 0.1, 0, 0, 0.2, 
                    0.1, 0.1, 1, 0, 0, 0, 2, 1]),                          
        N1, ['viewpoint']), 
    'gastro': EvalPathConfig(
        15, 15, 15, 15, 15, 15, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0.1, 0.1, 0, 0, 0, 
                    0.1, 0.1, 0, 0, 0, 0, 0, 1]),                          
        N2, ['biergarten', 'cafe', 'ice_cream', 'restaurant', 'pub']), 
    'accom': EvalPathConfig(
        16, 16, 16, 20, 16, 16, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 5, 
                0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 0, 0, 1]),                          
        N1, ['camp_site', 'guest_house', 'hostel', 'hotel', 'motel']), 
    'beach_water': EvalPathConfig(
        17, 27, 17, 27, 17, 17, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0.2, 0.2, 0, 0, 0.5, 
                    0.2, 0.2, 0, 0, 0, 0, 0, 1]),                          
        N2, ['bathing_place', 'beach', 'beach_resort', 'kneipp_water_cure', 
                'recreation_ground', 'swimming_area', 'water_park']), 
    'information_map': EvalPathConfig(
        27, 22, 22, 40, 11, 11, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 5, 
                0, 0, 0, 0, 0, 0.5, 
                0.2, 0.2, 0, 0, 0, 0, 1, 1]),                          
        N2, ['information', 'map topo', 'map toposcope', 'panorama', 'picnic_site', 'picnic_table',]), 
    'lighthouses': EvalPathConfig(
        28, 23, 18, 40, 18, 18, 'Dest', 
        np.array([0, 0, 0, 0, 0.01, 0.05, 
                0, 0, 0, 0, 0, 0.1, 
                0, 0.2, 0.2, 0, 0, 0.5, 
                0.2, 0.2, 5, 0, 0, 0, 2, 1]),                          
        N2, ['lighthouse', ]), 
    'hiking_dests': EvalPathConfig(
        0, 23, 0, 0, 12, 0, 'Dest', 
        np.array([0, 0, 0, 0, 0.01, 0.05, 
                0, 0, 0, 0, 0, 5, 
                0, 0.2, 0.2, 0, 0, 0.5, 
                0.2, 0.2, 5, 0, 0, 0, 2, 1]),                          
        N2, ['alpine_hut', 'barefootpath', 'mountain_pass', 'mountain_pass_hiking', 
            'peak', 'peak_hiking', 'water_wheel', 'watermill', ]), 
    'nature_reserve': EvalPathConfig(
        10, 10, 10, 30, 10, 10, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0.2, 0.2, 0, 0, 2, 
                    0.2, 0.2, 0, 0, 0, 0, 2, 1]),                          
        None, ['natural_monument', 'nature_reserve']), 
}

SECONDARY_EVALUATION_PATHS: dict[str, EvalPathConfig] = {
    'priority_bicycle_gp': EvalPathConfig(
        10, 10, 10, 10, 0, 0, 'Start/Via', 
        np.array([0.1, 0.1, 0.1, 0.1, 0, 0, 
                    0.5, 0, 0.25, 0, 0.25, 0.25, 
                    0.25, 0.1, 0, 0, 0, 0, 
                    5, 0, 0, 0, 0, 0, 0, 0]), 
        N1, ['guidepost_bicycle', 'guidepost_bonus', 'is_platz', 'is_wpt', 'marketplace', 'square', ]),
    'priority_hiking_gp': EvalPathConfig(
        0, 0, 0, 0, 10, 10, 'Start/Via', 
        np.array([0, 0, 0, 0, 0.1, 0.1, 
                        0.25, 0, 0.25, 0, 0.25, 0.25, 
                        0.25, 0, 0.1, 0, 0, 0, 
                        0, 5, 0, 0, 0, 0, 0, 0]), 
        N2, ['guidepost_hiking', 'guidepost_bonus', 'is_platz', 'is_wpt', 'marketplace', 'square', ]), 
    'named_bicycle_gp': EvalPathConfig(
        10, 10, 10, 10, 0, 0, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                0.5, 0, 0, 0, 0, 0, 
                1, 0, 0, 0, 0, 0, 
                5, 0, 0, 0, 0, 0, 0, 0]),                          
        N1, ['guidepost_bicycle', 'guidepost_bonus', 'named_intersection', 'named_area']),
    'named_hiking_gp': EvalPathConfig(
        0, 0, 0, 0, 10, 10, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                0.25, 0, 0, 0, 0, 0, 
                1, 0, 1, 0, 0, 0, 
                0, 5, 0, 0, 0, 0, 0, 0]),                          
        N1, ['guidepost_hiking', 'guidepost_bonus', 'named_intersection', 'named_area', 'iwn', 'nwn', 'rwn', 'lwn']), 
    'traffic_infra': EvalPathConfig(
        11, 11, 11, 11, 11, 11, 'Start/Via', 
        np.array([0.1, 0, 0.1, 0, 0.1, 0, 
                0.5, 0, 2, 0, 0.25, 0.25, 
                0, 1, 0, 0, 0, 0, 
                0.1, 0.1, 0, 0, 0, 0, 0, 0]), 
        N1, ['bridge', 'bridge_bicycle', 'halt', 'ferry_terminal', 'station', 'tunnel_bicycle', ]), 
    'bicycle_routes': EvalPathConfig(
        12, 12, 12, 12, 0, 0, 'Start/Via', 
        np.array([1, 0, 0.1, 0, 0, 0, 
                    1, 0, 1, 0, 0, 0, 
                    0, 5, 0, 0, 0, 0, 
                    0.5, 0, 0, 0, 0, 0, 0, 0]), 
        None, ['qual010', 'qual011', 'qual012', 'qual013', 'qual014', 'qual015', 'qual020', 'qual023', 
                'qual024', 'qual025', 'icn', 'ncn', 'rcn', 'lcn']),  
    'mtb_routes': EvalPathConfig(
        30, 12, 22, 0, 15, 0, 'Start/Via', 
        np.array([0.1, 0, 1, 0, 0, 0, 
                    0, 0, 1, 0, 0, 0, 
                    0, 1, 0, 0, 0, 0, 
                    0.5, 0, 0, 0, 0, 0, 0, 0]), 
        None, ['mtb010', 'mtb012', 'mtb013', 'mtb014']),  
    'hiking_routes': EvalPathConfig(
        0, 22, 0, 0, 12, 12, 'Start/Via', 
        np.array([0, 0, 0, 0, 1, 0, 
                0, 0, 1, 0, 0, 0, 
                0, 0, 5, 0, 0, 0, 
                0, 0.5, 0, 0, 0, 0, 0, 0]),              
        None, ['hike010', 'hike011', 'hike012', 'hike013', 'hike017', 'hike018', 'iwn', 'nwn', 'rwn', 'lwn']),  
    'cycling': EvalPathConfig(
        15, 22, 15, 19, 0, 0, 'Start/Via', 
        np.array([1, 0, 0.1, 0, 0, 0, 
                    2, 0, 1, 0, 0, 0, 
                    1.5, 0, 0, 0, 0.1, 0.2, 
                    1, 0, 0, 0, 0, 0, 0, 0]), 
        None, ['qual030', 'qual031', 'qual032', 'qual040', 'qual046', 'qual060', 'qual066', 'qual090', 'qual142', ]), 
    'gravel': EvalPathConfig(
        15, 22, 10, 0, 0, 0, 'Start/Via',  
        np.array([1, 0, 0.5, 0, 0, 0, 
                    1, 0, 2, 0, 0, 0, 
                    1.5, 0, 0, 0, 0.1, 0.2, 
                    1, 0, 0, 0, 0, 0, 0, 0]), 
        None, ['qual050', 'qual052', 'qual055', 'qual056', ]), 
    'mtb': EvalPathConfig(
        30, 15, 22, 0, 25, 0, 'Start/Via', 
        np.array([0.1, 0, 1, 0, 0.1, 0, 
                    1, 0, 1, 0, 0, 0, 
                    0, 0.5, 0, 0, 0.1, 0.2, 
                    1, 0, 0, 0, 0, 0, 0, 0]), 
        None, ['qual100', 'mtb030', 'mtb031', 'mtb032', 'mtb033', 'mtb034', 'mtb036', 'mtb040', 
               'mtb046', 'mtb050', 'mtb052', 'mtb055', 'mtb056', 'mtb090', 'mtb091', 'mtb092', 
               'mtb097', 'mtb100', 'mtb101', 'mtb102', 'mtb105', 'mtb106', 'qual125', 'qual129', ]), 
    'hiking': EvalPathConfig(
        0, 30, 0, 0, 10, 0, 'Start/Via', 
        np.array([0, 0, 0, 0, 1, 0, 
                    1, 0, 1, 1, 1, 0.1, 
                    0, 0, 0.5, 0, 0, 0.5, 
                    0, 1, 0, 0, 0, 0, 0, 0]), 
        None, ['hike014', 'hike015', 'hike030', 'hike031', 'hike032', 'hike033', 'hike034', 
               'hike035', 'hike036', 'hike037', 'hike038', 'hike039', 'hike090', 'hike091', 
               'hike092', 'hike097', 'qual123', 'qual124', 'hike123', 'hike126', 'hike127', 
               'qual130', 'qual131', 'qual132', 'qual135', 'qual136', 'hike130', 'hike131', 
               'hike135', 'hike136', 'hike198', ]), 
    'rennrad': EvalPathConfig(
        15, 30, 15, 12, 0, 0, 'Start/Via', 
        np.array([1, 0, 0, 0, 0, 0, 
                    2, 0, 1, 0, 0, 0, 
                    1, 0, 0, 0, 0.1, 0, 
                    0.5, 0, 0, 0, 0, 0, 0, 0]), 
        None, ['qual070', 'qual080', 'qual033', 'qual034', 'qual036', ]), 
    'gp_bridge': EvalPathConfig(
        24, 16, 16, 40, 12, 16, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0.5, 0, 
                0, 1, 1, 0, 0, 0, 
                5, 5, 0, 0, 0, 0, 0, 0]), 
        None, ['guidepost_bicycle', 'guidepost_hiking', 'bridge', 'bridge_bicycle', 'bridge_hiking' ]), 
    'gp_only': EvalPathConfig(
        24, 18, 18, 50, 15, 16, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0.1, 0.1, 0, 0, 0, 
                    5, 5, 0, 0, 0, 0, 0, 0]), 
        None, ['guidepost_bicycle', 'guidepost_hiking']), 
    'wayside_chapel_art': EvalPathConfig(
        25, 25, 30, 40, 17, 17, 'Start/Via', 
        np.array([0, 0, 0, 0, 0.01, 0, 
                    0, 0, 0, 2.5, 0, 1, 
                    0, 0, 0, 0, 0, 0.5, 
                    0, 0, 0, 0, 0, 0, 3, 1]), 
        N1*2, ['art', 'artwork', 'shrine', 'wayside_chapel', 'chapel', 'church',]), 
    'gp_wayside_art': EvalPathConfig(
        25, 25, 30, 40, 17, 17, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 5, 0, 2, 
                    0, 0, 0, 0, 0, 0.5, 
                    2, 2, 0, 0, 0, 0, 3, 1]), 
        N1*2, ['guidepost_bicycle', 'guidepost_hiking', 'art', 'artwork', 'shrine', 
                'wayside_chapel', 'chapel', 'church',]), 
    'localities': EvalPathConfig(
        20, 20, 20, 20, 20, 20, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 3, 0, 0, 1, 
                    0, 0, 0, 0, 0, 0, 
                    0.1, 0, 0, 0, 0, 0, 0.2, 0.1]), 
        N1*2, ['city_block', 'college', 'island', 'locality', 'neighbourhood', 
                'quarter', 'square', 'suburb', 'university', 'named_area']), 
    'small_locations': EvalPathConfig(
        23, 23, 23, 23, 23, 23, 'Start/Via', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 3, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0.1, 0, 0, 0, 0, 0, 2, 1]), 
        N1*3, ['farm', 'farmyard', 'hamlet', 'isolated_dwelling', 'named_area', ]), 
    'priority_place': EvalPathConfig(
        10, 10, 10, 20, 10, 10, 'Start/Via', 
        np.array([0.1, 0, 0.1, 0, 0.1, 0, 
                    1, 0, 1, 0, 3, 2, 
                    3, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 1, 0]),                          
        N1*2, ['is_platz', 'marketplace', 'square', ]), 
    'is_wpt': EvalPathConfig(
        9, 0, 0, 0, 0, 0, 'Start/Via', 
        np.array([0.1, 0, 0.1, 0, 0.1, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]),                          
        None, ['is_wpt']), 
    'named_intersection': EvalPathConfig(
        27, 27, 27, 27, 27, 27, 'Start/Via', 
        np.array([0.1, 0, 0.1, 0, 0.1, 0, 
                    1, 0, 0, 0, 0, 0, 
                    3, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]),                          
        N1*2, ['named_intersection', ]), 
    'named_area': EvalPathConfig(
        27, 27, 27, 27, 27, 27, 'Start/Via', 
        np.array([0.1, 0, 0.1, 0, 0.1, 0, 
                    1, 0, 0, 0, 0, 0, 
                    3, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]),                          
        N1*2, ['named_area', ]), 
    'roundabouts': EvalPathConfig(
        28, 28, 28, 28, 35, 35, 'Start/Via', 
        np.array([0.1, 0, 0, 0, 0, 0, 
                    1, 0, 0, 0, 0, 0, 
                    3, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]),                          
        N1, ['roundabouts']), 
    'parking': EvalPathConfig(
        0, 0, 0, 0, 11, 11, 'Start/Via', 
        np.array([0, 0, 0.1, 0, 0.2, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 10, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0]),                          
        N1, ['parking', 'parking_aisle', 'parking_space', ]), 
    
    
    'viewpoints': EvalPathConfig(
        10, 10, 10, 20, 10, 10, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0.1, 0.1, 0, 0, 0.2, 
                    0.1, 0.1, 1, 0, 0, 0, 2, 1]),                          
        None, ['viewpoint']), 
    'gastro': EvalPathConfig(
        15, 15, 15, 15, 15, 15, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0.1, 0.1, 0, 0, 0, 
                    0.1, 0.1, 0, 0, 0, 0, 0, 1]),                          
        None, ['biergarten', 'cafe', 'ice_cream', 'restaurant', 'pub']), 
    'accom': EvalPathConfig(
        16, 16, 16, 20, 16, 16, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 5, 
                0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 0, 0, 1]),                          
        None, ['camp_site', 'guest_house', 'hostel', 'hotel', 'motel']), 
    'beach_water': EvalPathConfig(
        17, 27, 17, 27, 17, 17, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0.2, 0.2, 0, 0, 0.5, 
                    0.2, 0.2, 0, 0, 0, 0, 0, 1]),                          
        N1, ['bathing_place', 'beach', 'beach_resort', 'kneipp_water_cure', 
                'recreation_ground', 'swimming_area', 'water_park']), 
    'information_map': EvalPathConfig(
        27, 22, 22, 40, 11, 11, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                0, 0, 0, 0, 0, 5, 
                0, 0, 0, 0, 0, 0.5, 
                0.2, 0.2, 0, 0, 0, 0, 1, 1]),                          
        N1, ['information', 'map topo', 'map toposcope', 'panorama', 'picnic_site', 'picnic_table',]), 
    'lighthouses': EvalPathConfig(
        28, 23, 18, 40, 18, 18, 'Dest', 
        np.array([0, 0, 0, 0, 0.01, 0.05, 
                0, 0, 0, 0, 0, 0.1, 
                0, 0.2, 0.2, 0, 0, 0.5, 
                0.2, 0.2, 10, 0, 0, 0, 2, 1]),                          
        N2, ['lighthouse', ]), 
    'hiking_dests': EvalPathConfig(
        50, 30, 40, 50, 12, 12, 'Dest', 
        np.array([0, 0, 0, 0, 0.01, 0.05, 
                0, 0, 0, 0, 0, 5, 
                0, 0.2, 0.2, 0, 0, 0.5, 
                0.2, 0.2, 5, 0, 0, 0, 2, 1]),                          
        None, ['alpine_hut', 'barefootpath', 'mountain_pass', 'mountain_pass_hiking', 
            'peak', 'peak_hiking', 'water_wheel', 'watermill', 'windmill',]), 
    'nature_reserve': EvalPathConfig(
        10, 10, 10, 30, 10, 10, 'Dest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0.2, 0.2, 0, 0, 2, 
                    0.2, 0.2, 0, 0, 0, 0, 2, 1]),                          
        None, ['natural_monument', 'nature_reserve']), 
}

    # Auxiliary dests
    # shops
    # fast_food
    # vending_machines

AUX_EVALUATION_PATHS: dict[str, EvalPathConfig] = {
    'bakery': EvalPathConfig(
        10, 10, 10, 10, 10, 10, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0.1, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 2, 0, 0, 0, 0.5]),                          
        None, ['shop_bakery', 'shop_pastry', 'shop_coffee']), 
    'ice_cream': EvalPathConfig(
        11, 11, 11, 11, 11, 11, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0.1, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 2, 0, 0, 0, 0.5]),                          
        None, ['shop_ice_cream', 'shop_glacier', 'shop_kiosk']), 
    'food': EvalPathConfig(
        12, 12, 12, 12, 12, 12, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0.1, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 2, 0, 0, 0, 0.5]),                          
        None, ['shop_supermarket', 'shop_convenience', 'shop_kiosk', 'shop_bakery']), 
    'food_drinks_ice': EvalPathConfig(
        13, 13, 13, 13, 13, 13, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0.1, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 2, 0, 0, 0, 0.25]),                          
        None, ['shop_supermarket', 'shop_convenience', 'shop_kiosk', 'shop_bakery', 
                'shop_pastry', 'shop_coffee', 'shop_ice_cream', 'shop_glacier', 
                'shop_farm', 'shop']), 
    'drinking_water': EvalPathConfig(
        15, 15, 15, 15, 15, 15, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 0, 0.25]),                          
        None, ['drinking_water', ]), 
    'bicycle_shop': EvalPathConfig(
        16, 16, 16, 16, 0, 0, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0.1, 0, 0, 0, 0, 
                    0, 0, 0, 5, 0, 0, 0, 0.5]),                          
        None, ['shop_bicycle',]), 
    'bicycle_rental': EvalPathConfig(
        17, 17, 17, 17, 0, 0, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0.1, 0, 0, 0, 0, 
                    0, 0, 0, 0.1, 0, 00, 1]),                          
        None, ['bicycle_rental',]), 
    'hofladen': EvalPathConfig(
        19, 0, 19, 0, 19, 0, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 4, 1, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 15, 0, 0, 1, 1]),                          
        None, ['shop_farm',]), 
    'shelter': EvalPathConfig(
        0, 14, 0, 0, 14, 14, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 5, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 1, 1]),                          
        None, ['shelter', 'alpine_hut']), 
    'fast_food': EvalPathConfig(
        25, 25, 25, 25, 30, 30, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0.1, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 5, 0, 0, 0]),                          
        None, ['fast_food']), 
    'bicycle_tubes': EvalPathConfig(
        27, 27, 27, 18, 0, 0, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 2, 0, 0]),                          
        None, ['vending_bicycle_tube', 'vending_bicycle_tube_repair']), 
    'vending_machine': EvalPathConfig(
        29, 29, 29, 29, 29, 29, 'AuxDest', 
        np.array([0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 0, 
                    0, 0, 0, 0, 0, 2, 0, 0]),                          
        None, ['vending_machine']), 
}


AUX_TAGSET_WGHTS: dict[str, dict[str | None, int]] = {
    'shop': {
        'convenience': 5, 'butcher': 1, 'bakery': 10, 'deli': 1, 'supermarket': 10, 'farm': 2, 'kiosk': 5, 'pastry': 5, 'chocolate': 1, 
        'food': 1, 'beverages': 1, 'grocery': 1, 'delicatessen': 1, 'ice_cream': 3, 'coffee': 3, 'fast_food': 0, 'dairy': 0, 
        'cheese': 0, 'water': 1, 'vegan_food': 1, 'grocery store': 1, 'health_food|organic': 1, 'bistro': 1, 
        'fresh_drinks_from_fruits': 1, 'bicycle': 1, 'pastery': 1, 'glacier': 3, 'organic_food': 1, 'shoarma': 0, 
        'sweets': 0, 'grocery_store': 1, 'pasta': 0, 'farmers_market': 0
    },
    
    'lighthouse': {
        None: 1, 'yes': 1, 'tower': 1, 'lighthouse': 1, 'industrial': 0, 'ruins': 1, 'service': 0, 'house': 1, 'roof': 0, 'public': 1},
    
    'vending_machine': {
        'kaffe': 1, 'snacks': 1, 'smoothies': 1, '__coffee': 1, 'trinks': 1, 'salad': 0, 'apple_juice': 1, 'ice_and_eggs': 1, 
        'lemonade': 1, 'beverags': 1, 'viez': 1, 'cookies': 1, 'snack': 1, 'soft_drinks': 1, 'sparkling_water': 1, 
        'bicycle_tube': 1, 'farm': 1, 'ice': 1, 'drinks|pizza': 1, 'beverages/drinks': 1, 'energydrinks': 1, 'strawberry': 1, 
        'snacks_+_drinks': 1, 'juices': 1, 'pizza': 1, 'soft_ice_cream': 1, 'muesli': 0, 'ice_cream,_cheese': 1, 
        'bicycle_tube_repair': 1, 'drinks': 1, 'icecream': 1, 'coffe': 1, 'eis': 1, 'apple_spritzer': 1, 'fruitsappen': 1, 
        'cakes': 1, 'apple': 1, 'apples': 1, 'cake': 1, 'coffee': 1, 'ice_cream': 1, 'eistee': 1, 'drinking': 1, 'soft_ice': 1, 
        'saisonales_obst_und_gemüse': 1, 'drinks:water': 1, 'müsli': 0, 'pie': 1, 'energy_drinks': 1, 'ice_creme': 1, 'snaks': 1, 
        'chocolate': 1, 'strawberrys': 1, 'strawberries': 1, 'sandwich': 1, 'wasser': 1, 'cola': 1, 'food:_beverages': 1, 
        'juice': 1, 'bevande_calde_e_snack': 1, 'saisonal': 1, 'dringks': 1, 'beverages_and_snacks': 1, 'pain': 1, 
        'rolls': 1, 'walnuesse': 0, 'cider': 1, 'saft': 1, 'snacks:sweets': 1, 'berverage': 1, 'fruit': 1, 'fruits': 1, 
        'softdrinks': 1, 'drinking_water': 1, 'soda': 1, 'cold_drinks': 1, 'water': 1, 'salat': 1, 'saisonales': 1, 
        'drink': 1, 'beverage': 1, 'food': 1, 'spritzer': 1, 'sandwiches': 1, 'cafe': 1, 'icecreme': 1, 'beverages': 1, 
        'ice_crean': 1, 'chocolate_bar_s': 1, 'pastry': 1, 'icecreem': 1, 'fruit_juice': 1, 'farm_products': 1
    }, 

    'fast_food': {
        '1_meter_pizza': 1, 'afgan': 1, 'afghan': 1, 'african': 1, 'afro': 1, 'alcohol': 1, 'allergenenvrij': 1, 'alsatian': 1, 
        'american': 1, 'american_burger': 1, 'american_pizza': 1, 'anatolian': 1, 'antillais': 1, 'antillaise': 1, 'antillean': 1, 
        'antilles': 1, 'antipasti': 1, 'arab': 1, 'arab:manakish': 1, 'arabic': 1, 'arancini': 1, 'arancino': 1, 'argentinian': 1, 
        'armenian': 1, 'asian': 1, 'asien': 1, 'australian': 1, 'austrian': 1, 'açaí': 1, 'back_kartoffeln': 1, 'backwaren': 1, 
        'baguette': 1, 'baguettes': 1, 'bahn_mi': 1, 'bakery': 1, 'baklava': 1, 'balkan': 1, 'balkar': 1, 'banh_mi': 1, 
        'banjalučki_ćevapi': 1, 'bao': 1, 'baozi': 1, 'baquettes': 1, 'bar_and_grill': 1, 'barbecue': 1, 'bavarian': 1, 'bbq': 1, 
        'beef': 1, 'beef_bowl': 1, 'beer': 1, 'begels': 1, 'beignet': 1, 'belgian': 1, 'bento': 1, 'beverages': 1, 'bibimbap': 1, 
        'bistro': 1, 'bockwurst': 1, 'boisson': 1, 'bokit': 1, 'bolivian': 1, 'bosna': 1, 'bosner': 1, 'bosnian': 1, 'bosnisch': 1, 
        'brasserie': 1, 'bratwurst': 1, 'brazilian': 1, 'bread': 1, 'breakfast': 1, 'brunch': 1, 'bruschetta': 1, 'bruschettas': 1, 
        'bubble_tea': 1, 'bubble_waffeln': 1, 'buffet': 1, 'burek': 1, 'burger': 1, 'burger_and_pizza': 1, 'burgery': 1, 
        'buritos': 1, 'buritto': 1, 'burrito': 1, 'burritos': 1, 'buschenschank': 1, 'börek': 1, 'cafe': 1, 'cafe_food': 1, 
        'cafee': 1, 'cafetaira': 1, 'cafetaria': 1, 'cafeteria': 1, 'caffè': 1, 'café': 1, 'cake': 1, 
        'californian': 1, 'calzone': 1, 'cambodian': 1, 'canadian': 1, 'cannolo': 1, 'canteen': 1, 'cantonese': 1, 'caribbean': 1, 
        'casserole': 1, 'cestoviny': 1, 'cevapcici': 1, 'cevape': 1, 'charcuterie_ibérique': 1, 'cheburek': 1, 'cheeseburger': 1, 
        'cheesecake': 1, 'chestnut': 1, 'chicken': 1, 'chicken_nuggets': 1, 'chickenkebab': 1, 'chilean': 1, 'chili': 1, 
        'chimney_cake': 1, 'chinese': 1, 'chinese_dumplings': 1, 'chips': 1, 'chocofruits': 1, 'chocolate': 1, 'chocolate_mousse': 1, 
        'churro': 1, 'churros': 1, 'cicchetti': 1, 'cigkofte': 1, 'cinese': 1, 'cocco_ripieno': 1, 'cocktail': 1, 'cocktails': 1, 
        'coffee': 1, 'coffee_shop': 1, 'coffee_to_go': 1, 'columbian': 1, 'congolese': 1, 'cookie': 1, 'cookies': 1, 
        'coppa_al_limone': 1, 'cordon_bleu': 1, 'corn': 1, 'corn_dog': 1, 'cornetpizza': 1, 'couscous': 1, 'cream': 1, 
        'crepe': 1, 'crepes': 1, 'crimean': 1, 'croatian': 1, 'croque': 1, 'croques': 1, 'crousty': 1, 'crustacé': 1, 
        'crèpes': 1, 'créole': 1, 'emiliano': 1, 'bowl': 1, 'bowls': 1, 'bagel': 1, 'bagu': 1, 
        'cuban': 1, 'curry': 1, 'curry_wurst': 1, 'currys': 1, 'currywurst': 1, 'czech': 1, 'danish': 1, 'dansk': 1, 'deli': 1, 
        'delikatessen': 1, 'dessert': 1, 'dimsum': 1, 'diner': 1, 'dish_of_the_day': 1, 'doener': 1, 'domowa': 1, 'doner': 1, 
        'donner': 1, 'donut': 1, 'donuts': 1, 'drinks': 1, 'duck': 1, 'dumpling': 1, 'dumplings': 1, 'durum': 1, 'dutch': 1, 
        'döner': 1, 'dürüm': 1, 'ecuadorian': 1, 'egg': 1, 'egypt_food_&_cocktails': 1, 'egyptian': 1, 'emilian': 1, 'emiliana': 1, 
        'empanada': 1, 'en_cas': 1, 'escalope': 1, 'ethiopian': 1, 'european': 1, 'falafel': 1, 'fast_food': 1, 
        'fast_food_restaurant': 1, 'fatteh': 1, 'filipino': 1, 'fine_dining': 1, 'fingerfood': 1, 'fish': 1, 'fish_and_chips': 1, 
        'fish_sandwich': 1, 'flammkuchen': 1, 'flatbread': 1, 'focacce': 1, 'focaccia': 1, 'franconian': 1, 'french': 1, 
        'french_fries': 1, 'french_tacos': 1, 'fried_chicken': 1, 'fried_food': 1, 'fried_skewers': 1, 'fries': 1, 
        'frissensült': 1, 'frite': 1, 'gratins': 1, 'grec': 1, 'greek': 1, 'hummus': 1, 'hungarian': 1, 
        'friterie': 1, 'friteries': 1, 'frites': 1, 'friture': 1, 'frozen_yogurt': 1, 'fruchtquark': 1, 'fruit': 1, 
        'fruit_juice': 1, 'frytki+gulasz': 1, 'frytki+sos_serowy+boczek': 1, 'frytki': 1, 'frytki_belgijskie': 1, 
        'fränkisch': 1, 'ful': 1, 'fusion': 1, 'galette': 1, 'gastronomic': 1, 'gaufre': 1, 'gaufres': 1, 'gelati': 1, 
        'georgian': 1, 'german': 1, 'giodabrøds': 1, 'giros': 1, 'gofry': 1, 'gourmet': 1, 'goûter': 1, 'granita': 1, 
        'gril': 1, 'grill': 1, 'grill_': 1, 'grillades': 1, 'grilled': 1, 'grilled_chicken': 1, 'gyoza': 1, 'gyro': 1, 
        'gyros': 1, 'gözleme': 1, 'hake': 1, 'halloumi': 1, 'halászlé': 1, 'hamburger': 1, 'hamání_po_tanečních': 1, 
        'hasábburgonya': 1, 'hausmännisch': 1, 'hawaiian': 1, 'health_food': 1, 'healthy': 1, 'healthy_food': 1, 'heuriger': 1, 
        'homemade_dishes': 1, 'horse': 1, 'hot_chokolate': 1, 'hot_dog': 1, 'hotdog': 1, 'hotpot': 1, 'hranolky': 1, 
        'hähnchen': 1, 'ice_cream': 1, 'ice_vream': 1, 'imbiss': 1, 'imbiß': 1, 'indian': 1, 'indonesian': 1, 'insalate': 1, 
        'international': 1, 'iranian': 1, 'iraqi': 1, 'israeli': 1, 'italan': 1, 'italiaanse_ijsjes': 1, 'italian': 1, 
        'italian_and_turkish_fastfood': 1, 'italian_pizza': 1, 'italian_turkish': 1, 'japanese': 1, 'javanese': 1, 
        'jordanian': 1, 'juice': 1, 'kaaskroket': 1, 'kabab': 1, 'kaffee': 1, 'karkówka': 1, 'kazachstani': 1, 'kazakh': 1, 
        'kebab/schnitzel/nudeln/salate': 1, 'kebab': 1, 'kebab_pizza': 1, 'kebab_turkish': 1, 'kebap': 1, 'kenyérlángos': 1, 
        'kepab': 1, 'kleine_gerichte': 1, 'klobása_na_grilu': 1, 'knysze': 1, 'kochkäs_deener': 1, 'kofta': 1, 'korean': 1, 
        'korean:_breakfast': 1, 'korv': 1, 'kosovar': 1, 'krautschupfnudeln': 1, 'kuchania_bliskowschodnia': 1, 
        'kuchania_wege': 1, 'kumpir': 1, 'kurdish': 1, 'kyrgyz': 1, 'käsekrainer': 1, 'köfte': 1, 'köfte::burger': 1, 
        'kürtőskalács': 1, 'lahmacun': 1, 'langos': 1, 'langoš': 1, 'langoše': 1, 'lasagna': 1, 'latin_american': 1, 
        'lebanese': 1, 'lebanon': 1, 'leberkäse': 1, 'leberkässemmeln': 1, 'levante': 1, 'levantine': 1, 'local': 1, 
        'lunch': 1, 'lunch_bar': 1, 'làngos': 1, 'lángos': 1, 'lángoše': 1, 'macedonian': 1, 'macha': 1, 'maghrebi': 1, 
        'magyaros_ételek': 1, 'malaysian': 1, 'manakish': 1, 'manti': 1, 'marinades': 1, 'maroccan': 1, 'mashed_potatoes': 1, 
        'matcha': 1, 'maultaschen': 1, 'meat': 1, 'mediterranean': 1, 'melegszendvics': 1, 'mellanöstern': 1, 'melon': 1, 
        'metzgerei': 1, 'mexican': 1, 'monde': 1, 'mongolian': 1, 'naans': 1, 'nacho': 1, 'nudle': 1, 'nugget': 1, 
        'meze': 1, 'mezze': 1, 'middle_eastern': 1, 'milk_bar': 1, 'milkshake': 1, 'milkshakes': 1, 'minit': 1, 'momos': 1, 
        'moroccan': 1, 'morrocan': 1, 'muffin': 1, 'multi': 1, 'multi_cuisine': 1, 'mussel': 1, 'mäsitá_strava': 1, 'müsli': 1, 
        'nealko': 1, 'nepalese': 1, 'netherland': 1, 'noodle': 1, 'noodles': 1, 'north_african': 1, 'nudelgerichte': 1, 
        'nuggets': 1, 'obiady_domowe': 1, 'omlet': 1, 'onigiri': 1, 'organic': 1, 'oriental': 1, 'ostrich': 1, 'oysters': 1, 
        'paella': 1, 'panuozzi': 1, 'pates': 1, 'penne': 1, 'pierogi': 1, 'pies': 1, 'piza': 1, 'pizza,_kebab,': 1, 
        'pakistan': 1, 'pakistani': 1, 'palacsinta': 1, 'paleo': 1, 'palestinian': 1, 'pancake': 1, 'pancakes': 1, 'panini': 1, 
        'panzerotti': 1, 'pasta': 1, 'pasticciotto': 1, 'pastry': 1, 'pastry_pies': 1, 'patat': 1, 'patatine_fritte': 1, 
        'persian': 1, 'peruvian': 1, 'pesce': 1, 'petite_restauration': 1, 'pho': 1, 'piadina': 1, 'pide': 1, 'pie': 1, 
        'pilav': 1, 'pinchos': 1, 'pinsa': 1, 'pinsy': 1, 'pirôžky': 1, 'pista': 1, 'pita': 1, 'pitta': 1, 'pivo': 1, 
        'pizza': 1, 'pizza_&_kebab': 1, 'pizza_al_taglio': 1, 'pizza_burger': 1, 'pizza_takeaway': 1, 'pizzeria': 1, 
        'placek_po_węgiersku': 1, 'poke': 1, 'poke_bowl': 1, 'pork': 1, 'porridge': 1, 'prodej_uzenin': 1, 
        'plats_a_emporter': 1, 'pljeskavica': 1, 'pljeskavica_sa_sirom': 1, 'pohani_pileći_file': 1, 'poisson': 1, 
        'poké': 1, 'polish': 1, 'pomfrit': 1, 'pommes': 1, 'pommesbude': 1, 'pop_corn': 1, 'popcorn': 1, 'porchetta': 1, 
        'portuguese': 1, 'potato': 1, 'potatoe': 1, 'potatoes': 1, 'poutine': 1, 'povrće_žar': 1, 'pretzel': 1, 'prezzel': 1, 
        'pub': 1, 'pugliese': 1, 'párance': 1, 'párek_v_rohlíku': 1, 'quarkbällchen': 1, 'quesadillas': 1, 'quiche': 1, 
        'raclette': 1, 'ramen': 1, 'riz': 1, 'roster': 1, 'roti': 1, 'rychlé_občerstvení': 0, 'rétes': 1, 
        'regional': 1, 'regionalne': 1, 'regionalt': 1, 'restauration_rapide': 1, 'reunionese': 1, 'ribs': 1, 'rice': 1, 
        'roasted_chestnut': 0, 'roasted_chestnuts': 0, 'roasted_chicken': 1, 'rollo': 1, 'romanian': 1, 'rostbratwurst': 1, 
        'rotisserie': 1, 'rumanian': 1, 'rumänisch': 1, 'rumänische_küche': 1, 'russian': 1, 'russisch': 1, 
        'salad,burger': 1, 'salad': 1, 'salad_bar': 1, 'salads': 1, 'salat': 1, 'salate': 1, 'samosa': 1, 'sandwich': 1, 'sausage': 1, 
        'sausages': 1, 'savory_pancakes': 1, 'schaschlik': 1, 'schawarma': 1, 'schnitzel': 1, 'schnitzel_u._burger': 1, 'scone': 1, 
        'senegalese': 1, 'serbian': 1, 'shakshouke': 1, 'shashlik': 1, 'shawarma': 1, 'shoarma': 1, 'sicilian': 1, 'siciliana': 1, 
        'singaporean': 1, 'slovak': 1, 'slovenian': 1, 'slow_food': 1, 'slowakisch': 1, 'slush': 1, 'smash_burger': 1, 'smoothie': 1, 
        'smoothies': 1, 'smørrebrød': 1, 'snack': 1, 'snackbar': 1, 'snacks': 1, 'softijs': 1, 'somali': 1, 'soup': 1, 'soup_kitchen': 1, 
        'south_american': 1, 'south_east_asian': 1, 'south_indian': 1, 'spaghetti': 1, 'spanish': 1, 
        'spare_ribs': 0, 'special_kitchen': 0, 'spring_roll': 1, 'spring_rolls': 1, 'sri_lankan': 1, 'srilankese': 1, 'stew': 1, 
        'strandkiosk': 1, 'street_food': 1, 'streetfood': 1, 'strips': 1, 'stroopwafel': 1, 'strudel': 1, 'sudanese': 1, 'superfood': 1, 
        'surinam': 1, 'surinamese': 1, 'sushi': 1, 'swabian': 1, 'swedish': 1, 'sweets': 1, 'swiss': 1, 'syr': 0, 'syrian': 1, 
        'sültek': 1, 'sültkrumpli': 1, 'taccos': 1, 'taco': 1, 'tacos': 1, 'tacos_kebab': 1, 'taiwanese': 1, 'tamil': 1, 'tandoori': 1, 
        'tandori': 1, 'tapas': 1, 'tarte_flambee': 1, 'tatar': 1, 'teigwaren': 1, 'tex_mex': 1, 'thai': 1, 'thai_food': 1, 'thuringian': 1, 
        'thüringer_rostbratwurst': 1, 'tibetan': 1, 'tibetian': 1, 'tiramisu': 1, 'toast': 1, 'tople_hladne_salate': 1, 'tortilje': 1, 
        'tortillas': 1, 'tosti': 1, 'tostie': 1, 'tosty': 1, 'točená_zmrzlina': 1, 'traditional': 1, 'tramezzini': 1, 'tunisian': 1, 
        'tunisie': 1, 'tunisienne': 1, 'turc': 1, 'turecká': 1, 'turkey': 1, 'turkish': 1, 'turkish_pizza': 1, 'turks': 1, 'turque': 1, 
        'tuscan': 1, 'tuzemák': 1, 'ukrainian': 1, 'utopenec': 0, 'uzbek': 1, 'venezuelan': 1, 'venison': 0, 'verschieden': 0, 'vietnam': 1, 
        'vietnamese': 1, 'viking': 1, 'västafrikansk': 1, 'víno': 1, 'wafels': 1, 'waffle': 1, 'waffles': 1, 'watermelon': 1, 'wein': 1, 
        'wild': 0, 'windekäschde_calzöner': 0, 'wine': 1, 'wings': 1, 'wok': 1, 'wrap': 1, 'wraps': 1, 'wurstspezialitäten': 1, 
        'yoghourt': 1, 'yogurt': 1, 'youfka': 1, 'yufka': 1, 'zapiekanka': 1, 'zapiekanki': 1, 'zapikanki': 1, 'ziemniak_na_patyku': 1, 
        'zmrzlina': 1, 'zsíroskenyér': 0, 'çiğköfte': 1, 'ćevapi': 1, 'česká': 1, 'česká_kuchyně': 1, 'čevapi': 1, 'śniadania': 0
    }
}


FEAT_TAG_KEYS_SET: set[str] = set(['fast_food', 'vending_machine', 'lighthouse', 'shop'])
for k, v in AUX_TAGSET_WGHTS['shop'].items():
    if v > 1 or k == 'bicycle':
        FEAT_TAG_KEYS_SET.add(f"shop_{k}")

FEAT_TAG_KEYS: list[str] = sorted(FEAT_TAG_KEYS_SET)


def get_w_by_feat_tagset_id(REV_FEAT_TAGSET_DICT: dict[int, 
                                                       tuple[str, str]]) -> tuple[dict[int, int], 
                                                                                       dict[int, npt.NDArray[np.int64]]]:
    W_BY_FEAT_TAGSET_ID: dict[int, int] = {}
    W_BY_FEAT_TAGSET_ID_3D: dict[int, npt.NDArray[np.int64]] = {}
    wght_arr: npt.NDArray[np.int64] = np.array([0,0,0,0])
    col_map: dict[str, int] = {'lighthouse': 0, 'shop': 1, 'fast_food': 2, 'vending_machine': 3}
    for k, v in REV_FEAT_TAGSET_DICT.items():
        if v[0] in AUX_TAGSET_WGHTS:
            col_idx = col_map[v[0]]
            
            if v[1] in AUX_TAGSET_WGHTS[v[0]]:
                W_BY_FEAT_TAGSET_ID[k] = AUX_TAGSET_WGHTS[v[0]][v[1]]
                W_BY_FEAT_TAGSET_ID_3D[k] = wght_arr.copy()
                W_BY_FEAT_TAGSET_ID_3D[k][col_idx] = AUX_TAGSET_WGHTS[v[0]][v[1]]
                d = 250 if W_BY_FEAT_TAGSET_ID[k] > 1 else 100
                D_BY_FEAT_TAGSET_ID[k] = (d, v[1] if col_idx < 2 else v[0])

    return W_BY_FEAT_TAGSET_ID, W_BY_FEAT_TAGSET_ID_3D



TOURISM_DIM_IDX_MAP: dict[str, int] = {
    'historic_type': DIM3_IDX_HISTORIC, 'building_type': DIM3_IDX_BUILDING, 
    'tourism_type': DIM3_IDX_TOURISM, 'amenity_type': DIM3_IDX_TOURISM, 
    'parking': DIM3_IDX_PARKING, 'bicycle_charging': DIM3_IDX_BICYCLE_CHARGING}

qwghts: dict[int, tuple[int | float, int | float]] = {
    10: (10, 5), 11: (2, 10), 12: (1, 2), 13: (2, 2), 14: (1, 1), 15: (1, 1), 
         16: (0.25, 0.1), 17: (0.5, 2), 18: (1, 2),  
    20: (10, 5), 23: (5, 10), 24: (3, 2), 25: (1, 1), 26: (0.25, 0.1), 28: (1, 2), 29: (1, 2),
    30: (10, 2), 32: (10, 0), 
    40: (2, 2), 
    44: (2, 5), # Parkplätze + Rest Areas 
    50: (1, 3), 51: (1, 1), 52: (0, 5), 56: (0, 3), 
    66: (0, 2), 
    70: (2, 0), 
    #123: (0, 1), #124: (0, 1), 
    90: (2, 2), 91: (0, 1), 92: (0, 1), 95: (0, 1), 96: (0, 1), 97: (0, 1), 
    100: (2, 0), 131: (0, 1), 132: (0, 4), 135: (0, 2)}



# RELEVANT TOURISM ITEM and required DISTANCE in M
SIGNIF_TOURISM_NODES: dict[str, int] = {
    'alpine_hut': 10, 'aquarium': 10, 'aqueduct': 50, 'archaeological_site': 50, 'art': 10, 
    'arts_centre': 10, 'artwork': 10, 'attraction': 10, 'auditorium': 10, 'bakehouse': 10, 
    'baking_oven': 10, 'barefootpath': 10, 'barn': 10, 'bathing_place': 50, 'beach': 10, 
    'beach_resort': 50, 'bench': 10, 'biergarten': 50, 'binoculars': 10, 'bridge': 50, 
    'bicycle_rental': 100, 'bicycle_charging': 100, 'cafe': 10, 'camp_site': 100, 'castle': 100, 
    'castle_wall': 10, 'cathedral': 50, 'chapel': 10, 'church': 50, 'city_gate': 10, 
    'citywalls': 10, 'college': 10, 'colonnade': 10, 'drinking_water': 25, 
    'drinking_fountain': 25, 'fitness_station': 10, 'feeding_place': 10, 
    'fountain': 25, 'garden': 10, 'guest_house': 100, 'guidepost': 10, 'heritage': 10, 
    'heritage_building': 10, 'hospital': 10, 'hostel': 100, 'hotel': 100, 'ice_rink': 10, 
    'information': 10, 'kneipp_water_cure': 10, 'lawn': 10, 'manor': 50, 'maze': 10, 
    'meadow': 10, 'memorial': 10, 'milestone': 10, 'mine': 10, 'miniature_golf': 10, 
    'monastery': 50, 'monument': 25, 'mortuary': 10, 'motel': 100, 'museum': 10, 
    'nature_reserve': 50, 'palais': 25, 'park': 10, 'picnic_site': 10, 'picnic_table': 10, 
    'pitch': 10, 'place_of_worship': 10, 'planetarium': 10, 'playground': 10, 'pub': 10, 
    'public_building': 10, 'recreation_ground': 50, 'restaurant': 10, 'roman_road': 50, 
    'ruins': 10, 'scrub': 10, 'shrine': 10, 'shelter': 10, 'sports_centre': 10, 
    'sports_hall': 10, 'stadium': 50, 'swimming_area': 30, 'swimming_pool': 10, 
    'technical_monument': 10, 'theatre': 10, 'theme_park': 50, 'toilets': 10, 'tomb': 10, 
    'tower': 10, 'townhall': 10, 'university': 10, 'viewpoint': 50, 'village_green': 10, 
    'wall': 10, 'water_park': 50, 'water_pump': 10, 'watering_place': 10, 'wayside_chapel': 10, 
    'wayside_cross': 10, 'wayside_shrine': 10, 'wine_cellar': 50, 'winery': 50, 'zoo': 50, 
    'ferry_terminal': 150, 'station': 150, 'halt': 25, 'farm': 50, 'plot': 10, 'square': 25, 
    'locality': 50, 'isolated_dwelling': 25, 'islet': 50, 'hamlet': 50, 'city_block': 50, 
    'municipality': 150, 'village': 200, 'town': 150, 'neighbourhood': 200, 'suburb': 250, 
    'quarter': 250, 'island': 350, 'city': 350, 'map': 10, 'panorama': 25, 'map topo': 25,                    
    'map toposcope': 25, 'natural_monument': 25, 'bicycle_repair_station': 10, 
    'water_wheel': 10, 'granary': 25, 'arboretum': 25, 'soccer_golf': 10, 
    'windmill': 25, 'watermill': 25, 'viewpoint;information': 50, 
    'bicycle_parking': 5, 'ice_cream': 5, 'bakery': 10}


BRIDGE_TAG_VALS: set[str] = set([
    'yes', 'viaduct', 'movable', 'boardwalk', 'covered', 'cantilever', 
    'trestle', 'small_bridge', 'simple_brunnel', 'simple_suspension', 
    'staumauer', 'footbridge', 'stone_bridge', 'humpback'])
TUNNEL_TAG_VALS: set[str] = set(['yes', 'building_passage', 'covered', 'passage'])

# CHECK_WIKI_TYPES
v2_tourist: list[str] = ['viewpoint', 'attraction', 'artwork', 'alpine_hut', 'memorial', 'monument']
v_building: list[str] = ['cathedral', 'church', 'chapel', 'museum', 'monastery', 'castle']
v3_building: list[str] = ['scout_hut', 'clock', 'bell', 'villa', 'university', 'concert_hall', 
                          'baking_oven', 'arts_centre', 'marketplace']
v5_building: list[str] = ['marketplace', 'cathedral', 'tower', 'bakehouse', 'stadium', 'villa']
v4_historic: list[str] = ['castle', 'ruins', 'memorial', 'museum', 'monastery', 'aqueduct', 'chapel', 
                          'wayside_cross', 'building', 'roman_road', 'wayside_shrine', 'wayside_chapel', 
                          'city_gate', 'monument', 'church']


#NODES_TAGSETS_DICT
def get_bicycle_access_tag_idx(REV_TC_DICT: RevTagsetCombiDict) -> set[int]:
    return set([k for k, v in REV_TC_DICT.items() if \
                (v[19] is None or (v[19] != 'no' and v[19] != 'private' and v[19] != 'discouraged')) and\
                (v[20] is None or v[20] == 'yes' or v[20] == '' or v[20] == 'dismount') or\
                ((v[25] == 'yes' or v[25] in ['agriforest', 'conditional=yes'] or v[25] is None) and \
                (v[26] is None or v[26] in ['yes', '=yes', '', 'foot', 'unknown']) and \
                v[19] != 'no' and v[19] != 'private' and v[19] != 'discouraged') 
               ])

def get_hike_mtb_tag_idx(REV_HIKE_TAGSET_DICT: RevHikeTagsetDict) -> set[int]:
    width_vals2 = get_excluded_width_vals(REV_HIKE_TAGSET_DICT)
    return set([k for k, v in REV_HIKE_TAGSET_DICT.items() if\
                v[11] is None and v[21] != 'bad' and v[23] is None and (v[24] is None or v[24] == 'no') \
                and v[19] is None and v[12] is None and v[22] is None and v[17] in [None, 0, 1, 10] \
                and v[18] in [None, 0, 1, 2] and v[8] in [None, 'hiking', 'strolling'] and v[15] != 'extreme' \
                and str(v[16]).lower() not in ['pumptrack', 'downhill', 'pumptrail', 'dirtjump'] \
                and (v[14] is None or (v[14] not in width_vals and v[14] not in width_vals2))
            ])
    #return set([k for k, v in REV_HIKE_TAGSET_DICT.items() if\
    #            v[5] is None and v[15] != 'bad' and v[17] is None and (v[18] is None or v[18] == 'no') \
    #            and v[13] is None and v[6] is None and v[16] is None and v[11] in [None, 0, 1, 10] \
    #            and v[12] in [None, 0, 1, 2] and v[2] in [None, 'hiking', 'strolling'] and v[9] != 'extreme' \
    #            and str(v[10]).lower() not in ['pumptrack', 'downhill', 'pumptrail', 'dirtjump'] \
    #            and (v[8] is None or (v[8] not in width_vals and v[8] not in width_vals2))
    #        ])

def get_excluded_width_vals(REV_HIKE_TAGSET_DICT: RevHikeTagsetDict) -> set[int]:
    return set([k for k in set([v[14] for v in REV_HIKE_TAGSET_DICT.values()]) if isinstance(k, int) and k >= 100])
    #return set([k for k in set([v[8] for v in REV_HIKE_TAGSET_DICT.values()]) if isinstance(k, int) and k >= 100])

def get_bicycle_access_tag_idx_v0(rev_tc_df: pd.DataFrame, bqstr3: str) -> pd.Index:
    return rev_tc_df.query(bqstr3).index

# DEPRECATED
def get_hike_mtb_tag_idx_v0(rev_hike_tags_df: pd.DataFrame, hqstr: str, width_vals, incl_vals):  # type: ignore
    # Note: width_vals, incl_vals and width_vals2 are @parameters used in hqstr 
    width_vals2: list[int] = [k for k in rev_hike_tags_df.width.value_counts().index if isinstance(k, int) and k >= 100]  # type: ignore
    print("width_vals", len(width_vals), len(width_vals2), len(incl_vals))
    return rev_hike_tags_df.query(hqstr).index

def get_bridge_tunnel_tag_map(REV_TAGSET_DICT: RevTagsetDict) -> dict[TagsetId, tuple[TagVal, TagVal]]:
    return {idx: cast(tuple[TagVal, TagVal], cast(tuple, val)[19:21]) for idx, val in REV_TAGSET_DICT.items()}

def get_feat_by_tc_id(REV_TC_DICT: RevTagsetCombiDict, 
                      BRIDGE_WGHTS: dict[str, tuple[int, int]], 
                      REV_TAGSET_DICT: RevTagsetDict) -> dict[TagsetCombiId, list[int]]:
    FEAT_BY_TC_ID: dict[TagsetCombiId, list[int]] = {}
    BRIDGE_TUNNEL_TAG_MAP = get_bridge_tunnel_tag_map(REV_TAGSET_DICT)
    for k, v in REV_TC_DICT.items():
        brdg, tunnel = BRIDGE_TUNNEL_TAG_MAP[v[0]]
        FEAT_BY_TC_ID[k] = [0, 0, 0, 0, 0, 0, 0, 0]
        if v[15] in ['parking_aisle', 'rest_area'] or v[14] == 44:
            FEAT_BY_TC_ID[k][0] += 1 # bicycle
            FEAT_BY_TC_ID[k][1] += 3 # hiking
        if v[18] == 'roundabout':
            FEAT_BY_TC_ID[k][2] += 5 # bicycle
            FEAT_BY_TC_ID[k][3] += 1 # hiking
        if brdg in BRIDGE_WGHTS:
            FEAT_BY_TC_ID[k][4] += BRIDGE_WGHTS[brdg][0] # bicycle
            FEAT_BY_TC_ID[k][5] += BRIDGE_WGHTS[brdg][1] # hiking
        if tunnel == 'yes':
            FEAT_BY_TC_ID[k][6] += 2 # bicycle
            FEAT_BY_TC_ID[k][7] += 0 # hiking

    print("FEAT_BY_TC_ID", len(FEAT_BY_TC_ID))
    
    return FEAT_BY_TC_ID




def get_w_by_node_tagset_id(REV_NODES_TAGSET_DICT: RevTagsetDict) -> dict[TagsetId, int | tuple[int, int]]:
    W_BY_NODE_TAGSET_ID: dict[TagsetId, int | tuple[int, int]] = {}
    for k, v in REV_NODES_TAGSET_DICT.items():
        if v != -1:
            v = cast(TourismTagset, v)
            if v[0] == 'tourism':
                if v[1] == 'historic_type' and v[4] in HIST_WGHT_TOURISM:
                    W_BY_NODE_TAGSET_ID[k] = HIST_WGHT_TOURISM[v[4]]
                    D_BY_TAGSET_ID[k] = (100, v[4])
                elif v[1] == 'building_type' and v[5] in BUIL_WGHT_TOURISM:
                    W_BY_NODE_TAGSET_ID[k] = BUIL_WGHT_TOURISM[v[5]]
                    D_BY_TAGSET_ID[k] = (100, v[5])
                elif v[1] == 'bicycle_charging' and v[1] in WEIGHT_TOURISM_NODES:
                    W_BY_NODE_TAGSET_ID[k] = WEIGHT_TOURISM_NODES[v[1]]
                    D_BY_TAGSET_ID[k] = (100, v[1])
                else:
                    W_BY_NODE_TAGSET_ID[k] = 0
                    D_BY_TAGSET_ID[k] = (100, 'tourism/amenity')
                    for n in range(2, 6):
                        if (v[n] in WEIGHT_TOURISM_NODES and 
                            WEIGHT_TOURISM_NODES[cast(str, v[n])] > cast(int, W_BY_NODE_TAGSET_ID[k])):

                            W_BY_NODE_TAGSET_ID[k] = WEIGHT_TOURISM_NODES[cast(str, v[n])]
                            D_BY_TAGSET_ID[k] = (100, cast(str, v[n]))

            elif v[0] == 'locality' and v[2] in WEIGHT_LOC_NODES:
                W_BY_NODE_TAGSET_ID[k] = max(1, WEIGHT_LOC_NODES[v[2]])
                D_BY_TAGSET_ID[k] = (100, v[2])
            elif v[0] == 'guidepost_node':
                a: int = 1
                b: int = 1
                if isinstance(v[3], str):
                    if 'cn' in v[3]:
                        a = 5
                    if 'wn' in v[3]:
                        b = 5
                W_BY_NODE_TAGSET_ID[k] = (a, b)
                D_BY_TAGSET_ID[k] = (0, 'guidepost')
            elif v[0] in ['peak', 'mountain_pass']:
                a = 1
                b = 1
                # Unterschiedliche Gewichtung für Rad, Hike, MTB ERGÄNZEN - analog zu Guideposts gleich oberhalb?
                if v[0] == 'mountain_pass':
                    a = WEIGHT_LOC_NODES[v[0]]
                else:
                    b = WEIGHT_LOC_NODES[v[0]]
                W_BY_NODE_TAGSET_ID[k] = (a, b)
                #W_BY_NODE_TAGSET_ID[k] = max(1, WEIGHT_LOC_NODES[v[0]])
                D_BY_TAGSET_ID[k] = (0, v[0])
            else:
                W_BY_NODE_TAGSET_ID[k] = 0
                D_BY_TAGSET_ID[k] = (100, 'diverse')

    return W_BY_NODE_TAGSET_ID


def get_w_by_node_tagset_id_3d(REV_NODES_TAGSET_DICT: RevTagsetDict, 
                               W_BY_NODE_TAGSET_ID: dict[TagsetId, int | tuple[int, int]]):
    W_BY_NODE_TAGSET_ID_3D = {}
    REL_NODE_CATS = set(['station', 'halt', 'ferry_terminal', 'square', 'mountain_pass', 'peak'])
    for k, v in REV_NODES_TAGSET_DICT.items():
        v = cast(TourismTagset, v)
        if v[0] == 'guidepost_node':
            W_BY_NODE_TAGSET_ID_3D[k] = (np.array([1, 0, 1, 0, 0, 0]) * 
                                         cast(tuple[int,int], W_BY_NODE_TAGSET_ID[k])[0])  # cycling guideposts
            W_BY_NODE_TAGSET_ID_3D[k] += (np.array([0, 0, 0, 0, 1, 0]) * 
                                          cast(tuple[int,int], W_BY_NODE_TAGSET_ID[k])[1]) # hiking guideposts
        elif v[0] == 'peak':  # z.B. 800 / 1600 / 2400 / 3200 / 3200+
            W_BY_NODE_TAGSET_ID_3D['peak_low'] = np.array([1, 0, 1, 0, 2, 0]) 
            W_BY_NODE_TAGSET_ID_3D['peak_med'] = np.array([0, 1, 1, 0, 2, 0])
            W_BY_NODE_TAGSET_ID_3D['peak_high'] = np.array([0, 0, 0, 1, 0, 2])
            W_BY_NODE_TAGSET_ID_3D['peak_xl'] = np.array([0, 0, 0, 0, 0, 1])
            W_BY_NODE_TAGSET_ID_3D['peak_xxl'] = np.array([0, 0, 0, 0, 0, 0])
        elif v[0] == 'mountain_pass':  # z.B. 800 / 1600 / 2400 / 3200 / 3200+
            W_BY_NODE_TAGSET_ID_3D['pass_low'] = np.array([5, 0, 5, 0, 1, 0])
            W_BY_NODE_TAGSET_ID_3D['pass_med'] = np.array([0, 3, 5, 0, 1, 0])
            W_BY_NODE_TAGSET_ID_3D['pass_high'] = np.array([0, 0, 0, 5, 0, 1])
            W_BY_NODE_TAGSET_ID_3D['pass_xl'] = np.array([0, 0, 0, 0, 0, 1])
            W_BY_NODE_TAGSET_ID_3D['pass_xxl'] = np.array([0, 0, 0, 0, 0, 0])
        elif v[2] in REL_NODE_CATS:
            W_BY_NODE_TAGSET_ID_3D[k] = np.array([1, 0, 0, 0, 0, 0]) * W_BY_NODE_TAGSET_ID[k]
        else:
            W_BY_NODE_TAGSET_ID_3D[k] = np.array([0, 0, 0, 0, 0, 0]) * W_BY_NODE_TAGSET_ID[k]

    return W_BY_NODE_TAGSET_ID_3D


ZERO_QUALS: list[Quality] = [42, 45, 49, 55, 59, 69, 102, 103, 104, 106, 107, 108, 
                             110, 112, 115, 118, 120, 121, 122, 999]
ZERO_QUALS_BICYCLE: set[Quality] = set(cast(list[Quality], [39, 123, 124, 126, 127, 
                                                            128, 129, 135, 136, 140, 141, 190]) + ZERO_QUALS)
ZERO_QUALS_HIKING: set[Quality] = set(cast(list[Quality], [127, 128, 136, 140, 141, 
                                                           150, 155, 156, 157, 158, 159, 199]) + ZERO_QUALS)
ZERO_QUALS_MTB: set[Quality] = set(cast(list[Quality], [39, 123, 124, 126, 127, 128, 
                                                        135, 136, 140, 141, 199]) + ZERO_QUALS)

def get_qmap_dicts(REV_TC_DICT: RevTagsetCombiDict, REV_HIKE_TAGSET_DICT: RevHikeTagsetDict) -> tuple[dict[Quality, int], ...]:
    tc_qual_set: list[Quality] = sorted(set([v[14] for v in REV_TC_DICT.values()]))
    hike_qual_set0: list[Quality] = sorted(set([v[0] for v in REV_HIKE_TAGSET_DICT.values()]))
    hike_qual_set1: list[Quality] = sorted(set([v[1] for v in REV_HIKE_TAGSET_DICT.values()]))
    qmap: dict[Quality, int] = {v: n for n, v in enumerate(tc_qual_set)} # Bicycle
    htc_q_map0: dict[Quality, int] = {v: n + len(qmap) for n, v in enumerate(hike_qual_set0)} # Hiking
    htc_q_map1: dict[Quality, int] = {v: n + len(qmap) + len(htc_q_map0) for n, v in enumerate(hike_qual_set1)} # MTB
    
    return qmap, htc_q_map0, htc_q_map1

def load_tagset_dict_by_name(fname: str, base_path: str = '/kaggle/input/all-tagset-dicts') -> TagsetDict | RevTagsetDict | RevHikeTagsetDict:
    try:
        if os.path.exists(f"{base_path}/{fname}.gzip"):
            return do_ungzip_pkl(f"{base_path}/{fname}.gzip")
        elif os.path.exists(f"{base_path}/{fname}.pkl"):
            return do_unpickle(f"{base_path}/{fname}.pkl")
        else:
            return do_unpickle(f"{base_path}/{fname}.gzip")
    except Exception as e:
        print("Cannot load TAGSET DICT", os.getcwd(), fname, e)
        raise

# REV_TC_DICT
def load_rev_tc_dict(base_path: str = '/kaggle/input/all-tagset-dicts') -> RevTagsetCombiDict:
    fname: str = "REV_TAGSET_COMBI_DICT"
    return cast(RevTagsetCombiDict, load_tagset_dict_by_name(fname, base_path))

def get_rev_tag_combi_columns() -> list[str]:
    return ['tag_id', 'hike_tag_id', 'quality', 'hgwy', 'oneway', 'oneway_cond', 'junction', 
            'bicycle', 'bicycle_cond', 'oneway_bicycle', 'oneway_bicycle_cond', 'bicycle_fwd', 
            'bicycle_bwd', 'access', 'access_cond']

def get_rev_tag_combi_data(base_path: str = "/kaggle/input/all-tagset-dicts") -> tuple[RevTagsetCombiDict, pd.DataFrame]:
    REV_TC_DICT = load_rev_tc_dict(base_path)
    rev_tc_df = pd.DataFrame({k: cast(RevTagsetCombiVals, v)[:2] + \
                                 cast(RevTagsetCombiVals, v)[14:] for k, v in REV_TC_DICT.items()}).transpose()
    rev_tc_df.columns = get_rev_tag_combi_columns()

    return REV_TC_DICT, rev_tc_df

# REV_TAGSET_DICT
def load_rev_tagset_dict(base_path: str = '/kaggle/input/all-tagset-dicts', fname: str = "TAGSET_DICT") -> RevTagsetDict:
    return cast(RevTagsetDict, {v: k for k, v in load_tagset_dict_by_name(fname, base_path).items()})
    #return {v: k for k, v in do_unpickle(f"{base_path}/{fname}.pkl").items()}

def get_rev_tagset_columns() -> list[str]:
    return ['quality', 'hgwy', 'oneway', 'oneway_cond', 'junction', 'bicycle', 'bicycle_cond', 
            'oneway_bicycle', 'oneway_bicycle_cond', 'bicycle_fwd', 'bicycle_bwd', 'bicycle_road', 
            'motor_vehicle', 'motor_vehicle_cond', 'access', 'access_cond', 'surface', 
            'tracktype', 'smoothness', 'bridge', 'tunnel', 'layer', 'mtb_scale', 'maxspeed', 
            'lanes', 'crossing', 'scenic', 'traffic']

def get_rev_tagset_data(base_path: str = "/kaggle/input/all-tagset-dicts") -> tuple[RevTagsetDict, pd.DataFrame]:
    REV_TAGSET_DICT = load_rev_tagset_dict(base_path)
    # Fix layer
    #for idx in [159762, 162702]:
    #    vals = list(REV_TAGSET_DICT[idx])
    #    vals[21] = int(REV_TAGSET_DICT[idx][21])
    #    REV_TAGSET_DICT[idx] = tuple(vals)

    rev_tags_df = pd.DataFrame(REV_TAGSET_DICT).transpose()
    rev_tags_df.columns = get_rev_tagset_columns()

    return REV_TAGSET_DICT, rev_tags_df

# REV_HIKE_TAGSET_DICT
def load_rev_hike_tagset_dict(base_path: str = '/kaggle/input/all-tagset-dicts') -> RevHikeTagsetDict:
    fname: str = "REV_HIKE_TAGSET_DICT"
    return cast(RevHikeTagsetDict, load_tagset_dict_by_name(fname, base_path))
    #return do_unpickle(f"{base_path}/REV_HIKE_TAGSET_DICT.pkl")

def get_rev_hike_tagset_columns() -> list[str]:
    return ['hike_quality', 'mtb_quality', 'hike_total', 'hike_qual_pen', 'hike_surf_pen', 
            'mtb_total', 'mtb_qual_pen', 'mtb_surf_pen', 'sac_scale', 'hike_surface', 'hike_smoothness', 
            'hike_condition', 'hike_overgrown', 'has_sidewalk', 'width', 'incline', 'mtb_type', 
            'mtb_scale', 'mtb_scale_uphill', 'mtb_scale_imba', 'hiking', 'trail_visibility', 
            'ladder', 'safety_rope', 'ford']

def get_rev_hike_tagset_data(base_path: str = "/kaggle/input/all-tagset-dicts") -> tuple[RevHikeTagsetDict, pd.DataFrame]:
    REV_HIKE_TAGSET_DICT = load_rev_hike_tagset_dict(base_path)
    rev_hike_tags_df = pd.DataFrame(REV_HIKE_TAGSET_DICT).transpose()
    rev_hike_tags_df.columns = get_rev_hike_tagset_columns()

    return REV_HIKE_TAGSET_DICT, rev_hike_tags_df



