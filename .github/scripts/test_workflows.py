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
