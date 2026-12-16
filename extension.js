import { Extension, InjectionManager } from 'resource:///org/gnome/shell/extensions/extension.js';
import * as Main from 'resource:///org/gnome/shell/ui/main.js';

export default class SmoothOverviewExitExtension extends Extension {
    enable() {
        this._handlerId = null;
        this._injectionManager = null;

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

        this._injectionManager = new InjectionManager();
        this._injectionManager.overrideMethod(tracker, 'emit', originalMethod => {
            return function (signal, ...args) {
                if (signal === 'end' && args[1] === 0 && Main.overview?._shownState === 'HIDDEN') {
                    Main.overview._overview?.controls?.gestureEnd(0, args[0]);
                    return;
                }

                return originalMethod.call(this, signal, ...args);
            };
        });
    }

    disable() {
        if (this._handlerId !== null) {
            Main.overview?._swipeTracker?.disconnect(this._handlerId);
            this._handlerId = null;
        }

        if (this._injectionManager !== null) {
            this._injectionManager.clear();
            this._injectionManager = null;
        }
    }
}
