from __future__ import annotations
import numpy as np
from numba import njit
from shapely.geometry import Polygon, MultiPolygon, LinearRing, LineString, MultiLineString
from shapely.geometry.base import BaseGeometry
from geom_helpers.distance_helper import get_dist, convert_lonlat_to_m
from typing import cast

from basic_helpers.types_base import Coordinate, BBox, CoordVal
'''
try:
    sys.path.append("C:/01_AnacondaProjects/osmium")
    from distance_helper import get_dist, convert_lonlat_to_m
except:
    try:
        sys.path.append("../distance_helper")
        from distance_helper import get_dist_circle_coords, convert_lonlat_to_m
    except Exception as e:
        print("Could not load", e)
'''

# Helper functions for polygons
def analyze_polygon(poly: Polygon) -> tuple[int, int, BBox]:
    min_lon, min_lat, max_lon, max_lat = poly.bounds
    w = int(round(get_dist((min_lat, min_lon), (min_lat, max_lon))))
    h = int(round(get_dist((min_lat, min_lon), (max_lat, min_lon))))

    return w, h, (min_lon, min_lat, max_lon, max_lat) 

@njit(fastmath=True)
def analyze_polygon_fast(min_lon: CoordVal, min_lat: CoordVal, 
                         max_lon: CoordVal, max_lat: CoordVal) -> tuple[int, int]:
    w = int(round(get_dist((min_lat, min_lon), (min_lat, max_lon))))
    h = int(round(get_dist((min_lat, min_lon), (max_lat, min_lon))))

    return w, h 

def get_poly_area(poly: Polygon, w: int, h: int, bbox: BBox) -> int:
    bbox_area = w*h
    min_lon, min_lat, max_lon, max_lat = bbox
    poly_area_in_bbox_ratio: float | np.floating = ((poly.area + 1e-12)  / 
                                                    ((max_lon - min_lon) * 
                                                     (max_lat - min_lat) + 1e-12))
    poly_area_m2 = int(bbox_area * poly_area_in_bbox_ratio)
    return poly_area_m2


def get_poly_length_width(poly: BaseGeometry) -> tuple[float, float]:
    mrr_coords: list = list(cast(Polygon, poly.minimum_rotated_rectangle).exterior.coords)
    edges: list[tuple] = sorted(
        [(get_dist(cast(Coordinate, mrr_coords[i][::-1]), 
                   cast(Coordinate, mrr_coords[i + 1][::-1])), 
                   mrr_coords[i], mrr_coords[i + 1]) for i in range(4)]
        )
    poly_length: float = 0.5 * (edges[-1][0] + edges[-2][0])
    poly_width: float = 0.5 * (edges[0][0] + edges[1][0])
    
    return round(poly_length), round(poly_width)


@njit(fastmath=True)
def get_poly_area_fast(poly_area: float, w: int, h: int, 
                       min_lon: CoordVal, min_lat: CoordVal, max_lon: CoordVal, max_lat: CoordVal) -> int:
    bbox_area = w*h
    poly_area_in_bbox_ratio = ((poly_area + 1e-12) / 
                               ((max_lon - min_lon) * 
                                (max_lat - min_lat) + 1e-12))
    return int(bbox_area * poly_area_in_bbox_ratio)

def transform_geom_to_m(g: BaseGeometry, base_lat: int, base_lon: int) -> Polygon | MultiPolygon | MultiLineString | LineString | LinearRing | None:
    if g.geom_type == 'MultiPolygon':
        #print("MPoly")
        return MultiPolygon([cast(Polygon, transform_geom_to_m(g_child, base_lat, base_lon)) for g_child in cast(MultiPolygon, g).geoms])
    elif g.geom_type == 'Polygon':
        #print("Poly")
        extRing = cast(LinearRing, transform_geom_to_m(cast(Polygon, g).exterior, base_lat, base_lon))
        if len(cast(Polygon, g).interiors) > 0:
            holes = [[convert_lonlat_to_m(c[0], c[1], base_lat, base_lon) for c in g_int.coords] for g_int in cast(Polygon, g).interiors]
            return Polygon(extRing, holes)
        else:
            return Polygon(extRing)
    elif g.geom_type == 'LinearRing':
        #print("LinearRing", g.coords)
        return LinearRing([convert_lonlat_to_m(c[0], c[1], base_lat, base_lon) for c in g.coords])        
    elif g.geom_type == 'LineString':
        #print("LineString")
        return LineString([convert_lonlat_to_m(c[0], c[1], base_lat, base_lon) for c in g.coords]) 
    elif g.geom_type == 'MultiLineString':
        #print("LineString")
        return MultiLineString([cast(LineString, transform_geom_to_m(g_child, base_lat, base_lon)) for g_child in cast(MultiLineString, g).geoms])
    
    return None