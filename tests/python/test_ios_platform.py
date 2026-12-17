import unittest

from support import PBXPROJ, RepoTestCase, load_script, requires_git, run_json, run_script

SCRIPT = "review-architecture-ios/scripts/ios_platform.py"
ip = load_script(SCRIPT)

PACKAGE_SWIFT = """// swift-tools-version: 5.9
import PackageDescription

let package = Package(
    name: "Networking",
    platforms: [.iOS(.v15), .macOS(.v13)],
    products: [.library(name: "Networking", targets: ["Networking"])],
    dependencies: [
        .package(url: "https://github.com/apple/swift-log.git", branch: "main"),
        .package(url: "https://github.com/onevcat/Kingfisher.git", exact: "7.0.0"),
        .package(url: "https://github.com/kean/Nuke.git", from: "12.0.0"),
        .package(url: "https://github.com/example/Beta.git", from: "2.0.0-beta.1")
    ],
    targets: [
        .target(name: "Networking", swiftSettings: [.enableUpcomingFeature("ExistentialAny")])
    ]
)
"""


def resolved(**pins):
    """Package.resolved (version 2); a value starting with 'branch ' is a branch pin, and a
    (value, revision) pair sets the pin's revision."""
    entries = []
    for identity, value in pins.items():
        value, revision = value if isinstance(value, tuple) else (value, "0123456789abcdef")
        state = {"revision": revision}
        if value.startswith("branch "):
            state["branch"] = value[len("branch "):]
        else:
            state["version"] = value
        entries.append({"identity": identity, "kind": "remoteSourceControl",
                        "location": f"https://example.com/{identity}.git", "state": state})
    return {"pins": entries, "version": 2}


APP_RESOLVED = "App.xcodeproj/project.xcworkspace/xcshareddata/swiftpm/Package.resolved"
PACKAGE_RESOLVED = "Packages/Networking/Package.resolved"
APP_REV, PACKAGE_REV = "aaaaaaaaaaaaaaaa", "bbbbbbbbbbbbbbbb"


@requires_git
class IosPlatformTests(RepoTestCase):
    def setUp(self):
        super().setUp()
        self.write("App.xcodeproj/project.pbxproj", PBXPROJ)
        self.write(APP_RESOLVED, resolved(alamofire="5.9.0", **{"swift-log": ("branch main", APP_REV)}))
        self.write("Packages/Networking/Package.swift", PACKAGE_SWIFT)
        self.write(PACKAGE_RESOLVED, resolved(alamofire="5.8.0", **{"swift-log": ("branch main", PACKAGE_REV)}))
        self.write("App/Feature.swift", "\n".join([
            "if #available(iOS 15, *) {}",
            "if #available(iOS 16.0, *) {}",
            "if #available(iOS 17.4, *) {}",
            "@available(iOS 17.4, macOS 14, *)",
            "struct New {}",
        ]))
        self.write(".build/checkouts/Dep/Old.swift", "if #available(iOS 9, *) {}")
        self.commit()
        self.result = run_json(self, SCRIPT, "--repo", self.repo)

    def test_xcode_target_settings_include_project_defaults(self):
        target = self.result["xcode_targets"]["App.xcodeproj/project.pbxproj: App"]
        self.assertEqual(target["IPHONEOS_DEPLOYMENT_TARGET"], ["16.0", "17.0"])
        self.assertEqual(target["SDKROOT"], ["iphoneos"])
        self.assertEqual(target["SWIFT_STRICT_CONCURRENCY"], ["complete"])
        self.assertEqual(self.result["xcode_settings"]["IPHONEOS_DEPLOYMENT_TARGET"]["16.0"]["count"], 2)

    def test_manifest_summary(self):
        (manifest,) = self.result["manifests"]
        self.assertEqual(manifest["tools_version"], "5.9")
        self.assertEqual(manifest["platforms"], ["iOS(.v15)", "macOS(.v13)"])
        self.assertEqual(manifest["swift_settings"], ['enableUpcomingFeature("ExistentialAny")'])

    def test_pinned_requirements(self):
        pins = {(p["kind"], p["url"]) for p in self.result["pinned_requirements"]}
        self.assertEqual(pins, {
            ("branch", "https://github.com/apple/swift-log.git"),
            ("exact", "https://github.com/onevcat/Kingfisher.git"),
            ("pre-release 2.0.0-beta.1", "https://github.com/example/Beta.git"),
            ("branch", "https://github.com/Alamofire/Alamofire.git"),
        })

    def test_resolved_files_drift_and_branch_pins(self):
        self.assertEqual(self.result["app_resolved_files"], [APP_RESOLVED])
        # The same branch resolved at two revisions is drift too.
        self.assertEqual(self.result["resolved_drift"], {
            "alamofire": {APP_RESOLVED: "5.9.0", PACKAGE_RESOLVED: "5.8.0"},
            "swift-log": {APP_RESOLVED: f"branch main @ {APP_REV}", PACKAGE_RESOLVED: f"branch main @ {PACKAGE_REV}"},
        })
        self.assertEqual(self.result["resolved_branch_pins"][APP_RESOLVED], {"swift-log": f"branch main @ {APP_REV}"})

    def test_availability_uses_lowest_app_target_and_built_platforms(self):
        availability = self.result["availability"]
        self.assertEqual(availability["platforms_built"], ["iOS"])
        self.assertEqual(availability["minimum_deployment_targets"], {"iOS": "16.0"})
        self.assertEqual(availability["total"], 4)  # the .build checkout is skipped
        self.assertEqual(availability["platform_clauses"], 5)
        self.assertEqual(availability["dead_checks"], {
            "iOS 15 (at or below iOS 16.0)": 1,
            "iOS 16.0 (at or below iOS 16.0)": 1,
            "macOS 14 (platform not built)": 1,
        })
        self.assertEqual(availability["needed_checks"], {"iOS 17.4": 2})
        # The @available(iOS 17.4, macOS 14, *) check has one dead clause (macOS), so 3 checks hold
        # 3 dead platform versions: iOS 15, iOS 16.0, and that macOS 14.
        self.assertEqual(availability["dead_platform_versions"], 3)
        self.assertEqual(availability["checks_with_a_dead_platform_version"], 3)

    def test_text_output(self):
        result = run_script(SCRIPT, "--repo", self.repo)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Availability checks: 4 total, naming 5 platform versions", result.stdout)
        self.assertIn("dead: 3 platform versions in 3 checks", result.stdout)
        self.assertIn("alamofire: " + APP_RESOLVED + "=5.9.0", result.stdout)


