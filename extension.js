import { Extension } from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

export default class SmoothOverviewExitExtension extends Extension {
    enable() {
        this._handlerId = null;

        const tracker = Main.overview?._swipeTracker;
        if (!tracker)
            return;

        this._handlerId = tracker.connect('update', (_tracker, progress) => {
            if (progress !== 0 || !Main.overview._shown)
                return;

            const controls = Main.overview._overview?.controls;
            if (!controls)
                return;

            if (controls._stateAdjustment?.value !== 0)
                controls.gestureProgress(0);
        });
    }

    disable() {
        if (this._handlerId !== null) {
            Main.overview?._swipeTracker?.disconnect(this._handlerId);
            this._handlerId = null;
        }
    }
}
