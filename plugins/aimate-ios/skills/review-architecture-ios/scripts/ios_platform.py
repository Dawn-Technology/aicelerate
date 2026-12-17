#!/usr/bin/env python3
"""iOS platform and dependency health for a repository (read-only, offline).

Reports, from tracked files only:

- deployment targets per platform in Xcode projects and Package.swift files;
- Swift language version, strict concurrency, and swift-tools-version settings;
- package requirements pinned to a branch, a revision, or an exact version;
- every tracked Package.resolved, and pins that differ between them;
- availability code: #available, #unavailable, and @available counts per
  platform version, the files with the most checks, and which checks are dead
  (at or below the lowest deployment target, or for a platform no target builds
  for); a platform that is built but whose deployment target is not in the
  project file or a tracked .xcconfig gets "floor unknown" instead;
- which Package.resolved drives the app build (the one in the app workspace);
- the local Xcode version, for comparison with what the project requires.

It never fetches anything and never states support or end-of-life dates.

Runs on Python 3.9, the version Xcode ships; run it with `xcrun python3`.

Usage: xcrun python3 ios_platform.py --repo <path> [--json]
"""

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

if sys.version_info < (3, 9):
    sys.exit("Needs Python 3.9 or newer. Run it with Xcode's Python: xcrun python3 " + sys.argv[0])
from collections import Counter, defaultdict

SKIP_PARTS = {".build", "DerivedData", "checkouts", "Pods", "Carthage", "node_modules"}
SETTINGS = [
    "IPHONEOS_DEPLOYMENT_TARGET", "TVOS_DEPLOYMENT_TARGET", "WATCHOS_DEPLOYMENT_TARGET",
    "MACOSX_DEPLOYMENT_TARGET", "XROS_DEPLOYMENT_TARGET", "SWIFT_VERSION",
    "SWIFT_STRICT_CONCURRENCY", "SWIFT_APPROACHABLE_CONCURRENCY", "SWIFT_DEFAULT_ACTOR_ISOLATION",
    "SWIFT_UPCOMING_FEATURE_EXISTENTIAL_ANY", "SDKROOT", "SUPPORTED_PLATFORMS", "SUPPORTS_MACCATALYST",
]
# Mac Catalyst's own floor, when a target overrides the iOS one for the Mac SDK.
CATALYST_FLOOR = "IPHONEOS_DEPLOYMENT_TARGET[sdk=macosx*]"
CATALYST_MINIMUM = (13, 1, 0)
# A build setting line in a project file: KEY = value; or "KEY[condition]" = "value";
SETTING_RE = re.compile(r'^\s*"?(\w+)(\[[^\]\n]*\])?"?\s*=\s*"?([^";\n]+?)"?\s*;', re.M)
XCCONFIG_RE = re.compile(r"^\s*(\w+)\s*=\s*(.*?)\s*(?://.*)?$")
SDK_PLATFORM = {"iphoneos": "iOS", "iphonesimulator": "iOS", "macosx": "macOS", "appletvos": "tvOS",
                "appletvsimulator": "tvOS", "watchos": "watchOS", "watchsimulator": "watchOS",
                "xros": "visionOS", "xrsimulator": "visionOS"}
AVAIL_RE = re.compile(r"(#available|#unavailable|@available)\s*\(([^)]*)\)")
PLATFORM_VER_RE = re.compile(r"\b(iOS|tvOS|watchOS|macOS|visionOS|macCatalyst)\s+(\d+(?:\.\d+){0,2})")
FLOOR_UNKNOWN = "floor unknown (deployment target not in the project file; check xcconfig)"


def git_files(repo):
    out = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if not (set(f.split("/")) & SKIP_PARTS)]


def read(repo, f):
    try:
        return Path(repo, f).read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def setting_key(name, condition):
    """The SETTINGS key a project-file line sets, or None. Of the conditional keys only the
    Mac Catalyst override of the iOS floor counts; its exact spelling varies, so match loosely."""
    if not condition:
        return name if name in SETTINGS else None
    if name == "IPHONEOS_DEPLOYMENT_TARGET" and "sdk=macosx" in condition.replace(" ", ""):
        return CATALYST_FLOOR
    return None