MAC_TARGET = """\t\tT00000000000000000000002 /* App (macOS) */ = {
\t\t\tisa = PBXNativeTarget;
\t\t\tbuildConfigurationList = L00000000000000000000003 /* Build configuration list for PBXNativeTarget "App (macOS)" */;
\t\t\tname = "App (macOS)";
\t\t};
"""
MAC_LIST = """\t\tL00000000000000000000003 /* Build configuration list for PBXNativeTarget "App (macOS)" */ = {
\t\t\tisa = XCConfigurationList;
\t\t\tbuildConfigurations = (
\t\t\t\tC00000000000000000000005 /* Release */,
\t\t\t);
\t\t};
"""
MAC_CONFIG = """\t\tC00000000000000000000005 /* Release */ = {
\t\t\tisa = XCBuildConfiguration;
\t\t\tbuildSettings = {
\t\t\t\tIPHONEOS_DEPLOYMENT_TARGET = 15.6;
\t\t\t\tMACOSX_DEPLOYMENT_TARGET = 13.0;
\t\t\t\tSDKROOT = macosx;
\t\t\t};
\t\t\tname = Release;
\t\t};
"""


def with_macos_target(pbxproj):
    for marker, block in (("/* End PBXNativeTarget section */", MAC_TARGET),
                          ("/* End XCConfigurationList section */", MAC_LIST),
                          ("/* End XCBuildConfiguration section */", MAC_CONFIG)):
        pbxproj = pbxproj.replace(marker, block + marker, 1)
    return pbxproj


@requires_git
class MultiPlatformTests(RepoTestCase):
    def test_inert_ios_setting_of_a_macos_target_is_not_the_ios_floor(self):
        self.write("App.xcodeproj/project.pbxproj", with_macos_target(PBXPROJ))
        self.write("App/Feature.swift", "if #available(iOS 15.6, *) {}\nif #available(macOS 13, *) {}\n")
        self.commit()
        result = run_json(self, SCRIPT, "--repo", self.repo)
        target = result["xcode_targets"]["App.xcodeproj/project.pbxproj: App (macOS)"]
        self.assertEqual(target["IPHONEOS_DEPLOYMENT_TARGET"], ["15.6"])  # still listed per target
        availability = result["availability"]
        self.assertEqual(availability["platforms_built"], ["iOS", "macOS"])
        self.assertEqual(availability["minimum_deployment_targets"], {"iOS": "16.0", "macOS": "13.0"})
        self.assertEqual(availability["dead_checks"], {
            "iOS 15.6 (at or below iOS 16.0)": 1, "macOS 13 (at or below macOS 13.0)": 1})

    def test_one_check_naming_two_dead_platforms_counts_once_as_a_check(self):
        self.write("App.xcodeproj/project.pbxproj", with_macos_target(PBXPROJ))
        self.write("App/Widget.swift", "@available(iOS 15, macOS 12, *)\nstruct Old {}\n")
        self.commit()
        availability = run_json(self, SCRIPT, "--repo", self.repo)["availability"]
        self.assertEqual(availability["dead_platform_versions"], 2)
        self.assertEqual(availability["checks_with_a_dead_platform_version"], 1)


