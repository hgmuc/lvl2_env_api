import pytest
import pandas as pd
from timeit import default_timer

from lvl2_env_api.env_config import load_rev_hike_tagset_dict, get_rev_hike_tagset_columns, get_rev_hike_tagset_data
from lvl2_env_api.env_config import load_rev_tagset_dict, get_rev_tagset_columns, get_rev_tagset_data
from lvl2_env_api.env_config import get_rev_tag_combi_columns, get_rev_tag_combi_data
from lvl2_env_api.env_config import get_qmap_dicts
#from lvl2_env_api.env_config import get_bridge_tunnel_tag_map, get_feat_by_tc_id, BRIDGE_WGHTS

class TestRevTagsetData0:
    def test_load_rev_tagset_dict1(self):
        ways_base_path = "tests/data"
        REV_TAGSET_DICT = load_rev_tagset_dict(ways_base_path)
        print("TAGSET_DICT 1", len(REV_TAGSET_DICT))

    def test_load_tagset_dict2(self, tagset_dict):
        #ways_base_path = "../data"
        TAGSET_DICT = tagset_dict
        print("TAGSET_DICT 2", len(TAGSET_DICT))

class TestGetQMapDicts:
    @pytest.mark.localdata
    def test_get_qmap_dicts_local(self, rev_tc_combi_dict_prod):
        s = default_timer()
        ways_base_path = "C:/01_AnacondaProjects/osmium/lvl1" # "tests/data"
        #REV_TC_DICT = load_rev_tc_dict(ways_base_path)
        REV_TC_DICT = rev_tc_combi_dict_prod
        REV_HIKE_TAGSET_DICT = load_rev_hike_tagset_dict(ways_base_path)
        qmap, htc_q_map0, htc_q_map1 = get_qmap_dicts(REV_TC_DICT, REV_HIKE_TAGSET_DICT)
        print(f"{default_timer() - s:.2f} sec")
        assert isinstance(qmap, dict), "ERROR: qmap not a dict"
        assert len(qmap) == 67, f"ERROR: qmap length != 67 - {len(qmap)}"
        assert isinstance(htc_q_map0, dict), "ERROR: htc_q_map0 not a dict"
        assert len(htc_q_map0) == 57, f"ERROR: htc_q_map0 length != 57 - {len(htc_q_map0)}"
        assert isinstance(htc_q_map1, dict), "ERROR: htc_q_map1 not a dict"
        assert len(htc_q_map1) == 80, f"ERROR: htc_q_map1 length != 80 - {len(htc_q_map1)}"
        #print("qmap      ", len(qmap), list(qmap))
        #print("htc_q_map0", len(htc_q_map0), list(htc_q_map0))
        #print("htc_q_map1", len(htc_q_map1), list(htc_q_map1))

    def test_get_qmap_dicts(self, rev_tc_combi_dict):
        s = default_timer()
        ways_base_path = "tests/data"
        #REV_TC_DICT = load_rev_tc_dict(ways_base_path)
        REV_TC_DICT = rev_tc_combi_dict
        REV_HIKE_TAGSET_DICT = load_rev_hike_tagset_dict(ways_base_path)
        qmap, htc_q_map0, htc_q_map1 = get_qmap_dicts(REV_TC_DICT, REV_HIKE_TAGSET_DICT)
        print(f"{default_timer() - s:.2f} sec")
        assert isinstance(qmap, dict), "ERROR: qmap not a dict"
        assert len(qmap) == 28, f"ERROR: qmap length != 28 - {len(qmap)}"
        assert isinstance(htc_q_map0, dict), "ERROR: htc_q_map0 not a dict"
        assert len(htc_q_map0) == 36, f"ERROR: htc_q_map0 length != 36 - {len(htc_q_map0)}"
        assert isinstance(htc_q_map1, dict), "ERROR: htc_q_map1 not a dict"
        assert len(htc_q_map1) == 40, f"ERROR: htc_q_map1 length != 40 - {len(htc_q_map1)}"



class TestRevTagCombiData:
    @pytest.mark.localdata
    def test_load_rev_tc_dict_local(self, rev_tc_combi_dict_prod):
        #ways_base_path = "C:/01_AnacondaProjects/osmium/lvl1"
        #REV_TC_DICT = load_rev_tc_dict(ways_base_path)
        REV_TC_DICT = rev_tc_combi_dict_prod
        assert isinstance(REV_TC_DICT, dict), "ERROR load_rev_tc_dict #1"
        assert len(REV_TC_DICT) > 0, "ERROR load_rev_tc_dict #2"

    def test_load_rev_tc_dict(self, rev_tc_combi_dict):
        #ways_base_path = "C:/01_AnacondaProjects/osmium/lvl1"
        #REV_TC_DICT = load_rev_tc_dict(ways_base_path)
        REV_TC_DICT = rev_tc_combi_dict
        assert isinstance(REV_TC_DICT, dict), "ERROR load_rev_tc_dict #1"
        assert len(REV_TC_DICT) > 0, "ERROR load_rev_tc_dict #2"

    def test_get_rev_tag_combi_columns(self):
        columns = get_rev_tag_combi_columns()
        assert len(columns) == 15, f"ERROR get_rev_tag_combi_columns: {len(columns)} vs 15"

    def test_get_rev_tag_combi_data1(self):
        s = default_timer()
        ways_base_path = "tests/data" # "C:/01_AnacondaProjects/osmium/lvl1"
        REV_TC_DICT, rev_tc_df = get_rev_tag_combi_data(ways_base_path)
        print(f"{default_timer() - s:.2f} sec")
        columns = get_rev_tag_combi_columns()
        assert isinstance(REV_TC_DICT, dict), "ERROR get_rev_tag_combi_data #1"
        assert len(REV_TC_DICT) > 0, "ERROR get_rev_tag_combi_data #2"
        assert isinstance(rev_tc_df, pd.DataFrame), f"ERROR get_rev_tag_combi_data #3 - {type(rev_tc_df)} vs 'pd.DataFrame'"
        assert len(rev_tc_df) == len(REV_TC_DICT), "ERROR get_rev_tag_combi_data #4"
        assert len(columns) == 15, f"ERROR get_rev_tag_combi_data: {len(columns)} vs 15"
        assert list(rev_tc_df.columns) == columns, f"ERROR get_rev_tag_combi_data: {list(rev_tc_df.columns)} vs {columns}"

