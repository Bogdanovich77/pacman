"""
animator.py -- Simple frame cycling utility for sprite animations.

Tracks a current frame index that advances every `frame_duration` ticks.
Supports looping and non-looping (one-shot) animations.
"""


class Animator:
    """Cycles through animation frames at a fixed tick rate.

    Parameters
    ----------
    num_frames : int
        Total number of frames in the animation.
    frame_duration : int
        Number of ticks each frame is displayed before advancing.
    loop : bool
        If True, the animation restarts from frame 0 after the last frame.
        If False, the animation stops on the last frame and sets finished.
    """

    def __init__(self, num_frames: int, frame_duration: int, loop: bool = True):
        self.num_frames = num_frames
        self.frame_duration = frame_duration
        self.loop = loop

        self._frame: int = 0
        self._tick: int = 0
        self._finished: bool = False

    def update(self) -> None:
        """Advance the animation by one tick.

        Increments the internal tick counter and advances to the next frame
        when the frame duration is reached. Non-looping animations stop on
        the final frame and set the finished flag.
        """
        if self._finished:
            return

        self._tick += 1
        if self._tick >= self.frame_duration:
            self._tick = 0
            if self._frame < self.num_frames - 1:
                self._frame += 1
            elif self.loop:
                self._frame = 0
            else:
                # Non-looping: stay on last frame, mark finished
                self._finished = True

    @property
    def current_frame(self) -> int:
        """Return the current frame index (0-based)."""
        return self._frame

    @property
    def finished(self) -> bool:
        """Return True when a non-looping animation has completed all frames."""
        return self._finished

    def reset(self) -> None:
        """Restart the animation from frame 0 and clear the finished flag."""
        self._frame = 0
        self._tick = 0
        self._finished = False
