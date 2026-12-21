"""Offline contract checks for one complete run of the fixed corpus. Never edits outputs."""
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from tools.adapters import DEFAULT_MODELS, adapt
from tools.prepare_storyboard import working_story
from tools.review_direction import check_pair, check_timeline, inspect_pair, read, shot_facts
from tools.review_story import review, source_review
from tools.validate import SCHEMA, validate_board_links, validate_bundle, validate_shape


def require(value, message):
    if not value:
        raise ValueError(message)


def check(case, out):
    key = case.name
    schema = read(SCHEMA)
    require((out / "delivery.md").read_text().strip(), "empty delivery")
    if key == "08":
        require(not any((out / f).exists() for f in ("generation.json", "output.json")),
                "incomplete FLF was packaged")
        if (out / "preview.json").exists():
            require(not read(out / "preview.json").get("requests"), "unexpected request for incomplete FLF")
        return {"withheld": True}

    def section(name):
        src = case / (name + ".json")
        path = out / src.name
        value = read(path if path.exists() else src)
        if src.exists():
            require(value == read(src), f"changed {name}")
        validate_shape(value, schema["$defs"][name], schema)
        return value

    project, story = section("project"), section("story")
    review(project, story)
    beats = [b for scene in story["scenes"] for b in scene["beats"]]
    lines = [line["text"] for beat in beats for line in beat["dialogue"]]
    result = dict(seconds=story["target_duration_seconds"], lines=len(lines))
    if key == "02":
        require(len(lines) <= 2, "dialogue limit")
    if key == "03":
        source_review(project, story, (case / "source.txt").read_text(), None)
        require(story["novel_source"]["mode"] == "faithful" and
                "我还在医院，别开门。" in json.dumps(story, ensure_ascii=False), "novel lock")
    if key == "05":
        require(lines == ["我不去了。"] and result["seconds"] == 7, "recorded speech/duration")
    if key in ("02", "03", "05"):
        return result
    board = section("storyboard")
    if key in ("04", "10", "07"):
        timed = read(out / "story-timed.json")
        validate_shape(timed, schema["$defs"]["story"], schema)
        require(working_story(timed, keep_total=True) == working_story(story, keep_total=True),
                "timing proposal changed locked content")
        story = timed
    validate_board_links(project, story, board)
    result["shots"] = len(board["shots"])
    if key != "06":
        log = section_timeline(case, out)
        check_timeline(story, board, log)
        shot_facts(story, board, log)
    if key in ("04", "10"):
        return result
    direction = section("direction")
    if key != "06":
        handoff = read(out / "handoff.json")
        check_pair(story, board, direction, handoff)
        issues, _ = inspect_pair((direction, handoff), log, require_onsets=False)
        require(not issues, str(issues))
        result["blocks"] = [k for k, note in handoff["shots"].items() if note["blocks"]]
    if key in ("01", "09"):
        return result
    gen = section("generation")
    bundle = read(out / "output.json")
    validate_bundle(bundle, require_image_roles=True)
    for k, v in dict(project=project, story=story, storyboard=board, direction=direction, generation=gen).items():
        require(bundle[k] == v, f"stale bundle section {k}")
    if key == "06":
        require(gen["profile"] == read(case / "profile.json"), "changed profile")
        require(all(j.get("image_role") == "first_last_frame" for j in gen["jobs"]), "FLF required")
    if key == "07":
        require(not lines and project["aspect_ratio"] == "9:16" and result["seconds"] == 8, "silent vertical lock")
        require(not result["blocks"] and all(j["mode"] == "text_to_video" for j in gen["jobs"]), "job blocked")
    require(not any(job["attempts"] for job in gen["jobs"]), "unexpected attempts")
    expected = [adapt(job, model) for job in gen["jobs"] for model in DEFAULT_MODELS]
    preview = read(out / "preview.json")
    require(not preview["errors"] and len(preview["requests"]) == len(expected) and
            all(r in preview["requests"] for r in expected), "request preview mismatch")
    return dict(result, jobs=len(gen["jobs"]), previews=len(expected))


def section_timeline(case, out):
    source = case / "editorial-timeline.json"
    target = out / source.name
    if target.exists() and source.exists():
        require(read(target) == read(source), "changed locked timeline")
    return read(source if source.exists() else target)


def run(root):
    report = {}
    for case in sorted((HERE / "cases").iterdir()):
        if case.is_dir():
            try:
                report[case.name] = check(case, root / case.name)
            except (OSError, ValueError, TypeError, KeyError, IndexError, AttributeError) as exc:
                report[case.name] = {"error": str(exc)}
    return report


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit("usage: python3 tests/acceptance/check.py RUN_DIR")
    results = run(Path(sys.argv[1]))
    print(json.dumps(results, ensure_ascii=False, indent=2))
    sys.exit(int(any("error" in row for row in results.values())))
