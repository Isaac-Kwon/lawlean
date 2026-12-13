# SPDX-License-Identifier: Apache-2.0
"""Entry points kept for installed console scripts."""


def tui() -> int:
    from lawlean.tui.app import main

    return main()


def gui() -> int:
    from lawlean.gui.launcher import main

    return main()
