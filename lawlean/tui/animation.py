# SPDX-License-Identifier: Apache-2.0
"""A Textual animator that stays stopped once it was stopped.

Textual stops its animator when the app quits, but screens still run their pending callbacks while they close (the tab
underline moves then). Such a late ``animate`` marks the animator as busy although no timer will ever run again, and whoever
waits for the animations to finish (``Pilot.press`` of the key that quits) waits for ever.
"""
from __future__ import annotations

from textual._animator import Animator
from textual.app import App


class StoppableAnimator(Animator):
    stopped = False

    async def start(self) -> None:
        self.stopped = False
        await super().start()

    async def stop(self) -> None:
        self.stopped = True
        await super().stop()

    def animate(self, *args, **kwargs) -> None:
        if not self.stopped:
            super().animate(*args, **kwargs)


def install(app: App) -> None:
    """Give ``app`` a ``StoppableAnimator``; call it in ``__init__``, before any widget binds the animator."""
    app._animator = StoppableAnimator(app)
    app._animate = app._animator.bind(app)
