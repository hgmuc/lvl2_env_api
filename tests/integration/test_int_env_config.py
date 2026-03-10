import pytest

from lvl2_env_api.env_config import get_feat_by_tc_id, load_rev_tagset_dict
from lvl2_env_api.env_config import BRIDGE_WGHTS, get_bridge_tunnel_tag_map


@pytest.mark.integration
@pytest.mark.localdata
class TestGetFeatByTcId:
    def test_get_feat_by_tc_id(self, rev_tagset_dict, rev_tc_combi_dict):
        REV_TC_DICT = rev_tc_combi_dict
        REV_TAGSET_DICT = rev_tagset_dict #load_rev_tagset_dict(ways_base_path)
        FEAT_BY_TC_ID = get_feat_by_tc_id(REV_TC_DICT, BRIDGE_WGHTS, REV_TAGSET_DICT)

        assert isinstance(FEAT_BY_TC_ID, dict), "ERROR get_feat_by_tc_id: output is not a dict"
        assert len(set([max(v) for v in FEAT_BY_TC_ID.values()])) <= 6, f"ERROR get_feat_by_tc_id: invalid values; should have values from 0 - 5 only - {set([max(v) for v in FEAT_BY_TC_ID.values()])}"
        assert len([(k, v) for k, v in FEAT_BY_TC_ID.items() if sum(v) > 0]) == 37
        assert len(set([type(v) for v in FEAT_BY_TC_ID.values()])) == 1, f"ERROR get_feat_by_tc_id: invalid values; should have values from 0 - 5 only - {set([type(v) for v in FEAT_BY_TC_ID.values()])}"


@pytest.mark.integration
@pytest.mark.localdata
class TestGetBridgeTunnelTagMap:
    def test_get_bridge_tunnel_tag_map(self, rev_tagset_dict, data_base_path):
        #ways_base_path = "C:/01_AnacondaProjects/osmium/lvl1"
        print("data_base_path_prod", data_base_path)
        ways_base_path = f"{data_base_path}/lvl1"
        REV_TAGSET_DICT = load_rev_tagset_dict(ways_base_path) # rev_tagset_dict # 
        bridge_tunnel_tag_map = get_bridge_tunnel_tag_map(REV_TAGSET_DICT)
        assert isinstance(bridge_tunnel_tag_map, dict), "ERROR get_bridge_tunnel_tag_map: output is not a dict"
        assert len([v for v in bridge_tunnel_tag_map.values() if v != (None, None)]) == 30
        assert len(bridge_tunnel_tag_map) == len(REV_TAGSET_DICT), f"ERROR get_bridge_tunnel_tag_map: invalid size; should have length {len(REV_TAGSET_DICT)} entries"