@requires_git
class PackageOnlyRepoTests(RepoTestCase):
    def test_package_platforms_count_when_there_is_no_xcode_project(self):
        self.write("Package.swift", PACKAGE_SWIFT)
        self.write("Sources/Networking/Client.swift", "if #available(macOS 13, *) {}\nif #available(iOS 16, *) {}")
        self.commit()
        availability = run_json(self, SCRIPT, "--repo", self.repo)["availability"]
        # An iOS package also builds for Mac Catalyst, from its iOS floor.
        self.assertEqual(availability["minimum_deployment_targets"],
                         {"iOS": "15.0", "macCatalyst": "15.0", "macOS": "13.0"})
        self.assertEqual(availability["dead_checks"], {"macOS 13 (at or below macOS 13.0)": 1})
        self.assertEqual(availability["needed_checks"], {"iOS 16": 1})

    def test_declared_mac_catalyst_floor_wins_over_ios(self):
        self.write("Package.swift", PACKAGE_SWIFT.replace(".macOS(.v13)", ".macCatalyst(.v16)"))
        self.write("Sources/Networking/Client.swift", "if #available(macCatalyst 15.4, *) {}")
        self.commit()
        availability = run_json(self, SCRIPT, "--repo", self.repo)["availability"]
        self.assertEqual(availability["minimum_deployment_targets"], {"iOS": "15.0", "macCatalyst": "16.0"})
        self.assertEqual(availability["dead_checks"], {"macCatalyst 15.4 (at or below macCatalyst 16.0)": 1})


class VersionTests(unittest.TestCase):
    def test_patch_versions(self):
        self.assertEqual(ip.as_version("17"), (17, 0, 0))
        self.assertEqual(ip.as_version(".v15"), (15, 0, 0))
        self.assertEqual(ip.as_version("17.0.1"), (17, 0, 1))
        self.assertGreater(ip.as_version("17.0.1"), ip.as_version("17.0"))
        self.assertEqual(ip.PLATFORM_VER_RE.findall("iOS 17.0.1, macOS 14, *"), [("iOS", "17.0.1"), ("macOS", "14")])
        self.assertEqual(ip.version_text((16, 0, 0)), "16.0")
        self.assertEqual(ip.version_text((13, 1, 2)), "13.1.2")

    def test_setting_keys(self):
        self.assertEqual(ip.setting_key("SDKROOT", None), "SDKROOT")
        self.assertIsNone(ip.setting_key("PRODUCT_NAME", None))
        self.assertEqual(ip.setting_key("IPHONEOS_DEPLOYMENT_TARGET", "[sdk=macosx*]"), ip.CATALYST_FLOOR)
        self.assertIsNone(ip.setting_key("IPHONEOS_DEPLOYMENT_TARGET", "[sdk=iphonesimulator*]"))
        match = ip.SETTING_RE.match('\t\t\t\t"IPHONEOS_DEPLOYMENT_TARGET[sdk=macosx*]" = 17.0;')
        self.assertEqual(match.groups(), ("IPHONEOS_DEPLOYMENT_TARGET", "[sdk=macosx*]", "17.0"))


def without_ios_floor(pbxproj):
    for value in ("16.0", "17.0"):
        pbxproj = pbxproj.replace(f"\t\t\t\tIPHONEOS_DEPLOYMENT_TARGET = {value};\n", "")
    return pbxproj


def target_setting(pbxproj, line):
    """Add a build setting line to the App target's Debug configuration."""
    return pbxproj.replace("\t\t\t\tPRODUCT_BUNDLE_IDENTIFIER = com.example.app;\n",
                           f"\t\t\t\tPRODUCT_BUNDLE_IDENTIFIER = com.example.app;\n\t\t\t\t{line}\n", 1)


