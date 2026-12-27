import pytest
import shipped_models


def test_shipped_models_have_the_published_size(tmp_path):
    assert shipped_models.build(tmp_path) == {'Pong_basic2': (402, 0), 'MontezumaRevenge_basic17': (450, 4)}


@pytest.mark.parametrize('rule, expected', [('x.velocity_y = RandomValues([5])', -1),
                                            ('x.velocity_y = SeqValues([0, +2, -3])  # note', 3)])
def test_time_window(rule, expected):
    assert shipped_models.window(rule) == expected


def test_pruning_no_rules_does_nothing():
    import run  # noqa: F401  (sets up the import order the authors rely on)
    from learners.models import MoEObjModel
    model = MoEObjModel('m', None, [], 'ball')
    model.prune_programs()
    assert model.rules == [] and model.params == []


def test_pruning_still_drops_small_weights():
    import run  # noqa: F401
    from learners.models import MoEObjModel
    rule = 'def alter_ball_objects(obj_list: ObjList, action: str) -> ObjList:\n    return obj_list  # {}'
    model = MoEObjModel('m', None, [rule.format(i) for i in range(3)], 'ball')
    model.params = [0.5, 0.01, 2.0]
    model.prune_programs()
    assert model.params == [0.5, 2.0]
