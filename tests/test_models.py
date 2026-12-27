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


def test_functions_are_split_and_plain_ones_left_alone():
    from learners.utils import process_llm_response_to_codes as parse
    one = 'def alter_ball_objects(obj_list, _):\n    # note\n    return obj_list'
    two = one.replace('note', 'other')
    fence = '```python\n{}\n```'
    assert parse(fence.format(one)) == [one]
    assert parse(fence.format(f'# Behavior 1\n{one}\n\n\n# Behavior 2\n{two}')) == [one, two]
    broken, helper = 'def alter_ball_objects(:', 'def helper():\n    pass\n\n' + one
    assert parse(fence.format(broken)) == [broken] and parse(fence.format(helper)) == [helper]


def test_rules_are_added_in_order_whatever_the_reply_order():
    import asyncio
    import run  # noqa: F401
    from learners.obj_model_learner import ObjModelLearner
    arrived, added = [], []

    async def ask(i):
        await asyncio.sleep(0.03 * (3 - i))
        arrived.append(i)
        return lambda: added.append(i)

    ObjModelLearner._run_in_order(None, [ask(i) for i in range(3)])
    assert arrived == [2, 1, 0] and added == [0, 1, 2]