@requires_git
class FloorTests(RepoTestCase):
    def availability(self, pbxproj, code, **extra):
        self.write("App.xcodeproj/project.pbxproj", pbxproj)
        self.write("App/Feature.swift", code)
        for path, content in extra.items():
            self.write(path, content)
        self.commit()
        return run_json(self, SCRIPT, "--repo", self.repo)["availability"]

    def test_patch_versions_compare_beyond_minor(self):
        availability = self.availability(PBXPROJ, "if #available(iOS 16.0.1, *) {}\nif #available(iOS 15.4.1, *) {}\n")
        self.assertEqual(availability["needed_checks"], {"iOS 16.0.1": 1})
        self.assertEqual(availability["dead_checks"], {"iOS 15.4.1 (at or below iOS 16.0)": 1})

    def test_mac_catalyst_uses_the_ios_floor(self):
        pbxproj = target_setting(PBXPROJ, "SUPPORTS_MACCATALYST = YES;")
        availability = self.availability(pbxproj, "if #available(macCatalyst 15, *) {}\nif #available(macCatalyst 17, *) {}\n")
        self.assertEqual(availability["platforms_built"], ["iOS", "macCatalyst"])
        self.assertEqual(availability["minimum_deployment_targets"], {"iOS": "16.0", "macCatalyst": "16.0"})
        self.assertEqual(availability["dead_checks"], {"macCatalyst 15 (at or below macCatalyst 16.0)": 1})
        self.assertEqual(availability["needed_checks"], {"macCatalyst 17": 1})

    def test_mac_catalyst_override_and_minimum(self):
        pbxproj = target_setting(PBXPROJ, 'SUPPORTS_MACCATALYST = YES;\n\t\t\t\t"IPHONEOS_DEPLOYMENT_TARGET[sdk=macosx*]" = 17.0;')
        availability = self.availability(pbxproj, "if #available(macCatalyst 16.4, *) {}\n")
        self.assertEqual(availability["minimum_deployment_targets"]["macCatalyst"], "17.0")
        self.assertEqual(availability["dead_checks"], {"macCatalyst 16.4 (at or below macCatalyst 17.0)": 1})
        pbxproj = target_setting(PBXPROJ.replace("= 16.0;", "= 13.0;").replace("= 17.0;", "= 13.0;"),
                                 "SUPPORTS_MACCATALYST = YES;")
        self.write("App.xcodeproj/project.pbxproj", pbxproj)
        self.commit()
        availability = run_json(self, SCRIPT, "--repo", self.repo)["availability"]
        self.assertEqual(availability["minimum_deployment_targets"], {"iOS": "13.0", "macCatalyst": "13.1"})

    def test_mac_catalyst_without_the_setting_is_not_built(self):
        availability = self.availability(PBXPROJ, "if #available(macCatalyst 15, *) {}\n")
        self.assertEqual(availability["dead_checks"], {"macCatalyst 15 (platform not built)": 1})

    def test_unknown_floor_is_neither_dead_nor_needed(self):
        availability = self.availability(without_ios_floor(PBXPROJ), "if #available(iOS 15, *) {}\nif #available(iOS 18, *) {}\n")
        self.assertEqual(availability["platforms_built"], ["iOS"])
        self.assertEqual(availability["minimum_deployment_targets"], {})
        self.assertEqual(availability["platforms_with_unknown_floor"], ["iOS"])
        self.assertEqual(availability["floor_unknown_checks"], {"iOS 15": 1, "iOS 18": 1})
        self.assertEqual((availability["dead_checks"], availability["needed_checks"]), ({}, {}))
        self.assertEqual(availability["checks_with_a_dead_platform_version"], 0)
        text = run_script(SCRIPT, "--repo", self.repo).stdout
        self.assertIn(ip.FLOOR_UNKNOWN + ": ", text)

    def test_floor_from_a_tracked_xcconfig(self):
        reference = "\t\t\tisa = XCBuildConfiguration;\n\t\t\tbaseConfigurationReference = X00000000000000000000001 /* Base.xcconfig */;\n"
        pbxproj = without_ios_floor(PBXPROJ).replace("\t\t\tisa = XCBuildConfiguration;\n", reference, 2)
        xcconfig = "#include \"Shared.xcconfig\"\nSWIFT_VERSION = 5.0 // comment\nIPHONEOS_DEPLOYMENT_TARGET[sdk=iphonesimulator*] = 12.0\n"
        availability = self.availability(pbxproj, "if #available(iOS 15, *) {}\n", **{
            "Config/Base.xcconfig": xcconfig,
            "Config/Shared.xcconfig": "IPHONEOS_DEPLOYMENT_TARGET = 15.0\nTVOS_DEPLOYMENT_TARGET = $(inherited)\n"})
        self.assertEqual(availability["minimum_deployment_targets"], {"iOS": "15.0"})
        self.assertEqual(availability["dead_checks"], {"iOS 15 (at or below iOS 15.0)": 1})

    def test_platform_is_not_called_unbuilt_when_a_target_has_no_sdk(self):
        # Only the App target sets SDKROOT; the macOS target names no SDK (it may come from an xcconfig).
        pbxproj = with_macos_target(PBXPROJ).replace("\t\t\t\tSDKROOT = macosx;\n", "")
        pbxproj = target_setting(pbxproj.replace("\t\t\t\tSDKROOT = iphoneos;\n", ""), "SDKROOT = iphoneos;")
        availability = self.availability(pbxproj, "if #available(tvOS 15, *) {}\nif #available(iOS 17, *) {}\n")
        self.assertEqual(availability["floor_unknown_checks"], {"tvOS 15": 1})
        self.assertEqual(availability["needed_checks"], {"iOS 17": 1})


if __name__ == "__main__":
    unittest.main()
