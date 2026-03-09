import unittest
from shapely.geometry import Polygon

from lvl2_env_api.shape_helpers import analyze_polygon, analyze_polygon_fast, get_poly_area, get_poly_area_fast

# python -m unittest test_shape_helpers.py

class TestAnalyzePolygon(unittest.TestCase):
    def test_analyze_polygon(self):
        p1 = Polygon([[4.2, 44.2], [4.21, 44.4], [4.3, 44.4], [4.28, 44.17], [4.2, 44.2]])
        w, h, bbox = analyze_polygon(p1) 
        min_lon, min_lat, max_lon, max_lat = bbox
        self.assertAlmostEqual(w, 7985, delta=1, msg=f"ERROR w #1- {w:.1f}")
        self.assertAlmostEqual(h, 25603, delta=1, msg=f"ERROR h #1- {h:.1f}")
        self.assertAlmostEqual(min_lon, 4.2, delta=1e-3, msg=f"ERROR min_lon #1- {min_lon:.1f}")
        self.assertAlmostEqual(min_lat, 44.17, delta=1e-3, msg=f"ERROR min_lat #1- {min_lat:.1f}")
        self.assertAlmostEqual(max_lon, 4.3, delta=1e-3, msg=f"ERROR max_lon #1- {max_lon:.1f}")
        self.assertAlmostEqual(max_lat, 44.4, delta=1e-3, msg=f"ERROR max_lat #1- {max_lat:.1f}")

        w, h = analyze_polygon_fast(*p1.bounds) 
        self.assertAlmostEqual(w, 7985, delta=1, msg=f"ERROR w #1- {w:.1f}")
        self.assertAlmostEqual(h, 25603, delta=1, msg=f"ERROR h #1- {h:.1f}")

poly5 = Polygon([[0, 0], [1, 0], [1, 1], [0, 1], [0, 0]])
poly6 = Polygon([[0, 0], [1, 0], [1, 1], [0, 0]])
poly6a = Polygon([[0, 0], [10, 0], [10, 10], [0, 0]])
poly7 = Polygon([[0, 0], [2, 0], [2, 2], [0, 2], [0, 0]])
poly8 = Polygon([[0, 0], [2, 0], [2, 2], [0, 0]])
poly9 = Polygon([[0, 0], [2, 0], [2, 2], [1.25, 2], [0, 0]])


class TestAnalyzePolygon2(unittest.TestCase):
    def test_get_poly_area(self):
        self.assertEqual(get_poly_area(poly5, 1, 1, poly5.bounds), 1, "Error - get_poly_area - poly5")
        self.assertEqual(get_poly_area(poly6, 1, 1, poly6.bounds), 0, "Error - get_poly_area - poly6")
        self.assertEqual(get_poly_area(poly6a, 10, 10, poly6a.bounds), 50, "Error - get_poly_area - poly6a")
        self.assertEqual(get_poly_area(poly7, 2, 2, poly7.bounds), 4, "Error - get_poly_area - poly7")
        self.assertEqual(get_poly_area(poly8, 2, 2, poly8.bounds), 2, "Error - get_poly_area - poly8")
        self.assertEqual(get_poly_area(poly9, 2, 2, poly9.bounds), 2, "Error - get_poly_area - poly9")

    def test_get_poly_area_fast(self):
        self.assertEqual(get_poly_area_fast(poly5.area, 1, 1, *poly5.bounds), 1, "Error - get_poly_area_fast - poly5")
        self.assertEqual(get_poly_area_fast(poly6.area, 1, 1, *poly6.bounds), 0, "Error - get_poly_area_fast - poly6")
        self.assertEqual(get_poly_area_fast(poly6a.area, 10, 10, *poly6a.bounds), 50, "Error - get_poly_area_fast - poly6a")
        self.assertEqual(get_poly_area_fast(poly7.area, 2, 2, *poly7.bounds), 4, "Error - get_poly_area_fast - poly7")
        self.assertEqual(get_poly_area_fast(poly8.area, 2, 2, *poly8.bounds), 2, "Error - get_poly_area_fast - poly8")
        self.assertEqual(get_poly_area_fast(poly9.area, 2, 2, *poly9.bounds), 2, "Error - get_poly_area - poly9")

