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

import pathlib
import re

WORKFLOWS = pathlib.Path(__file__).resolve().parents[1] / "workflows"


def test_cmd_steps_do_not_use_if_errorlevel():
    # `if errorlevel N` means errorlevel >= N, so negative exit codes pass it: a colcon build
    # failing with 4294967295 (-1, e.g. a failed MSVC link) left the job green.
    offending = [
        f"{path.name}:{lineno}"
        for path in sorted(WORKFLOWS.glob("*.y*ml"))
        for lineno, line in enumerate(path.read_text().splitlines(), 1)
        if re.search(r"\bif\s+(not\s+)?errorlevel\b", line, re.IGNORECASE)
    ]
    assert not offending, "use `if %ERRORLEVEL% NEQ 0` instead: " + ", ".join(offending)


def test_pixi_lock_of_build_tools_is_dropped_before_adding_ros_packages():
    # `pixi add` keeps the versions locked by the build tools install where it can, e.g. a newer icu
    # than RoboStack humble's rviz2 is built against: the solver then fell back to old RoboStack
    # builds (a whole older ros2-distro-mutex, rclcpp 16.0.19) instead of updating icu.
    text = (WORKFLOWS / "reusable-ros-tooling-win-build.yml").read_text()
    add = text.index("pixi add @all")
    step = text.rindex("- name:", 0, add)
    assert "Remove-Item pixi.lock" in text[step:add], "remove pixi.lock before `pixi add`"
