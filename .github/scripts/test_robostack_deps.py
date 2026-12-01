# Copyright 2026 ros2_control Development Team
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     http://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

"""Tests for robostack_deps.py."""

import textwrap

from robostack_deps import resolve

MAPPING = {
    "eigen": {"robostack": ["eigen", "eigen-abi-devel"]},
    "udev": {"robostack": {"linux": ["libudev"], "osx": [], "win64": ["libusb"]}},
    "acl": {"robostack": {"linux": ["libacl"], "osx": [], "win64": []}},
    "tl_expected": {"robostack": ["cpp-expected"]},
    "netpbm": {
        "robostack": {"osx-arm64": [], "osx": ["netpbm"], "linux": ["netpbm"], "win64": []}
    },
}


def write_pkg(root, name, deps="", ignore=False):
    pkg_dir = root / name
    pkg_dir.mkdir(parents=True)
    (pkg_dir / "package.xml").write_text(textwrap.dedent(f"""\
            <?xml version="1.0"?>
            <package format="3">
              <name>{name}</name>
              <version>0.0.0</version>
              <description>test</description>
              <maintainer email="a@example.com">a</maintainer>
              <license>Apache-2.0</license>
              {deps}
            </package>
            """))
    if ignore:
        (pkg_dir / "COLCON_IGNORE").touch()


def test_ros_deps_map_to_distro_packages_and_source_packages_are_excluded(tmp_path):
    write_pkg(tmp_path, "my_pkg", "<depend>rclcpp</depend><depend>my_msgs</depend>")
    write_pkg(tmp_path, "my_msgs", "<buildtool_depend>ament_cmake</buildtool_depend>")
    assert resolve([tmp_path], "rolling", MAPPING) == [
        "ros-rolling-ament-cmake",
        "ros-rolling-rclcpp",
    ]


def test_system_keys_use_robostack_mapping_for_win64(tmp_path):
    write_pkg(
        tmp_path,
        "my_pkg",
        "<depend>eigen</depend><depend>udev</depend><depend>acl</depend>"
        "<depend>tl_expected</depend>",
    )
    assert resolve([tmp_path], "rolling", MAPPING) == [
        "cpp-expected",
        "eigen",
        "eigen-abi-devel",
        "libusb",
    ]


def test_conditions_are_evaluated_for_ros2(tmp_path):
    write_pkg(
        tmp_path,
        "my_pkg",
        '<depend condition="$ROS_VERSION == 1">roscpp</depend>'
        '<depend condition="$ROS_VERSION == 2">rclcpp</depend>',
    )
    assert resolve([tmp_path], "rolling", MAPPING) == ["ros-rolling-rclcpp"]


def test_skipped_packages_are_not_built_and_their_deps_are_ignored(tmp_path):
    write_pkg(tmp_path, "my_pkg", "<depend>mujoco_vendor</depend>")
    write_pkg(tmp_path, "mujoco_ros2_control", "<depend>mujoco</depend>")
    write_pkg(tmp_path, "demo", "<depend>gz_sim</depend>")
    write_pkg(tmp_path, "uses_demo", "<depend>demo</depend>")
    write_pkg(tmp_path, "ignored", "<depend>foo</depend>", ignore=True)
    assert resolve(
        [tmp_path],
        "rolling",
        MAPPING,
        skip_packages=["demo"],
        skip_packages_regex="^mujoco.*$",
        skip_keys=["mujoco_vendor"],
    ) == ["ros-rolling-demo"]


def test_platform_specific_entries_fall_back_to_platform_family(tmp_path):
    write_pkg(tmp_path, "my_pkg", "<depend>udev</depend><depend>netpbm</depend>")
    # exact subdir key wins over its family, e.g. osx-arm64 over osx
    assert resolve([tmp_path], "rolling", MAPPING, platform="osx-arm64") == []
    assert resolve([tmp_path], "rolling", MAPPING, platform="osx-64") == ["netpbm"]
    assert resolve([tmp_path], "rolling", MAPPING, platform="linux-aarch64") == [
        "libudev",
        "netpbm",
    ]