class TestRevTagsetData:
    def test_load_rev_tagset_dict(self, rev_tagset_dict):
        #ways_base_path = "C:/01_AnacondaProjects/osmium/lvl1"
        REV_TAGSET_DICT = rev_tagset_dict #load_rev_tagset_dict(ways_base_path)
        assert isinstance(REV_TAGSET_DICT, dict), "ERROR load_rev_tagset_dict #1"
        assert len(REV_TAGSET_DICT) > 0, "ERROR load_rev_tagset_dict #2"

    def test_get_rev_hike_tagset_columns(self):
        columns = get_rev_tagset_columns()
        assert len(columns) == 28, f"ERROR get_rev_hike_tagset_columns: {len(columns)} vs 28"

    def test_get_rev_tagset_data(self):
        s = default_timer()
        ways_base_path = "tests/data" # "C:/01_AnacondaProjects/osmium/lvl1"
        REV_TAGSET_DICT, rev_tagset_df = get_rev_tagset_data(ways_base_path)
        print(f"{default_timer() - s:.2f} sec")
        columns = get_rev_tagset_columns()
        assert isinstance(REV_TAGSET_DICT, dict), "ERROR get_rev_tagset_data #1"
        assert len(REV_TAGSET_DICT) > 0, "ERROR get_rev_tagset_data #2"
        assert isinstance(rev_tagset_df, pd.DataFrame), f"ERROR get_rev_tagset_data #3 - {type(rev_tagset_df)} vs 'pd.DataFrame'"
        assert len(rev_tagset_df) == len(REV_TAGSET_DICT), "ERROR get_rev_tagset_data #4"
        assert len(columns) == 28, f"ERROR get_rev_tagset_data: {len(columns)} vs 28"
        assert list(rev_tagset_df.columns) == columns, f"ERROR get_rev_tagset_data: {list(rev_tagset_df.columns)} vs {columns}"


class TestRevHikeTagsetData:
    @pytest.mark.localdata
    def test_load_rev_hike_tagset_dict_local(self):
        ways_base_path = "C:/01_AnacondaProjects/osmium/lvl1"
        REV_HIKE_TAGSET_DICT = load_rev_hike_tagset_dict(ways_base_path)
        assert isinstance(REV_HIKE_TAGSET_DICT, dict), "ERROR load_rev_hike_tagset_dict #1"
        assert len(REV_HIKE_TAGSET_DICT) > 0, "ERROR load_rev_hike_tagset_dict #2"

    def test_load_rev_hike_tagset_dict(self):
        ways_base_path = "tests/data" # "C:/01_AnacondaProjects/osmium/lvl1"
        REV_HIKE_TAGSET_DICT = load_rev_hike_tagset_dict(ways_base_path)
        assert isinstance(REV_HIKE_TAGSET_DICT, dict), "ERROR load_rev_hike_tagset_dict #1"
        assert len(REV_HIKE_TAGSET_DICT) > 0, "ERROR load_rev_hike_tagset_dict #2"

    def test_get_rev_hike_tagset_columns(self):
        columns = get_rev_hike_tagset_columns()
        assert len(columns) == 25, f"ERROR get_rev_hike_tagset_columns: {len(columns)} vs 25"

    @pytest.mark.slow
    @pytest.mark.localdata
    def test_get_rev_hike_tagset_data(self):
        s = default_timer()
        ways_base_path = "C:/01_AnacondaProjects/osmium/lvl1"
        REV_HIKE_TAGSET_DICT, rev_hike_tagset_df = get_rev_hike_tagset_data(ways_base_path)
        print(f"{default_timer() - s:.2f} sec")
        columns = get_rev_hike_tagset_columns()
        assert isinstance(REV_HIKE_TAGSET_DICT, dict), "ERROR get_rev_hike_tagset_data #1"
        assert len(REV_HIKE_TAGSET_DICT) > 0, "ERROR get_rev_hike_tagset_data #2"
        assert isinstance(rev_hike_tagset_df, pd.DataFrame), f"ERROR get_rev_hike_tagset_data #3 - {type(rev_hike_tagset_df)} vs 'pd.DataFrame'"
        assert len(rev_hike_tagset_df) == len(REV_HIKE_TAGSET_DICT), "ERROR get_rev_hike_tagset_data #4"
        assert len(columns) == 25, f"ERROR get_rev_hike_tagset_data: {len(columns)} vs 25"
        assert list(rev_hike_tagset_df.columns) == columns, f"ERROR get_rev_hike_tagset_data: {list(rev_hike_tagset_df.columns)} vs {columns}"
