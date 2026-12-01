import time

import cv2
import numpy as np
import requests

from conftest import FakeDetector, textured
from hercules.config import GrowthCfg, PipelineCfg, StartCheckCfg
from hercules.growth import GrowthMonitor
from hercules.startcheck import ReferenceStore, bed_difference, run_check


def bed(seed=1, h=360, w=640):
    img = cv2.GaussianBlur(textured(seed, h, w), (9, 9), 0)
    img[h // 2:] = (img[h // 2:] * 0.25).astype(np.uint8)      # dark "bed" in the lower half
    return img


def with_object(img, color=(200, 200, 200), frac=0.02):
    out = img.copy()
    h, w = out.shape[:2]
    r = int(np.sqrt(frac * h * w / np.pi))
    cv2.circle(out, (w // 2, int(h * 0.75)), r, color, -1)
    return out


# ---------------------------------------------------------------- start check
def test_object_found_lighting_and_shift_ignored():
    cfg = StartCheckCfg()
    ref = bed()
    objs, _ = bed_difference(ref, with_object(ref), [0, 0, 1, 1], cfg)
    assert len(objs) == 1 and objs[0][1] > 0.5               # in the lower half of the frame
    darker = (ref * 0.8).astype(np.uint8)
    shifted = np.roll(darker, 3, axis=1)
    objs, _ = bed_difference(ref, shifted, [0, 0, 1, 1], cfg)
    assert objs == []


def test_object_needs_to_differ_from_every_reference_and_ignore_zones():
    cfg = StartCheckCfg()
    ref = bed()
    cur = with_object(ref)
    objs, _ = bed_difference([ref, cur], cur, [0, 0, 1, 1], cfg)   # object already in one reference
    assert objs == []
    objs, _ = bed_difference(ref, cur, [0, 0, 1, 1], cfg, ignore_zones=[[0.3, 0.5, 0.7, 1.0]])
    assert objs == []


def test_status_mapping():
    pc = PipelineCfg()
    ref = bed()
    cfg = StartCheckCfg()
    res, _ = run_check([ref] * 3, ref, FakeDetector(), pc, cfg)
    assert res.status == "pass"
    res, _ = run_check([with_object(ref)] * 3, ref, FakeDetector(), pc, cfg)
    assert res.status == "warn" and res.objects                  # objects warn by default
    cfg.objects_action = "block"
    res, _ = run_check([with_object(ref)] * 3, ref, FakeDetector(), pc, cfg)
    assert res.status == "fail"
    cfg = StartCheckCfg(spaghetti_p=0.5)
    red = textured(4, 360, 640, red=True)                          # FakeDetector: big red patch = failure 0.9
    res, _ = run_check([red] * 3, None, FakeDetector(), pc, cfg)
    assert res.status == "fail" and "spaghetti" in res.reasons[0]
    res, _ = run_check([ref] * 3, None, FakeDetector(), pc, cfg)
    assert res.status == "no_reference_pass"


def test_median_removes_a_passing_hand():
    pc, cfg = PipelineCfg(), StartCheckCfg()
    ref = bed()
    frames = [ref.copy() for _ in range(5)]
    cv2.rectangle(frames[2], (200, 200), (400, 350), (180, 160, 150), -1)   # one frame with a hand
    res, _ = run_check(frames, ref, FakeDetector(), pc, cfg)
    assert res.status == "pass"


def test_reference_store(tmp_path):
    st = ReferenceStore(str(tmp_path), keep=3)
    st.add(bed(), [0, 0, 1, 1])
    assert st.load()[0] == []                                      # no learning without an operator reference
    st.save(bed(), [0, 0, 1, 1])
    for i in range(4):
        st.add(bed(i + 2), [0, 0, 1, 1])
        time.sleep(0.002)
    imgs, meta = st.load()
    assert len(imgs) == 3 and meta[0]["source"] == "operator"
    st.save(bed(), [0, 0, 1, 1])
    assert len(st.load()[0]) == 1


# ---------------------------------------------------------------- nozzle clog
def scene(t, height_px, rng):
    img = bed(7)
    h, w = img.shape[:2]
    cv2.rectangle(img, (280, int(h * 0.9) - height_px), (360, int(h * 0.9)), (40, 40, 200), -1)   # the print
    x = int(320 + 200 * np.sin(t / 7.0))                                                       # the moving head
    y = int(h * 0.9) - height_px - 60
    cv2.rectangle(img, (x - 40, y - 50), (x + 40, y + 10), (30, 30, 30), -1)
    noise = rng.normal(0, 2, img.shape)
    return np.clip(img + noise, 0, 255).astype(np.uint8)


def run_growth(clog_at, until, cfg):
    gm = GrowthMonitor(cfg)
    rng = np.random.default_rng(0)
    states = []
    t = 0.0
    while t < until:
        grow_t = min(t, clog_at)
        states.append(gm.update(t, scene(t, int(4 + grow_t / 12), rng), [0, 0, 1, 1]))
        t += 5.0
    return states


def test_growth_normal_vs_clog():
    cfg = GrowthCfg(growth_threshold=0.3)
    normal = run_growth(clog_at=10**9, until=2400, cfg=cfg)
    assert not any(s.stalled for s in normal)
    rel = [s.relative for s in normal if s.relative is not None]
    assert rel and min(rel) > 0.4                 # stays clear of the 0.3 threshold
    clog = run_growth(clog_at=1200, until=2400, cfg=cfg)
    stalled_t = [s.t for s in clog if s.stalled]
    assert stalled_t and 1200 < stalled_t[0] < 1200 + cfg.compare_s + cfg.median_window_s + 60


def test_growth_needs_printer_to_advance():
    cfg = GrowthCfg(growth_threshold=0.3)
    gm = GrowthMonitor(cfg)
    rng = np.random.default_rng(0)
    s = None
    for k in range(400):                                  # frozen print, but the layer number does not move
        t = k * 5.0
        s = gm.update(t, scene(t, 20, rng), [0, 0, 1, 1], layer=50)
    assert s.growth is not None and not s.stalled        # paused / slow layer: no clog alarm


# ---------------------------------------------------------------- end to end
def test_start_check_blocks_print_on_leftover_spaghetti(tmp_path, mock_moonraker):
    import test_integration as ti
    srv, pr = mock_moonraker
    d = tmp_path / "frames"
    d.mkdir()
    rows = ["index,file,t_s"]
    for i in range(60):
        cv2.imwrite(str(d / f"frame_{i:06d}.jpg"), textured(i, red=True))   # spaghetti already on the bed
        rows.append(f"{i},frame_{i:06d}.jpg,{float(i)}")
    (d / "frames.csv").write_text("\n".join(rows) + "\n")
    mon = ti.make(tmp_path, str(d), srv.url, actions__pause_policy="auto", start_check__spaghetti_p="0.5",
                  start_check__window_s="1", camera__replay_speed="1", decision__warmup_s="600")
    from hercules.web import create_app
    app = create_app(mon).test_client()
    mon.start()
    try:
        requests.post(srv.url + "/mock/start?filename=part.gcode")
        assert ti.wait(lambda: mon.start_check_last is not None, timeout=30)
        assert mon.start_check_last["status"] == "fail" and mon.start_check_last["trigger"] == "print start"
        assert ti.wait(lambda: pr.state == "paused", timeout=20)
        inc = [i for i in mon.incidents.list() if i["category"] == "start_check"][0]
        assert inc["action"] == "paused" and inc["severity"] == "critical"
        assert app.get("/start_check/last_check.jpg").status_code == 200
        r = app.post("/api/start_check/reference")
        assert r.status_code == 200 and mon.status()["start_check"]["references"] == 1
    finally:
        mon.stop()
