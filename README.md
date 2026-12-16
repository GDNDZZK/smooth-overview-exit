# Smooth Overview Exit

A tiny GNOME Shell extension that works around two touchpad gesture regressions introduced in **GNOME Shell 48.3** (commit `fb30a942` / [!3777](https://gitlab.gnome.org/GNOME/gnome-shell/-/merge_requests/3777)):

1. Exiting the Activities Overview with a 3-finger downward swipe stalls on the last non-zero frame until you lift your fingers.
2. Doing a 3-finger downward swipe on the desktop (`HIDDEN`) throws `Error: Invalid overview shown transition from HIDDEN to HIDING` in the journal and skips `controls.gestureEnd()` cleanup.

Upstream tracking:
- Issue: https://gitlab.gnome.org/GNOME/gnome-shell/-/issues/9585
- Merge Request: https://gitlab.gnome.org/GNOME/gnome-shell/-/merge_requests/4598

## Root Cause

In GNOME Shell 48.3+, `js/ui/overview.js` added an unconditional `if (progress === 0) return;` at the top of `_gestureUpdate()`:

```js
_gestureUpdate(tracker, progress) {
    if (progress === 0)
        return;

    if (!this._shown) {
        // ...
    }

    this._overview.controls.gestureProgress(progress);
}
```

- When exiting an already-open overview (`this._shown === true`), once the swipe clamps to `0`, `_gestureUpdate()` returns early and drops the final `controls.gestureProgress(0)` update until fingers are lifted.
- When swiping down on the desktop (`_shownState === 'HIDDEN'`), `_gestureUpdate()` returns early so the overview never leaves `HIDDEN`, but `_gestureEnd()` still unconditionally calls `_changeShownState(OverviewShownState.HIDING)`, throwing an error before `controls.gestureEnd()` can run `prepareToLeaveOverview()` and reset `gestureInProgress`.

## How This Extension Works

1. Connects to `Main.overview._swipeTracker`'s `update` signal and dispatches the missing `controls.gestureProgress(0)` when `progress === 0 && Main.overview._shown`.
2. Uses `InjectionManager` to intercept `Main.overview._swipeTracker.emit('end', duration, 0)` when `Main.overview._shownState === 'HIDDEN'`, running `controls.gestureEnd(0, duration)` directly so `gestureInProgress` and `prepareToLeaveOverview()` are cleaned up without triggering the invalid `HIDDEN -> HIDING` transition.

Once fixed upstream, the extension stays harmless and cleanly restores everything on `disable()`.

## Installation

```bash
git clone https://github.com/GDNDZZK/smooth-overview-exit.git
cd smooth-overview-exit
make install
```

On Wayland, log out and log back in so GNOME Shell detects the newly installed extension, then enable it:

```bash
gnome-extensions enable smooth-overview-exit@gdndzzk.github.io
```

## Supported GNOME Shell Versions

- GNOME Shell 48 (48.3+)
- GNOME Shell 49
- GNOME Shell 50

## License

GPL-3.0-or-later
