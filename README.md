# Smooth Overview Exit

A tiny GNOME Shell extension that fixes a regression introduced in **GNOME Shell 48.3** where exiting the Activities Overview via a 3-finger touchpad swipe stalls on the last non-zero frame until you lift your fingers.

一个极简的 GNOME Shell 扩展，用于修复自 **GNOME Shell 48.3** 引入的触控板手势回归问题：在活动界面用三指下滑退出时，画面会卡在最后一个非零帧，直到松开手指才完成动画。

## Root Cause / 原因分析

In GNOME Shell 48.3+, `js/ui/overview.js` added an early return at the top of `_gestureUpdate()`:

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

This check was meant to prevent downward swipes on the desktop (`!this._shown`) from entering the overview. However, because it returns unconditionally when `progress === 0`, exiting an already-open overview (`this._shown === true`) drops the final `progress = 0` update once the swipe clamps to `0`. The overview stays stuck at the previous non-zero progress value until the fingers are lifted and `_gestureEnd()` runs.

## How This Extension Fixes It / 修复原理

This extension listens to `Main.overview._swipeTracker`'s `update` signal and dispatches the missing `controls.gestureProgress(0)` only when `progress === 0 && Main.overview._shown`, preserving the desktop guard while letting the exit gesture smoothly reach `0` before finger release.

If GNOME Shell fixes this upstream in the future, the extension automatically becomes a no-op (`controls._stateAdjustment.value` is already `0`).

## Installation / 安装方法

```bash
git clone https://github.com/GDNDZZK/smooth-overview-exit.git
cd smooth-overview-exit
make install
```

On Wayland, log out and log back in so GNOME Shell detects the newly installed extension, then enable it:

```bash
gnome-extensions enable smooth-overview-exit@gdndzzk.github.io
```

## Supported GNOME Shell Versions / 支持版本

- GNOME Shell 48 (48.3+)
- GNOME Shell 49
- GNOME Shell 50

## Automated Release & EGO Upload / CI/CD 自动发布

Pushing a version tag (e.g. `v1.0.0`) or manually triggering the **Release & Upload to EGO** workflow will automatically validate, pack, create a GitHub Release, and upload the bundle to `extensions.gnome.org`.

Configure these repository secrets once:

```bash
gh secret set EGO_USERNAME --repo GDNDZZK/smooth-overview-exit
gh secret set EGO_PASSWORD --repo GDNDZZK/smooth-overview-exit
```

## License

GPL-3.0-or-later
