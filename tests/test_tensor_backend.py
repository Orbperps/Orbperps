import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "backend"))

from app.services.tensor_backend import proximity_weighted_density, sigmoid, active_device


def test_active_device():
    assert active_device() in ("cpu", "cuda")


def test_sigmoid_range():
    assert 0 < sigmoid(0.0) < 1
    assert abs(sigmoid(0.0) - 0.5) < 1e-9
    assert sigmoid(10) > 0.99
    assert sigmoid(-10) < 0.01


def test_proximity_closer_wall_weighs_more():
    # same density, one near one far → near contributes more
    near = proximity_weighted_density([0.5], [0.02])
    far = proximity_weighted_density([0.5], [0.20])
    assert near > far


def test_proximity_more_density_more_pressure():
    light = proximity_weighted_density([0.2], [0.05])
    heavy = proximity_weighted_density([0.8], [0.05])
    assert heavy > light


def test_proximity_sums_multiple_walls():
    one = proximity_weighted_density([0.3], [0.05])
    two = proximity_weighted_density([0.3, 0.3], [0.05, 0.05])
    assert two > one


def test_proximity_empty():
    assert proximity_weighted_density([], []) == 0.0
