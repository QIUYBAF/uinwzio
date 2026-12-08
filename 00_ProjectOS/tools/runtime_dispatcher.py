"""ProjectOS Runtime Dispatcher 1.0: pure routing, no external actions.
Run with a JSON request from stdin or a file. 'available' means verified ready,
not merely installed. Three.js is also verified per shot. A route is a plan, never an execution or authorization.
"""
import argparse
import json
import sys
from pathlib import Path

ENVIRONMENTS = {"chat", "work-cloud", "work-local", "codex-cloud", "codex-local", "unknown"}
TOOLS = {"agentcut", "ffmpeg", "camera25d", "remotion", "blender", "blender_rig", "ai_video", "adobe", "capcut", "agentcut_asr", "threejs"}
SHOT_ROUTES = {
    "basic": (("ffmpeg",), ()),
    "spatial": (("camera25d", "blender"), ("ffmpeg",)),
    "motion_graphics": (("remotion",), ("agentcut",)),
    "three_d": (("blender", "threejs"), ()),
    "character_motion": (("blender_rig", "ai_video"), ()),
}
AUX_ROUTES = {
    "image_cleanup": (("adobe",), ()),
    "speech_enhancement": (("adobe",), ()),
    "auto_caption": (("agentcut_asr", "capcut"), ()),
    "template_effects": (("capcut",), ()),
}


def choose(routes, ready, approximate=False):
    exact, fallback = routes
    for tool in exact:
        if tool in ready:
            return {"status": "ready", "tool": tool}
    if approximate:
        for tool in fallback:
            if tool in ready:
                return {"status": "preview_only", "tool": tool, "reason": "Not equivalent; keep required effect open."}
    return {"status": "blocked", "tool": None, "requires_one_of": list(exact)}


def route(request):
    env = request.get("environment", "unknown")
    location = request.get("asset_location", "unknown")
    if env not in ENVIRONMENTS or location not in {"local", "cloud", "unknown"}:
        raise ValueError("Invalid environment or asset_location")
    names = request.get("available", [])
    if not isinstance(names, list) or any(x not in TOOLS for x in names):
        raise ValueError("available must list known, verified-ready tools")
    ready = set(names)
    # Camera25D produces MP4 through FFmpeg; local ASR requires AgentCut.
    if "ffmpeg" not in ready:
        ready.discard("camera25d")
    if "agentcut" not in ready:
        ready.discard("agentcut_asr")
    approximate = request.get("allow_approximate_preview", False)
    if not isinstance(approximate, bool):
        raise ValueError("allow_approximate_preview must be boolean")
    shots = []
    ids = set()
    for shot in request.get("shots", []):
        sid, kind = shot["id"], shot["kind"]
        if not isinstance(sid, str) or not sid or sid in ids or kind not in SHOT_ROUTES:
            raise ValueError("Each shot needs a unique nonempty id and known kind")
        ids.add(sid)
        # A generic WebGL check does not prove that a specific production scene renders.
        scene_verified = shot.get("threejs_scene_verified", False)
        if not isinstance(scene_verified, bool) or (scene_verified and kind != "three_d"):
            raise ValueError("threejs_scene_verified is a boolean for three_d shots only")
        shot_ready = ready if scene_verified else ready - {"threejs"}
        shots.append({"id": sid, "kind": kind, **choose(SHOT_ROUTES[kind], shot_ready, approximate)})
    auxiliary = []
    for job in dict.fromkeys(request.get("needs", [])):
        if job not in AUX_ROUTES:
            raise ValueError("Unknown auxiliary job: " + str(job))
        auxiliary.append({"job": job, **choose(AUX_ROUTES[job], ready)})
    assembly_mode = request.get("assembly_mode", "structured")
    if assembly_mode not in {"structured", "simple"}:
        raise ValueError("assembly_mode must be structured or simple")
    # Simple cuts/mix/export can use a reproducible FFmpeg timeline. No forced editor.
    assembly = choose((("ffmpeg", "agentcut"), ()) if assembly_mode == "simple" else (("agentcut",), ()), ready)
    assembly["mode"] = assembly_mode
    export = choose((("ffmpeg",), ()), ready)
    open_items = [x for x in [*shots, *auxiliary, assembly, export] if x["status"] != "ready"]
    preferred = "asset-local runtime" if location == "local" else "existing authorized cloud runtime" if location == "cloud" else "current runtime; establish asset location before transfers"
    return {"version": "1.0", "environment": env, "asset_location": location,
            "preferred_execution": preferred, "assembly": assembly, "shots": shots,
            "auxiliary": auxiliary, "export": export,
            "status": "route_ready" if not open_items else "open",
            "open_count": len(open_items), "policy": "proxy first; no automatic transfer, charges, publishing, or fallback equivalence"}


