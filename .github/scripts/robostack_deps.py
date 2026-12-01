#!/usr/bin/env python3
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

"""
List the RoboStack conda packages needed to build ROS packages from source.

Every dependency declared in the package.xml files below the given paths is
resolved to conda package names for the given platform, except dependencies on packages that
are themselves built from source. Hence no rosdep skip-keys are needed for
packages in the source workspaces.

Resolution of a dependency key:
  * key in the RoboStack rosdep mapping (robostack.yaml) -> mapped packages
  * otherwise it is a ROS package -> ``ros-<distro>-<key with _ replaced by ->``

Usage:
  robostack_deps.py --distro rolling --mapping robostack.yaml [--platform osx-arm64] PATH [PATH ...]

Prints a space-separated list of conda package names to stdout.
"""

import argparse
import os
import re

import yaml
from catkin_pkg.packages import find_packages

DEP_TYPES = (
    "buildtool_depends",
    "buildtool_export_depends",
    "build_depends",
    "build_export_depends",
    "exec_depends",
    "test_depends",
)


def conda_packages(key, distro, mapping, platform="win64"):
    """
    Return the conda packages providing the rosdep ``key``.

    :param key: rosdep key or ROS package name
    :param distro: ROS distribution name, e.g. ``rolling``
    :param mapping: parsed robostack.yaml (rosdep key -> {"robostack": ...})
    :param platform: platform key used in robostack.yaml for per-platform entries, e.g.
        ``win64`` or ``osx-arm64``; a missing subdir key falls back to its family, e.g. ``osx``
    :returns: list of conda package names, empty if not needed on ``platform``
    """
    entry = mapping.get(key)
    if entry is None:
        return [f"ros-{distro}-{key.replace('_', '-')}"]
    packages = entry["robostack"]
    if isinstance(packages, dict):
        return packages.get(platform, packages.get(platform.split("-")[0], []))
    return packages


def resolve(
    paths,
    distro,
    mapping,
    skip_packages=(),
    skip_packages_regex="",
    skip_keys=(),
    platform="win64",
):
    """
    Resolve the conda packages needed to build the packages found below ``paths``.

    :param paths: directories to search for package.xml files (COLCON_IGNORE is honored)
    :param distro: ROS distribution name, e.g. ``rolling``
    :param mapping: parsed robostack.yaml
    :param skip_packages: names of source packages which are not built; their dependencies
        are not collected, and packages depending on them get the binary instead
    :param skip_packages_regex: like ``skip_packages``, matched with ``re.match`` as colcon does
    :param skip_keys: dependency keys which must not be installed
    :param platform: platform key of robostack.yaml, see :func:`conda_packages`
    :returns: sorted list of unique conda package names
    """
    packages = {}
    for path in paths:
        packages.update({pkg.name: pkg for pkg in find_packages(str(path)).values()})

    built = {
        name: pkg
        for name, pkg in packages.items()
        if name not in skip_packages
        and not (skip_packages_regex and re.match(skip_packages_regex, name))
    }

    condition_context = {
        **os.environ,
        "ROS_VERSION": "2",
        "ROS_DISTRO": distro,
        "ROS_PYTHON_VERSION": "3",
    }
    keys = set()
    for pkg in built.values():
        pkg.evaluate_conditions(condition_context)
        for dep_type in DEP_TYPES:
            keys.update(dep.name for dep in getattr(pkg, dep_type) if dep.evaluated_condition)
    keys -= built.keys()
    keys -= set(skip_keys)

    return sorted(
        {name for key in keys for name in conda_packages(key, distro, mapping, platform)}
    )


def main():
    """Parse the command line and print the resolved conda packages."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[1])
    parser.add_argument("paths", nargs="+", help="directories containing ROS packages")
    parser.add_argument("--distro", required=True, help="ROS distribution, e.g. rolling")
    parser.add_argument(
        "--mapping",
        action="append",
        required=True,
        help="robostack.yaml rosdep mapping; later files override earlier ones",
    )
    parser.add_argument("--skip-packages", default="", help="space-separated package names")
    parser.add_argument("--skip-packages-regex", default="", help="regex for package names")
    parser.add_argument("--skip-keys", default="", help="space-separated dependency keys")
    parser.add_argument(
        "--platform", default="win64", help="robostack.yaml platform key, e.g. win64 or osx-arm64"
    )
    args = parser.parse_args()

    mapping = {}
    for mapping_file in args.mapping:
        with open(mapping_file, encoding="utf-8") as f:
            mapping.update(yaml.safe_load(f) or {})

    print(
        " ".join(
            resolve(
                args.paths,
                args.distro,
                mapping,
                skip_packages=args.skip_packages.split(),
                skip_packages_regex=args.skip_packages_regex,
                skip_keys=args.skip_keys.split(),
                platform=args.platform,
            )
        )
    )


if __name__ == "__main__":
    main()
