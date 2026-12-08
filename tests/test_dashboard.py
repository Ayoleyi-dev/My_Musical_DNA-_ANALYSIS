"""The Python dashboard renders all seven pages from data/public/ at a fixed 16:9 size."""
import matplotlib.image as mpimg

from src.analytics import dashboard


def test_dashboard_renders_all_pages(tmp_path):
    paths = dashboard.build(tmp_path, dpi=60)
    assert [p.name for p in paths] == [name + ".png" for name, _ in dashboard.PAGES]
    for p in paths:
        h, w = mpimg.imread(p).shape[:2]
        assert (w, h) == (16 * 60, 9 * 60)