def self_test():
    def one(kind, ready, approx=False):
        return route({"shots": [{"id": "s", "kind": kind}], "available": ready,
                      "allow_approximate_preview": approx})["shots"][0]
    assert one("basic", ["ffmpeg", "remotion"])["tool"] == "ffmpeg"
    assert one("spatial", ["camera25d", "ffmpeg", "blender"])["tool"] == "camera25d"
    assert one("spatial", ["camera25d", "blender"])["tool"] == "blender"
    assert one("spatial", ["ffmpeg"])["status"] == "blocked"
    assert one("spatial", ["ffmpeg"], True)["status"] == "preview_only"
    assert one("motion_graphics", ["remotion", "ffmpeg"])["tool"] == "remotion"
    assert one("three_d", ["ffmpeg"], True)["status"] == "blocked"
    assert one("character_motion", ["blender", "ai_video"])["tool"] == "ai_video"
    assert one("character_motion", ["blender_rig", "ai_video"])["tool"] == "blender_rig"
    r = route({"available": ["agentcut", "agentcut_asr", "capcut", "ffmpeg"], "needs": ["auto_caption"]})
    assert r["status"] == "route_ready" and r["auxiliary"][0]["tool"] == "agentcut_asr"
    assert route({"available": ["ffmpeg"]})["status"] == "open"
    assert route({"available": ["agentcut", "ffmpeg"], "asset_location": "local"})["preferred_execution"] == "asset-local runtime"
    assert route({"available": ["agentcut", "ffmpeg"], "needs": ["template_effects"]})["status"] == "open"
    assert route({"available": ["ffmpeg"], "assembly_mode": "simple"})["status"] == "route_ready"
    assert route({"available": ["agentcut", "ffmpeg"], "assembly_mode": "simple"})["assembly"]["tool"] == "ffmpeg"
    assert route({"available": ["agentcut", "ffmpeg"]})["assembly"]["tool"] == "agentcut"
    verified = {"id": "lake", "kind": "three_d", "threejs_scene_verified": True}
    unchecked = {"id": "other", "kind": "three_d"}
    r = route({"available": ["ffmpeg", "threejs"], "shots": [verified, unchecked]})
    assert r["shots"][0]["status"] == "ready" and r["shots"][0]["tool"] == "threejs"
    assert r["shots"][1]["status"] == "blocked"
    assert route({"available": ["ffmpeg"], "shots": [verified]})["shots"][0]["status"] == "blocked"
    assert route({"available": ["blender", "threejs"], "shots": [verified]})["shots"][0]["tool"] == "blender"
    assert one("character_motion", ["threejs"])["status"] == "blocked"
    try:
        route({"available": ["threejs"], "shots": [{**verified, "threejs_scene_verified": "true"}]})
    except ValueError:
        pass
    else:
        raise AssertionError("String must not be accepted as verification")
    print("22 routing checks passed")


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("request", nargs="?", help="JSON file, or stdin when omitted")
    p.add_argument("--self-test", action="store_true")
    args = p.parse_args()
    if args.self_test:
        self_test()
        return
    try:
        raw = Path(args.request).read_text(encoding="utf-8") if args.request else sys.stdin.read()
        print(json.dumps(route(json.loads(raw)), ensure_ascii=False, indent=2))
    except (ValueError, KeyError, TypeError, OSError) as e:
        p.error(str(e))


if __name__ == "__main__":
    main()