def xcconfig_settings(repo, path, tracked, seen=()):
    """SETTINGS in a tracked .xcconfig and the files it includes, as {key: (value, line)};
    skips conditional keys and values that reference other settings, such as $(inherited)."""
    vals = {}
    for i, line in enumerate(read(repo, path).splitlines(), 1):
        inc = re.match(r'\s*#include\??\s+"([^"]+)"', line)
        if inc:
            target = os.path.normpath(os.path.join(os.path.dirname(path), inc.group(1)))
            if target in tracked and target not in seen:
                vals.update(xcconfig_settings(repo, target, tracked, seen + (path,)))
            continue
        m = XCCONFIG_RE.match(line)
        if m and m.group(1) in SETTINGS and m.group(2) and "$(" not in m.group(2):
            vals[m.group(1)] = (m.group(2).strip('"'), f"{path}:{i}")
    return vals


def as_version(text):
    """(major, minor, patch) from "17", "17.0.1", or ".v15"; None when there is no number."""
    nums = re.findall(r"\d+", text.replace("_", "."))
    return (tuple(int(n) for n in nums[:3]) + (0, 0))[:3] if nums else None


def version_text(ver):
    return ".".join(map(str, ver[:2] if ver[2] == 0 else ver))


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    files = git_files(repo)
    result = {}

    xcode = defaultdict(lambda: defaultdict(list))
    tracked = set(files)
    xcconfigs = {f: xcconfig_settings(repo, f, tracked) for f in files if f.endswith(".xcconfig")}
    for f, vals in xcconfigs.items():
        for k, (v, loc) in vals.items():
            if loc.startswith(f + ":"):
                xcode[k][v].append(loc)
    for pbx in [f for f in files if f.endswith("project.pbxproj")]:
        for i, line in enumerate(read(repo, pbx).splitlines(), 1):
            m = SETTING_RE.match(line)
            key = m and setting_key(m.group(1), m.group(2))
            if key:
                xcode[key][m.group(3)].append(f"{pbx}:{i}")

    def base_xcconfig(header):
        """Settings of the .xcconfig a configuration is based on, matched by file name."""
        ref = re.search(r"baseConfigurationReference = \w+ /\* ([^*]+?) \*/;", header) or \
            re.search(r"baseConfigurationReferenceRelativePath = \"?([^\";]+)\"?;", header)
        if not ref:
            return {}
        matches = [f for f in xcconfigs if os.path.basename(f) == os.path.basename(ref.group(1))]
        return {k: v for k, (v, _) in xcconfigs[matches[0]].items()} if len(matches) == 1 else {}

    per_target = {}
    for pbx in [f for f in files if f.endswith("project.pbxproj")]:
        text = read(repo, pbx)
        configs = {}
        for m in re.finditer(r"(\w{24}) /\* ([^*]+?) \*/ = \{\s*isa = XCBuildConfiguration;(.*?)buildSettings = \{(.*?)\n\t\t\t\};", text, re.S):
            vals = {}
            for sm in SETTING_RE.finditer(m.group(4)):
                key = setting_key(sm.group(1), sm.group(2))
                if key:
                    vals[key] = sm.group(3)
            # Xcode applies a configuration's .xcconfig first and its own settings over it.
            configs[m.group(1)] = (m.group(2), base_xcconfig(m.group(3)), vals)
        lists = {m.group(1): re.findall(r"(\w{24})", m.group(2)) for m in re.finditer(r"(\w{24}) /\*[^*]*\*/ = \{\s*isa = XCConfigurationList;\s*buildConfigurations = \((.*?)\);", text, re.S)}
        project_defaults = {}
        pm = re.search(r"isa = PBXProject;.*?buildConfigurationList = (\w{24})", text, re.S)
        if pm:
            for cid in lists.get(pm.group(1), []):
                if cid in configs:
                    name, base, vals = configs[cid]
                    project_defaults[name] = dict(base, **vals)
        for m in re.finditer(r"\w{24} /\* ([^*]+?) \*/ = \{\s*isa = PBXNativeTarget;\s*buildConfigurationList = (\w{24})", text, re.S):
            merged = defaultdict(set)
            for cid in lists.get(m.group(2), []):
                if cid in configs:
                    name, base, vals = configs[cid]
                    effective = dict(project_defaults.get(name, {}))
                    effective.update(base)
                    effective.update(vals)
                    for k, v in effective.items():
                        merged[k].add(v)
            per_target[f"{pbx}: {m.group(1)}"] = {k: sorted(v) for k, v in merged.items()}
    result["xcode_targets"] = per_target
    result["xcode_settings"] = {k: {v: {"count": len(locs), "first": locs[:2]} for v, locs in vals.items()} for k, vals in xcode.items()}

    manifests = []
    pins = []
    for m in [f for f in files if os.path.basename(f) == "Package.swift"]:
        text = read(repo, m)
        tools = re.search(r"swift-tools-version:\s*([\d.]+)", text)
        langs = re.findall(r"swiftLanguageModes?:\s*\[([^\]]*)\]|swiftLanguageVersions?:\s*\[([^\]]*)\]", text)
        platforms = re.findall(r"\.(iOS|tvOS|watchOS|macOS|visionOS|macCatalyst)\(([^)]*)\)", text)
        settings = sorted(set(re.findall(r"\.(enableUpcomingFeature|enableExperimentalFeature|unsafeFlags|swiftLanguageMode)\(([^)]*)\)", text)))
        manifests.append({
            "manifest": m,
            "tools_version": tools.group(1) if tools else None,
            "language_modes": [a or b for a, b in langs],
            "platforms": [f"{p}({v})" for p, v in platforms],
            "swift_settings": [f"{k}({v})" for k, v in settings],
        })
        for mm in re.finditer(r"\.package\((.*?)\)\s*(?:,|\n|\])", text, re.S):
            body = " ".join(mm.group(1).split())
            url = re.search(r"url:\s*\"([^\"]+)\"", body)
            kind = None
            for k in ("branch", "revision", "exact"):
                if re.search(rf"\b{k}:", body) or re.search(rf"\.{k}\(", body):
                    kind = k
            pre = re.search(r"\"(\d+\.\d+\.\d+-[\w.]+)\"", body)
            if pre and not kind:
                kind = "pre-release " + pre.group(1)
            if kind:
                line = text[: mm.start()].count("\n") + 1
                pins.append({"location": f"{m}:{line}", "kind": kind, "url": url.group(1) if url else body[:120]})
    for pbx in [f for f in files if f.endswith("project.pbxproj")]:
        text = read(repo, pbx)
        for m in re.finditer(r"isa = XCRemoteSwiftPackageReference;\s*repositoryURL = \"?([^\";]+)\"?;\s*requirement = \{(.*?)\};", text, re.S):
            kind = re.search(r"kind = (\w+);", m.group(2))
            if kind and kind.group(1) in ("branch", "revision", "exactVersion"):
                line = text[: m.start()].count("\n") + 1
                pins.append({"location": f"{pbx}:{line}", "kind": kind.group(1), "url": m.group(1)})
    result["manifests"] = manifests
    result["pinned_requirements"] = pins

    resolved = {}
    for r in [f for f in files if os.path.basename(f) == "Package.resolved"]:
        try:
            data = json.loads(read(repo, r))
        except json.JSONDecodeError:
            continue
        entries = data.get("pins") or data.get("object", {}).get("pins", [])
        resolved[r] = {
            (p.get("identity") or p.get("package", "")).lower(): p.get("state", {}).get("version")
            or (("branch " + p["state"]["branch"] + " @ " + p["state"].get("revision", "unknown"))
                if p.get("state", {}).get("branch") else None)
            or ("rev " + p.get("state", {}).get("revision", "")[:9])
            for p in entries
        }
    drift = {}
    if len(resolved) > 1:
        names = set().union(*[set(v) for v in resolved.values()])
        for n in sorted(names):
            vals = {r: pins_.get(n) for r, pins_ in resolved.items()}
            if len({v for v in vals.values() if v}) > 1:
                drift[n] = vals
    result["resolved_files"] = {r: len(v) for r, v in resolved.items()}
    result["resolved_drift"] = drift
    result["resolved_branch_pins"] = {r: {n: v for n, v in pins_.items() if v and v.startswith("branch")} for r, pins_ in resolved.items()}

    versions, per_file = Counter(), Counter()
    check_clauses = []  # the platform versions each check names, to count checks with a dead clause
    for f in [f for f in files if f.endswith(".swift")]:
        for m in AVAIL_RE.finditer(read(repo, f)):
            per_file[f] += 1
            clauses = PLATFORM_VER_RE.findall(m.group(2))
            check_clauses.append(clauses)
            for p, v in clauses:
                versions[f"{p} {v}"] += 1
    # Lowest deployment target per platform. With Xcode targets, only their settings count, and
    # each platform is in one of three states: built with a known floor, built with a floor that
    # is not in the project file (it may come from an untracked or unmatched .xcconfig, so its
    # checks are neither dead nor needed), or not built. Without Xcode targets, the package
    # manifests decide.
    setting_platform = {"IPHONEOS_DEPLOYMENT_TARGET": "iOS", "TVOS_DEPLOYMENT_TARGET": "tvOS",
                        "WATCHOS_DEPLOYMENT_TARGET": "watchOS", "MACOSX_DEPLOYMENT_TARGET": "macOS",
                        "XROS_DEPLOYMENT_TARGET": "visionOS"}

    def lowest(values):
        vers = [v for v in map(as_version, values) if v]
        return min(vers) if vers else None

    def target_platforms(vals):
        plats = {SDK_PLATFORM[s] for value in vals.get("SUPPORTED_PLATFORMS", []) + vals.get("SDKROOT", [])
                 for s in value.split() if s in SDK_PLATFORM}
        if "YES" in vals.get("SUPPORTS_MACCATALYST", []):
            plats.add("macCatalyst")
        return plats

    def target_floor(vals, plat):
        if plat == "macCatalyst":
            # Catalyst uses iOS version numbers: its own override if set, else the iOS floor.
            floor = lowest(vals.get(CATALYST_FLOOR) or vals.get("IPHONEOS_DEPLOYMENT_TARGET", []))
            return max(floor, CATALYST_MINIMUM) if floor else None
        key = next(k for k, p in setting_platform.items() if p == plat)
        return lowest(vals.get(key, []))

    targets = list(result["xcode_targets"].values())
    built = set()
    for vals in targets:
        built |= target_platforms(vals)
    # "Not built" needs SDKROOT or SUPPORTED_PLATFORMS for every target.
    platforms_known = all(target_platforms(vals) - {"macCatalyst"} for vals in targets)
    minimums, unknown = {}, set()
    for vals in targets:
        # A target's deployment target only counts for the platforms it builds: a macOS target
        # often carries an inert IPHONEOS_DEPLOYMENT_TARGET that is not the app's iOS floor.
        own = target_platforms(vals)
        for plat in sorted(own or built or set(setting_platform.values())):
            floor = target_floor(vals, plat)
            if floor:
                minimums[plat] = min(minimums.get(plat, floor), floor)
                built.add(plat)
            elif own:
                unknown.add(plat)
    if not targets:
        for m in manifests:
            declared = {}
            for spec in m["platforms"]:
                plat, _, rest = spec.partition("(")
                ver = as_version(rest)
                if ver:
                    declared[plat] = ver
            if "iOS" in declared and "macCatalyst" not in declared:
                declared["macCatalyst"] = max(declared["iOS"], CATALYST_MINIMUM)
            for plat, ver in declared.items():
                minimums[plat] = min(minimums.get(plat, ver), ver)
        built = set(minimums)
    for plat in unknown:
        minimums.pop(plat, None)

    def floor_state(plat):
        if plat in minimums:
            return "known"
        return "unknown" if plat in built or not platforms_known else "not built"

    def clause_dead(plat, ver):
        state = floor_state(plat)
        return state == "not built" or (state == "known" and as_version(ver) <= minimums[plat])

    dead, live, floor_unknown = Counter(), Counter(), Counter()
    for key, count in versions.items():
        plat, ver = key.split(" ")
        state = floor_state(plat)
        if state == "unknown":
            floor_unknown[key] += count
        elif state == "not built":
            dead[f"{key} (platform not built)"] += count
        elif clause_dead(plat, ver):
            dead[f"{key} (at or below {plat} {version_text(minimums[plat])})"] += count
        else:
            live[key] += count

    dead_check_count = sum(1 for clauses in check_clauses if any(clause_dead(p, v) for p, v in clauses))
    result["availability"] = {
        "total": sum(per_file.values()),
        "by_platform_version": dict(versions.most_common()),
        "platforms_built": sorted(built),
        "minimum_deployment_targets": {k: version_text(v) for k, v in sorted(minimums.items())},
        "platforms_with_unknown_floor": sorted(p for p in built | {k.split(" ")[0] for k in versions} if floor_state(p) == "unknown"),
        "platform_clauses": sum(versions.values()),
        "dead_checks": dict(dead.most_common()),
        "dead_platform_versions": sum(dead.values()),
        "checks_with_a_dead_platform_version": dead_check_count,
        "needed_checks": dict(live.most_common()),
        "floor_unknown_checks": dict(floor_unknown.most_common()),
        "top_files": per_file.most_common(10),
    }
    result["app_resolved_files"] = [r for r in resolved if "xcshareddata/swiftpm/" in r]

    try:
        xv = subprocess.run(["xcodebuild", "-version"], capture_output=True, text=True)
    except OSError:
        xv = None
    result["local_xcode"] = xv.stdout.strip().replace("\n", " ") if xv and xv.returncode == 0 else "not available"

    if args.json:
        json.dump(result, sys.stdout, indent=2)
        return

    print("Local Xcode:", result["local_xcode"])
    print("\nXcode build settings (value: count, first locations):")
    for k, vals in sorted(result["xcode_settings"].items()):
        print(f"  {k}: " + "; ".join(f"{v} x{d['count']} ({d['first'][0]})" for v, d in vals.items()))
    print("\nPer Xcode target (project defaults applied; several values mean configurations differ):")
    for t, vals in result["xcode_targets"].items():
        print(f"  {t}: " + ", ".join(f"{k.replace('_DEPLOYMENT_TARGET', '')}={'/'.join(v)}" for k, v in sorted(vals.items())))
    print("\nPackage manifests:")
    for m in manifests:
        print(f"  {m['manifest']}: tools {m['tools_version']}, platforms {m['platforms']}, language {m['language_modes'] or 'default'}, settings {m['swift_settings'] or 'none'}")
    print("\nRequirements pinned to a branch, revision, or exact version:")
    for p in pins or [{"location": "none", "kind": "", "url": ""}]:
        print(f"  {p['location']} {p['kind']} {p['url']}")
    print("\nPackage.resolved files:", result["resolved_files"] or "none")
    print("  used by the app build (app workspace):", ", ".join(result["app_resolved_files"]) or "none found; check the workspace")
    for r, b in result["resolved_branch_pins"].items():
        if b:
            print(f"  {r} branch pins: {b}")
    print("Pins that differ between Package.resolved files:", "none" if not drift else "")
    for n, vals in drift.items():
        print(f"  {n}: " + "; ".join(f"{r}={v}" for r, v in vals.items()))
    a = result["availability"]
    print(f"\nAvailability checks: {a['total']} total, naming {a['platform_clauses']} platform versions "
          "(one check can name several platforms; the counts below are per platform version)")
    print("  platforms built by the Xcode targets:", ", ".join(a["platforms_built"]) or "none found")
    print("  by platform version:", ", ".join(f"{k} x{v}" for k, v in a["by_platform_version"].items()) or "none")
    print("  lowest deployment targets:", ", ".join(f"{k} {v}" for k, v in a["minimum_deployment_targets"].items()) or "none found")
    if a["platforms_with_unknown_floor"]:
        print("  built, lowest deployment target unknown:", ", ".join(a["platforms_with_unknown_floor"]))
    n = a["checks_with_a_dead_platform_version"]
    print(f"  dead: {a['dead_platform_versions']} platform versions in {n} check{'' if n == 1 else 's'}")
    print("  dead (always true, or platform not built):", ", ".join(f"{k} x{v}" for k, v in a["dead_checks"].items()) or "none")
    print("  still needed:", ", ".join(f"{k} x{v}" for k, v in a["needed_checks"].items()) or "none")
    if a["floor_unknown_checks"]:
        print(f"  {FLOOR_UNKNOWN}:", ", ".join(f"{k} x{v}" for k, v in a["floor_unknown_checks"].items()))
    print("  top files:", ", ".join(f"{f} ({n})" for f, n in a["top_files"]) or "none")


if __name__ == "__main__":
    main()
