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
  for);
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

if sys.version_info < (3, 9):
    sys.exit("Needs Python 3.9 or newer. Run it with Xcode's Python: xcrun python3 " + sys.argv[0])
from collections import Counter, defaultdict

SKIP_PARTS = {".build", "DerivedData", "checkouts", "Pods", "Carthage", "node_modules"}
SETTINGS = [
    "IPHONEOS_DEPLOYMENT_TARGET", "TVOS_DEPLOYMENT_TARGET", "WATCHOS_DEPLOYMENT_TARGET",
    "MACOSX_DEPLOYMENT_TARGET", "XROS_DEPLOYMENT_TARGET", "SWIFT_VERSION",
    "SWIFT_STRICT_CONCURRENCY", "SWIFT_APPROACHABLE_CONCURRENCY", "SWIFT_DEFAULT_ACTOR_ISOLATION",
    "SWIFT_UPCOMING_FEATURE_EXISTENTIAL_ANY", "SDKROOT", "SUPPORTED_PLATFORMS",
]
SDK_PLATFORM = {"iphoneos": "iOS", "iphonesimulator": "iOS", "macosx": "macOS", "appletvos": "tvOS",
                "appletvsimulator": "tvOS", "watchos": "watchOS", "watchsimulator": "watchOS",
                "xros": "visionOS", "xrsimulator": "visionOS"}
AVAIL_RE = re.compile(r"(#available|#unavailable|@available)\s*\(([^)]*)\)")
PLATFORM_VER_RE = re.compile(r"\b(iOS|tvOS|watchOS|macOS|visionOS|macCatalyst)\s+(\d+(?:\.\d+)?)")


def git_files(repo):
    out = subprocess.run(["git", "-C", repo, "ls-files"], capture_output=True, text=True, check=True).stdout
    return [f for f in out.splitlines() if not (set(f.split("/")) & SKIP_PARTS)]


def read(repo, f):
    try:
        return open(os.path.join(repo, f), encoding="utf-8", errors="replace").read()
    except OSError:
        return ""


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--repo", required=True)
    ap.add_argument("--json", action="store_true")
    args = ap.parse_args()
    repo = os.path.abspath(args.repo)
    files = git_files(repo)
    result = {}

    xcode = defaultdict(lambda: defaultdict(list))
    for pbx in [f for f in files if f.endswith("project.pbxproj")]:
        for i, line in enumerate(read(repo, pbx).splitlines(), 1):
            m = re.match(r"\s*(\w+) = \"?([^\";]+)\"?;", line)
            if m and m.group(1) in SETTINGS:
                xcode[m.group(1)][m.group(2)].append(f"{pbx}:{i}")
    per_target = {}
    for pbx in [f for f in files if f.endswith("project.pbxproj")]:
        text = read(repo, pbx)
        configs = {}
        for m in re.finditer(r"(\w{24}) /\* ([^*]+?) \*/ = \{\s*isa = XCBuildConfiguration;.*?buildSettings = \{(.*?)\n\t\t\t\};", text, re.S):
            vals = dict(re.findall(r"\n\s*(\w+) = \"?([^\";\n]+)\"?;", m.group(3)))
            configs[m.group(1)] = (m.group(2), {k: v for k, v in vals.items() if k in SETTINGS})
        lists = {m.group(1): re.findall(r"(\w{24})", m.group(2)) for m in re.finditer(r"(\w{24}) /\*[^*]*\*/ = \{\s*isa = XCConfigurationList;\s*buildConfigurations = \((.*?)\);", text, re.S)}
        project_defaults = {}
        pm = re.search(r"isa = PBXProject;.*?buildConfigurationList = (\w{24})", text, re.S)
        if pm:
            for cid in lists.get(pm.group(1), []):
                if cid in configs:
                    project_defaults[configs[cid][0]] = configs[cid][1]
        for m in re.finditer(r"\w{24} /\* ([^*]+?) \*/ = \{\s*isa = PBXNativeTarget;\s*buildConfigurationList = (\w{24})", text, re.S):
            merged = defaultdict(set)
            for cid in lists.get(m.group(2), []):
                if cid in configs:
                    effective = dict(project_defaults.get(configs[cid][0], {}))
                    effective.update(configs[cid][1])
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
    # Lowest deployment target per platform, from Xcode targets and package manifests.
    setting_platform = {"IPHONEOS_DEPLOYMENT_TARGET": "iOS", "TVOS_DEPLOYMENT_TARGET": "tvOS",
                        "WATCHOS_DEPLOYMENT_TARGET": "watchOS", "MACOSX_DEPLOYMENT_TARGET": "macOS",
                        "XROS_DEPLOYMENT_TARGET": "visionOS"}

    def as_version(text):
        nums = re.findall(r"\d+", text.replace("_", "."))
        return (tuple(int(n) for n in nums[:2]) + (0,))[:2] if nums else None

    # Platforms the Xcode targets build for; the app's floor wins over a package's, which only
    # applies when no Xcode target sets that platform (or the repository has no Xcode project).
    def target_platforms(vals):
        return {SDK_PLATFORM[s] for value in vals.get("SUPPORTED_PLATFORMS", []) + vals.get("SDKROOT", [])
                for s in value.split() if s in SDK_PLATFORM}

    built = set()
    for vals in result.get("xcode_targets", {}).values():
        built |= target_platforms(vals)
    app_minimums, package_minimums = {}, {}
    for vals in result.get("xcode_targets", {}).values():
        # A target's deployment target only counts for the platforms it builds: a macOS target
        # often carries an inert IPHONEOS_DEPLOYMENT_TARGET that is not the app's iOS floor.
        own = target_platforms(vals) or built
        for key, values in vals.items():
            if key in setting_platform:
                for v in values:
                    ver = as_version(v)
                    plat = setting_platform[key]
                    if ver and (not own or plat in own):
                        app_minimums[plat] = min(app_minimums.get(plat, ver), ver)
    for m in manifests:
        for spec in m["platforms"]:
            plat, _, rest = spec.partition("(")
            ver = as_version(rest)
            if ver:
                package_minimums[plat] = min(package_minimums.get(plat, ver), ver)
    if not built:
        built = set(app_minimums) | set(package_minimums)
    minimums = {p: app_minimums.get(p, package_minimums.get(p)) for p in built if p in app_minimums or p in package_minimums}
    dead, live = Counter(), Counter()
    for key, count in versions.items():
        plat, ver = key.split(" ")
        lowest = minimums.get(plat)
        if lowest is None:
            dead[f"{key} (platform not built)"] += count
        elif as_version(ver) <= lowest:
            dead[f"{key} (at or below {plat} {'.'.join(map(str, lowest))})"] += count
        else:
            live[key] += count

    def clause_dead(plat, ver):
        return minimums.get(plat) is None or as_version(ver) <= minimums[plat]

    dead_check_count = sum(1 for clauses in check_clauses if any(clause_dead(p, v) for p, v in clauses))
    result["availability"] = {
        "total": sum(per_file.values()),
        "by_platform_version": dict(versions.most_common()),
        "platforms_built": sorted(built),
        "minimum_deployment_targets": {k: ".".join(map(str, v)) for k, v in minimums.items()},
        "platform_clauses": sum(versions.values()),
        "dead_checks": dict(dead.most_common()),
        "dead_platform_versions": sum(dead.values()),
        "checks_with_a_dead_platform_version": dead_check_count,
        "needed_checks": dict(live.most_common()),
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
    n = a["checks_with_a_dead_platform_version"]
    print(f"  dead: {a['dead_platform_versions']} platform versions in {n} check{'' if n == 1 else 's'}")
    print("  dead (always true, or platform not built):", ", ".join(f"{k} x{v}" for k, v in a["dead_checks"].items()) or "none")
    print("  still needed:", ", ".join(f"{k} x{v}" for k, v in a["needed_checks"].items()) or "none")
    print("  top files:", ", ".join(f"{f} ({n})" for f, n in a["top_files"]) or "none")


if __name__ == "__main__":
    main()
